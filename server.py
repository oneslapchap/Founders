"""One loopback vLLM instance serves all villagers. No cloud API fallback."""
import gzip
import json
import time
from pathlib import Path
import urllib.error
import urllib.request
from collections import deque
from tempfile import TemporaryDirectory

import chronicle
import island
import report
import run
import simtime
import travel

DEFAULT = island.MODELS["server"]
CHAPTER = 50 * 12  # months per replay chapter
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Inference:
    def decide(self, req, stop):
        body = dict(model=req["model"], messages=req["messages"],
                    chat_template_kwargs={"enable_thinking": False},
                    structured_outputs={"json": island.schema(req)},
                    temperature=0.7, top_p=0.8, max_tokens=192)
        started = time.monotonic()
        for attempt in range(3):
            if stop.is_set():
                raise RuntimeError("Paused")
            body["seed"] = (req["seed"] + attempt) & 0x7fffffff
            call = urllib.request.Request("http://127.0.0.1:8000/v1/chat/completions",
                json.dumps(body).encode(), {"Content-Type": "application/json"})
            try:
                with LOCAL.open(call, timeout=180) as response:
                    data = json.load(response)
                choice = data["choices"][0]
                raw = choice["message"]["content"]
                if (choice["finish_reason"] != "stop" or not isinstance(raw, str)
                        or not island.valid_reply(req, json.loads(raw))):
                    raise ValueError("Invalid or truncated decision")
                usage = data["usage"]
                return dict(raw=raw, agent=req["agent"], model=req["model"],
                            version=data["model"], call=data["id"], pid=None,
                            ms=round(1000*(time.monotonic()-started)),
                            in_tokens=usage["prompt_tokens"], out_tokens=usage["completion_tokens"],
                            generation_seed=body["seed"])
            except urllib.error.HTTPError as error:
                if error.code not in (408, 429) and error.code < 500:
                    raise RuntimeError(f"vLLM HTTP {error.code}. Check model and vLLM log.") from error
                reason = str(error)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                reason = str(error)
            if attempt < 2:
                stop.wait(2**attempt)
        raise RuntimeError(f"Villager {req['agent']} failed after 3 tries. {reason}")


def village(seed, model, population=None):
    w = island.new_world(seed=seed, lineup="server")
    w.update(calendar="month", campaign=True)
    if population:
        # A synthetic June with seven months of history and a full census.
        import copy
        for i in range(len(w["agents"]), population):
            a = copy.deepcopy(w["agents"][i % 6])
            a.update(id=i+1, name=f"V{i+1}", lifespan=island.lifespan(seed,i+1))
            w["agents"].append(a)
        tick = 12*(population-1)+6
        w.update(day=tick, done=tick-1, needed=(3*population+1)//2)
        for a in w["agents"]:
            a["memory"] = [
                f"{simtime.date(w,d)} farmed, shared food with V{a['id']+1}, ate dinner, "
                f"stored {a['food']} meals, helped build the village well and guarded the settlement."
                for d in range(tick-7,tick)]
    for a in w["agents"]:
        a["model"] = model
    chronicle.begin(w)
    travel.begin(w)
    return w


def archive(folder, w):
    """Write immutable monthly evidence before committing the new resume point."""
    tick = w["done"]
    frame = report.snapshot(w)
    if tick % CHAPTER == 0:
        # A new chapter needs all deceased ancestors for its opening frame.
        frame["agents"] = [{k:v for k,v in a.items() if k != "memory"} for a in w["agents"]]
    row = w["log"][-1] if tick else None
    memories = {d["agent"]: w["agents"][d["agent"]-1]["memory"][-1]
                for d in row["decisions"]} if row else {}
    name = folder / f"{tick:06}.json.gz"
    tmp = name.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=1) as stream:
        json.dump([frame,row,memories], stream, ensure_ascii=False, separators=(",",":"))
    tmp.replace(name)
    w["log"].clear()
    for a in w["agents"]:
        # The long-memory prompt reads only the last seven entries.
        a["memory"] = a["memory"][-7:] if a["alive"] else []
    run.save(folder/"world.json", w)


