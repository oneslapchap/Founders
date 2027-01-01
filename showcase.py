"""Generate an offline, scripted demonstration of the 3D spectator controls."""
import argparse
import json
from pathlib import Path
import webbrowser

from island import new_world, request, resolve, schema
from report import render


def showcase(years=55):
    world = new_world(lineup="demo")
    world["campaign"] = True
    for year in range(1, years+1):
        decisions = []
        for agent in world["agents"]:
            if not agent["alive"]:
                continue
            req = request(world, agent)
            jobs = ("build","farm")
            if year % 4 == 0:
                jobs = ("school","clinic","bakery","workshop","townhouse","house","chop")
            elif year % 3 == 0:
                jobs = ("chop",)
            priority = ("ask", *jobs, "farm", "rest")
            action = next(job for job in priority if job in req["choices"])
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
