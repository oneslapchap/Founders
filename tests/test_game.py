import io,json,unittest,sys,contextlib,tempfile
from pathlib import Path
from unittest.mock import patch
from argparse import Namespace
import run,report
from island import new_world,request,resolve

def pick(w,fn,yes=()):
    ds=[]
    for a in w["agents"]:
        if not a["alive"]: continue
        r=request(w,a)
        act=fn(r)
        reply=dict(action=act)
        if r["partner"]:reply["family"]="yes" if a["id"] in yes else "no"
        ds.append(dict(request=r,action=act,raw=json.dumps(reply),agent=a["id"],
                       ms=1,in_tokens=1,out_tokens=1,model=a["model"]))
    return resolve(w,ds)

class Game(unittest.TestCase):
    def test_equal(self):
        a,b=new_world(),new_world(lineup="cloud")
        for i in range(2):
            l,r=[request(w,w["agents"][i]) for w in (a,b)]
            self.assertNotEqual(l.pop("model"),r.pop("model"))
            self.assertEqual(l,r)
    def test_private(self):
        w=new_world()
        w["agents"][1]["memory"]=["private123"]
        self.assertNotIn("private123",str(request(w,w["agents"][0])))
    def test_missing(self):
        with self.assertRaises(ValueError): resolve(new_world(),[])
    def test_invalid(self):
        with self.assertRaises(ValueError): pick(new_world(),lambda r:"fly")
    def test_hunger(self):
        w=new_world()
        for a in w["agents"]: a["food"]=0
        for _ in range(2): w=pick(w,lambda r:"build" if "build" in r["choices"] else "give")
        self.assertTrue(w["over"])
    def test_raid(self):
        w=new_world(20)
        w["day"]=10
        w=pick(w,lambda r:"raid" if "raid" in r["choices"] else "farm")
        self.assertEqual(w["log"][0]["wars"],2)
        self.assertGreater(report.stats(w)["Meals raided"],0)
    def test_family(self):
        w=new_world()
        self.assertFalse(pick(w,lambda r:"farm",[1])["pending"])
        w=pick(w,lambda r:"farm",[1,2])
        for _ in range(2): w=pick(w,lambda r:"farm")
        child=w["agents"][-1]
        self.assertEqual((child["born"],child["parents"],child["generation"]),(4,[1,2],2))
        self.assertCountEqual(request(w,child)["choices"],["wait","ask"])
        for _ in range(10): w=pick(w,lambda r:"ask" if "ask" in r["choices"] else "farm")
        self.assertIn("farm",request(w,w["agents"][-1])["choices"])
    def test_age(self):
        w=new_world()
        for _ in range(50): w=pick(w,lambda r:"build" if "build" in r["choices"] else "farm")
        self.assertTrue(w["over"])
        self.assertEqual(w["done"],50)
    def test_cap(self):
        w=new_world(100)
        self.assertIsNone(request(w,w["agents"][0])["partner"])
    def test_day100(self):
        w=new_world()
        w["day"]=100
        self.assertTrue(pick(w,lambda r:"farm")["over"])
    def test_cloud(self):
        req=request(new_world(lineup="cloud"),new_world(lineup="cloud")["agents"][0])
        resp=dict(id="id",model="gpt-6-luna",choices=[dict(finish_reason="stop",
                message=dict(content='{"action":"farm","family":"yes"}'))],usage=dict(prompt_tokens=20,completion_tokens=6))
        with patch("run.urllib.request.urlopen",return_value=io.BytesIO(json.dumps(resp).encode())) as post:
            d=run.cloud(req,"fake")
            payload=json.loads(post.call_args.args[0].data)
            self.assertFalse(payload["store"])
            self.assertEqual(payload["messages"],req["messages"])
            self.assertNotIn("fake",str(d))
            self.assertEqual(d["out_tokens"],6)
    def test_resume(self):
        def fake(r,key):
            return dict(agent=r["agent"],model=r["model"],raw='{"action":"farm","family":"yes"}',ms=2)
        o=Namespace(seed=42,mode="cloud",until=1,max_calls=1,paid=False)
        with tempfile.TemporaryDirectory() as tmp,patch.object(run,"ROOT",Path(tmp)),patch.dict("os.environ",OPENAI_API_KEY="fake"),patch.object(run,"cloud",side_effect=fake) as post,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError): run.run(o)
            self.assertEqual(post.call_count,0)
            o.paid=True
            with self.assertRaises(ValueError):run.run(o)
            self.assertEqual(post.call_count,1)
            o.max_calls=20
            self.assertEqual(run.run(o)["done"],1)
            self.assertEqual(post.call_count,2)
    def test_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)
            for mode in ("qwen","cloud"):
                (f/mode).mkdir()
                w=new_world(lineup=mode)
                run.save(f/mode/"world.json",w)
            with self.assertRaises(ValueError): report.compare(f)
            for mode in ("qwen","cloud"):
                w=new_world(lineup=mode)
                for a in w["agents"]:a["food"]=0
                for _ in range(2):w=pick(w,lambda r:"build")
                run.save(f/mode/"world.json",w)
            report.compare(f)
            page = (f/"comparison.html").read_text(encoding="utf-8")
            self.assertIn("Draw",page)
            self.assertIn("Qwen3 14B",page)
            self.assertIn('href="qwen/replay.html"',page)

    def test_large_cloud_growth_and_privacy(self):
        w = new_world(100, lineup="cloud-large")
        w["agents"][0]["memory"] = ["old", "day-two"] + ["recent"] * 6
        w["agents"][1]["memory"] = ["private123"]
        prompt = request(w,w["agents"][0])["messages"][1]["content"]
        self.assertIn("day-two",prompt)
        self.assertIn("100 alive",prompt)
        self.assertNotIn("private123",prompt)
        for _ in range(3):
            w = pick(w,lambda r:"farm",range(1,101))
        self.assertEqual(len(w["agents"]),150)
        self.assertEqual({a["model"] for a in w["agents"]},{"gpt-6-luna"})

    def test_large_cloud_resume(self):
        def fake(req,key):
            return dict(agent=req["agent"], model=req["model"], raw='{"action":"farm","family":"yes"}',
                        in_tokens=1, out_tokens=1)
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
            o.max_calls = 2
            w = run.run(o)
            self.assertEqual(w["initial"],2)
            self.assertEqual(post.call_count,2)
            local.assert_not_called()
            folder = Path(tmp)/"runs"/"42"
            self.assertFalse((folder/"cloud").exists())
            report.render(w,folder/"cloud-large")

    def test_absolute_targets_cross_and_resume_past_100(self):
        w = new_world(lineup="demo")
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
