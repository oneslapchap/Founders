"""Public village economy, seasons and politics. No access to private model messages."""
import travel
import simtime

from collections import Counter
import city

COLORS = ("Red", "Blue", "Gold")
SITES = ("fields", "forest", "ford")
TECH = ("axes", "irrigation", "masonry")
JOBS = {"farm":"farmer", "chop":"forester", "build":"builder", "attack":"fighter"}
TERM = 5


def side(a):
    return a.get("team", (a["id"]-1) % 2)


def settlement(chief=None):
    return dict(wood=0, trees=[1]*5, cabins=0, post=False, grain=0, granary=False,
                herd=0, tech=[], chief=chief, priority=None, offer=None)


def citizen(a, team):
    a.update(team=team, skills={}, unhappy=0)


def weather(day):
    season = (day-1)//10 % 4
    if 4 <= day % 10 <= 9:
        return ("Drought", "Heat wave", "Flood", "Frost")[season]
    return ("Spring", "Summer", "Autumn", "Winter")[season]


def relation(i, j):
    return f"{min(i,j)}-{max(i,j)}"


def pact(w, i, j):
    if i == j:
        return None
    deal = w["treaties"].get(relation(i,j))
    return deal if deal and deal["until"] >= w["day"] else None


def allies(w, team):
    for i in range(len(w["camps"])):
        deal = pact(w,team,i)
        if deal and deal["kind"] == "alliance":
            yield i


def bonus(w, a, job):
    team = side(a)
    camp = w["camps"][team]
    site = {"farm":"fields","chop":"forest","build":"ford"}.get(job)
    skill = a["skills"].get(job,0) >= 3
    coordinated = camp["priority"] == job and camp["chief"] != a["id"]
    return travel.bonus(camp,job) + int(skill) + int(coordinated) + int(site is not None and w["land"][site] == team)


def harvest(w, a):
    team = side(a)
    camp = w["camps"][team]
    event = weather(simtime.year(w))
    irrigated = "irrigation" in camp["tech"]
    bridge = any(team in pair for pair in w["bridges"])
    # Low stores unlock gathering alongside crops, even when fields dry up.
    forage = 0
    if w.get("family_food") and a["food"] <= 2:
        forage = 5 if a["missed"] else 4
    if w["dry"] and w["well"] < 1 and not irrigated and not bridge:
        return forage
    base = 1 if event in ("Frost","Heat wave") and not irrigated else 2
    amount = base + int(camp.get("era",0)>=2) + bonus(w,a,"farm") + int(irrigated) + int(bridge)
    return max(forage + int(w["well"] == 1), amount) if forage else amount


def candidates(w,a):
    election=w["day"]%24==6 if w.get("seasonal_events") else w["day"]%(TERM*simtime.period(w))==0
    if "camps" not in w or not election or a["age"] < w["adult_age"]:
        return []
    eligible = [b for b in w["agents"] if b["alive"] and side(b)==side(a) and b["age"]>=w["adult_age"]]
    # Keep ballots small in large settlements. Always include a sitting chief.
    chief = w["camps"][side(a)]["chief"]
    eligible.sort(key=lambda b:(b["id"]!=chief,-sum(b["skills"].values()),b["id"]))
    return [b["name"] for b in eligible[:4]] if len(eligible)>1 else []


