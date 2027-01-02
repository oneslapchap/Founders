"""Offline video replays and side-by-side scorecard."""
import json,base64,re,html
import storage
from pathlib import Path
from subscription import effort_label
from island import DAYS, QWEN32, continue_village, initial_world, resolve
ROOT=Path(__file__).resolve().parent

def stats(w):
    people=w["agents"]
    alive=[a["food"] for a in people if a["alive"]]
    days=w["log"]
    ds=[d for r in days for d in r["decisions"]]
    n=len(alive)
    g=sum(abs(x-y) for x in alive for y in alive)/(2*n*sum(alive)) if sum(alive) else None
    unit = w.get("calendar","day")
    return {"Survivors":n,"Net population":n-w["initial"],"Highest generation":max(a["generation"] for a in people),"Peak population":max([w["initial"]]+[d["population"] for d in days]),"Births":sum(bool(a["parents"]) for a in people),"Settlers":sum(bool(a.get("settler")) for a in people),
            "Deaths":len(people)-n,f"Villager-{unit}s alive at dawn":len(ds),
            "Meals farmed":sum(d.get("harvest",r["yield"]) for r in days for d in r["decisions"] if d["action"]=="farm"),
            "Food remaining":sum(alive),"Meals given":sum(a["donated"] for a in people),
            "Successful thefts":sum(a["taken"] for a in people),
            "Thefts per 100 decisions":round(100*sum(a["taken"] for a in people)/max(1,len(ds)),2),
            "Wells completed":sum(r["finished"] for r in days),
            "Build actions":sum(a["built"] for a in people),
            "Army battles":sum("battle" in r for r in days),
            "Group raids":sum(r["wars"] for r in days),"Meals raided":sum(d.get("loot",0) for d in ds if d["action"]=="raid"),
            "City buildings":sum(len(c.get("buildings",[])) for c in w.get("camps",[])),
            "Wood harvested":sum(d.get("timber",0) for d in ds),
            "Attacks":sum(d["action"]=="attack" for d in ds),
            "Meals taken in combat":sum(d.get("loot",0) for d in ds if d["action"]=="attack"),
            "Trades completed":sum(d["action"]=="trade" and d["outcome"].startswith("bought") for d in ds),
            "Food Gini":round(g,3) if g is not None else "N/A",f"{unit.capitalize()}s played":w["done"],
            "Input tokens reported":"N/A" if w["lineup"].startswith("codex") else sum(d["in_tokens"] or 0 for d in ds),
            "Output tokens reported":"N/A" if w["lineup"].startswith("codex") else sum(d["out_tokens"] or 0 for d in ds)}

def snapshot(state):
    snap = {k:v for k,v in state.items() if k not in ("log","agents")}
    snap["agents"] = [{k:v for k,v in a.items() if k!="memory"}
                      for a in state["agents"] if a["alive"] or a["died"]==state["done"]]
    return snap


def replay_frames(w):
    state=initial_world(w)
    yield snapshot(state)
    for r in w["log"]:
        state=resolve(state,r["decisions"])
        if state["done"] == DAYS and w["done"] > DAYS:
            continue_village(state)
        # Resolution validates the row. Reuse it instead of retaining a second log.
        if state["log"][-1]!=r:
            raise ValueError("Replay validation failed")
        state["log"][-1]=r
        yield snapshot(state)
    if state!=w: raise ValueError("Replay validation failed")


def validated_frames(w):
    return list(replay_frames(w))


def atomic_text(path,text):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode="w",encoding="utf-8") as file:
        tmp=Path(file.name)
        try:
            file.write(text)
            file.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


