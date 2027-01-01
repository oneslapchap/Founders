import json
from pathlib import Path
import tempfile
import unittest

import campaign
import island
import report
from showcase import showcase


class WarCouncil(unittest.TestCase):
    def setUp(self):
        self.w = island.new_world(count=6,lineup="smol")
        self.w.update(campaign=True,day=5)

    def fight(self, red, blue):
        decisions = []
        for a in self.w["agents"]:
            req = island.request(self.w,a)
            reply = {k:v["enum"][0] for k,v in island.schema(req)["properties"].items()}
            reply["action"] = "farm"
            if "family" in reply:
                reply["family"] = "no"
            if "formation" in reply:
                reply["formation"] = (red,blue)[a["team"]]
            decisions.append(dict(request=req,raw=json.dumps(reply),agent=a["id"],action="farm",ms=1))
        return island.resolve(self.w,decisions)

    def test_counters_and_consequences(self):
        for attack, defense in campaign.COUNTER.items():
            w=self.fight(attack, defense)
            battle=w["log"][-1]["battle"]
            self.assertEqual(battle["winner"],0)
            self.assertEqual(w["land"]["fields"],0)
            self.assertEqual(w["camps"][0]["army"]["wins"],1)
            self.assertEqual(w["agents"][1]["hp"],2)
            self.assertIn("battle",w["agents"][0]["memory"][-1])
            self.assertEqual(self.w["agents"][1]["hp"],4)

    def test_peace_treaty_and_draw(self):
        self.assertNotIn("battle",self.fight("peace","peace")["log"][-1])
        w=self.fight("line","line")
        self.assertIsNone(w["log"][-1]["battle"]["winner"])
        self.assertTrue(all(a["hp"]==3 for a in w["agents"]))
        self.w["treaties"]["0-1"]=dict(until=6,kind="truce")
        self.assertIsNone(campaign.muster(self.w))
        self.assertNotIn("battle",self.fight("line","wedge")["log"][-1])

    def test_children_and_unsupplied_adults_stay_home(self):
        self.w["agents"][0]["age"]=8
        self.w["agents"][1]["food"]=1
        self.assertEqual(campaign.muster(self.w)["units"],[[3,5],[4,6]])
        self.w["agents"][2]["hp"]=0
        self.assertIsNone(campaign.muster(self.w))

    def test_public_dialogue_and_compatibility(self):
        a=self.w["agents"][0]
        req=island.request(self.w,a)
        reply={k:v["enum"][0] for k,v in island.schema(req)["properties"].items()}
        self.assertTrue(island.valid_reply(req,reply))
        reply["say"]="outside the available lines"
        self.assertFalse(island.valid_reply(req,reply))
        self.w["lineup"]="codex"
        self.assertTrue(island.valid_reply(island.request(self.w,a),reply))
        del self.w["campaign"]
        old=island.request(self.w,a)
        self.assertNotIn("say",island.schema(old)["properties"])
        self.assertNotIn("front",old)

    def test_offline_showcase(self):
        w=showcase()
        self.assertGreater(report.stats(w)["Army battles"],0)
        with tempfile.TemporaryDirectory() as tmp:
            report.render(w,Path(tmp))
            html=(Path(tmp)/"replay.html").read_text(encoding="utf-8")
            self.assertIn("window.createWorld",html)
            self.assertNotIn('<script src=',html)
            self.assertIn('id="battle"',html)
