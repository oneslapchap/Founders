"""Crumb Island. Model requests choose verbs. This module resolves their consequences."""
import copy
import json
import random
import re

import simtime
import bonds
import campaign
import council
import chronicle
import travel
import frontier
import society

FOUNDERS = 6
BIRTH_YEARS = 1
ADULT_AGE = 18
SMOL = "smollm:135m"
QWEN = "qwen3:0.6b"
QWEN32 = "hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M"
LOCAL_MODELS = {"smol": SMOL, "qwen": QWEN, "qwen32": QWEN32, "qwen4": "qwen3:4b", "qwen8": "qwen3:8b", "qwen14": "qwen3:14b"}
NAMES = "Pip Bea Theo Rose Milo Juno Finn Dot Moss Nova Felix Bo Wren Mina Rune Ash".split()
DAYS = 100
LIMIT = 100
CLOUD_MODES = ("cloud", "cloud-large")
CODEX_MODES = ("codex", "codex-large")
LARGE_MODES = ("cloud-large", "codex-large", "server")
MODELS = {"server": "Qwen/Qwen3-8B", **LOCAL_MODELS, **dict.fromkeys(CODEX_MODES, "codex"), "demo": "fixture", **dict.fromkeys(CLOUD_MODES, "gpt-6-luna")}


def population_limit(lineup):
    return 500 if lineup in LARGE_MODES else LIMIT


NAMES.extend("V%03d" % i for i in range(len(NAMES)+1, LIMIT+1))


def lifespan(seed, agent_id):
    """Use a separate seed so lifetimes never alter pairings or decisions."""
    return round(random.Random(f"age:{seed}:{agent_id}").triangular(72,88,80))


def new_world(count=None, seed=42, lineup="smol", *, fast_growth=True, annual=True):
    # Explicit counts also reconstruct older experiments with two founding towns.
    three_factions = count is None and fast_growth and annual
    if count is None:
        count = FOUNDERS if three_factions else 2
    if not 2 <= count <= LIMIT or lineup not in MODELS:
        raise ValueError("Choose 2 to 100 agents and a supported lineup.")
    people = [dict(id=i + 1, name=NAMES[i], model=MODELS[lineup], food=9, missed=0,
                   born=1, age=10, parents=[], generation=1, trait=("helpful" if i%2 else "cautious"), alive=True, action=None, target=None, memory=[], calls=0, built=0,
                   donated=0, taken=0, died=None, last_ms=None) for i in range(count)]
    world = dict(seed=seed, initial=count, pending=[], day=1, done=0, dry=False, agents=people,
                work=0, needed=(3 * count + 1) // 2, well=0.0, complete_day=None,
                over=False, lineup=lineup, log=[])
    if fast_growth:
        if annual:
            world.update(family_food=True, calendar="year", birth_years=BIRTH_YEARS, adult_age=ADULT_AGE)
        else:
            world.update(birth_days=2, adult_age=6)
        world.update(camps=[society.settlement(1), society.settlement(2)],
                     land=dict.fromkeys(society.SITES), treaties={}, proposals={}, bridges=[])
        if three_factions:
            world["three_factions"] = True
            world["camps"].append(society.settlement(3))
        if annual:
            for camp in world["camps"]:
                camp["buildings"]=[]
        for a in people:
            if annual:
                a.update(age=20,lifespan=lifespan(seed,a["id"]))
            a["hp"] = frontier.HEALTH
            society.citizen(a,(a["id"]-1) % len(world["camps"]))
    return world


def capacity(w):
    if w.get("three_factions"):
        # Open one more place each year. Expected children reserve places too.
        return min(340, 9 + simtime.year(w))
    return population_limit(w["lineup"])