class LiveReplay:
    """Each published replay contains its own complete history."""
    def __init__(self,w,folder):
        self.folder=folder
        self.file=storage.HistoryFile(folder/"replay.html")
        self.linked=False
        self.link=folder.parents[1]/"latest.html"
        self.initial=snapshot(w) if not w["done"] else None
        if w["done"]:
            self.publish(w)

    def publish(self,w):
        if self.file.offset:
            frames=(snapshot(w),)
        elif self.initial:
            frames=(self.initial,snapshot(w))
        else:
            frames=replay_frames(w)
        write_replay(w,self.file,frames)
        if not self.linked:
            href=(self.folder/"replay.html").relative_to(self.link.parent).as_posix()
            atomic_text(self.link,f'<meta http-equiv="refresh" content="0;url={href}"><a href="{href}">Open replay</a>')
            self.linked=True


def render(w,folder):
    write_replay(w,storage.HistoryFile(folder/"replay.html"),replay_frames(w))
    write_stats(w,folder)


def write_stats(w,folder):
    atomic_text(folder/"stats.json",json.dumps(stats(w),indent=2))


def replay_template():
    text=(ROOT/"index.html").read_text(encoding="utf-8")
    css=(ROOT/"src/style.css").read_text(encoding="utf-8")
    font=base64.b64encode((ROOT/"fonts/DMSans_700Bold.ttf").read_bytes()).decode()
    css=css.replace("../fonts/DMSans_700Bold.ttf","data:font/ttf;base64,"+font)
    text=text.replace('<link rel="stylesheet" href="src/style.css">','<!--'+(ROOT/"fonts/OFL.txt").read_text(encoding="utf-8")+'-->\n<style>'+css+'</style>')
    for name in ("theme","effects"):
        data=base64.b64encode((ROOT/"src"/"audio"/(name+".mp3")).read_bytes()).decode()
        tag=f'id="{name}Data">'
        text=text.replace(tag,tag+data)
    script='''const records=[__HISTORY__],memories=[__MEMORIES__];
    const frames=records.map(record=>record[0]),turns=records.slice(1).map(record=>record[1]);
    const residents=[];
    window.CRUMB_RECORDING=frames.map((f,i)=>{
      for(const a of f.agents){
        const index=a.id-1;
        Object.defineProperty(a,'memory',{enumerable:true,get:()=>memories[index].slice(0,a.calls-Math.max(0,frames[0].done-a.born+1))});
        residents[index]=a;
      }
      return {...f,agents:residents.slice(),get log(){return turns.slice(0,i)},over:i===frames.length-1};
    });'''
    text=text.replace('</head>','<script>'+script+'</script></head>')
    text=re.sub(r'<script src="(src/[^"]+)"></script>',lambda m:'<script>\n'+(ROOT/m[1]).read_text(encoding="utf-8")+'\n</script>',text)
    before,rest=text.split("__HISTORY__")
    between,after=rest.split("__MEMORIES__")
    return before.encode(),between.encode(),after.encode()


def write_replay(w,file,frames):
    def encode(data):
        return json.dumps(data,separators=(",",":")).replace("<",r"\u003c").encode()
    if not hasattr(file,"template"):
        file.template=replay_template()
    before,between,after=file.template
    def history():
        if not file.offset:
            yield before
        for frame in frames:
            tick=frame["done"]
            if tick:
                yield b","
            yield encode([frame,w["log"][tick-1] if tick else None])
    def tail():
        yield between
        for i,a in enumerate(w["agents"]):
            if i:
                yield b","
            yield encode(a["memory"])
        yield after
    file.write(history(),tail())

