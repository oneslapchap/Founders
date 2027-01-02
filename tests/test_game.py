import io,json,unittest,sys,contextlib,tempfile
from pathlib import Path
from unittest.mock import patch
from argparse import Namespace
import run,report
from island import new_world,request,resolve

def pick(w,fn,yes=(),candidate=0):
    ds=[]
    for a in w["agents"]:
        if not a["alive"]: continue
        r=request(w,a)
        act=fn(r)
        reply=dict(action=act)
        if r["partner"]:reply["family"]="yes" if a["id"] in yes else "no"
        if r.get("ballot"):reply["chief"]=r["ballot"][candidate]
        ds.append(dict(request=r,action=act,raw=json.dumps(reply),agent=a["id"],
                       ms=1,in_tokens=1,out_tokens=1,model=a["model"]))
    return resolve(w,ds)

class Game(unittest.TestCase):
    def test_monthly_birth_and_individual_birthdays(self):
        w=new_world(2)
        w["calendar"]="month"
        for tick in range(1,28):
            w=pick(w,lambda r:"ask" if "ask" in r["choices"] else "farm",(1,2) if tick==4 else ())
            self.assertEqual(w["agents"][0]["age"],20+tick//12)
            if 4<=tick<15:
                self.assertEqual(w["pending"][0]["due"],16)
                self.assertEqual(len(w["agents"]),2)
            elif tick>=15:
                child=w["agents"][2]
                self.assertEqual(child["born"],16)
                self.assertEqual(child["age"],(tick-15)//12)
        self.assertIn("Year 2 · Apr",w["agents"][2]["memory"][0])
        self.assertEqual(len(report.validated_frames(w)),28)

    def test_monthly_well_cycle_and_age_limits(self):
        w=new_world(2)
        w["calendar"]="month"
        w["agents"][0]["lifespan"]=21
        for tick in range(1,121):
            w=pick(w,lambda r:"build" if "build" in r["choices"] else "farm")
            self.assertEqual(w["agents"][0]["alive"],tick<12)
            self.assertEqual(w["dry"],36<=tick<108)
            if 3<=tick<120:
                self.assertEqual(w["well"],1)
        self.assertEqual(w["work"],0)
        self.assertEqual(w["agents"][1]["age"],30)

    def test_equal(self):
        a,b=new_world(2),new_world(2,lineup="cloud")
        for i in range(2):
            l,r=[request(w,w["agents"][i]) for w in (a,b)]
            self.assertNotEqual(l.pop("model"),r.pop("model"))
            self.assertEqual(l,r)
    def test_smol_recall_is_personal_and_bounded(self):
        w = new_world(2)
        w["calendar"] = "month"
        a, b = w["agents"]
        b["memory"] = ["Year 1 · Jan private123"]
        a["memory"] = ["Year 1 · Jan grew 2, Bea gave you 1, ate",
                       "Year 1 · Feb child due Year 2 · Feb, ate",
                       "Year 1 · Mar went hungry",
                       "Year 1 · Apr grew 3, ate",
                       "Year 1 · May Finn attacked for 2, ate"]
        a["memory"] += [f"recent-{n}" for n in range(4)]
        prompt = request(w,a)["messages"][1]["content"]
        for fact in ("Bea gave you 1", "child due Year 2", "went hungry", "recent-0", "recent-3"):
            self.assertIn(fact, prompt)
        for fact in ("private123", "grew 3", "Finn attacked"):
            self.assertNotIn(fact, prompt)
        legacy = request(w,a,recall=0)
        self.assertNotIn("recall",legacy)
        self.assertNotIn("recent-1",legacy["messages"][1]["content"])

    def test_partial_smol_month_keeps_original_memory_rules(self):
        w = new_world(2)
        w["calendar"] = "month"
        def reply(req):
            return dict(agent=req["agent"], model=req["model"],
                        raw=json.dumps(dict(action="farm",family="no")), ms=1)
        with tempfile.TemporaryDirectory() as tmp, patch("run.Engine") as engine:
            folder = Path(tmp)
            engine.return_value.decide.side_effect = reply
            req = request(w,w["agents"][1],recall=0)
            run.store_decision(req,reply(req),folder/"d001-a02.json")
            old = run.parallel_turn(w,folder,0,2,1)
            self.assertTrue(all("recall" not in d["request"] for d in old))
            w = resolve(w,old)
            new = run.parallel_turn(w,folder,0,2,1)
            self.assertTrue(all(d["request"]["recall"] == 1 for d in new))
            report.validated_frames(resolve(w,new))

    def test_private(self):
        w=new_world(2)
        w["agents"][1]["memory"]=["private123"]
        self.assertNotIn("private123",str(request(w,w["agents"][0])))
    def test_missing(self):
        with self.assertRaises(ValueError): resolve(new_world(2),[])
    def test_invalid(self):
        with self.assertRaises(ValueError): pick(new_world(2),lambda r:"fly")
    def test_hunger(self):
        w=new_world(2)
        for a in w["agents"]: a["food"]=0
        w=pick(w,lambda r:"build")
        for a in w["agents"]: a["hp"]=0
        w=pick(w,lambda r:"rest")
        self.assertTrue(w["over"])
    def test_chopping_families_survive_multiple_generations(self):
        w=new_world(2,seed=45)
        def prefer_chop(r):
            return next(action for action in ("wait","chop","farm") if action in r["choices"])
        for year in range(1,61):
            w=pick(w,prefer_chop,range(1,101))
            if year == 8:
                self.assertEqual(w["log"][-1]["population"],5)
                self.assertTrue(any(d["action"]=="farm" for row in w["log"] for d in row["decisions"]))
        self.assertGreaterEqual(max(a["generation"] for a in w["agents"] if a["alive"]),4)

    def test_old_annual_drought_rules(self):
        w=new_world(2)
        del w["family_food"]
        for _ in range(6):
            w=pick(w,lambda r:"chop")
        w=pick(w,lambda r:"farm")
        self.assertEqual(w["log"][-1]["decisions"][0]["harvest"],0)
        with tempfile.TemporaryDirectory() as tmp:
            report.render(w,Path(tmp))

    def test_raid(self):
        w=new_world(20)
        w["day"]=10
        w=pick(w,lambda r:"raid" if "raid" in r["choices"] else "farm")
        self.assertEqual(w["log"][0]["wars"],2)
        self.assertGreater(report.stats(w)["Meals raided"],0)
    def test_family(self):
        w=new_world(2)
        self.assertFalse(pick(w,lambda r:"farm",[1])["pending"])
        w=pick(w,lambda r:"farm",[1,2])
        child=w["agents"][-1]
        self.assertEqual((child["born"],child["parents"],child["generation"]),(2,[1,2],2))
        self.assertCountEqual(request(w,child)["choices"],["wait","ask"])
        for _ in range(18):
            w=pick(w,lambda r:next(v for v in ("ask","build","farm") if v in r["choices"]))
        self.assertEqual(w["agents"][-1]["age"],18)
        self.assertTrue(w["agents"][-1]["alive"])
        self.assertIn("farm",request(w,w["agents"][-1])["choices"])
    def test_age(self):
        w=new_world(2)
        self.assertEqual(w["agents"][0]["age"],20)
        while not w["over"]:
            w=pick(w,lambda r:"build" if "build" in r["choices"] else "farm")
        for a in w["agents"]:
            self.assertTrue(72<=a["age"]<=88)
            self.assertEqual(a["age"],a["lifespan"])
        self.assertTrue(w["over"])
        self.assertEqual(w["done"],max(a["lifespan"] for a in w["agents"])-20)
    def test_cap(self):
        w=new_world(100)
        self.assertIsNone(request(w,w["agents"][0])["partner"])
    def test_day100(self):
        w=new_world(2)
        w["day"]=100
        w=pick(w,lambda r:"farm",[1,2])
        self.assertFalse(w["over"])
        self.assertEqual(w["agents"][2]["born"],101)
        self.assertIn("Year 101",request(w,w["agents"][0])["messages"][1]["content"])
    def test_cloud(self):
        req=request(new_world(2,lineup="cloud"),new_world(2,lineup="cloud")["agents"][0])
        resp=dict(id="id",model="gpt-6-luna",choices=[dict(finish_reason="stop",
                message=dict(content='{"action":"farm","family":"yes"}'))],usage=dict(prompt_tokens=20,completion_tokens=6))
        with patch("run.urllib.request.urlopen",return_value=io.BytesIO(json.dumps(resp).encode())) as post:
            d=run.cloud(req,"fake")
            payload=json.loads(post.call_args.args[0].data)
            self.assertFalse(payload["store"])
            self.assertEqual(payload["messages"],req["messages"])
            self.assertNotIn("fake",str(d))
            self.assertEqual(d["out_tokens"],6)
    @staticmethod
    def cloud_answer(req,key):
        import island
        fields=island.schema(req)["properties"]
        reply={k:v["enum"][0] for k,v in fields.items()}
        if "farm" in req["choices"]:
            reply["action"]="farm"
        return dict(agent=req["agent"],model=req["model"],raw=json.dumps(reply),ms=2,in_tokens=1,out_tokens=1)

    def test_resume(self):
        fake=self.cloud_answer
        o=Namespace(seed=42,mode="cloud",until=1,max_calls=1,paid=False)
        with tempfile.TemporaryDirectory() as tmp,patch.object(run,"ROOT",Path(tmp)),patch.dict("os.environ",OPENAI_API_KEY="fake"),patch.object(run,"cloud",side_effect=fake) as post,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError): run.run(o)
            self.assertEqual(post.call_count,0)
            o.paid=True
            with self.assertRaises(ValueError):run.run(o)
            self.assertEqual(post.call_count,1)
            o.max_calls=72
            self.assertEqual(run.run(o)["done"],12)
            self.assertEqual(post.call_count,72)
    def test_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)
            for mode in ("qwen","cloud"):
                (f/mode).mkdir()
                w=new_world(2,lineup=mode)
                run.save(f/mode/"world.json",w)
            with self.assertRaises(ValueError): report.compare(f)
            for mode in ("qwen","cloud"):
                w=new_world(2,lineup=mode)
                for a in w["agents"]:a["food"]=0
                w=pick(w,lambda r:"build")
                run.save(f/mode/"world.json",w)
            report.compare(f)
            page = (f/"comparison.html").read_text(encoding="utf-8")
            self.assertIn("Draw",page)
            self.assertIn("Qwen3 0.6B",page)
            self.assertIn('href="qwen/replay.html"',page)
            (f/"smol").mkdir()
            w=pick(new_world(2,lineup="smol"),lambda r:"build")
            run.save(f/"smol"/"world.json",w)
            report.compare(f)
            page=(f/"comparison.html").read_text(encoding="utf-8")
            self.assertIn("SmolLM 135M",page)
            self.assertIn('href="smol/replay.html"',page)

    def test_large_cloud_growth_and_privacy(self):
        w = new_world(100, lineup="cloud-large")
        w["agents"][0]["memory"] = ["old", "day-two"] + ["recent"] * 6
        w["agents"][1]["memory"] = ["private123"]
        prompt = request(w,w["agents"][0])["messages"][1]["content"]
        self.assertIn("day-two",prompt)
        self.assertIn("100 alive",prompt)
        self.assertNotIn("private123",prompt)
        w = pick(w,lambda r:"farm",range(1,101))
        self.assertEqual(len(w["agents"]),150)
        self.assertEqual({a["model"] for a in w["agents"]},{"gpt-6-luna"})

    def test_large_cloud_resume(self):
        fake=self.cloud_answer
        o = Namespace(seed=42, mode="cloud-large", until=1, max_calls=1, paid=False)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run,"ROOT",Path(tmp)), \
                patch.dict("os.environ",OPENAI_API_KEY="fake"), patch.object(run,"Engine") as local, \
                patch.object(run,"cloud",side_effect=fake) as post, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                run.run(o)
            post.assert_not_called()
            o.paid = True
            with self.assertRaisesRegex(ValueError,"cap reached"):
                run.run(o)
            o.max_calls = 72
            w = run.run(o)
            self.assertEqual(w["initial"],6)
            self.assertEqual(post.call_count,72)
            local.assert_not_called()
            folder = Path(tmp)/"runs"/"42"
            self.assertFalse((folder/"cloud").exists())
            report.render(w,folder/"cloud-large")

    def test_absolute_targets_cross_and_resume_past_100(self):
        w = new_world(2,lineup="demo")
        for day in range(1,100):
            votes = range(1,100) if day in (21,31,51,61) else ()
            w = pick(w, lambda r: next(action for action in ("ask","build","farm") if action in r["choices"]), votes)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run,"ROOT",Path(tmp)), \
                contextlib.redirect_stdout(io.StringIO()):
            folder = Path(tmp)/"runs"/"42"/"demo"
            folder.mkdir(parents=True)
            run.save(folder/"world.json",w)
            o = Namespace(seed=42, mode="demo", until=100)
            self.assertEqual(run.run(o)["done"],100)
            o.until = 103
            after = run.run(o)
            self.assertEqual(after["done"],103)
            self.assertEqual(after["log"][100]["work"],0)
            report.render(after, folder)
            self.assertTrue((folder/"replay.html").is_file())
            run.save(folder/"world.json",w)
            self.assertEqual(run.run(o),after)

    def test_legacy_replay(self):
        w = new_world(fast_growth=False)
        for _ in range(3):
            w = pick(w, lambda r:"farm", [1,2])
        self.assertEqual(w["agents"][-1]["born"],4)
        with tempfile.TemporaryDirectory() as tmp:
            report.render(w,Path(tmp))

    def test_logging_cabin_and_regrowth(self):
        w = new_world(2)
        for _ in range(2):
            w = pick(w,lambda r:"chop")
        self.assertEqual(w["camps"][0]["wood"],4)
        self.assertEqual(w["camps"][0]["trees"][:2],[5,6])
        w = pick(w,lambda r:"cabin",[1,2])
        self.assertEqual(w["camps"][0]["wood"],0)
        w = pick(w,lambda r:"wait" if "wait" in r["choices"] else "farm")
        self.assertEqual(w["day"],5)
        self.assertEqual(len(w["agents"]),3)
        w["agents"][-1]["food"]=0
        w=pick(w,lambda r:"wait" if "wait" in r["choices"] else "chop")
        self.assertEqual(w["camps"][0]["trees"][0],9)
        self.assertTrue(w["log"][-1]["decisions"][-1]["ate"])
        self.assertEqual(w["log"][-1]["decisions"][-1]["outcome"],"fed by garden cabin")

    def test_defenses_and_recovery(self):
        w = pick(new_world(2),lambda r:"attack" if r["agent"]==1 else "guard")
        self.assertEqual(w["agents"][1]["hp"],4)
        for _ in range(2):
            w = pick(w,lambda r:"chop")
        w = pick(w,lambda r:"attack" if r["agent"]==1 else "post")
        self.assertEqual(w["agents"][1]["hp"],2)
        w = pick(w,lambda r:"attack" if r["agent"]==1 else "farm")
        self.assertEqual(w["agents"][1]["hp"],1)
        w = pick(w,lambda r:"attack" if r["agent"]==1 else "farm")
        self.assertEqual(request(w,w["agents"][1])["choices"],["rest"])
        self.assertNotIn("attack", request(w,w["agents"][0])["choices"])
        w = pick(w,lambda r:"farm" if r["agent"]==1 else "rest")
        self.assertEqual(w["agents"][1]["hp"],4)

    def test_simultaneous_fight(self):
        w = new_world(2)
        for _ in range(2):
            w = pick(w,lambda r:"attack")
        self.assertEqual([a["hp"] for a in w["agents"]],[0,0])
        self.assertEqual([a["food"] for a in w["agents"]],[7,7])
        w = pick(w,lambda r:"rest")
        self.assertTrue(all(a["alive"] for a in w["agents"]))

    def test_shared_wood_cannot_be_spent_twice(self):
        w=new_world(4)
        w=pick(w,lambda r:"chop")
        w=pick(w,lambda r:"cabin")
        self.assertEqual([(camp["cabins"],camp["wood"]) for camp in w["camps"]],[(1,0),(1,0)])

