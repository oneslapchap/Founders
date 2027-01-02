"""Public dialogue and military councils."""
from collections import Counter
import json
import random
import simtime
import society
import chronicle

FORMATIONS = ("line", "wedge", "flank")
COUNTER = {"line":"wedge", "wedge":"flank", "flank":"line"}


def muster(w):
    interval=12 if w.get("seasonal_events") else 5*simtime.period(w)
    if w.get("survival_rules"):
        interval=6
    if w["day"] % interval:
        return None
    troops = []
    for i in range(len(w["camps"])):
        troops.append([a["id"] for a in w["agents"] if a["alive"] and society.side(a)==i
                       and a["age"]>=w["adult_age"] and a["hp"] and not a.get("jail") and a["food"]>=2])
    pairs = [(i,j) for i,group in enumerate(troops) for j in range(i+1,len(troops))
             if min(len(group),len(troops[j]))>=2 and not society.pact(w,i,j)]
    if not pairs:
        return None
    turn = w["day"]//interval-1
    teams = pairs[turn%len(pairs)]
    return dict(teams=list(teams), units=[troops[i] for i in teams], site=society.SITES[turn%3])


def briefing(w,a,req,free_text):
    child = a["age"] < w["adult_age"]
    neighbor = w["agents"][req["target"]-1]["name"] if req["target"] else None
    lines = []
    if child:
        lines += ["I want to be big enough to help with the harvest.",
                  "I hope someone saves me a seat by the fire.",
                  "When I grow up, I want to build a house of my own."]
    elif not a["hp"]:
        lines += ["I took a beating. I need a quiet place to recover."]
    elif a["food"]<=2:
        lines += ["My pantry is nearly empty. I need to bring something home.",
                  "I can hear my stomach growling louder than the sea."]
    else:
        if w["well"]<1:
            lines.append(f"We still need {w['needed']-w['work']} work on the well. I worry about the next harvest.")
        if req["partner"]:
            mate=w["agents"][req["partner"]-1]["name"]
            lines.append(f"I wonder if {mate} feels ready to raise a child with me.")
        if w["camps"][society.side(a)]["wood"]>=2:
            lines.append("There's timber in the store. A roof would make this place feel like home.")
        lines.append(f"I have {a['food']} meals tucked away. How long will they last us?")
    if a["parents"]:
        living=[w["agents"][i-1]["name"] for i in a["parents"] if w["agents"][i-1]["alive"]]
        if living:
            lines.insert(0,f"I want {living[0]} to see that I'm growing braver every year.")
    children=[b for b in w["agents"] if b["alive"] and a["id"] in b["parents"]]
    if children:
        youngest=children[-1]
        if youngest["age"]<w["adult_age"]:
            lines.insert(0,f"{youngest['name']} is only {youngest['age']}. I need to keep food on the table.")
        else:
            lines.append(f"I remember when {youngest['name']} was small enough to carry.")
    if a["hp"] in (1,2):
        lines.insert(0,"I'm still sore from the last fight. I can't afford another bad hit.")
    if neighbor:
        lines.append(f"I wonder what {neighbor} will do before the sun goes down.")
    lines.append("The weather makes me nervous. I hope the little ones are safe." if w["dry"]
                 else "It's a good day to be outside. I can see clear across the bay.")
    council = muster(w)
    if council and any(a["id"] in group for group in council["units"]):
        enemy = next(i for i in council["teams"] if i!=society.side(a))
        name = society.COLORS[enemy]
        req["front"] = council["site"]
        req["messages"][1]["content"] += (f" War council against {name} for the {req['front']}. "
            "Vote separately in formation. Peace stays home unless attacked. Line beats wedge, "
            "wedge beats flank, flank beats line. The losers take 2 damage.")
        if w.get("survival_rules"):
            owner=w["land"][req["front"]]
            holder="unclaimed" if owner is None else "held by "+society.COLORS[owner]
            prize={"fields":"harvest","forest":"timber","ford":"well construction"}[req["front"]]
            forces=dict(zip(council["teams"],map(len,council["units"])))
            req["messages"][1]["content"]+=(f" This site is {holder}. Control improves {prize}."
                f" We can field {forces[society.side(a)]} against {forces[enemy]}.")
        lines.insert(0,f"If we march against {name}, I want everyone to come back alive.")
    # Vary the shortlist deterministically so small models see fresh dialogue.
    random.Random(req["seed"]+9).shuffle(lines)
    req["speech"] = "original" if free_text else lines
    req["messages"][0]["content"] += (" Include formation." if "front" in req else "") + (
        " Include say, one short in-character sentence about your goal or worry this year."
        if free_text else " In say choose one public line about your hopes or worries.")
    if simtime.period(w)==12:
        req["messages"][0]["content"]=req["messages"][0]["content"].replace("this year.","this month.")
    if not free_text:
        req["messages"][1]["content"] += " Lines: "+" | ".join(lines)