def publish(folder, done, rebuild=False):
    """Bound browser memory by making each 50-year recording standalone."""
    if not done:
        raise ValueError("No complete months to watch yet")
    dest = folder/"watch"
    dest.mkdir(exist_ok=True)
    links = []
    calendar = {"calendar":"month"}
    for start in range(0, done, CHAPTER):
        end = min(start+CHAPTER, done)
        # A live export can capture world.json after the archive file list.
        # Each chapter starts with a full frame. Never splice across a gap.
        missing = next((tick for tick in range(start,end+1)
                        if not (folder/f"{tick:06}.json.gz").is_file()), None)
        warning = ""
        if missing is not None:
            warning = (f"Missing {missing:06}.json.gz. Restore the missing monthly files "
                       "from the original server and press R to rebuild.")
            if missing <= start+1:
                print(warning, flush=True)
                links.append(f"<li>Year {start//12+1} chapter unavailable. {warning}</li>")
                continue
            end = missing-1
            print(f"Partial chapter through {simtime.date(calendar,end)}. {warning}",flush=True)
        page = dest/f"year-{start//12+1:04}-{end:06}.html"
        links.append(f'<li><a href="{page.name}">Year {start//12+1} through '
                     f'{simtime.date(calendar,end)}</a> {warning}</li>')
        if page.exists() and not rebuild:
            continue
        before, between, after = report.replay_template()
        tmp = page.with_suffix(".tmp")
        with tmp.open("wb") as stream:
            stream.write(before)
            memories = []
            for tick in range(start,end+1):
                with gzip.open(folder/f"{tick:06}.json.gz","rt",encoding="utf-8") as source:
                    frame,row,notes = json.load(source)
                if frame["done"] != tick:
                    raise ValueError("Wrong chapter frame")
                if tick == start:
                    row = None
                else:
                    stream.write(b",")
                for a in frame["agents"]:
                    if a["id"] > len(memories):
                        memories.append([])
                    if tick > start and str(a["id"]) in notes:
                        memories[a["id"]-1].append(notes[str(a["id"])])
                stream.write(encode([frame,row]))
            stream.write(between)
            stream.write(encode(memories)[1:-1])
            stream.write(after)
        tmp.replace(page)
    report.atomic_text(dest/"index.html", '<!doctype html><meta charset="utf-8">'
        '<title>Founders · Civilization</title><style>body{font:18px/1.8 system-ui;'
        'max-width:48rem;margin:5% auto;background:#faf5e8;color:#183733}a{color:#146253}'
        '</style><h1>Founders</h1><p>Choose a chapter. Each opens offline.</p><ol>'
        + "".join(links) + "</ol>")


def encode(data):
    return json.dumps(data,separators=(",",":")).replace("<",r"\u003c").encode()


def turn(w, folder, concurrency):
    decisions = run.parallel_turn(w, folder, 4, concurrency, server=Inference())
    result = island.resolve(w, decisions)
    archive(folder, result)
    # Only the unfinished month needs separate files for out-of-order replies.
    for d in decisions:
        (folder/f"d{w['day']:03}-a{d['agent']:02}.json").unlink(missing_ok=True)
    return result, decisions