def initial_world(w):
    # Older recordings used three days to birth and ten to adulthood.
    count = None if w.get("three_factions") else w["initial"]
    state = new_world(count, w["seed"], w["lineup"], fast_growth="camps" in w, annual="calendar" in w)
    if w.get("calendar")=="month":
        state["calendar"]="month"
    if w.get("campaign"):
        state["campaign"]=True
    if w.get("chronicle"):
        chronicle.begin(state)
    if "forecast" in w:
        travel.begin(state)
    if "reasoning_effort" in w:
        state["reasoning_effort"]=w["reasoning_effort"]
    if not w.get("family_food"):
        state.pop("family_food", None)
    # The original qwen lineup used 14B. Preserve the recorded tag on replay.
    for a in state["agents"]:
        a["model"] = w["agents"][a["id"]-1]["model"]
    return state


def conditions(w):
    return {"day": w["day"], "dry": w["dry"], "well": w["well"],
            "work": w["work"], "yield": 2 if not w["dry"] or w["well"] == 1 else 0}


def partner(w,a):
    day=w["day"]
    busy={i for p in w["pending"] for i in p["parents"]}
    minimum = 3
    if w.get("family_food"):
        minimum = 4
        dependents = {}
        for child in w["agents"]:
            if child["alive"] and child["age"] < w["adult_age"]:
                for parent in child["parents"]:
                    dependents[parent] = dependents.get(parent, 0) + 1
        busy.update(i for i, count in dependents.items() if count >= 3)
    pool=[b for b in w["agents"] if b["alive"] and b["age"]>=w.get("adult_age",10) and b.get("hp",1) and b["food"]>=minimum and not b.get("jail") and b["id"] not in busy]
    if ("calendar" not in w and DAYS-w.get("birth_days",3) < day <= DAYS) or a not in pool or sum(b["alive"] for b in w["agents"])+len(w["pending"])>=capacity(w):
        return None
    random.Random(w["seed"]+day).shuffle(pool)
    j=pool.index(a)^1
    return pool[j] if j<len(pool) else None

def schema(req):
    fields={"action":dict(type="string",enum=req["choices"])}
    if req["partner"]:
        fields["family"]=dict(type="string",enum=["yes","no"])
    if req.get("ballot"):
        fields["chief"]=dict(type="string",enum=req["ballot"])
    if "front" in req:
        fields["formation"]=dict(type="string",enum=[*campaign.FORMATIONS,"peace"])
    if "speech" in req:
        fields["say"]=dict(type="string")
        if req["speech"]!="original":
            fields["say"]["enum"]=req["speech"]
    return dict(type="object",properties=fields,required=list(fields),additionalProperties=False)

def valid_reply(req, decoded):
    props=schema(req)["properties"]
    return (isinstance(decoded,dict) and set(decoded)==set(props)
            and all(decoded[k] in v["enum"] if "enum" in v else
                    isinstance(decoded[k],str) and 0<len(decoded[k].strip())<=500 for k,v in props.items()))


def smol_memory(a, other, mate):
    """Four recent summaries and one dated fact per relevant older topic."""
    history = a["memory"]
    if not history:
        return "No prior events."
    recent = " / ".join(m[:100] for m in history[-4:])
    people = {person["name"] for person in (other, mate) if person}
    facts = {}
    for entry in reversed(history[:-4]):
        match = re.match(r"(Year \d+ · \w+) (.+)", entry)
        if not match:
            continue
        date, summary = match.groups()
        for event in summary.split(", "):
            if people.intersection(event.split()):
                topic = "person"
            elif "went hungry" in event or event.startswith("fed by "):
                topic = "food"
            elif event.startswith("child due "):
                topic = "family"
            elif any(word in event for word in ("gave you", "from you", "attacked", "raided you", "friend", "grudge")):
                topic = "social"
            else:
                continue
            facts.setdefault(topic, f"{date} {event}"[:90])
        if len(facts) == 4:
            break
    priority = ("person", "food", "family", "social")
    older = [facts[key] for key in priority if key in facts][:3]
    if not older:
        return recent
    return "Earlier: " + " / ".join(older) + ". Recent: " + recent


