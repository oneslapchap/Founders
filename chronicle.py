"""Settlement history and public, replayable scenes. Calendar events follow the recorded clock."""
import travel
import simtime
import random
import city
from society import COLORS, side

AGES = ("Founding", "Bronze", "Iron", "Industrial", "Aviation")
ISLES = ("Pearl Cay", "Moon Shoal", "Gull Rock")
CULTS = ("the Hearth", "the Tide", "the Dawn")
COST = dict(**travel.COST, voyage=3, temple=3, wall=3, catapult=4, tower=3, rebuild=1)


def begin(w):
    w["chronicle"] = True
    for a in w["agents"]:
        a["house"] = a["name"]
    for c in w["camps"]:
        establish(c)


def establish(c):
    c.update(era=0, knowledge=0, unrest=0, regime="Chiefdom", faith=None,
             festival=0, wall=0, catapult=False, tower=False, wolves=0,
             explored=False, colony=False, ruins=[], occupation=None)


def repairable(c):
    lots=c["buildings"]
    if len(lots)>=city.LOTS:
        return None
    homes=sum(x in city.HOMES for x in lots)
    return next((x for x in reversed(c["ruins"]) if
                 (homes<city.HOME_LIMIT if x in city.HOMES else x not in lots)),None)


def orders(w,a,moves):
    c=w["camps"][side(a)]
    text=f" House {a['house']}. {AGES[c['era']]} age. Unrest {c['unrest']}/6. Wolves {c['wolves']}."
    if a.get("jail"):
        moves.clear()
        moves.update(serve="serve sentence and receive a meal",escape="try to escape prison")
        return text+" In prison."
    if "farm" not in moves:
        return text
    if c["wolves"]:
        moves["hunt"]="hunt a wolf for 3 meals and protect the herd"
    if c["unrest"]>=2 and c["chief"]!=a["id"]:
        moves["revolt"]="rally against the chief"
    if c["era"]<(4 if "forecast" in w else 3):
        moves["invent"]="gain 4 knowledge toward the next age"
    if c["faith"] and not c["festival"] and a["food"]>=3:
        moves["festival"]=f"share 1 meal at a festival of {c['faith']} to lower unrest"
    projects = {
        "voyage":(not c["colony"],"settle the island" if c["explored"] else "launch an exploration ship"),
        "temple":(not c["faith"],"found a temple"),
        "wall":(c["wall"]<3,"fortify the settlement"),
        "catapult":(c["era"]>=1 and not c["catapult"],"build a wall breaker"),
        "tower":(c["era"]>=1 and not c["tower"],"build a siege tower"),
        "rebuild":(bool(repairable(c)),"restore a ruined building")}
    for job,(available,desc) in projects.items():
        if available and c["wood"]>=COST[job]:
            moves[job]=f"{desc} for {COST[job]} wood"
    return text


def scene(row,kind,k,line,actor=None,**data):
    row.setdefault("scenes",[]).append(dict(kind=kind,team=k,line=line,actor=actor,**data))
    row["events"].append(line)