def resolve(dawn,w,row,private):
    battle = muster(dawn)
    if not battle:
        return
    orders = {d["agent"]:json.loads(d["raw"])["formation"] for d in row["decisions"] if "front" in d["request"]}
    formations = []
    for group in battle["units"]:
        votes = Counter(orders[i] for i in group)
        formations.append(votes.most_common(1)[0][0])
    teams = battle["teams"]
    names = [society.COLORS[i] for i in teams]
    if formations==["peace","peace"] or society.pact(w,*teams):
        line=" and ".join(names)+" stood down at the war council."
        if w.get("seasonal_events"):
            chronicle.scene(row,"peace",teams[0],line)
        else:
            row["events"].append(line)
        return
    battle["formations"] = formations
    power = []
    for k,i in enumerate(teams):
        units = [w["agents"][n-1] for n in battle["units"][k]]
        battle["units"][k] = [a["id"] for a in units if a["hp"]]
        strength = sum(2+int(a["skills"].get("attack",0)>=3 or a.get("campaigns",0)>=3) for a in units if a["hp"])
        if strength and COUNTER.get(formations[k])==formations[1-k]:
            strength += 3
        if strength and formations[k]=="peace":
            strength += int(w["camps"][i]["post"])*2
        power.append(strength)
        row["events"].append(f"{names[k]} fielded {len(battle['units'][k])} in {formations[k] if formations[k]!='peace' else 'home defense'}.")
    if w.get("chronicle"):
        chronicle.siege(w,battle,power)
    winner = None if power[0]==power[1] else power.index(max(power))
    battle.update(power=power,winner=None if winner is None else teams[winner])
    site = battle["site"]
    outcome = f"Stalemate at the {site}."
    if winner is not None:
        if formations[winner]=="peace":
            outcome = f"{names[winner]} repelled the invasion of the {site}."
        else:
            w["land"][site] = teams[winner]
            outcome = f"{names[winner]} won the battle for the {site}."
    for k,group in enumerate(battle["units"]):
        camp = w["camps"][teams[k]]
        army = camp.setdefault("army",dict(battles=0,wins=0))
        army.update(battles=army["battles"]+1,wins=army["wins"]+int(winner==k),
                    formation=formations[k],year=simtime.year(w),size=len(group))
        damage = 1 if winner is None else 0 if winner==k else 2
        for n in group:
            a = w["agents"][n-1]
            a["campaigns"]=a.get("campaigns",0)+1
            a["hp"]=max(0,a["hp"]-damage)
            private[n].append(f"{outcome} Lost {damage} HP")
    if battle.get("siege"):
        siege=battle["siege"]
        target=society.COLORS[siege["defender"]]
        text=(f"{names[winner]} captured {target}. The occupiers demand timber." if siege["captured"]
              else f"The siege left {target} with {siege['after']} wall strength.")
        chronicle.scene(row,"siege",siege["defender"],text)
    battle["outcome"]=outcome
    row["events"].append(outcome)
    row["battle"]=battle