def request(w, a, *, civic=False, recall=None):
    """No other villager's hidden messages, random state or pending move enters this prompt."""
    if civic>=2:
        w=dict(w,seasonal_events=True,social_events=civic>=3,survival_rules=civic>=4)
    day = w["day"]
    others = [b for b in w["agents"] if b["alive"] and b["id"] != a["id"]]
    other = others[(day - 1) % len(others)] if others else None
    raid_month = day % (10*simtime.period(w)) == 0
    if civic>=3:
        other = bonds.neighbor(w,a,others)
        raid_month = day%6==0 and other and other["age"]>=w["adult_age"]
    target = other["id"] if other else None
    moves = {"farm": "grow %d meals today" % conditions(w)["yield"]}
    remaining = w["needed"] - w["work"]
    if remaining:
        moves["build"] = "add 1 work to the shared well"
    if other and a["food"]:
        moves["give"] = "send 1 meal to " + other["name"]
    if other and other["food"]:
        moves["steal"] = "take 1 meal from " + other["name"]
    if raid_month and other and society.side(other) != society.side(a) and (other["food"] or ("camps" in w and w["camps"][society.side(other)]["grain"])):
        moves["raid"] = "take up to 2 from " + other["name"] + " if 2+ of your side raid, else waste turn"
    mate=partner(w,a)
    adult_age = w.get("adult_age",10)
    if a["age"]<adult_age:
        moves={"ask":"ask parents for food before dinner","wait":"wait and use your own food"}
        if w.get("family_food") and not a["food"]:
            moves["wait"]="wait for a cabin meal or parental help"
    status = ""
    extra = {}
    if "camps" in w:
        extra["team"] = society.side(a)
        if "farm" in moves:
            moves["farm"]=f"grow {society.harvest(w,a)} meals"
            if "build" in moves:
                moves["build"]=f"add {1+society.bonus(w,a,'build')} well work"
            if other and society.pact(w,society.side(a),society.side(other)):
                moves.pop("raid",None)
                moves.pop("steal",None)
        rival, status = frontier.orders(w,a,moves,others)
        status += society.orders(w,a,moves,others,extra)
    if w.get("chronicle"):
        status += chronicle.orders(w,a,moves)
    if "forecast" in w:
        status += bonds.orders(w,a,other,moves)
        status += travel.orders(w["camps"][society.side(a)],moves)
    if w.get("family_food") and "farm" in moves:
        children = sum(a["id"] in b["parents"] and b["age"] < adult_age for b in others)
        status += f" You support {children} children. Keep food in reserve."
        if a["food"] <= 2 and (children or a["missed"] or civic>=4):
            moves = {"farm": f"emergency harvest and forage for {society.harvest(w,a)} meals"}
            status += " Food shortage. This turn is reserved for food."
    brief=""
    if civic and "forecast" in w:
        extra["civic"]=int(civic)
        brief=council.assign(w,a,moves)
        if brief:
            status=status.replace(" Keep food in reserve.","")
    # Reorder choices independently to avoid always giving the first option to one verb.
    seed = (w["seed"] * 65537 + day * 131 + a["id"] * 7919) & 0x7fffffff
    verbs = list(moves)
    random.Random(seed).shuffle(verbs)
    goal = "at day 100" if "calendar" not in w and day <= DAYS else "over the coming seasons"
    system = ("You are %s on Crumb Island. Maximize your village population %s. You eat 1 meal at sunset. "
              "Miss two meals in a row and you die. You may help others or betray them. "
              "Drought days 4-9 each 10-day season. Wells reset after day 10 of each season. A finished well lets everyone farm 2 meals starting the next day. "
              "Choose one available action. Output only JSON with the action field." % (a["name"], goal))
    seen = ("%s has %d meals, missed %d." % (other["name"], other["food"], other["missed"])
            if other else "You are alone.")
    large = w["lineup"] in LARGE_MODES
    monthly_smol = w["lineup"] == "smol" and w.get("calendar") == "month"
    if recall is None:
        recall = int(monthly_smol)
    if recall == 1 and monthly_smol:
        extra["recall"] = 1
        past = smol_memory(a, other, mate)
    elif recall == 0:
        history = 7 if large else 2
        past = " / ".join(m[:155] for m in a["memory"][-history:]) or "No prior events."
    else:
        raise ValueError("Unknown memory rules")
    annual = "calendar" in w
    unit = w.get("calendar","day")
    monthly = unit=="month"
    year = simtime.year(w)
    forecast = "Drought" if w["dry"] else "Rain"
    if "camps" in w and year>10:
        forecast = society.weather(year)
    if "forecast" in w:
        if monthly:
            quarter=simtime.season(day)
            forecast=travel.SEASONS[quarter]+" "+w["forecast"][quarter]
        else:
            forecast=", ".join(f"{season} {sky}" for season,sky in zip(travel.SEASONS,w["forecast"]))
    if annual:
        status = status.replace("today","this turn").replace("tomorrow","next turn").replace(" days"," turns")
        duration = " years" if monthly else " turns"
        moves = {k:v.replace("today","this turn").replace(" days",duration) for k,v in moves.items()}
    prompt = (f"{simtime.date(w,day)}. {forecast}. You have {a['food']} meals and missed {a['missed']}. {seen} "
              f"Well needs {remaining} more work. Your memory: {past}\nOptions: "
              + ". ".join(k + " = " + moves[k] for k in verbs)+".")
    cycle = "Well cycle year" if monthly or "forecast" in w else "Season "+unit
    prompt += f" {cycle} {(year-1)%10+1}/10. Side {society.COLORS[society.side(a)]}."
    prompt+=" Age %d. Trait %s. Adult at %d." % (a["age"],a["trait"],adult_age)
    prompt += (" Natural lifespan around 80 years." if annual else " Die at 60.") + status
    if large:
        children = sum(b["age"] < adult_age for b in others) + int(a["age"] < adult_age)
        prompt += (f" Village census: {len(others)+1} alive, {children} children, "
                   f"{len(w['pending'])} expected births. Consider food through the next drought, "
                   "how many adults can build the well and how to keep children fed.")
    if mate and "camps" in w:
        delay = "one year" if annual else f"{w['birth_days']} days"
        prompt += (f" Family vote with {mate['name']}: yes or no, independent of work. "
                   f"Two yes votes transfer one meal each to a child arriving in {delay}. "
                   f"The child can work at age {adult_age}. Births are the only way to grow. "
                   "Prefer yes when both have enough food. You can still build or farm "
                   + ("this turn." if annual else "today."))
        if civic>=4 and len(others)<6:
            prompt+=" The village needs a new generation. Consider starting a family while both households can provide."
    elif mate:
        prompt+=" Also output family yes or no. If both you and %s say yes, each pays 1 meal today and a child arrives in 3 days. Help feed children until age 10." % mate["name"]
    if "camps" in w:
        fields = ["action"] + (["family"] if mate else []) + (["chief"] if "ballot" in extra else [])
        system = ("You are %s on Crumb Island. Maximize population %s. Eat 1 meal nightly. Two misses kill. "
                  "Bad weather days 4-9 each season. Build the well before day 4 to keep farming. "
                  "It resets every 10 days. Jobs improve after three uses. "
                  "Choose one action. Return JSON fields: %s." % (a["name"],goal,", ".join(fields)))
        if annual:
            timing = "One turn is one month. Twelve months age you one year." if monthly else "Each turn ages you one year."
            interval = "year" if monthly else "turn"
            system = (f"You are {a['name']} on Crumb Island. Maximize long-term population. "
                      f"{timing} Take one action and eat one meal per turn. Two misses kill. "
                      f"Bad weather on {interval}s 4-9 of each 10-{interval} cycle. Build the well before {interval} 4. "
                      "The well resets every cycle. Jobs improve after three uses. Return JSON fields: "+", ".join(fields)+".")
    if w.get("three_factions"):
        prompt=prompt.replace("Births are the only way to grow. ", "")
    if brief:
        system=system.replace("Maximize long-term population.", "Build a thriving and varied civilization.")
        prompt=prompt.replace("Consider food through the next drought, how many adults can build the well and how to keep children fed.", "")
        prompt+=brief+" Explain your specific plan in your own words."
    req = dict(**extra,partner=mate["id"] if mate else None, agent=a["id"], model=a["model"], target=target, seed=seed, choices=verbs,
                messages=[dict(role="system", content=system), dict(role="user", content=prompt)])
    if "reasoning_effort" in w:
        req["reasoning_effort"]=w["reasoning_effort"]
    if "attack" in moves:
        req["rival"] = rival
    if w.get("campaign"):
        campaign.briefing(w,a,req,w["lineup"] in CODEX_MODES or w["lineup"]=="server")
    return req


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
    # The first saved decision fixes the rules for this whole turn, including replays.
    civic=decisions[0]["request"].get("civic",0)
    recall=decisions[0]["request"].get("recall",0)
    if civic not in (0,1,2,3,4):
        raise ValueError("Unknown work rules")
    if civic>=2:
        w=dict(w,seasonal_events=True,social_events=civic>=3,survival_rules=civic>=4)
    for a, d in zip(living, decisions):
        if d["request"] != request(w, a, civic=civic, recall=recall) or d["action"] not in d["request"]["choices"]:
            raise ValueError("Invalid choice or stale turn.")
        decoded=json.loads(d["raw"])
        if not valid_reply(d["request"],decoded) or decoded["action"]!=d["action"]:
            raise ValueError("Invalid decision fields")
    # Completed turns and deceased villagers are immutable. Reuse that history.
    out = copy.deepcopy({k:v for k,v in w.items() if k not in ("log","agents")})
    out["log"] = w["log"].copy()
    out["agents"] = [copy.deepcopy(a) if a["alive"] else a for a in w["agents"]]
    annual = "calendar" in w
    label = "Y" if annual else "D"
    period=simtime.period(w)
    agents = out["agents"]
    people = [a for a in agents if a["alive"]]
    day = w["day"]
    row = dict(**conditions(w), decisions=copy.deepcopy(decisions), events=[])
    if "forecast" in w:
        row["forecast"]=w["forecast"]
    events = row["events"]
    private = {a["id"]: [] for a in people}
    votes={d["request"]["agent"]:json.loads(d["raw"]).get("family") for d in decisions}
    slots=capacity(w)-len(people)-len(out["pending"])
    for a,d in zip(people,decisions):
        i,j=a["id"],d["request"]["partner"]
        if j and i<j and votes[i]==votes[j]=="yes" and slots:
            a["food"]-=1
            agents[j-1]["food"]-=1
            slots-=1
            due = day + period*w.get("birth_years",w.get("birth_days",3))
            out["pending"].append(dict(parents=[i,j],due=due))
            arrival = "in "+simtime.date(w,due) if period==12 else ("in year " if annual else "on day ")+str(due)
            events.append(f"{a['name']} and {agents[j-1]['name']} expect a child {arrival}.")
            due_label=simtime.date(w,due) if period==12 else label+str(due)
            for k in (i,j): private[k].append("child due "+due_label)
    for a, d in zip(people, row["decisions"]):
        a["action"] = d["action"]
        a["target"] = d["request"]["rival" if a["action"]=="attack" else "target"]
        a["last_ms"] = d["ms"]
        a["calls"] += 1
        if a["action"] == "farm":
            amount = society.harvest(w,a) if "camps" in w else row["yield"]
            if "camps" in w:
                d["harvest"] = amount
            a["food"] += amount
            d["outcome"] = "grew %d" % amount
        elif a["action"] == "build":
            a["built"] += 1
            out["work"] = min(w["needed"], out["work"] + 1 + (society.bonus(w,a,"build") if "camps" in w else 0))
            d["outcome"] = "worked on the well"
    # Orders to give or steal transfer an existing meal. Collisions use a rotating priority.
    # Givers act first. Theft can fail if another villager emptied the target's pantry.
    queue = list(zip(people, row["decisions"]))
    offset = (day - 1) % len(queue)
    queue = queue[offset:] + queue[:offset]
    guard = frontier.resolve_orders(out,queue,events,private,w) if "camps" in out else set()
    if "camps" in w:
        society.conduct(out,queue,events)
        if w.get("chronicle"):
            chronicle.projects(out,queue,row)
        if w.get("campaign"):
            campaign.resolve(w,out,row,private)
    meals = [camp["cabins"] for camp in out.get("camps",[])]
    raids = {team: sum(d["action"]=="raid" and society.side(a)==team for a,d in queue)
             for team in (range(len(w["camps"])) if "camps" in w else [1,0])}
    row["wars"] = sum(n >= 2 for n in raids.values())
    for side,n in raids.items():
        if n >= 2:
            events.append(society.COLORS[side] + " launched a group raid.")
    for verb in ["give", "steal", "raid"]:
        for a, d in queue:
            if a["action"] != verb:
                continue
            b = agents[a["target"] - 1]
            giver, recipient = (a, b) if verb == "give" else (b, a)
            if verb == "raid":
                if society.side(b) in guard:
                    d["outcome"] = "raid blocked by guards"
                    continue
                if raids[society.side(a)] < 2:
                    d["outcome"] = "raid failed without allies"
                    continue
                if "camps" in w:
                    stock = out["camps"][society.side(b)]
                    stored = min(2,stock["grain"])
                    stock["grain"] -= stored
                    a["food"] += stored
                    loot = min(2-stored,b["food"])
                else:
                    stored = 0
                    loot = min(2, b["food"])
                b["food"] -= loot
                a["food"] += loot
                loot += stored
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
    if "camps" in w:
        if w.get("chronicle"):
            chronicle.incidents(out,queue,row)
            if "forecast" in w:
                travel.service(out,row)
        society.distribute(out,queue,events)
        if "forecast" in w:
            bonds.resolve(out,queue,row,private)
            if civic>=3 and day%2==0:
                bonds.lesson(out,queue,row,private)
    if out["work"] == w["needed"] and not w["complete_day"]:
        out["complete_day"] = day
        events.append("Well finished. Irrigation starts next turn." if annual else "Well finished. Irrigation starts tomorrow.")
    out["well"] = out["work"] / w["needed"]
    for a, d in zip(people, row["decisions"]):
        if a["action"] in ("ask","wait"):
            d["outcome"]="waited" if a["action"]=="wait" else "asked for food"
            if meals and not a["food"] and meals[society.side(a)]:
                meals[society.side(a)] -= 1
                a["food"] += 1
                d["outcome"] = "fed by garden cabin"
            parents=[agents[i-1] for i in a["parents"] if agents[i-1]["alive"]]
            if parents and (a["action"]=="ask" or w.get("family_food")) and not a["food"]:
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
        if (day-a["born"]+1)%period==0:
            a["age"]+=1
        if a["age"]>=a.get("lifespan",60) and a["alive"]:
            a.update(alive=False,died=day)
            events.append(a["name"]+" died of old age"+(f" at {a['age']}" if annual else "")+".")
        summary = [d["outcome"]] + private[a["id"]] + ["ate" if fed else "went hungry"]
        a["memory"].append((simtime.date(w,day)+" " if period==12 else label+"%d " % day) + ", ".join(summary))
        d.update(name=a["name"], ate=fed, remaining=a["food"], alive=a["alive"])
    if w.get("three_factions"):
        chronicle.casualties(out,row)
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
        baby=new_world(2,w["seed"],w["lineup"],annual=annual)["agents"][0]
        rng=random.Random(w["seed"]+day*1000+len(agents))
        trait=rng.choice(pair)["trait"]
        if rng.random()<.2: trait=rng.choice(["bold","generous","selfish","patient"])
        baby.update(model=pair[0]["model"],id=len(agents)+1,name=NAMES[len(agents)] if len(agents)<len(NAMES) else "V%d"%(len(agents)+1),
                    age=0,generation=max(b["generation"] for b in pair)+1,parents=pregnancy["parents"],
                    trait=trait,born=day+1,food=2)
        if annual:
            baby["lifespan"]=lifespan(w["seed"],baby["id"])
        if "camps" in w:
            team=society.side(pair[(baby["id"]-1)%2])
            if civic>=4 and society.side(pair[0])!=society.side(pair[1]):
                counts={society.side(b):0 for b in pair}
                for resident in agents:
                    if resident["alive"] and society.side(resident) in counts:
                        counts[society.side(resident)]+=1
                if min(counts.values())<6 and counts[team]>min(counts.values()):
                    team=min(counts,key=counts.get)
            society.citizen(baby,team)
        else:
            for field in ("hp","team","skills","unhappy"):
                baby.pop(field,None)
        agents.append(baby)
        birthday = simtime.date(w,day+1) if period==12 else ("year " if annual else "day ")+str(day+1)
        events.append(f"{baby['name']} born for {birthday}.")
    if "camps" in w:
        society.sunset(out,queue,events)
        if (civic>=4 or w.get("three_factions")) and day<=300*period:
            welcome_settlers(out,row)
        if w.get("chronicle"):
            chronicle.history(w,out,row)
    row["population"]=sum(a["alive"] for a in agents)
    if day % (10*simtime.period(w)) == 0 and (annual or day != DAYS) and row["population"]:
        out.update(work=0,well=0.0,needed=(3*sum(a["alive"] for a in agents)+1)//2,complete_day=None)
        events.append(("Well cycle" if "forecast" in w else "Season")+" ended. The well needs rebuilding.")
    out["log"].append(row)
    out["done"] = day
    out["over"] = (not annual and day == DAYS) or not row["population"]
    out["day"] = day if out["over"] else day + 1
    if "forecast" in w:
        out["forecast"]=travel.forecast(w["seed"],simtime.year(out))
    out["dry"] = 4 <= simtime.year(out) % 10 <= 9
    out.pop("seasonal_events",None)
    out.pop("social_events",None)
    out.pop("survival_rules",None)
    return out


def welcome_settlers(w,row):
    """Keep founding towns staffed during the first 300 years."""
    agents=w["agents"]
    living=[a for a in agents if a["alive"]]
    room=capacity(w)-len(living)-len(w["pending"])
    if w.get("three_factions"):
        teams=range(3)
        sizes=[sum(society.side(a)==k for a in living) for k in teams]
        needed=[max(0,2-sum(society.side(a)==k and a["age"]>=w["adult_age"] for a in living)) for k in teams]
        # Invite migrants to smaller towns if births lag well behind capacity.
        if w["day"] % simtime.period(w)==0:
            vacancies=room-capacity(w)//5-sum(needed)
            for _ in range(min(6,vacancies)):
                team=min(teams,key=lambda k:sizes[k]+needed[k])
                needed[team]+=1
    else:
        if w["day"]<60 and sum(a["age"]>=w["adult_age"] for a in living)>=2:
            return
        minimum=1 if w["day"]<60 else 2
        needed=[minimum-sum(society.side(a)==k and a["age"]>=w["adult_age"] for a in living) for k in (0,1)]
    for team,count in enumerate(needed):
        for _ in range(min(room,count)):
            i=len(agents)+1
            a=new_world(2,lineup=w["lineup"],seed=w["seed"])["agents"][0]
            name=NAMES[i-1] if i<=len(NAMES) else f"V{i}"
            a.update(id=i,name=name,house=name,settler=True,born=w["day"]+1,
                     model=agents[0]["model"],lifespan=lifespan(w["seed"],i),
                     trait=random.Random(f"settler:{w['seed']}:{i}").choice(["bold","generous","patient","helpful"]))
            society.citizen(a,team)
            agents.append(a)
            room-=1
            chronicle.scene(row,"arrival",team,f"{name} sailed in with nine meals and settled in {society.COLORS[team]}.",i)
