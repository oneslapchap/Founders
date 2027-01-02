"""Public links by villager ID. Only living participants act on a bond."""
import chronicle
from society import pact, side


def orders(w,a,other,moves):
    if not other or "farm" not in moves:
        return ""
    if other["id"] in a.get("grudges",[]):
        moves["forgive"]="make peace with "+other["name"]
    elif other["id"] not in a.get("friends",[]):
        moves["befriend"]="befriend "+other["name"]+" and share spare food in emergencies"
    text=""
    for key in ("friends","grudges"):
        names=[w["agents"][i-1]["name"] for i in a.get(key,[]) if w["agents"][i-1]["alive"]]
        if names:
            text+=" "+key.capitalize()+" "+", ".join(names[-4:])+"."
    return text


def link(a,b,kind):
    if b["id"] in a.get(kind,[]):
        return False
    for key in ("friends","grudges"):
        if b["id"] in a.get(key,[]):
            a[key].remove(b["id"])
    if kind:
        a.setdefault(kind,[]).append(b["id"])
    return True


def resolve(w,queue,row,private):
    # Reconcile gestures before hostile acts so betrayal wins simultaneous orders.
    for a,d in queue:
        verb=d["action"]
        if verb not in ("befriend","give","forgive"):
            continue
        b=w["agents"][a["target"]-1]
        if verb=="forgive":
            link(a,b,None)
            d["outcome"]="forgave "+b["name"]
            chronicle.scene(row,"peace",side(a),a["name"]+" "+d["outcome"]+".",a["id"])
        elif verb=="befriend" or d["outcome"].startswith("gave"):
            if verb=="befriend":
                d["outcome"]="befriended "+b["name"]
            if link(a,b,"friends"):
                link(b,a,"friends")
                chronicle.scene(row,"friends",side(a),f"{a['name']} and {b['name']} became friends.",a["id"])
                private[b["id"]].append("new friend "+a["name"])
    for a,d in queue:
        if (d["action"]=="attack" and d.get("damage")) or (d["action"]=="steal" and d["outcome"].startswith("stole")) or (d["action"]=="raid" and d.get("loot")):
            b=w["agents"][a["target"]-1]
            betrayal=a["id"] in b.get("friends",[])
            if link(b,a,"grudges"):
                if betrayal:
                    link(a,b,None)
                text=("A friendship ended. " if betrayal else "")+f"{b['name']} now holds a grudge against {a['name']}."
                chronicle.scene(row,"grudge",side(b),text,b["id"])
                private[b["id"]].append("grudge against "+a["name"])
    for a,_ in queue:
        if a["food"]:
            continue
        for i in a.get("friends",[]):
            donor=w["agents"][i-1]
            if donor["alive"] and donor["food"]>=3:
                donor["food"]-=1
                a["food"]+=1
                donor["donated"]+=1
                private[a["id"]].append("fed by "+donor["name"])
                private[i].append("fed friend "+a["name"])
                chronicle.scene(row,"rescue",side(a),f"{donor['name']} shared dinner with {a['name']} when their pantry was empty.",i)
                break


def neighbor(w,a,others):
    if not others:
        return None
    day=w["day"]
    adults=[b for b in others if b["age"]>=w["adult_age"]]
    if day%6==0:
        rivals=[b for b in adults if side(b)!=side(a) and not pact(w,side(a),side(b))
                and (b["food"] or w["camps"][side(b)]["grain"])]
        if rivals:
            return rivals[(day//6+side(a))%len(rivals)]
    if day%6==3:
        grudges=[b for b in adults if b["id"] in a.get("grudges",[])]
        if grudges:
            return grudges[(day//6)%len(grudges)]
    # Offset each villager in the living roster so gifts spread across households.
    offset=sum(b["id"]<a["id"] for b in others)
    return others[(offset+day-1)%len(others)]


def lesson(w,queue,row,private):
    subjects={"farm":"farming","chop":"forestry","build":"well building"}
    for teacher,d in queue:
        job=d["action"]
        if job not in subjects or teacher["skills"].get(job,0)<3 or not teacher["hp"]:
            continue
        if job=="chop" and "tree" not in d:
            continue
        for pupil,_ in queue:
            if not (12<=pupil["age"]<w["adult_age"] and side(pupil)==side(teacher)):
                continue
            points=pupil["skills"].get(job,0)
            if points>=3 or teacher["id"] in pupil.get("grudges",[]):
                continue
            pupil["skills"][job]=points+1
            subject=subjects[job]
            private[pupil["id"]].append(f"learned {subject} from {teacher['name']}")
            private[teacher["id"]].append(f"taught {pupil['name']} {subject}")
            line=f"{teacher['name']} taught {pupil['name']} {subject} ({points+1}/3)."
            chronicle.scene(row,"lesson",side(teacher),line,teacher["id"],partner=pupil["id"])
            return
