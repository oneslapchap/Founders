"""Start one private vLLM process and supervise a time-limited Founders job on Linux."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

from run import lock_run
from server import DEFAULT, LOCAL

ROOT = Path(__file__).resolve().parent


def stop_pod(pod, key):
    # Stop only this Pod. Termination would discard the volume disk.
    req = urllib.request.Request(f"https://api.runpod.io/v2/pods/{pod}/action",
        b'{"action":"stop"}', {"Authorization":"Bearer "+key, "Content-Type":"application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=15) as response:
                print("Runpod stop requested", response.status, flush=True)
                return
        except OSError as exc:
            print("Stop request failed",exc,flush=True)
            if attempt < 2:
                time.sleep(3)
    raise RuntimeError("Stop the Pod manually in the Runpod console now")


def end_group(proc):
    try:
        os.killpg(proc.pid,signal.SIGTERM)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            pass
        os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def ready_model(model):
    with LOCAL.open("http://127.0.0.1:8000/v1/models", timeout=3) as response:
        if model not in [m["id"] for m in json.load(response)["data"]]:
            raise RuntimeError("Different model on port 8000. Wait for it to unload or stop it first.")


def keep_warm(llm):
    """Only the original owner can shut down its server. Never unload mid-job."""
    import fcntl
    try:
        while llm.poll() is None:
            remaining = (ROOT/"runs/overnight.lock").stat().st_mtime + 600 - time.time()
            if remaining > 0:
                try:
                    llm.wait(timeout=min(remaining,600))
                    return
                except subprocess.TimeoutExpired:
                    continue
            with (ROOT/"runs/overnight.lock").open("a+b") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                # A later simulation may have refreshed the idle timer while we waited.
                if os.fstat(lock.fileno()).st_mtime + 600 <= time.time():
                    end_group(llm)
                    return
    finally:
        if llm.poll() is None:
            end_group(llm)


class EngineFailure(RuntimeError):
    """A failed simulation whose model server needs restarting."""


def engine_failure(llm, offset):
    # Ignore earlier seeds and avoid loading an entire long-running access log.
    path = ROOT/"runs/vllm.log"
    if path.exists():
        with path.open("rb") as log:
            log.seek(offset)
            for line in log:
                if b"cuda out of memory" in line.lower() or b"OutOfMemoryError" in line:
                    return "GPU out of memory"
                if b"EngineDeadError" in line:
                    return "vLLM engine died"
    if llm is not None and llm.poll() is not None:
        return "vLLM exited"
    try:
        with LOCAL.open("http://127.0.0.1:8000/health", timeout=3):
            return None
    except OSError:
        return "vLLM health check failed"


def supervise(o):
    deadline = time.monotonic()+3600*o.hours
    for attempt in range(3):
        try:
            return run_attempt(o, deadline)
        except EngineFailure as exc:
            if attempt == 2 or time.monotonic()+10 >= deadline:
                raise RuntimeError(f"{exc}. Recovery stopped. Check runs/vllm.log.") from exc
            o.concurrency = max(1, o.concurrency // 2)
            print(f"{exc}. Recovery {attempt+1}/2 in 10s · seed {o.seed} · "
                  f"up to {o.concurrency} simultaneous decisions · resuming checkpoint",
                  flush=True)
            time.sleep(10)
            if time.monotonic() >= deadline:
                raise TimeoutError("Session limit reached during recovery") from exc


def run_attempt(o, deadline):
    env = dict(os.environ)
    env.pop("RUNPOD_API_KEY",None)
    env.setdefault("HF_HOME",str(ROOT/".hf-cache"))
    # Invoking .venv/bin/python directly does not put its Ninja executable on PATH.
    env["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), env.get("PATH", os.defpath)])
    settings = dict(cwd=ROOT,env=env,start_new_session=True)
    cli = shutil.which("vllm",path=str(Path(sys.executable).parent)) or shutil.which("vllm")
    if not cli:
        raise RuntimeError("Install vLLM first. See SERVER.md")
    command = [cli,"serve",o.model,"--host","127.0.0.1","--port","8000",
               "--gpu-memory-utilization","0.85",
               "--max-model-len","8192","--max-num-seqs",str(o.concurrency)]
    llm = None
    try:
        try:
            ready_model(o.model)
            print(f"Reusing {o.model} already loaded on the GPU.", flush=True)
        except urllib.error.URLError as exc:
            if not isinstance(exc.reason, ConnectionRefusedError):
                raise RuntimeError("Cannot verify vLLM on port 8000. Check runs/vllm.log") from exc
            print(f"Starting vLLM for {o.model} with an 85% GPU memory target. Cached weights are reused when available.", flush=True)
            with (ROOT/"runs/vllm.log").open("a") as log:
                print(f"\nSeed {o.seed} · {o.model} · {time.ctime()}", file=log, flush=True)
                llm = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, **settings)
            startup = min(deadline,time.monotonic()+1800)
            while True:
                if llm.poll() is not None:
                    raise RuntimeError("vLLM exited. Check runs/vllm.log")
                if time.monotonic() >= startup:
                    raise TimeoutError("GPU startup timed out")
                try:
                    ready_model(o.model)
                    break
                except OSError:
                    time.sleep(2)
        args = [sys.executable,"-u","run.py","server","--model",o.model,
                "--until",str(o.until),"--hourly",str(o.hourly),
                "--concurrency",str(o.concurrency),"--seed",str(o.seed)]
        if o.benchmark:
            args.append("--benchmark")
        if o.archive_only:
            args.append("--archive-only")
        log_path = ROOT/"runs/vllm.log"
        offset = log_path.stat().st_size if log_path.exists() else 0
        job = subprocess.Popen(args,**settings)
        try:
            status = job.wait(timeout=max(0,deadline-time.monotonic()))
            if status == 1 and not o.benchmark:
                reason = engine_failure(llm, offset)
                if reason:
                    raise EngineFailure(reason)
            if status:
                raise RuntimeError(f"Founders exited with status {status}")
        except subprocess.TimeoutExpired:
            print("Time limit reached. Resume with the same seed.",flush=True)
        finally:
            if job.poll() is None:
                end_group(job)
        if o.keep_warm and not o.stop_pod and job.returncode == 0:
            if llm is None:
                print("Leaving the existing vLLM server running.", flush=True)
            owner, llm = llm, None
            return owner
    finally:
        if llm is not None:
            end_group(llm)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark",action="store_true")
    parser.add_argument("--hours",type=float,default=16)
    parser.add_argument("--hourly",type=float,required=True,help="USD per GPU hour")
    parser.add_argument("--until",type=int,default=300)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--concurrency",type=int,default=64)
    parser.add_argument("--model",default=DEFAULT,choices=["Qwen/Qwen3-"+n+"B" for n in ("4","8","14","32")])
    parser.add_argument("--stop-pod",action="store_true",help="Stop this Runpod Pod on exit, including failure")
    parser.add_argument("--archive-only", action="store_true",
                        help="Keep server checkpoints and monthly archives, defer HTML export")
    parser.add_argument("--keep-warm", action="store_true", help="Keep a new server loaded for 10 idle minutes")
    o = parser.parse_args()
    if o.archive_only and o.benchmark:
        parser.error("--archive-only requires a simulation")
    if not (sys.platform=="linux" and 0<o.hours<=168 and math.isfinite(o.hourly)
            and o.hourly>=0 and 1<=o.concurrency<=256 and 0<=o.seed<2**31 and o.until>0):
        parser.error("Use Linux, 0–168 hours (positive), positive years, a valid seed, rate and concurrency 1–256")
    pod = os.getenv("RUNPOD_POD_ID","")
    key = os.getenv("RUNPOD_API_KEY")
    if o.stop_pod and not (re.fullmatch("[a-zA-Z0-9_-]+",pod) and key
                            and Path("/workspace") in ROOT.parents):
        parser.error("--stop-pod requires RUNPOD_POD_ID, RUNPOD_API_KEY and a checkout under /workspace")
    (ROOT/"runs").mkdir(exist_ok=True)
    with (ROOT/"runs/overnight.lock").open("a+b") as lock:
        lock_run(lock)
        # Publish only after locking, so a competing launch cannot replace the live log.
        name = os.environ.pop("FOUNDERS_JOB_LOG", "")
        lock.truncate(0)
        if re.fullmatch(r"overnight-[0-9]+-[a-zA-Z0-9]+", name):
            lock.write(name.encode("ascii"))
            lock.flush()
        print(f"Session limit {o.hours}h · estimated compute ${o.hours*o.hourly:.2f} · "
              f"stop Pod on exit {o.stop_pod}",flush=True)
        signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
        try:
            owner = supervise(o)
        finally:
            lock.truncate(0)
            os.utime(lock.fileno(), None)
            if o.stop_pod:
                stop_pod(pod,key)
            else:
                print("GPU rental remains active. Stop it in the console.",flush=True)

    if owner is not None:
        print("Run finished. Close this window and reopen to start another run. "
              "Qwen will unload after 10 idle minutes.", flush=True)
        keep_warm(owner)


if __name__=="__main__":
    main()