def benchmark(o, root):
    root.mkdir(exist_ok=True)
    samples = []
    template_bytes = sum(map(len, report.replay_template()))
    print(f"16-hour goal · average at most {16*3600/(o.until*12):.2f}s/month",flush=True)
    for count in (50,100,200,300):
        with TemporaryDirectory(dir=root) as tmp:
            w = village(o.seed, o.model or DEFAULT, count)
            started = time.monotonic()
            result, decisions = turn(w, Path(tmp), o.concurrency)
            seconds = time.monotonic()-started
            path = Path(tmp)/f"{result['done']:06}.json.gz"
            with gzip.open(path, "rt", encoding="utf8") as stream:
                frame, row, notes = json.load(stream)
            # One template and opening frame per chapter, plus monthly data.
            months = o.until*12
            chapters = (months+CHAPTER-1)//CHAPTER
            archive_gb = path.stat().st_size*months/1e9
            replay_gb = (chapters*(template_bytes+len(encode([frame,None]))) +
                         months*(len(encode([frame,row]))+len(encode(list(notes.values())))))/1e9
            hours = seconds*months/3600
            samples.append(dict(population=count, seconds=seconds, decisions_per_second=count/seconds,
                                hours_at_constant_population=hours, usd=hours*o.hourly,
                                archive_gb=archive_gb, replay_gb=replay_gb,
                                output_tokens=sum(d["out_tokens"] for d in decisions)))
            print(f"{count} villagers · {seconds:.2f}s/month · {count/seconds:.2f} decisions/s · "
                  f"{o.until} years at this population ≈ {hours:.2f}h / ${hours*o.hourly:.2f}", flush=True)
            print(f"At this population for {o.until} years ≈ {archive_gb:.2f} GB archives "
                  f"+ {replay_gb:.2f} GB HTML (excludes accumulated history)", flush=True)
    # Interpolate at the three-faction population cap for each simulated year.
    # Clamp outside measured sizes. No prediction of births or survival.
    def seconds_at(n):
        for left,right in zip(samples,samples[1:]):
            if n<=right["population"]:
                fraction = max(0,n-left["population"])/(right["population"]-left["population"])
                return left["seconds"]+fraction*(right["seconds"]-left["seconds"])
        return samples[-1]["seconds"]
    hours = sum(seconds_at(min(340,9+year)) for year in range(1,o.until+1))*12/3600
    print(f"Growing population scenario ≈ {hours:.2f}h / ${hours*o.hourly:.2f} · "
          f"{'within' if hours<=16 else 'over'} 16h before setup and replay export",flush=True)
    run.save(root/"benchmark-results.json",dict(model=o.model or DEFAULT, years=o.until,
             concurrency=o.concurrency, hourly=o.hourly, samples=samples,
             growth_hours=hours, growth_usd=hours*o.hourly))


def simulate(o, folder):
    folder.mkdir(exist_ok=True)
    state = folder/"world.json"
    if state.exists():
        w = json.loads(state.read_bytes())
        if w["lineup"]!="server" or w["seed"]!=o.seed:
            raise ValueError("Checkpoint mismatch")
        if o.model and o.model!=w["agents"][0]["model"]:
            raise ValueError("Use the saved model or start a fresh seed")
    else:
        w = village(o.seed, o.model or DEFAULT)
        archive(folder,w)
    if o.replay_only:
        return publish(folder,w["done"],True)
    target = o.until*12
    start = time.monotonic()
    recent = deque(maxlen=12)
    print(f"Seed {o.seed} · {w['agents'][0]['model']} · {folder}",flush=True)
    while w["done"] < target and not w["over"]:
        then = time.monotonic()
        w, decisions = turn(w,folder,o.concurrency)
        tick = w["done"]
        if not o.archive_only and tick % CHAPTER == 0:
            publish(folder,tick)
        elapsed = time.monotonic()-start
        recent.append((time.monotonic()-then,len(decisions)))
        seconds = sum(t for t,_ in recent)
        rate = sum(n for _,n in recent)/seconds
        remaining = 0 if w["over"] else seconds/len(recent)*(target-tick)/3600
        alive = sum(a["alive"] for a in w["agents"])
        cost = o.hourly*elapsed/3600
        run.save(folder/"progress.json",dict(month=tick, target=target, population=alive,
                 decisions_per_second=rate, remaining_hours=remaining, session_usd=cost,
                 projected_session_usd=cost+remaining*o.hourly, extinct=w["over"]))
        print(f"{simtime.date(w,tick)} · {alive} alive · {rate:.2f} decisions/s · "
              f"${cost:.2f} this session · at recent pace {remaining:.2f}h left "
              f"(${remaining*o.hourly:.2f} more)",flush=True)
    if not o.archive_only:
        publish(folder,w["done"])
    print("Extinct." if w["over"] else "Target reached.",
          folder if o.archive_only else folder/"watch/index.html")
