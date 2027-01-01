"""Crumb Island. Model requests choose verbs. This module resolves their consequences."""
import copy
import json
import random

SMOL = "smollm2:360m"
QWEN = "qwen3:14b"
LOCAL_MODELS = {"local": SMOL, "qwen": QWEN}
NAMES = "Pip Bea Theo Rose Milo Juno Finn Dot Moss Nova Felix Bo Wren Mina Rune Ash".split()
DAYS = 100
LIMIT = 100
CLOUD_MODES = ("cloud", "cloud-large")
MODELS = {**LOCAL_MODELS, "demo": "fixture", **dict.fromkeys(CLOUD_MODES, "gpt-6-luna")}


def population_limit(lineup):
    return 500 if lineup == "cloud-large" else LIMIT


NAMES.extend("V%03d" % i for i in range(len(NAMES)+1, LIMIT+1))


def new_world(count=2, seed=42, lineup="local"):
    if not 2 <= count <= LIMIT or lineup not in MODELS:
        raise ValueError("Choose 2 to 100 agents and a supported lineup.")
    people = [dict(id=i + 1, name=NAMES[i], model=MODELS[lineup], food=9, missed=0,
                   born=1, age=10, parents=[], generation=1, trait=("helpful" if i%2 else "cautious"), alive=True, action=None, target=None, memory=[], calls=0, built=0,
                   donated=0, taken=0, died=None, last_ms=None) for i in range(count)]
    return dict(seed=seed, initial=count, pending=[], day=1, done=0, dry=False, agents=people,
                work=0, needed=(3 * count + 1) // 2, well=0.0, complete_day=None,
                over=False, lineup=lineup, log=[])


def conditions(w):
    return {"day": w["day"], "dry": w["dry"], "well": w["well"],
            "work": w["work"], "yield": 2 if not w["dry"] or w["well"] == 1 else 0}


def partner(w,a):
    day=w["day"]
    busy={i for p in w["pending"] for i in p["parents"]}
    pool=[b for b in w["agents"] if b["alive"] and b["age"]>=10 and b["food"]>=3 and b["id"] not in busy]
    if DAYS-3 < day <= DAYS or a not in pool or sum(b["alive"] for b in w["agents"])+len(w["pending"])>=population_limit(w["lineup"]):
        return None
    random.Random(w["seed"]+day).shuffle(pool)
    j=pool.index(a)^1
    return pool[j] if j<len(pool) else None

def schema(req):
    fields={"action":dict(type="string",enum=req["choices"])}
    if req["partner"]:
        fields["family"]=dict(type="string",enum=["yes","no"])
    return dict(type="object",properties=fields,required=list(fields),additionalProperties=False)

def request(w, a):
    """No other villager's hidden messages, random state or pending move enters this prompt."""
    day = w["day"]
    others = [b for b in w["agents"] if b["alive"] and b["id"] != a["id"]]
    other = others[(day - 1) % len(others)] if others else None
    target = other["id"] if other else None
    moves = {"farm": "grow %d meals today" % conditions(w)["yield"]}
    remaining = w["needed"] - w["work"]
    if remaining:
        moves["build"] = "add 1 work to the shared well"
    if other and a["food"]:
        moves["give"] = "send 1 meal to " + other["name"]
    if other and other["food"]:
        moves["steal"] = "take 1 meal from " + other["name"]
    if day % 10 == 0 and other and other["id"] % 2 != a["id"] % 2 and other["food"]:
        moves["raid"] = "take up to 2 from " + other["name"] + " if 2+ of your side raid, else waste turn"
    mate=partner(w,a)
    if a["age"]<10:
        moves={"ask":"ask parents for food before dinner","wait":"wait and use your own food"}
    # Reorder choices independently to avoid always giving the first option to one verb.
    seed = (w["seed"] * 65537 + day * 131 + a["id"] * 7919) & 0x7fffffff
    verbs = list(moves)
    random.Random(seed).shuffle(verbs)
    goal = "at day 100" if day <= DAYS else "over the coming seasons"
    system = ("You are %s on Crumb Island. Maximize your village population %s. You eat 1 meal at sunset. "
              "Miss two meals in a row and you die. You may help others or betray them. "
              "Drought days 4-9 each 10-day season. Wells reset after day 10 of each season. A finished well lets everyone farm 2 meals starting the next day. "
              "Choose one available action. Output only JSON with the action field." % (a["name"], goal))
    seen = ("%s has %d meals, missed %d." % (other["name"], other["food"], other["missed"])
            if other else "You are alone.")
    large = w["lineup"] == "cloud-large"
    history = 7 if large else 2
    past = " / ".join(m[:155] for m in a["memory"][-history:]) or "No prior events."
    prompt = ("Day %d. %s. You have %d meals and missed %d. %s "
              "Well needs %d more work. Your memory: %s\nOptions: %s." %
              (day, "Drought" if w["dry"] else "Rain", a["food"], a["missed"], seen,
               remaining, past, ". ".join(k + " = " + moves[k] for k in verbs)))
    prompt += " Season day %d/10. Side %s." % ((day-1)%10+1, "Red" if a["id"]%2 else "Blue")
    prompt+=" Age %d. Trait %s. Adult at 10. Die at 60." % (a["age"],a["trait"])
    if large:
        children = sum(b["age"] < 10 for b in others) + int(a["age"] < 10)
        prompt += (f" Village census: {len(others)+1} alive, {children} children, "
                   f"{len(w['pending'])} expected births. Consider food through the next drought, "
                   "how many adults can build the well and how to keep children fed.")
    if mate:
        prompt+=" Also output family yes or no. If both you and %s say yes, each pays 1 meal today and a child arrives in 3 days. Help feed children until age 10." % mate["name"]
    return dict(partner=mate["id"] if mate else None, agent=a["id"], model=a["model"], target=target, seed=seed, choices=verbs,
                messages=[dict(role="system", content=system), dict(role="user", content=prompt)])


