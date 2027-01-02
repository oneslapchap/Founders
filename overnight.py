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


def supervise(o):
    deadline = time.monotonic()+3600*o.hours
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
               "--max-model-len","8192","--max-num-seqs",str(o.concurrency)]
    with (ROOT/"runs/vllm.log").open("a") as log:
        llm = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, **settings)
        try:
            startup = min(deadline,time.monotonic()+1800)
            while True:
                if llm.poll() is not None:
                    raise RuntimeError("vLLM exited. Check runs/vllm.log")
                if time.monotonic() >= startup:
                    raise TimeoutError("GPU startup timed out")
                try:
                    with LOCAL.open("http://127.0.0.1:8000/v1/models", timeout=3) as response:
                        if o.model not in [m["id"] for m in json.load(response)["data"]]:
                            raise RuntimeError("Wrong model on port 8000")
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
            job = subprocess.Popen(args,**settings)
            try:
                status = job.wait(timeout=max(0,deadline-time.monotonic()))
                if status:
                    raise RuntimeError(f"Founders exited with status {status}")
            except subprocess.TimeoutExpired:
                print("Time limit reached. Resume with the same seed.",flush=True)
            finally:
                if job.poll() is None:
                    end_group(job)
        finally:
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
        print(f"Session limit {o.hours}h · estimated compute ${o.hours*o.hourly:.2f} · "
              f"stop Pod on exit {o.stop_pod}",flush=True)
        signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
        try:
            supervise(o)
        finally:
            if o.stop_pod:
                stop_pod(pod,key)
            else:
                print("GPU rental remains active. Stop it in the console.",flush=True)


if __name__=="__main__":
    main()
