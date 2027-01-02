"""Resumable, one decision per living villager. Python 3.9+, no pip dependencies."""
import argparse, errno, getpass, json, os, random, time, urllib.request, urllib.error, sys, signal
from pathlib import Path
from contextlib import closing, ExitStack, nullcontext
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from threading import Event, Lock
from engines import Engine, TemporaryOllamaError, manifest_path, installed_models
import storage
import subscription
import chronicle
import travel
import simtime
from island import valid_reply, continue_village, new_world, request, resolve, DAYS, FOUNDERS, LOCAL_MODELS, MODELS, CLOUD_MODES, CODEX_MODES, schema as decision_schema

ROOT = Path(__file__).resolve().parent
def reserve_seed(runs, mode, start=42):
    """Claim an unused folder, including when two launchers start together."""
    for seed in range(start, 2**31):
        try:
            (runs / str(seed) / mode).mkdir(parents=True)
        except FileExistsError:
            continue
        return seed
    raise RuntimeError("No unused seeds remain.")


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)

class Checkpoint:
    def __init__(self,path):
        self.file=storage.HistoryFile(path)
        self.count=0

    def save(self,w):
        def history():
            if not self.file.offset:
                yield b'{"log":['
            for i in range(self.count,len(w["log"])):
                if i:
                    yield b','
                yield json.dumps(w["log"][i],ensure_ascii=False,separators=(",",":")).encode()
        def tail():
            yield b'],'
            current={k:v for k,v in w.items() if k not in ("log","agents")}
            yield json.dumps(current,ensure_ascii=False,separators=(",",":")).encode()[1:-1]
            yield b',"agents":['
            for i,a in enumerate(w["agents"]):
                if i:
                    yield b','
                yield json.dumps(a,ensure_ascii=False,separators=(",",":")).encode()
            yield b']}'
        self.file.write(history(),tail())
        self.count=len(w["log"])


