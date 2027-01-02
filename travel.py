"""One weather forecast per year and settlement-owned transport networks."""
import random
import simtime

SEASONS = ("Spring", "Summer", "Autumn", "Winter")
ROADS = ("well", "farms", "forest")
COST = {"station": 3, "rail": 3, "airport": 6, "crossing": 3, "road": 2, "stable": 2, "garage": 5}


def forecast(seed, year):
    rng = random.Random(f"weather:{seed}:{year}")
    sky = [rng.choice(options) for options in (
        ("Clear", "Showers", "Rain"), ("Sunny", "Breezy", "Sunny"),
        ("Wind", "Rain", "Cloudy"), ("Snow", "Snow", "Clear"))]
    # Keep the existing ten-year well challenge, within a four-season year.
    if 4 <= year % 10 <= 9:
        i = ((year-1)//10) % 4
        sky[(1, 1, 2, 3)[i]] = ("Drought", "Heat wave", "Flood", "Frost")[i]
    return sky


def begin(w):
    w["forecast"] = forecast(w["seed"], simtime.year(w))
    for c in w["camps"]:
        establish(c)


def establish(c):
    c.update(station=False,rail=False,airport=False,crossing=False, roads=0, stable=False, garage=False)


def orders(c,moves):
    if "farm" in moves:
        if c["era"]>=3 and not c["station"] and c["wood"]>=3:
            moves["station"]="build a railway station for 3 wood"
        if c["station"] and not c["rail"] and c["wood"]>=3:
            moves["rail"]="lay track to the central junction for 3 wood"
        if c["era"]>=4 and not c["airport"] and c["wood"]>=6:
            moves["airport"]="build an airport for 6 wood to open flight routes"
        if not c["crossing"] and c["wood"]>=3:
            moves["crossing"]="build a bridge for 3 wood to bypass the ford and speed well work"
        if c["roads"]<3 and c["wood"]>=2:
            moves["road"]=f"spend 2 wood on a faster road to the {ROADS[c['roads']]}"
        if c["roads"] and not c["stable"] and c["wood"]>=2:
            moves["stable"]="spend 2 wood for horses on roads"
        if c["era"]>=3 and c["stable"] and not c["garage"] and c["wood"]>=5:
            moves["garage"]="spend 5 wood to motorize roads with cars"
    return f" Roads {c['roads']}/3. Transport {vehicle(c)}."


def vehicle(c):
    return "car" if c.get("garage") else "horse" if c.get("stable") else "foot"


def route(c, action):
    required={"build":1, "claim":1, "farm":2, "chop":3}.get(action)
    return bool(required and c.get("roads",0)>=required)


def bonus(c, action):
    bridge=int(action=="build" and c.get("crossing",False))
    if not route(c, action):
        return bridge
    return bridge + (2 if c["garage"] else int(c["stable"] or action=="build"))


def construct(c,k,a,d,row):
    import chronicle
    job=a["action"]
    if job in ("station","rail","airport"):
        c[job]=True
        description={"station":"built a station beside the town","rail":"laid track to the rail junction",
                     "airport":"opened an airport with a runway"}[job]
    elif job=="crossing":
        c["crossing"]=True
        description="bridged the river, opening a shortcut to the well"
    elif job=="road":
        target=ROADS[c["roads"]]
        c["roads"]+=1
        description="built a road to the "+target
    else:
        c[job]=True
        description=("opened the stables. Riders can now use the roads" if job=="stable"
                     else "opened a garage. Cars now carry workers and supplies")
    d.update(outcome=description,built=True)
    a["built"]+=1
    chronicle.scene(row,job,k,a["name"]+" "+description+".",a["id"])

def service(w, row):
    """Connect only complete pairs. Save departures so replay and rewards agree."""
    import chronicle
    from society import side, COLORS
    interval=3 if w.get("seasonal_events") else simtime.period(w)
    if w["day"]%interval:
        return
    for mode in ("rail","airport"):
        nodes=[k for k,c in enumerate(w["camps"]) if c[mode] and (mode!="rail" or c["station"])
               and any(a["alive"] and side(a)==k for a in w["agents"])]
        if len(nodes)<2:
            continue
        i=(w["day"]//interval)%len(nodes)
        origin,dest=nodes[i-1],nodes[i]
        kind="train" if mode=="rail" else "flight"
        row.setdefault("departures",{})[kind]=[origin,dest]
        c=w["camps"][dest]
        if kind=="train":
            c["wood"]+=2
            cargo="two loads of timber"
        else:
            hungry=min((a for a in w["agents"] if side(a)==dest and a["alive"]),key=lambda a:a["food"])
            hungry["food"]+=2
            cargo="two meals for "+hungry["name"]
        if not c.get(kind) or (w["day"]%12==0 if w.get("seasonal_events") else simtime.year(w)%9==0):
            chronicle.scene(row,kind,dest,f"The {kind} from {COLORS[origin]} brought {cargo} to {COLORS[dest]}.")
        c[kind]=c.get(kind,0)+1
