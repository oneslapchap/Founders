"""Cross-year regression cases for the director's public history."""
import json
from pathlib import Path
import tempfile
import unittest

import chronicle
import island
import report
import travel
from showcase import showcase


def village():
    w=island.new_world(count=6,lineup="smol")
    chronicle.begin(w)
    w["campaign"]=True
    for camp in w["camps"]:
        camp["wood"]=20
    return w


def play(w,orders=None,civic=0):
    decisions=[]
    for a in w["agents"]:
        if not a["alive"]:
            continue
        r=island.request(w,a,civic=civic)
        act=(orders or {}).get(a["id"],"farm")
        reply={k:v["enum"][0] for k,v in island.schema(r)["properties"].items()}
        reply["action"]=act
        if "family" in reply:
            reply["family"]="no"
        decisions.append(dict(request=r,agent=a["id"],action=act,raw=json.dumps(reply),ms=1,in_tokens=0,out_tokens=0))
    return island.resolve(w,decisions)


class History(unittest.TestCase):
    def test_three_factions_and_capacity(self):
        w=island.new_world()
        self.assertEqual([a["team"] for a in w["agents"]], [0,1,2,0,1,2])
        self.assertEqual([c["chief"] for c in w["camps"]], [1,2,3])
        self.assertEqual(island.initial_world(w),w)
        w.update(calendar="month",day=3600)
        self.assertEqual(island.capacity(w),309)
        w["day"]=12000
        self.assertEqual(island.capacity(w),340)
        w["day"]=12
        w["pending"]=[dict(parents=[1,4],due=13)]
        island.welcome_settlers(w,dict(events=[]))
        self.assertEqual(len(w["agents"]),7)
        self.assertTrue(w["agents"][-1]["settler"])

    def test_casualties_and_atomic_cooldown(self):
        w=island.new_world(60)
        w["day"]=60
        for a in w["agents"]:
            a["memory"]=["ate"]
        def battle():
            row=dict(events=[],decisions=[dict(agent=a["id"]) for a in w["agents"]],
                     battle=dict(teams=[0,1],formations=["line","wedge"],winner=0,
                                 site="ford",units=[[],list(range(2,61,2))]))
            chronicle.casualties(w,row)
            return row
        w["camps"][0].update(era=3,airport=True)
        self.assertEqual(battle()["scenes"][0]["kind"],"casualties")
        self.assertNotIn("scenes",battle())
        w["camps"][0].update(era=4,airport=False)
        self.assertNotIn("scenes",battle())
        w["camps"][0]["airport"]=True
        row=battle()
        strike=row["scenes"][0]
        self.assertEqual(strike["kind"],"atomic")
        self.assertEqual(len(strike["lost"]),2)
        for i in strike["lost"]:
            self.assertFalse(row["decisions"][i-1]["alive"])
            self.assertEqual(w["agents"][i-1]["cause"],"atomic")
        self.assertEqual(w["next_atomic"],100)
        self.assertNotIn("scenes",battle())

    def test_population_support_respects_no_votes_and_expires(self):
        w=island.new_world(2)
        w.update(calendar="month",campaign=True)
        chronicle.begin(w)
        travel.begin(w)
        w["day"]=60
        w=play(w,civic=4)
        self.assertEqual(w["pending"],[])
        self.assertEqual([a["age"] for a in w["agents"] if a.get("settler")],[20,20])
        self.assertEqual(report.stats(w)["Births"],0)
        self.assertTrue(all(len(a["memory"])==a["calls"] for a in w["agents"]))
        w["day"]=3601
        for a in w["agents"]:
            a["age"]=a["lifespan"]
        self.assertTrue(play(w,civic=4)["over"])

    def test_contests_and_councils_use_recorded_rules(self):
        w=village()
        w["calendar"]="month"
        travel.begin(w)
        w["day"]=6
        self.assertNotIn("front",island.request(w,w["agents"][0],civic=3))
        self.assertIn("front",island.request(w,w["agents"][0],civic=4))
        w["day"]=8
        result=play(w,civic=4)
        contest,=[s for s in result["log"][-1]["scenes"] if s["kind"]=="games"]
        self.assertNotEqual(contest["actor"],contest["partner"])
        self.assertEqual(result["camps"][contest["team"]]["cups"],1)
        self.assertFalse(any(c.get("cups") for c in play(w,civic=3)["camps"]))

    def test_monthly_social_rules(self):
        w=village()
        w["calendar"]="month"
        travel.begin(w)
        agents=w["agents"]
        targets=[island.request(w,a,civic=3)["target"] for a in agents]
        self.assertEqual(len(set(targets)),len(agents))
        w["day"]=6
        self.assertNotIn("raid",island.request(w,agents[0],civic=2)["choices"])
        self.assertIn("raid",island.request(w,agents[0],civic=3)["choices"])
        agents[0]["skills"]["farm"]=3
        agents[2]["age"]=15
        w=play(w,{3:"wait"},civic=3)
        self.assertEqual(w["agents"][2]["skills"]["farm"],1)
        self.assertIn("learned farming from Pip",w["agents"][2]["memory"][-1])
        self.assertEqual(sum(s["kind"]=="lesson" for s in w["log"][-1]["scenes"]),1)

    def test_showcase_has_all_systems(self):
        w=showcase()
        scenes=[
            s for r in w["log"] for s in r.get("scenes",[])]
        kinds={s["kind"] for s in scenes}
        self.assertFalse({"atomic","casualties","revolution","dynasty","temple","festival","era","eruption","tsunami",
                          "hunt","trial","escape","siege","rebuild","birth"}-kinds)
        self.assertEqual({s["colony"] for s in scenes if s["kind"]=="voyage"},{True,False})
        self.assertTrue(any(r.get("battle",{}).get("siege",{}).get("captured") for r in w["log"]))
        self.assertTrue(any(c["era"]==4 for c in w["camps"]))
        self.assertFalse({"station","rail","airport","train","flight","crossing","road","stable","garage","friends"}-kinds)
        for row in w["log"]:
            self.assertEqual(len(row["forecast"]),4)
            self.assertEqual(row["forecast"],travel.forecast(w["seed"],row["day"]))

    def test_routes_need_two_connected_towns(self):
        w=village()
        travel.begin(w)
        a,b=w["camps"]
        self.assertNotIn("station",island.request(w,w["agents"][0])["choices"])
        a.update(era=3,rail=True,station=True)
        self.assertNotIn("airport",island.request(w,w["agents"][0])["choices"])
        b.update(era=4,station=True,airport=True)
        row={"events":[]}
        travel.service(w,row)
        self.assertNotIn("departures",row)
        b.update(rail=True)
        a.update(era=4,airport=True)
        travel.service(w,row)
        self.assertEqual(row["departures"],{"train":[0,1],"flight":[0,1]})
        self.assertEqual(b["wood"],22)

    def test_roads_and_bridges(self):
        w=village()
        travel.begin(w)
        w=play(w,{1:"road",3:"road",5:"crossing"})
        c=w["camps"][0]
        self.assertEqual(c["roads"],1)
        self.assertEqual(travel.bonus(c,"build"),2)
        self.assertFalse(travel.route(c,"farm"))
        w=play(w,{1:"road",3:"stable"})
        self.assertEqual(travel.bonus(w["camps"][0],"farm"),1)

    def test_betrayal_and_forgiveness(self):
        w=island.new_world(2)
        chronicle.begin(w)
        travel.begin(w)
        w=play(w,{1:"befriend"})
        self.assertEqual(w["agents"][1]["friends"],[1])
        w=play(w,{1:"steal"})
        self.assertEqual(w["agents"][1]["friends"],[])
        self.assertEqual(w["agents"][1]["grudges"],[1])
        w=play(w,{2:"forgive"})
        self.assertFalse(w["agents"][1]["grudges"])

    def test_expedition_requires_two_years_and_produces_supplies(self):
        w=play(village(),{1:"voyage",3:"voyage"})
        self.assertTrue(w["camps"][0]["explored"])
        self.assertFalse(w["camps"][0]["colony"])
        self.assertEqual(w["camps"][0]["wood"],17)
        w=play(w,{1:"voyage"})
        self.assertNotIn("voyage",island.request(w,w["agents"][0])["choices"])
        w=play(play(w))
        self.assertEqual(w["camps"][0]["wood"],16)

    def test_crime_and_release(self):
        w=play(village(),{1:"steal"})
        self.assertEqual(w["agents"][0]["jail"],2)
        self.assertEqual(set(island.request(w,w["agents"][0])["choices"]),{"serve","escape"})
        w=play(play(w,{1:"serve"}),{1:"serve"})
        self.assertEqual(w["agents"][0]["jail"],0)
        self.assertIn("farm",island.request(w,w["agents"][0])["choices"])

    def test_wolves_and_festival(self):
        w=village()
        w["camps"][0].update(wolves=1,unrest=4)
        w=play(w,{1:"hunt",3:"temple"})
        self.assertEqual(w["camps"][0]["wolves"],0)
        self.assertTrue(w["camps"][0]["faith"])
        w=play(w,{3:"festival"})
        self.assertLess(w["camps"][0]["unrest"],4)
        self.assertNotIn("festival",island.request(w,w["agents"][2])["choices"])

    def test_siege_damage_and_occupation(self):
        w=village()
        a,b=w["camps"]
        a.update(tower=True,catapult=True)
        b.update(wall=3)
        battle={"teams":[0,1],"formations":["wedge","flank"]}
        chronicle.siege(w,battle,[8,4])
        self.assertEqual(b["wall"],1)
        self.assertFalse(a["catapult"] or a["tower"])
        self.assertEqual(b["occupation"]["owner"],0)
        self.assertEqual(play(w)["camps"][0]["wood"],21)

    def test_old_campaign_still_renders_without_new_orders(self):
        w=island.new_world(2)
        w["campaign"]=True
        w=play(w)
        self.assertNotIn("chronicle",w)
        self.assertNotIn("invent",island.request(w,w["agents"][0])["choices"])
        with tempfile.TemporaryDirectory() as tmp:
            report.render(w,Path(tmp))
            html=(Path(tmp)/"replay.html").read_text(encoding="utf-8")
            self.assertIn('id="thought"',html)
            self.assertIn("window.createStory",html)