def cloud(req, key):
    schema = decision_schema(req)
    body = dict(model="gpt-6-luna",messages=req["messages"],store=False,
                reasoning_effort="none",max_completion_tokens=80,
                response_format=dict(type="json_schema",json_schema=dict(
                    name="decision",strict=True,schema=schema)))
    r = urllib.request.Request("https://api.openai.com/v1/chat/completions",
        json.dumps(body).encode(),{"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=60) as f:
            data=json.load(f)
    except urllib.error.HTTPError as e:
        raise RuntimeError("API HTTP %s. Check key, model access, billing and rate limits. Resume later."%e.code) from None
    choice=data["choices"][0]
    if choice["finish_reason"]!="stop" or not choice["message"].get("content"):
        raise ValueError("Incomplete or refused response")
    return dict(raw=choice["message"]["content"],agent=req["agent"],model=req["model"],
                version=data["model"],call=data["id"],pid=None,in_tokens=data["usage"]["prompt_tokens"],
                out_tokens=data["usage"]["completion_tokens"])

def validate(req,d):
    parsed=json.loads(d["raw"])
    if (d["agent"]!=req["agent"] or d["model"]!=req["model"] or d["request"]!=req or
        not valid_reply(req,parsed) or parsed["action"]!=d["action"] or d["action"] not in req["choices"]):
        raise ValueError("Invalid decision or stale checkpoint")

CODEX_WORKERS = 12
SMOL_WORKERS = 8
SMOL_THREADS = 1


def mac_value(name):
    """Read a numeric macOS kernel value without spawning a process per turn."""
    import ctypes
    value=ctypes.c_uint64()
    size=ctypes.c_size_t(ctypes.sizeof(value))
    status=ctypes.CDLL(None).sysctlbyname(name.encode(),ctypes.byref(value),ctypes.byref(size),None,0)
    return None if status else value.value


class MacPool:
    """Bound simultaneous Metal work separately from warm private models."""
    def __init__(self, workers, automatic):
        memory=mac_value("hw.memsize") or 0
        # Budget 512 MiB per server including the runner and leave half for macOS,
        # the Python world, replay generation and transient allocations.
        budget=max(1,min(16,memory//(1024**3))) if memory else 4
        self.limit=min(budget,16 if automatic else workers)
        self.workers=min(self.limit,workers)
        self.capacity=self.limit
        self.healthy=0

    def tune(self,cache,pressure=None):
        if pressure is None:
            pressure=mac_value("kern.memorystatus_vm_pressure_level")
        previous=self.capacity
        if pressure is not None and pressure>=4:
            print("High memory pressure · releasing private models. Waiting to resume automatically.",flush=True)
            close_servers(cache,list(cache))
            self.capacity=1
            self.healthy=0
            while pressure is not None and pressure>=4:
                time.sleep(3)
                pressure=mac_value("kern.memorystatus_vm_pressure_level")
            print("Memory available · resuming with one worker.",flush=True)
        if pressure!=1:
            self.healthy=0
            self.capacity=min(self.capacity,4) if pressure is None else max(1,self.capacity//2)
        elif self.capacity<self.limit:
            self.healthy+=1
            if self.healthy>=6:
                self.capacity+=1
                self.healthy=0
        if previous!=self.capacity:
            print(f"Memory adjustment · up to {self.capacity} private models",flush=True)
        close_servers(cache,list(cache)[self.capacity:])
        return min(self.workers,self.capacity),self.capacity


class ReducePool(Exception):
    """Drain in-flight requests before changing the private model budget."""


def smol_threads(workers, living):
    # Use spare cores for small Windows villages without doubling a full pool.
    if os.name == "nt" and 2 * min(workers, living) <= (os.cpu_count() or 1):
        return 2
    return SMOL_THREADS


def smol_workers(default=SMOL_WORKERS):
    """Keep local capacity settings alongside the runs, outside version control."""
    path = ROOT / "runs" / "smol-workers.txt"
    try:
        value = path.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        return default
    if value not in {str(n) for n in range(1, 17)}:
        raise ValueError(f"Expected a worker count from 1 to 16 in {path}")
    return int(value)


def store_decision(req,ans,path):
    d=dict(request=req,action=json.loads(ans["raw"])["action"],**ans)
    validate(req,d)
    save(path,d)
    return d


def parallel_turn(w,folder,civic,workers,threads=None,cache=None,pool_limits=None,server=None):
    """Collect independent decisions from the same world, then resolve in ID order."""
    living=[a for a in w["agents"] if a["alive"]]
    results={}
    pending=[]
    recall=None
    for a in living:
        path=folder/("d%03d-a%02d.json"%(w["day"],a["id"]))
        if path.exists():
            d=json.loads(path.read_text(encoding="utf-8"))
            # A later villager may have finished first during an interrupted turn.
            if not results:
                civic=d["request"].get("civic",0)
                recall=d["request"].get("recall",0)
            validate(request(w,a,civic=civic,recall=recall),d)
            results[a["id"]]=d
        else:
            pending.append((a,path))

    # Use warm servers first. Keep only the final batch so a new server
    # always has a free slot, even when the village outgrows the pool.
    capacity=pool_limits.capacity if pool_limits else workers
    retain=set()
    if cache is not None:
        # A pressure change can restart scheduling in the middle of a month.
        # Saved respondents no longer occupy a slot in the pending queue.
        close_servers(cache,[i for i in cache if i in results])
        pending.sort(key=lambda job: job[0]["id"] not in cache)
        retain={a["id"] for a,_ in pending[-capacity:]}
    stop=Event()
    bootstrap=Lock()
    def local_decision(req):
        # Close a failed server before retrying with the same private store.
        stores=folder/"models"
        agent=req["agent"]
        with ExitStack() as stack:
            engine=cache.pop(agent,None) if cache is not None else None
            if engine is None:
                manifest=manifest_path(req["model"])
                ready=any((root/manifest).is_file() for root in (stores/"template",installed_models(req["model"])))
                # Serialize first-time download only.
                with nullcontext() if ready else bootstrap:
                    engine=Engine(threads,agent,stores,req["model"])
                    stack.callback(engine.close)
                    engine.ensure()
            else:
                stack.callback(engine.close)
                engine.threads=threads
            engine.keep_alive="5m" if agent in retain else 0
            ans=engine.decide(req)
            if agent in retain:
                cache[agent]=engine
                stack.pop_all()
        return ans

    def collect(a,path):
        req=request(w,a,civic=civic,recall=recall)
        if w["lineup"]=="server":
            ans=server.decide(req,stop)
        elif w["lineup"]=="smol":
            for attempt in range(3):
                try:
                    ans=local_decision(req)
                    break
                except TemporaryOllamaError as error:
                    if attempt==2:
                        raise RuntimeError(f"{error}. Villager {a['id']} paused after 3 attempts. Resume from saved experiments.") from error
                    delay=2**attempt
                    print(f"{error}. Restarting villager {a['id']} in {delay}s (attempt {attempt+2}/3).",flush=True)
                    if stop.wait(delay):
                        raise RuntimeError("Turn paused") from error
        else:
            print(simtime.date(w,w["day"])+f" | {w['lineup']} | {a['name']}",flush=True)
            ans=subscription.recover(req,folder/"recovery.log",stop)
        return store_decision(req,ans,path)

    jobs=iter(pending)
    active=set()
    retained=0
    next_check=time.monotonic()+.5
    with ThreadPoolExecutor(max_workers=workers) as pool:
        try:
            while True:
                if pool_limits and time.monotonic()>=next_check:
                    pressure=mac_value("kern.memorystatus_vm_pressure_level")
                    if pressure and (pressure>=4 or (pressure>=2 and capacity>1)):
                        raise ReducePool(pressure)
                    next_check=time.monotonic()+.5
                # A finished job can still occupy a slot with its warm server.
                while len(active)<workers and len(active)+retained<capacity:
                    job=next(jobs,None)
                    if job is None:
                        break
                    active.add(pool.submit(collect,*job))
                if not active:
                    break
                finished,active=wait(active,timeout=0.5,return_when=FIRST_COMPLETED)
                for future in finished:
                    decision=future.result()
                    results[decision["agent"]]=decision
                    if decision["agent"] in retain:
                        retained+=1
        finally:
            stop.set()
            for future in active:
                future.cancel()
    return [results[a["id"]] for a in living]


def close_servers(cache,agents):
    with ExitStack() as stack:
        for agent in agents:
            stack.callback(cache.pop(agent).close)


def run(o):
    cache={}
    try:
        return simulate(o,cache)
    finally:
        close_servers(cache,list(cache))


def simulate(o,cache):
    folder=(ROOT/"runs").resolve()/str(o.seed)/o.mode
    folder.mkdir(parents=True,exist_ok=True)
    state=folder/"world.json"
    if state.exists():
        w=json.loads(state.read_text(encoding="utf-8"))
    else:
        legacy=(folder/"d001-a01.json").exists()
        w=new_world(2 if legacy else None,o.seed,o.mode)
        if not legacy:
            w["calendar"]="month"
        if w["calendar"]=="month":
            w["campaign"]=True
            chronicle.begin(w)
            travel.begin(w)
        if o.mode in CODEX_MODES:
            model = subscription.selected_model()
            w["reasoning_effort"] = subscription.selected_effort()
            for person in w["agents"]:
                person["model"] = model
        # Persist the rules and model before any first-year decisions.
        if o.mode not in CLOUD_MODES:
            save(state,w)
    if w["initial"] != (FOUNDERS if w.get("three_factions") else 2):
        raise ValueError("This older save uses a different starting population. Use --years for a fresh village.")
    if w["lineup"]!=o.mode or w["seed"]!=o.seed:
        raise ValueError("Checkpoint mismatch")
    period=simtime.period(w)
    target = o.until * period
    replay_path=(folder/"replay.html").resolve()
    print(f"Seed {w['seed']} · {o.mode} · Target year {o.until}",flush=True)
    if o.mode in CODEX_MODES:
        print(f"Model {w['agents'][0]['model']} · Reasoning {subscription.effort_label(w)}",flush=True)
    pool=None
    if o.mode=="smol":
        workers=getattr(o,"workers",SMOL_WORKERS)
        if sys.platform=="darwin":
            pool=MacPool(workers,getattr(o,"auto_pool",True))
            pool.tune(cache)
        print(f"SmolLM · up to {workers} villagers in parallel",flush=True)
    print(f"Replay · {replay_path.as_uri()}",flush=True)
    if o.mode in CODEX_MODES or o.mode in LOCAL_MODELS:
        print("Open runs/latest.html after the first month. Refresh to see progress. Ctrl+C pauses.",flush=True)
    print(f"Population · Year {max(1,simtime.year(w,w['done']))}: {sum(a['alive'] for a in w['agents'])}",flush=True)
    from report import LiveReplay
    live=LiveReplay(w,folder) if o.mode in CODEX_MODES or o.mode in LOCAL_MODELS else None
    if w["done"] < target:
        continue_village(w)
    if w["over"] or w["done"] >= target:
        return w
    key=None
    if o.mode in CLOUD_MODES:
        if not o.paid: raise ValueError("Paid requests disabled. Read README.md and explicitly pass --paid.")
        key=os.getenv("OPENAI_API_KEY") or getpass.getpass("OpenAI API key (hidden): ").strip()
        if not key: raise ValueError("Missing API key")
        if not state.exists(): save(state,w)
    checkpoint=Checkpoint(state)
    meter=folder/"attempts.json"
    attempts=json.loads(meter.read_text(encoding="utf-8")) if meter.exists() else 0
    while not w["over"] and w["done"]<target:
        decisions=[]
        civic=4 if "forecast" in w and w.get("calendar")=="month" else 0
        if o.mode in CODEX_MODES:
            decisions=parallel_turn(w,folder,civic,CODEX_WORKERS)
        elif o.mode=="smol":
            living=sum(a["alive"] for a in w["agents"])
            active,capacity=pool.tune(cache) if pool else (workers,workers)
            threads=smol_threads(active,living) if getattr(o,"auto_threads",False) else o.threads
            print(f"{simtime.date(w,w['day'])} | {living} villagers | {min(active,living)} parallel · {len(cache)}/{capacity} warm | {threads} thread(s) each",flush=True)
            started=time.monotonic()
            try:
                decisions=parallel_turn(w,folder,civic,active,threads,cache,pool)
            except ReducePool as change:
                # The completed replies are already on disk. Reload this month
                # and schedule only the remaining villagers at lower concurrency.
                pool.tune(cache,change.args[0])
                continue
        else:
            for a in w["agents"]:
                if not a["alive"]: continue
                i=a["id"]
                path=folder/("d%03d-a%02d.json"%(w["day"],i))
                if path.exists():
                    d=json.loads(path.read_text(encoding="utf-8"))
                    # Finish a partial month using the rules its first villager saw.
                    if not decisions:
                        civic=d["request"].get("civic",0)
                    req=request(w,a,civic=civic)
                    validate(req,d)
                else:
                    req=request(w,a,civic=civic)
                    print(simtime.date(w,w["day"])+f" | {o.mode} | {a['name']}",flush=True)
                    if o.mode in LOCAL_MODELS:
                        # Larger local models run sequentially.
                        with closing(Engine(o.threads, i, folder/"models", req["model"])) as engine:
                            engine.ensure()
                            ans=engine.decide(req)
                    elif o.mode in CLOUD_MODES:
                        if attempts>=o.max_calls: raise ValueError("Cloud request cap reached. Check usage before increasing.")
                        attempts+=1
                        save(meter,attempts)
                        t=time.monotonic()
                        ans=cloud(req,key)
                        ans["ms"]=round(1000*(time.monotonic()-t))
                    else:
                        verb=random.Random(req["seed"]).choice(req["choices"])
                        reply=dict(action=verb)
                        if req["partner"]: reply["family"]=random.Random(req["seed"]+1).choice(["yes","no"])
                        if req.get("ballot"): reply["chief"]=random.Random(req["seed"]+2).choice(req["ballot"])
                        if "speech" in req:
                            reply["say"]=random.Random(req["seed"]+3).choice(req["speech"])
                        if "front" in req:
                            reply["formation"]=random.Random(req["seed"]+4).choice(["line","wedge","flank","peace"])
                        ans=dict(raw=json.dumps(reply),agent=i,model="fixture",call=i,
                                 version="DEMO",pid=None,ms=0,in_tokens=0,out_tokens=0)
                    d=store_decision(req,ans,path)
                decisions.append(d)
        w=resolve(w,decisions)
        checkpoint.save(w)
        if w["done"] % period == 0 or w["over"]:
            print(f"Population · Year {max(1,simtime.year(w,w['done']))}: {sum(a['alive'] for a in w['agents'])}",flush=True)
        if o.mode in LOCAL_MODELS:
            retired={f"agent-{a['id']:02d}" for a in w["agents"] if a["died"]==w["done"]}
            if retired:
                close_servers(cache,[i for i in cache if f"agent-{i:02d}" in retired])
                storage.cleanup(folder,retired)
        if live:
            live.publish(w)
        if o.mode=="smol":
            print(f"Saved {w['done']}/{target} · {time.monotonic()-started:.1f}s",flush=True)
        if w["done"] < target:
            continue_village(w)
    return w

RUN_BUSY = 75

def lock_run(lock):
    # Closing the descriptor releases the lock, including on an interrupted run.
    if os.name=="nt":
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=[*MODELS, "compare"])
    parser.add_argument("--seed",type=int,default=42)
    duration = parser.add_mutually_exclusive_group()
    duration.add_argument("--until", type=int, default=None, help="Absolute target year (server 300, others 100)")
    duration.add_argument("--years","--days", type=int, help="Start a fresh village for this many years, using the first unused seed")
    parser.add_argument("--resume", action="store_true", help="Require a saved experiment for this mode and seed")
    duration.add_argument("--replay-only", action="store_true", help="Rebuild the saved replay without model calls")
    parser.add_argument("--threads",type=int,help="Inference threads per local model (Windows Smol auto 1–2, other Smol 1, others 4)")
    parser.add_argument("--workers",type=int,help="Concurrent Smol villagers (1–16, overrides runs/smol-workers.txt, default 8)")
    parser.add_argument("--paid",action="store_true")
    parser.add_argument("--max-calls",type=int,default=10000)
    gpu=parser.add_argument_group("server · local vLLM on port 8000")
    gpu.add_argument("--model", default=None, choices=["Qwen/Qwen3-"+size+"B" for size in ("4","8","14","32")])
    gpu.add_argument("--concurrency", type=int, default=64)
    gpu.add_argument("--hourly", type=float, default=1.39, help="Estimated GPU USD per hour")
    gpu.add_argument("--benchmark", action="store_true")
    gpu.add_argument("--archive-only", action="store_true",
                        help="Keep server checkpoints and monthly archives, defer HTML export")
    o = parser.parse_args()
    if o.archive_only and (o.mode!="server" or o.benchmark or o.replay_only):
        parser.error("--archive-only requires a server simulation")
    if o.until is None:
        o.until=300 if o.mode=="server" else DAYS
    if o.mode=="server":
        import math
        if not (1<=o.concurrency<=256 and math.isfinite(o.hourly) and o.hourly>=0):
            parser.error("Use concurrency 1–256 and a finite nonnegative hourly rate")
        if o.benchmark:
            if o.resume or o.replay_only or o.years is not None or o.until<1:
                parser.error("Benchmark with --until YEARS only")
            from server import benchmark
            return benchmark(o, ROOT/"runs")
    elif o.benchmark or o.model or o.concurrency!=64 or o.hourly!=1.39:
        parser.error("GPU options require server mode")
    o.auto_threads=o.mode=="smol" and o.threads is None
    if o.threads is None:
        o.threads=SMOL_THREADS if o.mode=="smol" else 4
    o.auto_pool=False
    if o.workers is None:
        configured=smol_workers(None) if o.mode=="smol" else None
        o.auto_pool=configured is None
        o.workers=configured or SMOL_WORKERS
    elif o.mode!="smol" or not 1<=o.workers<=16:
        parser.error("--workers is for smol only and must be 1–16")
    if o.until < 1 or (o.years is not None and o.years < 1):
        parser.error("Years must be positive.")
    if not (1<=o.threads<=16 and 0<=o.seed<2**31):
        parser.error("Use threads 1–16 and seed 0–2147483647.")
    if o.mode=="compare" and (o.resume or o.replay_only):
        parser.error("Choose an experiment mode to resume or watch")
    if o.resume and o.years is not None:
        parser.error("Use --until to resume an experiment")
    if o.years is not None:
        if o.mode == "compare":
            parser.error("--years is for new simulations only")
        if o.mode in CLOUD_MODES and not o.paid:
            parser.error("Paid requests disabled. Read README.md and explicitly pass --paid.")
        o.seed = reserve_seed(ROOT/"runs", o.mode, o.seed)
        o.until = o.years
    folder=(ROOT/"runs").resolve()/str(o.seed)
    if o.mode=="compare":
        from report import compare
        compare(folder)
    else:
        folder.mkdir(parents=True,exist_ok=True)
        with (folder/(o.mode+".lock")).open("a+b") as lock, ExitStack() as on_exit:
            try:
                lock_run(lock)
            except OSError as exc:
                if exc.errno not in (errno.EAGAIN, errno.EWOULDBLOCK) and not (
                        os.name=="nt" and exc.errno==errno.EACCES):
                    raise
                print(f"Seed {o.seed} · {o.mode} is already open in another process. "
                      "Return to the original terminal.", file=sys.stderr)
                if os.name!="nt":
                    print("If you suspended it with Ctrl+Z, use jobs -l to find the job "
                          "and fg %N to resume it (replace N with its job number).", file=sys.stderr)
                sys.exit(RUN_BUSY)
            state=folder/o.mode/"world.json"
            if (o.resume or o.replay_only) and not state.is_file():
                parser.error("No saved experiment for this mode and seed")
            if o.mode=="server":
                from server import simulate as serve
                return serve(o,folder/o.mode)
            if o.replay_only:
                from report import render
                saved=json.loads(state.read_text(encoding="utf-8"))
                if not saved["done"]:
                    parser.error("No completed turns to replay yet")
                render(saved,folder/o.mode)
                print("Open",(folder/o.mode/"replay.html").resolve().as_uri())
                return
            if o.mode in LOCAL_MODELS:
                # Close private engines first, then clean up while still holding the run lock.
                on_exit.callback(storage.cleanup,folder/o.mode)
            try:
                w=run(o)
            except MemoryError:
                # Avoid loading another copy of a large checkpoint under pressure.
                raise
            except (KeyboardInterrupt, SystemExit, Exception):
                folder_mode=folder/o.mode
                if (folder_mode/"world.json").exists():
                    checkpoint=json.loads((folder_mode/"world.json").read_text(encoding="utf-8"))
                    if checkpoint["done"]:
                        from report import render
                        render(checkpoint,folder_mode)
                raise
            from report import render, write_stats
            if o.mode in LOCAL_MODELS or o.mode in CODEX_MODES:
                write_stats(w,folder/o.mode)
            else:
                render(w,folder/o.mode)

if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
    try: main()
    except KeyboardInterrupt: sys.exit("Paused.")
    except Exception as e: sys.exit("Stopped. %s."%e)