def projects(w,queue,row):
    day=w["day"]
    used=set()
    for a,d in queue:
        k=side(a)
        c=w["camps"][k]
        name,job=a["name"],a["action"]
        if job in COST or job=="festival":
            if ((k,job) in used or c["wood"]<COST.get(job,0)
                    or (job=="festival" and a["food"]<2)):
                d["outcome"]="could not fund another "+job
                continue
            used.add((k,job))
            c["wood"]-=COST.get(job,0)
        if job in travel.COST:
            travel.construct(c,k,a,d,row)
        elif job=="voyage":
            if c["explored"]:
                c["colony"]=True
                text=f"{name} founded a colony on {ISLES[k]}. Its first cargo arrives in {'six months' if w.get('seasonal_events') else 'two years'}."
            else:
                c["explored"]=True
                text=f"Beyond the reef, {name} spotted land. The crew named it {ISLES[k]}."
            c["landfall"]=day
            scene(row,"voyage",k,text,a["id"],colony=c["colony"])
            d["outcome"]="sailed to "+ISLES[k]
        elif job=="temple":
            c["faith"]=CULTS[(w["seed"]+k+day)%3]
            d["outcome"]="built a temple of "+c["faith"]
            scene(row,job,k,f"{name} lit the first lantern in the temple of {c['faith']}.",a["id"])
        elif job=="festival":
            a["food"]-=1
            c["festival"]=12 if w.get("seasonal_events") else 5*simtime.period(w)
            c["unrest"]=max(0,c["unrest"]-3)
            guests=[b for b,_ in queue if side(b)==k]
            min(guests,key=lambda b:b["food"])["food"]+=1
            d["outcome"]="hosted a festival"
            scene(row,job,k,f"{name} shared a meal. Lanterns rose over the festival of {c['faith']}.",a["id"])
        elif job in ("wall","catapult","tower"):
            c[job]=3 if job=="wall" else True
            d["outcome"]="raised a "+("siege tower" if job=="tower" else job)
            scene(row,"fortify",k,f"{name} {d['outcome']} for {COLORS[k]}.",a["id"])
        elif job=="rebuild":
            item=repairable(c)
            if not item:
                c["wood"]+=1
                d["outcome"]="found no free lot"
                continue
            c["ruins"].remove(item)
            c["buildings"].append(item)
            d["lot"]=len(c["buildings"])-1
            d["outcome"]="restored the "+item
            scene(row,"rebuild",k,f"{name} reopened the {item} on the old foundations.",a["id"])
        elif job=="invent":
            c["knowledge"]+=4
            d["outcome"]="recorded a new invention"
        elif job=="hunt":
            if c["wolves"]:
                c["wolves"]-=1
                a["food"]+=3
                d["outcome"]="hunted a wolf"
                scene(row,job,k,f"{name} tracked a wolf past the farm and brought home three meals.",a["id"])
            else:
                d["outcome"]="found only tracks"
        elif job=="revolt":
            c["unrest"]+=3
            d["outcome"]="called for a new government"
        elif job in ("serve","escape"):
            escaped=job=="escape" and random.Random(f"escape:{w['seed']}:{day}:{a['id']}").random()<.55
            a["jail"]=0 if escaped else max(0,a["jail"]-1)
            a["food"]+=1
            d["outcome"]="escaped from prison" if escaped else ("served a month in prison" if simtime.period(w)==12 else "served a year in prison")
            if escaped:
                c["unrest"]+=1
                scene(row,"escape",k,f"{name} slipped out of the stockade before dawn.",a["id"])
        if d.get("built") or job in ("build","research") or d.get("timber"):
            c["knowledge"]+=2 if job=="research" else 1


def siege(w,battle,power):
    if power[0]==power[1]:
        return
    lead=int(power[1]>power[0])
    if battle["formations"][lead]=="peace":
        return
    attacker,defender=battle["teams"][lead],battle["teams"][1-lead]
    army,fort=w["camps"][attacker],w["camps"][defender]
    if not (fort["wall"] or army["catapult"] or army["tower"]):
        return
    before=fort["wall"]
    fort["wall"]=max(0,before-(2 if army["catapult"] else 1))
    power[1-lead]+=fort["wall"]*2
    power[lead]+=2*int(army["tower"])
    breach=not fort["wall"] or army["tower"]
    captured=bool(breach and power[lead]>power[1-lead] and (army["tower"] or army["catapult"]))
    battle["siege"]=dict(attacker=attacker,defender=defender,catapult=army["catapult"],
                         tower=army["tower"],before=before,after=fort["wall"],captured=captured)
    if captured:
        fort["occupation"]=dict(owner=attacker,until=w["day"]+5*simtime.period(w)-1)
        fort["unrest"]+=2
    elif fort["wall"] and not breach:
        power[lead]=min(power[lead],power[1-lead])
    army["catapult"]=army["tower"]=False


