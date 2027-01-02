"""Monthly work assignments for established, well supplied settlements."""
from society import side

# One public works crew per town. Rotate its brief through available projects.
PROJECTS = (
    ("transport", ("road","crossing","stable","garage")),
    ("discovery", ("voyage","research","invent","school")),
    ("industry", ("station","rail","airport","workshop")),
    ("community", ("temple","festival","clinic","bakery","granary","rebuild")),
    ("security", ("post","wall","tower","catapult","hunt")),
)


def assign(w,a,moves):
    if "farm" not in moves or a["food"]<24 or a["missed"]:
        return ""
    team=side(a)
    c=w["camps"][team]
    members=[b for b in w["agents"] if b["alive"] and side(b)==team]
    workers=[b for b in members if b["age"]>=w["adult_age"] and b["hp"]
             and not b.get("jail") and b["food"]>=24 and not b["missed"]]
    if a not in workers or len(workers)<2 or any(b["missed"] for b in members):
        return ""
    # Retain enough food for a year of dinners even if all farms stop.
    if sum(b["food"] for b in workers)<12*len(members):
        return ""
    slot=(workers.index(a)-w["day"])%len(workers)
    groups=[(name,[v for v in jobs if v in moves]) for name,jobs in PROJECTS]
    groups=[g for g in groups if g[1]]
    if slot==0 and groups:
        name,options=groups[(w["day"]-1+team)%len(groups)]
        if not c["roads"] and "road" in moves:
            name,options=groups[0]
        if len(options)==1:
            options+=next(([jobs[0]] for other,jobs in groups if other!=name),[])
        if len(options)==1 and "chop" in moves:
            options.append("chop")
        if len(options)>1:
            guidance={
                "transport":"Prioritize the first road. Roads improve well work, then reach farms and forests.",
                "industry":"Stations with tracks and airports enable deliveries between towns.",
                "discovery":"A second voyage establishes a colony with recurring supplies.",
                "community":"Improve services and celebrate local culture.",
                "security":"Protect the herd and strengthen defenses."
            }
            return shortlist(moves,options,f"Lead {name} work. Choose a project. "+guidance[name])
    if slot==1 and c["wood"]<6 and "chop" in moves:
        options=[v for v in ("chop","build","hunt","give","befriend") if v in moves]
        if len(options)>1:
            return shortlist(moves,options,"Supply the builders. Aim for 6 timber before the next project.")
    if w.get("social_events"):
        if slot==1 and "invent" in moves:
            options=[v for v in ("invent","research","chop","offer") if v in moves]
            if "invent" in options or "research" in options:
                return shortlist(moves,options,"Advance knowledge and unlock the next age. Choose invention or research when possible.")
        # Rotate a market or social visit into the supply slot between projects.
        if slot==1 and w["day"]%3!=0:
            market=[v for v in ("trade","offer") if v in moves]
            social=[v for v in ("forgive","befriend","give") if v in moves]
            options=(market+social if w["day"]%3==1 or "trade" in market else social)
            if len(options)>1:
                return shortlist(moves,options,"Meet neighbors. Consider an exchange, a new friend or reconciliation.")
        if slot in (2,3) and "raid" in moves:
            options=[v for v in ("raid","guard","truce","forgive","befriend","give") if v in moves]
            if len(options)>1:
                return shortlist(moves,options,"Decide whether to raid together, defend home or approach peacefully.")
    if w.get("seasonal_events") and slot==2:
        if w.get("survival_rules") and "temple" in moves and w["day"]%3==1:
            options=[v for v in ("temple","befriend","give") if v in moves]
            return shortlist(moves,options,"Consider founding a temple to host annual festivals.")
        # A separate organizer can run a celebration while construction continues.
        options=[v for v in ("festival","revolt","befriend","forgive","give","guard") if v in moves]
        if len(options)>1 and ("festival" in options or "revolt" in options):
            return shortlist(moves,options,"Respond to local unrest or organize a festival for the community.")
    if w.get("seasonal_events") and slot==3 and c["wood"]>=6 and "voyage" in moves:
        options=[v for v in ("voyage","research","offer","trade","invent") if v in moves]
        if len(options)>1:
            return shortlist(moves,options,"Consider exploring overseas. A colony ships supplies twice a year.")
    if a["food"]>=36:
        options=[v for v in ("build","invent","hunt","befriend","forgive","give","claim",
                              "trade","truce","alliance","bridge","festival","guard","settle","migrate")
                 if v in moves]
        if len(options)>1:
            return shortlist(moves,options,"Rotate between public service, diplomacy and helping neighbors.")
    return ""


def shortlist(moves,options,brief):
    for verb in list(moves):
        if verb not in options:
            del moves[verb]
    return " Your town has a year's food in reserve. "+brief