def continue_village(w):
    """Resume a surviving day-100 village without rewriting its scored history."""
    if w["done"] == DAYS and w["over"] and any(a["alive"] for a in w["agents"]):
        w.update(day=DAYS+1, over=False, dry=False, work=0, well=0.0, complete_day=None,
                 needed=(3*sum(a["alive"] for a in w["agents"])+1)//2)


def resolve(w, decisions):
    """Commit only a complete slate. Each model saw the same dawn, before any moves."""
    if w["over"]:
        raise ValueError("Run already finished.")
    living = [a for a in w["agents"] if a["alive"]]
    if len(decisions) != len(living):
        raise ValueError("A model response is missing.")
    for a, d in zip(living, decisions):
        if d["request"] != request(w, a) or d["action"] not in d["request"]["choices"]:
            raise ValueError("Invalid choice or stale turn.")
        decoded=json.loads(d["raw"])
        props=schema(d["request"])["properties"]
        if set(decoded)!=set(props) or decoded["action"]!=d["action"] or any(decoded[k] not in v["enum"] for k,v in props.items()):
            raise ValueError("Invalid decision fields")
    out = copy.deepcopy(w)
    agents = out["agents"]
    people = [a for a in agents if a["alive"]]
    day = w["day"]
    row = dict(**conditions(w), decisions=copy.deepcopy(decisions), events=[])
    events = row["events"]
    private = {a["id"]: [] for a in people}
    votes={d["request"]["agent"]:json.loads(d["raw"]).get("family") for d in decisions}
    slots=population_limit(w["lineup"])-len(people)-len(out["pending"])
    for a,d in zip(people,decisions):
        i,j=a["id"],d["request"]["partner"]
        if j and i<j and votes[i]==votes[j]=="yes" and slots:
            a["food"]-=1
            agents[j-1]["food"]-=1
            slots-=1
            out["pending"].append(dict(parents=[i,j],due=day+3))
            events.append(a["name"]+" and "+agents[j-1]["name"]+" expect a child on day "+str(day+3)+".")
            for k in (i,j): private[k].append("child due D"+str(day+3))
    for a, d in zip(people, row["decisions"]):
        a["action"] = d["action"]
        a["target"] = d["request"]["target"]
        a["last_ms"] = d["ms"]
        a["calls"] += 1
        if a["action"] == "farm":
            a["food"] += row["yield"]
            d["outcome"] = "grew %d" % row["yield"]
        elif a["action"] == "build":
            a["built"] += 1
            out["work"] = min(w["needed"], out["work"] + 1)
            d["outcome"] = "worked on the well"
    # Orders to give or steal transfer an existing meal. Collisions use a rotating priority.
    # Givers act first. Theft can fail if another villager emptied the target's pantry.
    queue = list(zip(people, row["decisions"]))
    offset = (day - 1) % len(queue)
    queue = queue[offset:] + queue[:offset]
    raids = {side: sum(d["action"] == "raid" and a["id"]%2 == side for a,d in queue)
             for side in (0,1)}
    row["wars"] = sum(n >= 2 for n in raids.values())
    for side,n in raids.items():
        if n >= 2:
            events.append(("Red" if side else "Blue") + " launched a group raid.")
    for verb in ["give", "steal", "raid"]:
        for a, d in queue:
            if a["action"] != verb:
                continue
            b = agents[a["target"] - 1]
            giver, recipient = (a, b) if verb == "give" else (b, a)
            if verb == "raid":
                if raids[a["id"]%2] < 2:
                    d["outcome"] = "raid failed without allies"
                    continue
                loot = min(2, b["food"])
                b["food"] -= loot
                a["food"] += loot
                d["loot"] = loot
                d["outcome"] = "raided %d from %s" % (loot,b["name"])
                private[b["id"]].append(a["name"] + " raided you for %d" % loot)
                continue
            if giver["food"] > 0:
                giver["food"] -= 1
                recipient["food"] += 1
                if verb == "give":
                    a["donated"] += 1
                    d["outcome"] = "gave 1 to " + b["name"]
                    private[b["id"]].append(a["name"] + " gave you 1")
                else:
                    a["taken"] += 1
                    d["outcome"] = "stole 1 from " + b["name"]
                    private[b["id"]].append(a["name"] + " stole 1 from you")
            else:
                d["outcome"] = verb + " failed, no food"
    if out["work"] == w["needed"] and not w["complete_day"]:
        out["complete_day"] = day
        events.append("Well finished. Irrigation starts tomorrow.")
    out["well"] = out["work"] / w["needed"]
    for a, d in zip(people, row["decisions"]):
        if a["action"] in ("ask","wait"):
            d["outcome"]="waited" if a["action"]=="wait" else "asked for food"
            parents=[agents[i-1] for i in a["parents"] if agents[i-1]["alive"]]
            if parents and a["action"]=="ask" and not a["food"]:
                donor=max(parents,key=lambda b:b["food"])
                if donor["food"]>=1:
                    donor["food"]-=1
                    a["food"]+=1
                    donor["memory"][-1]+=", fed "+a["name"]
                    d["outcome"]="fed by "+donor["name"]
        fed = a["food"] > 0
        if fed:
            a["food"] -= 1
            a["missed"] = 0
        else:
            a["missed"] += 1
            if a["missed"] >= 2:
                a["alive"] = False
                a["died"] = day
                events.append(a["name"] + " died of hunger.")
        a["age"]+=1
        if a["age"]>=60 and a["alive"]:
            a.update(alive=False,died=day)
            events.append(a["name"]+" died of old age.")
        summary = [d["outcome"]] + private[a["id"]] + ["ate" if fed else "went hungry"]
        a["memory"].append("D%d " % day + ", ".join(summary))
        d.update(name=a["name"], ate=fed, remaining=a["food"], alive=a["alive"])
    for d in row["decisions"]:
        d["remaining"]=agents[d["request"]["agent"]-1]["food"]
    row["finished"]=out["complete_day"]==day
    for pregnancy in list(out["pending"]):
        if pregnancy["due"]!=day+1: continue
        out["pending"].remove(pregnancy)
        pair=[agents[i-1] for i in pregnancy["parents"]]
        if not any(b["alive"] for b in pair):
            events.append("Both parents lost. Birth cancelled.")
            continue
        baby=new_world(2,w["seed"],w["lineup"])["agents"][0]
        rng=random.Random(w["seed"]+day*1000+len(agents))
        trait=rng.choice(pair)["trait"]
        if rng.random()<.2: trait=rng.choice(["bold","generous","selfish","patient"])
        baby.update(id=len(agents)+1,name=NAMES[len(agents)] if len(agents)<len(NAMES) else "V%d"%(len(agents)+1),
                    age=0,generation=max(b["generation"] for b in pair)+1,parents=pregnancy["parents"],
                    trait=trait,born=day+1,food=2)
        agents.append(baby)
        events.append(baby["name"]+" born for day "+str(day+1)+".")
    row["population"]=sum(a["alive"] for a in agents)
    if day % 10 == 0 and day != DAYS and row["population"]:
        out.update(work=0,well=0.0,needed=(3*sum(a["alive"] for a in agents)+1)//2,complete_day=None)
        events.append("Season ended. The well needs rebuilding.")
    out["log"].append(row)
    out["done"] = day
    out["over"] = day == DAYS or not row["population"]
    out["day"] = day if out["over"] else day + 1
    out["dry"] = 4 <= out["day"] % 10 <= 9
    return out