def incidents(w,queue,row):
    day=w["day"]
    seasonal=w.get("seasonal_events")
    if w.get("survival_rules") and day%12==8:
        games(w,queue,row)
    cargo_interval=6 if seasonal else 2*simtime.period(w)
    disaster_interval=7 if seasonal else 17
    for a,d in queue:
        if d["action"]!="steal" or not d["outcome"].startswith("stole"):
            continue
        victim=w["agents"][a["target"]-1]
        k=side(a)
        c=w["camps"][k]
        # A guard or two witnesses bring the case to court.
        witnesses=[b for b,_ in queue if side(b)==k and b!=a and b["age"]>=18]
        if len(witnesses)>=2 or c["post"] or any(b["action"]=="guard" for b in witnesses):
            guilty=bool(c["post"] or sum(b["trait"]!="selfish" for b in witnesses)*2>=len(witnesses))
            if guilty:
                a["jail"]=2*simtime.period(w)
                if a["food"]:
                    a["food"]-=1
                    victim["food"]+=1
                c["unrest"]+=1
            text=f"{a['name']} stood trial for stealing from {victim['name']}. " + ("The sentence was two years." if guilty else "The jury acquitted them.")
            d["outcome"]+=", "+("convicted" if guilty else "acquitted")
            scene(row,"trial",k,text,a["id"],guilty=guilty)
        else:
            scene(row,"theft",k,f"{a['name']} slipped away with a meal from {victim['name']}.",a["id"])
    for k,c in enumerate(w["camps"]):
        people=[a for a,_ in queue if side(a)==k]
        if not people:
            continue
        if seasonal:
            c["festival"]=min(c["festival"],12)
        c["festival"]=max(0,c["festival"]-1)
        if c["colony"] and (day-c["landfall"])%cargo_interval==0 and day>c["landfall"]:
            c["wood"]+=2
            min(people,key=lambda a:a["food"])["food"]+=2
            line=f"{ISLES[k]} shipped two wood and two meals."
            if seasonal:
                scene(row,"cargo",k,line)
            else:
                row["events"].append(line)
        if c["occupation"]:
            if day>c["occupation"]["until"]:
                c["occupation"]=None
            elif c["wood"] and day%simtime.period(w)==0:
                c["wood"]-=1
                w["camps"][c["occupation"]["owner"]]["wood"]+=1
        raid=(day+2*k)%6==0 if seasonal else day%simtime.period(w)==0 and not (simtime.year(w)+k)%3
        if c["wolves"] and raid:
            if c["herd"]:
                c["herd"]-=1
                scene(row,"wolves",k,f"Wolves took a cow from {COLORS[k]}. The herd is down to {c['herd']}.")
            elif not c["wall"] and not c["post"]:
                target=max(people,key=lambda a:a["food"])
                if target["food"]>1:
                    target["food"]-=1
                    scene(row,"wolves",k,f"A wolf stole a meal from {target['name']}'s stores.",target["id"])
        arrival=((day+11*k+w["seed"])%36==0 if seasonal else
                 day%simtime.period(w)==0 and (simtime.year(w)+k*5+w["seed"])%11==0)
        if arrival and c["wolves"]<3:
            c["wolves"]+=1
            scene(row,"pack",k,f"Tracks by the fence reveal a new wolf near {COLORS[k]}.")
        if c["era"]<(4 if "forecast" in w else 3) and c["knowledge"]>= (6,16,32,55)[c["era"]]:
            c["era"]+=1
            scene(row,"era",k,f"{COLORS[k]} entered the {AGES[c['era']]} Age. "+(
                "Smiths can now build siege engines.","New ploughs yield an extra meal.","The mill now produces timber every year.","Engineers can now build airports.")[c["era"]-1])
        if c["era"]>=3 and day%simtime.period(w)==0:
            c["wood"]+=1
    if day%(disaster_interval*simtime.period(w))==0:
        rng=random.Random(f"disaster:{w['seed']}:{day}")
        occupied=sorted({side(a) for a,_ in queue})
        k=rng.choice(occupied)
        c=w["camps"][k]
        kind=("eruption","tsunami")[(simtime.year(w)//disaster_interval+w["seed"])%2]
        damage=1 if c["wall"] else 2
        lost=c["buildings"][-damage:]
        c["ruins"].extend(lost)
        del c["buildings"][-damage:]
        c["wood"]=max(0,c["wood"]-damage)
        c["wall"]=max(0,c["wall"]-1)
        c["unrest"]+=3
        text=("Ash rained down on " if kind=="eruption" else "A tidal wave struck ")+COLORS[k]+". "
        damage_text=("The " + " and ".join(lost) + (" fell." if len(lost)>1 else " collapsed.")) if lost else "The villagers fled to higher ground."
        scene(row,kind,k,text+damage_text)


def casualties(w,row):
    """Resolve deaths after dinner, before births, elections and resettlement."""
    def lose(team, cause, eligible=None):
        adults=[a for a in w["agents"] if a["alive"] and side(a)==team and a["age"]>=w["adult_age"]]
        pool=[a for a in adults if eligible is None or a["id"] in eligible]
        if len(adults)<12 or not pool:
            return []
        rng=random.Random(f"{cause}:{w['seed']}:{w['day']}:{team}")
        count=min(len(pool), max(1,len(adults)//(10 if cause=="atomic" else 40)))
        victims=rng.sample(pool,count)
        for a in victims:
            a.update(alive=False,died=w["day"],cause=cause)
            a["memory"][-1]+=", died in "+("an atomic strike" if cause=="atomic" else "the "+cause)
        return [a["id"] for a in victims]

    for event in row.get("scenes",[]):
        if event["kind"] in ("eruption","tsunami"):
            lost=lose(event["team"],event["kind"])
            if lost:
                event["lost"]=lost
                event["line"]+=f" Death toll of {len(lost)}."
                row["events"].append(f"{len(lost)} died in the {event['kind']}.")
    battle=row.get("battle")
    if battle and battle["winner"] is not None:
        winner=battle["winner"]
        win=battle["teams"].index(winner)
        target=battle["teams"][1-win]
        camp=w["camps"][winner]
        year=simtime.year(w)
        # A rare escalation of an offensive victory, never a defensive launch.
        if (battle["formations"][win]!="peace" and camp.get("era")==4 and camp.get("airport")
                and year>=w.get("next_atomic",40)
                and len(battle["units"][1-win])>=24):
            lost=lose(target,"atomic")
            if lost:
                w["next_atomic"]=year+40
                scene(row,"atomic",target,f"{COLORS[winner]} dropped an atomic bomb on {COLORS[target]}. {len(lost)} died.",lost=lost)
        elif year>=w.get("next_war_loss",5):
            lost=lose(target,"battle",set(battle["units"][1-win]))
            if lost:
                w["next_war_loss"]=year+5
                scene(row,"casualties",target,f"{COLORS[target]} lost {len(lost)} soldiers at the {battle['site']}.",lost=lost)
    for d in row["decisions"]:
        d["alive"]=w["agents"][d["agent"]-1]["alive"]


def history(dawn,w,row):
    day=w["day"]
    battle=row.get("battle",{})
    for a in w["agents"][len(dawn["agents"]):]:
        if a.get("settler"):
            continue
        parent=w["agents"][a["parents"][a["id"]%2]-1]
        a["house"]=parent["house"]
        scene(row,"birth",side(a),f"{a['name']} was born into House {a['house']}, generation {a['generation']}.",parent["id"],baby=a["id"])
    for k,c in enumerate(w["camps"]):
        if "era" not in c:
            establish(c)
            if "forecast" in w:
                travel.establish(c)
        members=[a for a in w["agents"] if a["alive"] and side(a)==k]
        adults=[a for a in members if a["age"]>=18 and not a.get("jail")]
        old=dawn["camps"][k]["chief"] if k<len(dawn["camps"]) else None
        prior=w["agents"][old-1] if old else None
        if prior and prior not in adults:
            heirs=[a for a in adults if a["house"]==prior["house"]]
            if heirs:
                heir=max(heirs,key=lambda a:a["age"])
                c["chief"]=heir["id"]
                scene(row,"dynasty",k,f"{heir['name']} inherited the leadership of House {heir['house']} from {prior['name']}.",heir["id"])
        if not any(a["id"]==c["chief"] for a in adults):
            c["chief"]=adults[0]["id"] if adults else None
        if c["chief"] and c["chief"]!=old and prior in adults:
            ruler=w["agents"][c["chief"]-1]
            scene(row,"election",k,f"{ruler['name']} of House {ruler['house']} took office in {COLORS[k]}.",ruler["id"])
        elif w.get("seasonal_events") and prior in adults and c["chief"]==old:
            voters=sum("ballot" in d["request"] and d["request"]["team"]==k for d in row["decisions"])
            if voters:
                scene(row,"election",k,f"{COLORS[k]} re-elected {prior['name']} after {voters} villagers voted.",old)
        loss=k in battle.get("teams",[]) and battle.get("winner") not in (k,None)
        c["unrest"]=min(6,max(0,c["unrest"]+int(loss)+int(any(a["missed"] for a in members))-
                              int(day%(4*simtime.period(w))==0 and not loss)))
        rebels=[a for a in adults if a["id"]!=c["chief"]]
        if rebels and c["unrest"]>=6:
            leader=max(rebels,key=lambda a:(a["action"]=="revolt",a["unhappy"],a["campaigns"] if "campaigns" in a else 0))
            c.update(chief=leader["id"],priority=None,unrest=0,occupation=None,
                     regime="Council" if c["regime"]=="Chiefdom" else "Chiefdom")
            scene(row,"revolution",k,f"{leader['name']} led a revolt. {COLORS[k]} now answers to a new {c['regime'].lower()}.",leader["id"])
        if c["regime"]=="Council" and c["chief"]:
            c["priority"]="farm"
        c["dynasty"]=w["agents"][c["chief"]-1]["house"] if c["chief"] else None

def games(w,queue,row):
    """Annual contests reward different trades even in peacetime."""
    year=simtime.year(w)
    contests=("farm","harvest fair"),("build","builders’ contest"),("chop","timber race"),("attack","archery tournament")
    job,event=contests[(year-1)%len(contests)]
    rng=random.Random(f"games:{w['seed']}:{year}")
    teams={}
    for a,_ in queue:
        if a["age"]>=w["adult_age"] and a["hp"] and not a.get("jail"):
            teams.setdefault(side(a),[]).append(a)
    if len(teams)<2:
        return
    finalists=[rng.choice(group) for group in teams.values()]
    def score(a):
        return min(3,a["skills"].get(job,0))+int(a["action"]==job)+rng.random()*5
    finalists.sort(key=score,reverse=True)
    winner,runner=finalists[:2]
    k=side(winner)
    camp=w["camps"][k]
    camp["wood"]+=2
    camp["cups"]=camp.get("cups",0)+1
    line=f"{winner['name']} beat {runner['name']} at the {event}. {COLORS[k]} won two timber and cup number {camp['cups']}."
    scene(row,"games",k,line,winner["id"],partner=runner["id"])
