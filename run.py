"""Resumable, one decision per living villager. Python 3.9+, no pip dependencies."""
import argparse, getpass, json, os, random, time, urllib.request, urllib.error, sys, signal
from pathlib import Path
from contextlib import ExitStack
from engines import Engine
from island import continue_village, new_world, request, resolve, DAYS, LIMIT, LOCAL_MODELS, CLOUD_MODES, schema as decision_schema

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
    props=decision_schema(req)["properties"]
    if (d["agent"]!=req["agent"] or d["model"]!=req["model"] or d["request"]!=req or
        set(parsed)!=set(props) or any(parsed[k] not in v["enum"] for k,v in props.items()) or parsed["action"]!=d["action"] or d["action"] not in req["choices"]):
        raise ValueError("Invalid decision or stale checkpoint")

def run(o):
    folder=ROOT/"runs"/str(o.seed)/o.mode
    folder.mkdir(parents=True,exist_ok=True)
    state=folder/"world.json"
    founders = getattr(o, "founders", None)
    if state.exists():
        w=json.loads(state.read_text(encoding="utf-8"))
    else:
        w=new_world(founders or 2,o.seed,o.mode)
    if founders is not None and founders != w["initial"]:
        raise ValueError("This seed already has a different founder count. Use a fresh seed.")
    if w["lineup"]!=o.mode or w["seed"]!=o.seed:
        raise ValueError("Checkpoint mismatch")
    target = o.until
    if w["done"] < target:
        continue_village(w)
    if w["over"] or w["done"] >= target:
        return w
    key=None
    if o.mode in CLOUD_MODES:
        if not o.paid: raise ValueError("Paid requests disabled. Read README.md and explicitly pass --paid.")
        key=os.getenv("OPENAI_API_KEY") or getpass.getpass("OpenAI API key (hidden): ").strip()
        if not key: raise ValueError("Missing API key")
        if o.mode == "cloud-large" and not state.exists():
            # Remember the starting count even if the first paid day is interrupted.
            save(state,w)
    meter=folder/"attempts.json"
    attempts=json.loads(meter.read_text(encoding="utf-8")) if meter.exists() else 0
    if o.mode in LOCAL_MODELS:
        model = LOCAL_MODELS[o.mode]
        # Two private 14B copies exceed 16 GB. Close one before loading the next.
        server_limit = 1 if o.mode == "qwen" else o.servers
        resident = o.mode != "qwen" and o.resident
    with ExitStack() as stack:
        servers={}
        def close_servers():
            while servers:
                servers.popitem()[1].close()
        stack.callback(close_servers)
        while not w["over"] and w["done"]<target:
            start=time.monotonic()
            decisions=[]
            for a in w["agents"]:
                if not a["alive"]: continue
                i=a["id"]
                req=request(w,a)
                path=folder/("d%03d-a%02d.json"%(w["day"],i))
                if path.exists():
                    d=json.loads(path.read_text(encoding="utf-8"))
                    validate(req,d)
                else:
                    print("Day %3d | %s | %s"%(w["day"],o.mode,a["name"]),flush=True)
                    if o.mode in LOCAL_MODELS:
                        if i not in servers:
                            if len(servers)>=server_limit:
                                # Keep the first villagers warm across days and rotate the last slot.
                                servers.popitem()[1].close()
                            eng=Engine(o.threads,i,resident,folder/"models",model)
                            servers[i]=eng
                            eng.ensure([model],True)
                        ans=servers[i].decide(req)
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
                        ans=dict(raw=json.dumps(reply),agent=i,model="fixture",call=i,
                                 version="DEMO",pid=None,ms=0,in_tokens=0,out_tokens=0)
                    d=dict(request=req,action=json.loads(ans["raw"])["action"],**ans)
                    validate(req,d)
                    save(path,d)
                decisions.append(d)
            w=resolve(w,decisions)
            for a in w["agents"]:
                if not a["alive"] and a["id"] in servers:
                    servers.pop(a["id"]).close()
            save(state,w)
            if w["done"] < target:
                continue_village(w)
            print("Day %d saved | %d alive | %.1fs"%(w["done"],sum(a["alive"] for a in w["agents"]),time.monotonic()-start),flush=True)
    return w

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
    parser.add_argument("mode",choices=["demo",*LOCAL_MODELS,*CLOUD_MODES,"compare"])
    parser.add_argument("--founders", type=int, help="Starting adults for cloud-large (2–100, default 2)")
    parser.add_argument("--seed",type=int,default=42)
    duration = parser.add_mutually_exclusive_group()
    duration.add_argument("--until", type=int, default=DAYS, help="Absolute target day (default 100)")
    duration.add_argument("--days", type=int, help="Start a fresh village for this many days, using the first unused seed")
    parser.add_argument("--threads",type=int,default=4)
    parser.add_argument("--servers", type=int, default=4, metavar="N",
                        help="Maximum private local servers retained (default 4)")
    parser.add_argument("--resident",action="store_true",
                        help="Keep local weights loaded between decisions for up to 30 minutes")

    parser.add_argument("--paid",action="store_true")
    parser.add_argument("--max-calls",type=int,default=10000)
    o=parser.parse_args()
    if o.founders is not None and (o.mode != "cloud-large" or not 2 <= o.founders <= LIMIT):
        parser.error("--founders requires cloud-large and 2–100 adults")
    if not 1 <= o.servers <= LIMIT:
        parser.error(f"Use 1–{LIMIT} servers.")
    if o.until < 1 or (o.days is not None and o.days < 1):
        parser.error("Days must be positive.")
    if not (1<=o.threads<=16 and 0<=o.seed<2**31):
        parser.error("Use threads 1–16 and seed 0–2147483647.")
    if o.days is not None:
        if o.mode == "compare":
            parser.error("--days is for new simulations only")
        if o.mode in CLOUD_MODES and not o.paid:
            parser.error("Paid requests disabled. Read README.md and explicitly pass --paid.")
        o.seed = reserve_seed(ROOT/"runs", o.mode, o.seed)
        o.until = o.days
        print(f"Fresh experiment · Seed {o.seed} · Target day {o.until}", flush=True)
    folder=ROOT/"runs"/str(o.seed)
    if o.mode=="compare":
        from report import compare
        compare(folder)
    else:
        folder.mkdir(parents=True,exist_ok=True)
        with (folder/(o.mode+".lock")).open("a+b") as lock:
            lock_run(lock)
            w=run(o)
            if not any(a["alive"] for a in w["agents"]):
                print(f"Village extinct on day {w['done']}. No villagers remain to take turns.")
            from report import render
            render(w,folder/o.mode)

if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
    try: main()
    except KeyboardInterrupt: sys.exit("Paused. Repeat the command to resume.")
    except Exception as e: sys.exit("Stopped. %s. Repeat the command to resume."%e)
