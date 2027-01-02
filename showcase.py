"""Generate an offline, scripted demonstration of the 3D spectator controls."""
import argparse
import json
from pathlib import Path
import webbrowser

import chronicle
import travel
from island import new_world, request, resolve, schema
from report import render


def showcase(years=125):
    world = new_world(seed=44,lineup="demo")
    world["campaign"] = True
    chronicle.begin(world)
    travel.begin(world)
    for year in range(1, years+1):
        decisions = []
        assigned=set()
        for agent in world["agents"]:
            if not agent["alive"]:
                continue
            req = request(world, agent)
            jobs = ("build","farm")
            if year % 4 == 0:
                jobs = ("school","clinic","bakery","workshop","townhouse","house","chop")
            elif year % 3 == 0:
                jobs = ("chop",)
            # Give the cast different roles, using the same legal orders as an AI run.
            k=req["team"]
            plan=[]
            if year in (6,13,22,32,41,53):
                plan.append("hunt")
            if year>=18:
                plan+=["rebuild","revolt"]
            if k==0 and year>=24:
                plan+=["voyage","catapult","tower"]
            if k==1 and year>=23:
                plan+=["temple","wall"]
                if year%7==0:
                    plan+=["festival"]
            if year in (39,47,54,60) and agent["id"] in (3,5,7):
                plan.insert(0,"steal")
            if year==29 and agent["id"]==3:
                plan.insert(0,"befriend")
            if year>=46:
                plan[0:0]=["garage","stable","road","crossing"]
            if year>=56:
                plan[0:0]=["airport","rail","station","invent"]
            if year>=62 and year%5==2:
                plan.insert(0,"befriend")
            special=[v for v in plan if (k,v) not in assigned]
            priority = ("ask", "escape", *special, *jobs, "farm", "rest")
            action = next(job for job in priority if job in req["choices"])
            assigned.add((k,action))
            fields = schema(req)["properties"]
            reply = {key:spec["enum"][0] for key,spec in fields.items()}
            reply["action"] = action
            if "formation" in reply:
                reply["formation"] = ("line","wedge","flank")[(year//5+req["team"])%3]
            decisions.append(dict(request=req, action=action, raw=json.dumps(reply),
                                  agent=agent["id"], model="fixture", ms=0, call=year,
                                  pid=None, version="Scripted", in_tokens=0, out_tokens=0))
        world = resolve(world, decisions)
        if world["over"]:
            break
    return world


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-open", action="store_true")
    args=parser.parse_args()
    folder = Path(__file__).resolve().parent/"runs"/"showcase"
    folder.mkdir(exist_ok=True,parents=True)
    render(showcase(),folder)
    if not args.no_open:
        webbrowser.open((folder/"replay.html").as_uri())