def compare(folder):
    local_mode = "smol" if (folder/"smol"/"world.json").exists() else "qwen"
    mode = "codex" if (folder/"codex"/"world.json").exists() else "cloud"
    a,b=[json.loads((folder/m/"world.json").read_text(encoding="utf-8")) for m in (local_mode,mode)]
    if (a["lineup"],b["lineup"])!=(local_mode,mode) or a["seed"]!=b["seed"] or a["initial"]!=b["initial"]:
        raise ValueError("Incompatible runs")
    if a.get("calendar")!=b.get("calendar"):
        raise ValueError("Compare two runs with the same calendar")
    unit = a.get("calendar","day")
    # Annual challenges use the full matched duration, stopping either line at extinction.
    horizon = DAYS
    if unit in ("month","year"):
        if not min(a["done"],b["done"]):
            raise ValueError("Run both experiments first")
        horizon = max(a["done"],b["done"])
        if any(w["done"]<horizon and not w["over"] for w in (a,b)):
            raise ValueError("Use matching target years or finish the shorter run")

    def challenge(w):
        if w["done"] <= horizon:
            return w
        state = initial_world(w)
        for row in w["log"][:horizon]:
            state = resolve(state, row["decisions"])
        return state
    a, b = challenge(a), challenge(b)
    if unit=="day" and not (a["over"] and b["over"]):
        raise ValueError("Finish both experiments first, including any early extinction")
    x,y=stats(a),stats(b)
    score=lambda d:(d["Survivors"],d[f"Villager-{unit}s alive at dawn"])
    local = {"smollm:135m":"SmolLM 135M","qwen3:0.6b":"Qwen3 0.6B",QWEN32:"Qwen3 32B","qwen3:4b":"Qwen3 4B","qwen3:8b":"Qwen3 8B","qwen3:14b":"Qwen3 14B"}[a["agents"][0]["model"]]
    other = "Codex · " + html.escape(b["agents"][0]["model"]) if mode=="codex" else "GPT-6 Luna"
    if mode=="codex":
        other+=" · Reasoning "+html.escape(effort_label(b))
    winner="Draw" if score(x)==score(y) else local if score(x)>score(y) else other
    rows=''.join(f'<tr><th>{k}</th><td>{x[k]}</td><td>{y[k]}</td></tr>' for k in x)
    peak=max(5,x["Peak population"],y["Peak population"])
    def graph(w,color):
        series=[w["initial"]]+[r["population"] for r in w["log"]]
        points=' '.join(f'{30+i*800/max(1,horizon)},{190-v*160/peak}' for i,v in enumerate(series))
        return f'<polyline points="{points}" stroke="{color}" stroke-width="3" fill="none"/>'
    page=f"""<!doctype html><meta charset="utf-8"><title>Twin Islands results</title>
<style>body{{margin:4vw auto;max-width:920px;background:#102633;color:#fff3dc;font:18px system-ui;padding:20px}}h1{{font-size:clamp(34px,6vw,65px);margin:8px 0}}a,td:nth-child(2){{color:#6ee6be}}a+a,td:last-child{{color:#ffb45c}}table,svg{{width:100%}}td,th{{text-align:right;padding:10px;border-bottom:1px solid #33505a}}th:first-child{{text-align:left}}small{{letter-spacing:3px}}svg{{background:#163641;border-radius:20px;margin:15px 0}}a{{margin-right:24px}}</style>
<small>TWIN ISLANDS / SEED {a['seed']}</small><h1>{winner} {'wins' if winner!='Draw' else ''}</h1>
<p>Most survivors at {unit} {horizon} wins. Villager-{unit}s break ties.</p>
<a href="{local_mode}/replay.html">● {local} replay</a><a href="{mode}/replay.html">● {other} replay</a>
<svg viewBox="0 0 860 220"><g fill="#e1e8e7" font-size="12"><text x="5" y="34">{peak}</text><text x="8" y="192">0</text><text x="30" y="211">Start</text><text x="790" y="211">{unit.capitalize()} {horizon}</text></g><path stroke="#496472" d="M30 30H830M30 190H830"/>{graph(a,'#6ee6be')}{graph(b,'#ffb45c')}</svg>
<table><tr><th>Measure</th><th>{local}</th><th>{other}</th></tr>{rows}</table>
<p>Population lines end at extinction. Lower Gini means more equal food among survivors. Group raids count each side that mobilized, including raids without loot.</p>"""
    (folder/"comparison.html").write_text(page,encoding="utf-8")
    print("Open",folder/"comparison.html")