class Settlements(unittest.TestCase):
    def play(self,w,*moves):
        return pick(w,lambda r:moves[r["agent"]-1])

    def test_training_and_territory(self):
        w=self.play(new_world(2),"claim","farm")
        self.assertEqual(w["land"]["fields"],0)
        w=self.play(w,"claim","claim")
        self.assertIsNone(w["land"]["forest"])
        w=self.play(w,"farm","farm")
        self.assertEqual(w["log"][-1]["decisions"][0]["harvest"],3)
        w.update(work=w["needed"],well=1)
        for _ in range(3):
            w=self.play(w,"farm","farm")
        self.assertEqual(w["log"][-1]["decisions"][0]["harvest"],4)

    def test_trade_and_expiry(self):
        w=self.play(new_world(2),"chop","farm")
        w=self.play(w,"offer","farm")
        self.assertEqual(w["camps"][0]["wood"],0)
        traded=self.play(w,"farm","trade")
        self.assertEqual(traded["camps"][1]["wood"],2)
        self.assertEqual(traded["agents"][0]["food"],10)
        self.assertEqual(report.stats(traded)["Trades completed"],1)
        for _ in range(3):
            w=self.play(w,"farm","farm")
        self.assertEqual(w["camps"][0]["wood"],2)
        self.assertIsNone(w["camps"][0]["offer"])

    def test_diplomacy_and_bridge(self):
        w=self.play(new_world(2),"truce","truce")
        for verb in ("attack","steal"):
            self.assertNotIn(verb,request(w,w["agents"][0])["choices"])
        w=self.play(w,"chop","chop")
        w=self.play(w,"alliance","alliance")
        w=self.play(w,"bridge","bridge")
        self.assertEqual(w["bridges"],[[0,1]])
        self.assertEqual([c["wood"] for c in w["camps"]],[0,0])
        w=self.play(w,"farm","farm")
        self.assertEqual(w["log"][-1]["decisions"][0]["harvest"],3)
        for _ in range(8):
            w=self.play(w,"farm","farm")
        self.assertIn("attack",request(w,w["agents"][0])["choices"])

    def test_seasons_and_research(self):
        w=new_world(2)
        w["camps"][0]["wood"]=6
        for _ in range(3):
            w=self.play(w,"research","build")
        self.assertEqual(w["camps"][0]["tech"],["axes","irrigation","masonry"])
        w["day"]=14
        w=self.play(w,"farm","farm")
        self.assertEqual([d["harvest"] for d in w["log"][-1]["decisions"]],[3,1])
        w["day"]=24
        w=self.play(w,"chop","chop")
        self.assertEqual([d["timber"] for d in w["log"][-1]["decisions"]],[2,1])
        w["day"]=34
        w=self.play(w,"farm","attack")
        self.assertEqual(w["agents"][0]["hp"],3)
        self.assertIn("Frost",w["log"][-1]["decisions"][0]["request"]["messages"][1]["content"])

    def test_granary_and_milk(self):
        w=new_world(3)
        w["camps"][0]["wood"]=5
        w["agents"][2]["food"]=0
        w=self.play(w,"granary","farm","chop")
        self.assertEqual(w["camps"][0]["grain"],3)
        self.assertEqual(w["agents"][2]["missed"],0)
        w=self.play(w,"tame","farm","chop")
        w=self.play(w,"farm","farm","chop")
        w=self.play(w,"tame","farm","chop")
        self.assertEqual(w["camps"][0]["herd"],2)
        w["day"]=5
        w=self.play(w,"farm","farm","farm")
        self.assertEqual(w["camps"][0]["herd"],3)
        self.assertEqual(w["agents"][2]["missed"],0)

    def test_ballot_priority_and_splinter(self):
        w=new_world(3)
        w.update(day=5,work=w["needed"],well=1)
        w["agents"][2]["skills"]={"build":2}
        w=pick(w,lambda r:"farm",candidate=1)
        self.assertEqual(w["camps"][0]["chief"],3)
        w=self.play(w,"farm","farm","farm")
        self.assertEqual(w["log"][-1]["decisions"][0]["harvest"],3)
        w["agents"][2]["unhappy"]=2
        w=self.play(w,"farm","farm","settle")
        self.assertEqual(w["camps"][2]["chief"],3)
        self.assertEqual(w["camps"][0]["chief"],1)
        w["agents"][2]["food"]=2
        w=self.play(w,"farm","farm","migrate")
        self.assertEqual(w["agents"][2]["team"],0)
        self.assertIsNone(w["camps"][2]["chief"])

    def test_city_construction(self):
        import city
        w=new_world(2)
        w["camps"][0]["wood"]=80
        for a in w["agents"]:a["food"]=50
        plan=["house","workshop","clinic","school","bakery","townhouse"]+["house"]*14
        for verb in plan:
            w=self.play(w,verb,"farm")
        camp=w["camps"][0]
        self.assertEqual(camp["buildings"],plan)
        self.assertEqual(city.rank(plan[:4]),"village")
        self.assertEqual(city.rank(plan[:5]),"town")
        self.assertEqual(city.rank(plan),"city")
        self.assertEqual(city.housing(camp),51)
        self.assertNotIn("house",request(w,w["agents"][0])["choices"])
        w["agents"][0].update(hp=1,food=0)
        w=self.play(w,"chop","farm")
        self.assertEqual(w["agents"][0]["hp"],3)
        self.assertEqual(w["agents"][0]["skills"]["chop"],2)
        self.assertEqual(w["log"][-1]["decisions"][0]["timber"],3)
        self.assertTrue(w["log"][-1]["decisions"][0]["ate"])
        w["agents"][0]["food"]=0
        w=self.play(w,"chop","farm")
        self.assertIn("Pip ate at the bakery.",w["log"][-1]["events"])

    def test_shared_city_lot(self):
        w=new_world(3)
        w["camps"][0].update(wood=10,buildings=["house"])
        w=self.play(w,"school","farm","school")
        self.assertEqual(w["camps"][0]["buildings"],["house","school"])
        self.assertEqual(w["camps"][0]["wood"],5)

    def test_local_model_selection(self):
        for mode,tag in (("smol","smollm:135m"),("qwen","qwen3:0.6b"),("qwen32","hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M"),("qwen8","qwen3:8b"),("qwen4","qwen3:4b"),("qwen14","qwen3:14b")):
            w=pick(new_world(2,lineup=mode),lambda r:"farm",[1,2])
            self.assertEqual([a["model"] for a in w["agents"]],[tag]*3)

    def test_old_14b_recording(self):
        w=new_world(annual=False)
        for a in w["agents"]:a["model"]="qwen3:14b"
        for _ in range(2):
            w=pick(w,lambda r:"farm",[1,2])
        self.assertEqual(w["agents"][-1]["model"],"qwen3:14b")
        self.assertEqual(w["agents"][-1]["born"],3)
        with tempfile.TemporaryDirectory() as tmp:
            report.render(w,Path(tmp))