def orders(w,a,moves,others,req):
    team = side(a)
    camp = w["camps"][team]
    wood = camp["wood"]
    day = w["day"]
    chief = camp["chief"] == a["id"]
    climate = "Four seasons" if "forecast" in w else weather(day)
    status = (f" {climate}. Grain {camp['grain']}/12, herd {camp['herd']}, "
              f"tech {','.join(camp['tech']) or 'none'}.")
    if a["age"] < w["adult_age"]:
        return status
    ballot = candidates(w,a)
    if ballot:
        req["ballot"] = ballot
        status += " Vote for chief in the chief field: "+", ".join(ballot)+"."
    if not a["hp"]:
        return status
    if "buildings" in camp:
        status += city.orders(camp,moves,1+sum(side(b)==team for b in others))
    if chief:
        status += " You are chief. Your job today guides your team tomorrow."
    if camp["priority"]:
        status += f" Team priority: {camp['priority']}."
    trained = [JOBS[k] for k,v in a["skills"].items() if v>=3]
    if trained:
        status += " Skills: "+", ".join(trained)+"."
    site = SITES[(day-1)%3]
    owner = w["land"][site]
    if owner!=team and (owner is None or not pact(w,team,owner)):
        req["site"] = site
        moves["claim"] = f"capture {site} for +1 {('food','wood','well work')[(day-1)%3]}"
    if wood>=3 and not camp["granary"]:
        moves["granary"]="spend 3 wood to store excess meals and feed hungry villagers"
    if wood and a["food"]>=3 and camp["herd"]<6:
        moves["tame"]="spend 1 wood and 1 meal on cattle for milk. Pairs breed"
    if wood>=2 and len(camp["tech"])<len(TECH):
        req["tech_index"]=len(camp["tech"])
        moves["research"]="spend 2 wood to unlock "+("better axes","irrigation","stronger walls")[len(camp["tech"])]
    teams = sorted({side(b) for b in others if side(b)!=team})
    if teams:
        if wood>=2 and not camp["offer"]:
            moves["offer"]="offer 2 wood for 2 meals for three days"
        offers = [i for i in teams if w["camps"][i]["offer"]]
        if offers and a["food"]>=4:
            req["seller"] = offers[0]
            moves["trade"]=f"pay 2 meals for 2 wood from {COLORS[offers[0]]}"
        if chief:
            partner = next((i for i in teams if w["proposals"].get(relation(team,i),{}).get("from")==i),
                           teams[((day-1)//3)%len(teams)])
            req["delegate"]=partner
            deal = pact(w,team,partner)
            offer = w["proposals"].get(relation(team,partner))
            if offer:
                status += f" {COLORS[offer['from']]} proposes {offer['kind']}."
            if not deal:
                duration="one peaceful year" if w.get("seasonal_events") else "5 peaceful days"
                moves["truce"]=f"agree to {duration} with {COLORS[partner]}"
            if not deal or deal["kind"]!="alliance":
                duration="two years" if w.get("seasonal_events") else "10 days"
                moves["alliance"]=f"agree to {duration} of mutual defense with {COLORS[partner]}"
            elif wood>=2 and sorted([team,partner]) not in w["bridges"]:
                moves["bridge"]=f"joint +1 food bridge with {COLORS[partner]}, 2 wood per side"
    if a["unhappy"]>0 or a["missed"] or a["food"]<=2:
        if teams:
            dest = max(teams,key=lambda i:w["camps"][i]["grain"]+w["camps"][i]["herd"])
            req["destination"]=dest
            moves["migrate"]="join "+COLORS[dest]+" with your own meals"
        if len(w["camps"])<3 and any(side(b)==team for b in others):
            moves["settle"]="found an independent Gold settlement"
    return status


def conduct(w,queue,events):
    camps = w["camps"]
    day = w["day"]
    claims = Counter()
    for a,d in queue:
        team = side(a)
        camp = camps[team]
        verb = a["action"]
        req = d["request"]
        if verb in city.PROJECTS:
            city.build(camp,a,d,events,COLORS[team])
        elif verb=="claim":
            claims[team]+=1
            d["outcome"]="contested "+req["site"]
        elif verb in ("research","granary","tame","offer"):
            cost = {"research":2,"granary":3,"tame":1,"offer":2}[verb]
            if (camp["wood"]<cost or (verb=="granary" and camp["granary"])
                    or (verb=="offer" and camp["offer"]) or (verb=="tame" and camp["herd"]>=6)
                    or (verb=="research" and len(camp["tech"])!=req["tech_index"])):
                d["outcome"]="project already taken or out of wood"
                continue
            camp["wood"]-=cost
            d["built"]=True
            if verb=="research":
                item = TECH[len(camp["tech"])]
                camp["tech"].append(item)
                d["outcome"]="unlocked "+item
            if verb=="granary":
                camp["granary"]=True
                d["outcome"]="built a granary"
            if verb=="tame":
                camp["herd"]+=1
                a["food"]-=1
                d["outcome"]="tamed a cow"
            if verb=="offer":
                camp["offer"]={"until":day+3*simtime.period(w),"seller":a["id"]}
                d["outcome"]="offered 2 wood for 2 meals"
            events.append(a["name"]+" "+d["outcome"]+".")
        elif verb=="trade":
            seller=camps[req["seller"]]
            if not seller["offer"] or a["food"]<2:
                d["outcome"]="trade unavailable"
                continue
            payee=w["agents"][seller["offer"]["seller"]-1]
            payee["food"]+=2
            a["food"]-=2
            camp["wood"]+=2
            seller["offer"]=None
            d["outcome"]="bought 2 wood from "+payee["name"]
            events.append(a["name"]+" "+d["outcome"]+".")
        elif verb in ("truce","alliance","bridge"):
            peer=req["delegate"]
            key=relation(team,peer)
            offer=w["proposals"].get(key)
            d["outcome"]=f"proposed {verb} to {COLORS[peer]}"
            if offer and offer["from"]==peer and offer["kind"]==verb:
                if verb=="bridge":
                    if min(camp["wood"],camps[peer]["wood"])<2:
                        d["outcome"]="bridge needs more wood"
                        continue
                    camp["wood"]-=2
                    camps[peer]["wood"]-=2
                    w["bridges"].append(sorted([team,peer]))
                else:
                    years=(1 if verb=="truce" else 2) if w.get("seasonal_events") else (5 if verb=="truce" else 10)
                    w["treaties"][key]=dict(kind=verb,until=day+years*simtime.period(w))
                del w["proposals"][key]
                d["outcome"]=f"agreed to {verb} with {COLORS[peer]}"
            else:
                w["proposals"][key]={"from":team,"kind":verb,"until":day+3*simtime.period(w)}
            events.append(COLORS[team]+" "+d["outcome"]+".")
        elif verb in ("migrate","settle"):
            d["outcome"]="moving at sunset"
    if claims:
        best=max(claims.values())
        winners=[i for i in claims if claims[i]==best]
        site=SITES[(day-1)%3]
        if len(winners)==1:
            w["land"][site]=winners[0]
            events.append(COLORS[winners[0]]+" captured the "+site+".")
        else:
            events.append("Tied claim. The "+site+" did not change hands.")


def distribute(w,queue,events):
    for i,camp in enumerate(w["camps"]):
        members=[a for a,d in queue if side(a)==i]
        if not members:
            continue
        if w["day"]%(5*simtime.period(w))==0 and 2<=camp["herd"]<6:
            camp["herd"]+=1
            events.append(COLORS[i]+" welcomed a calf.")
        milk=(camp["herd"]+w["day"]%2)//2
        if camp["granary"]:
            for a in members:
                amount=min(max(0,a["food"]-5),12-camp["grain"])
                a["food"]-=amount
                camp["grain"]+=amount
        for a in sorted(members,key=lambda b:(b["food"],-b["missed"])):
            if milk:
                a["food"]+=1
                milk-=1
            elif not a["food"] and camp["grain"]:
                a["food"]+=1
                camp["grain"]-=1
                events.append(a["name"]+" ate from the granary.")
        if "buildings" in camp:
            city.feed(camp,members,w["day"],events,w["adult_age"])
        if camp["granary"]:
            camp["grain"]=min(12,camp["grain"]+milk)


def sunset(w,queue,events):
    import json
    day=w["day"]
    for a,d in queue:
        if a["action"] in JOBS and (a["action"]!="chop" or "tree" in d):
            job=a["action"]
            previous = a["skills"].get(job,0)
            school = "school" in w["camps"][side(a)].get("buildings",[])
            a["skills"][job]=previous+1+int(school)
            if previous<3<=a["skills"][job]:
                events.append(a["name"]+" became a "+JOBS[job]+".")
        if not a["alive"]:
            continue
        if a["action"]=="settle" and len(w["camps"])<3:
            w["camps"].append(settlement(a["id"]))
            if "calendar" in w:
                w["camps"][-1]["buildings"]=[]
            events.append(a["name"]+" founded Gold settlement.")
        if a["action"] in ("migrate","settle"):
            a["team"]=d["request"].get("destination",2) if a["action"]=="migrate" else 2
            a["unhappy"]=0
            d["outcome"]="joined "+COLORS[side(a)]
            events.append(a["name"]+" "+d["outcome"]+".")
        else:
            a["unhappy"]=2 if a["missed"] or a["hp"]<4 else max(0,a["unhappy"]-1)
    for i,camp in enumerate(w["camps"]):
        adults=[a for a in w["agents"] if a["alive"] and side(a)==i and a["age"]>=w["adult_age"]]
        ballots=Counter(json.loads(d["raw"])["chief"] for a,d in queue if "ballot" in d["request"]
                        and d["request"]["team"]==i)
        prior=camp["chief"]
        chief=max(adults,key=lambda a:(ballots[a["name"]],a["id"]==prior,-a["id"]),default=None)
        camp["chief"]=chief and chief["id"]
        camp["priority"]=chief["action"] if chief and chief["action"] in JOBS else None
        if chief and (ballots or prior!=chief["id"]):
            events.append(COLORS[i]+" chose "+chief["name"]+" as chief.")
        offer=camp["offer"]
        if offer:
            seller=w["agents"][offer["seller"]-1]
            if offer["until"]<=day or not seller["alive"] or side(seller)!=i:
                camp["wood"]+=2
                camp["offer"]=None
    for table in (w["proposals"], w["treaties"]):
        for key in list(table):
            if table[key]["until"]<=day:
                del table[key]
