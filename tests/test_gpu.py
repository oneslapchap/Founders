import gzip
import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import island
import overnight
import run
import server


def answer(req):
    return json.dumps({k:v.get("enum",["I can help."])[0]
                       for k,v in island.schema(req)["properties"].items()})


def fake(req,stop):
    return dict(raw=answer(req),agent=req["agent"],model=req["model"],ms=5,
                pid=None,call=1,version="fake",in_tokens=20,out_tokens=10)


class ServerTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.o = SimpleNamespace(seed=42,model=None,until=1,hourly=2,concurrency=4,replay_only=False,archive_only=False)

    def test_wire_and_retry(self):
        w = server.village(42,server.DEFAULT)
        req = island.request(w,w["agents"][0],civic=4)
        self.assertEqual(req["speech"],"original")
        def reply(raw):
            return io.BytesIO(json.dumps(dict(id="test",model=server.DEFAULT,
                choices=[dict(finish_reason="stop",message=dict(content=raw))],
                usage=dict(prompt_tokens=20,completion_tokens=10))).encode())
        stop = Event()
        with patch.object(server.LOCAL,"open",side_effect=[reply("{}"),reply(answer(req))]) as send, \
                patch.object(stop,"wait"):
            d = server.Inference().decide(req,stop)
        call = send.call_args.args[0]
        self.assertEqual(call.full_url,"http://127.0.0.1:8000/v1/chat/completions")
        body = json.loads(call.data)
        self.assertEqual(body["messages"],req["messages"])
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
        self.assertEqual(body["structured_outputs"]["json"],island.schema(req))
        self.assertEqual(d["generation_seed"],req["seed"]+1)

    def test_resume_and_chapters(self):
        w = server.village(42,server.DEFAULT)
        server.archive(self.root,w)
        req = island.request(w,w["agents"][2],civic=4)
        run.store_decision(req,fake(req,None),self.root/"d001-a03.json")
        with patch.object(server.Inference,"decide",side_effect=fake) as decide, \
                patch.object(server,"CHAPTER",6), redirect_stdout(io.StringIO()):
            server.simulate(self.o,self.root)
            self.assertNotIn(req,[c.args[0] for c in decide.call_args_list])
            self.o.replay_only=True
            decide.reset_mock()
            server.simulate(self.o,self.root)
            decide.assert_not_called()
        self.assertFalse(list(self.root.glob("d*.json")))
        with gzip.open(self.root/"000001.json.gz") as f:
            frame,row,_=json.load(f)
        self.assertEqual([d["agent"] for d in row["decisions"]],list(range(1,7)))
        self.assertEqual(row["decisions"][2]["request"],req)
        state=json.loads((self.root/"world.json").read_bytes())
        self.assertEqual(state["log"],[])
        self.assertEqual(state["done"],12)
        self.assertEqual(len(state["agents"][0]["memory"]),7)
        self.assertEqual(len(list((self.root/"watch").glob("year-*.html"))),2)
        self.assertEqual(json.loads((self.root/"progress.json").read_bytes())["remaining_hours"],0)
        self.o.model="Qwen/Qwen3-4B"
        with self.assertRaises(ValueError):
            server.simulate(self.o,self.root)

    def test_defer_replays(self):
        self.o.archive_only = True
        with patch.object(server.Inference,"decide",side_effect=fake), patch.object(server,"CHAPTER",6), redirect_stdout(io.StringIO()):
            server.simulate(self.o,self.root)
        self.assertFalse((self.root/"watch").exists())
        self.assertTrue((self.root/"000012.json.gz").exists())
        server.publish(self.root,12,True)
        self.assertTrue((self.root/"watch/index.html").exists())

    def test_incomplete_download_preserves_checkpoint_and_recovers(self):
        self.o.archive_only = True
        index = self.root/"watch/index.html"
        with patch.object(server.Inference,"decide",side_effect=fake) as decide, \
                patch.object(server,"CHAPTER",6), redirect_stdout(io.StringIO()):
            server.simulate(self.o,self.root)
            checkpoint = (self.root/"world.json").read_bytes()
            self.o.replay_only = True
            decide.reset_mock()
            missing = self.root/"000010.json.gz"
            saved = missing.read_bytes()
            missing.unlink()
            server.simulate(self.o,self.root)
            partial = "year-0001-000009.html"
            self.assertTrue((index.parent/partial).is_file())
            self.assertIn(partial,index.read_text())
            self.assertIn(missing.name,index.read_text())
            self.assertFalse(list(index.parent.glob("*.tmp")))
            missing.write_bytes(saved)
            server.simulate(self.o,self.root)
            self.assertNotIn(missing.name,index.read_text())
            self.assertIn("000012.html",index.read_text())
            self.assertEqual(checkpoint,(self.root/"world.json").read_bytes())
            decide.assert_not_called()

    def test_benchmark_isolated(self):
        with patch.object(server.Inference,"decide",side_effect=fake), redirect_stdout(io.StringIO()):
            server.benchmark(self.o,self.root)
        results=json.loads((self.root/"benchmark-results.json").read_bytes())
        self.assertEqual([s["population"] for s in results["samples"]],[50,100,200,300])
        for sample in results["samples"]:
            self.assertGreater(sample["archive_gb"],0)
            self.assertGreater(sample["replay_gb"],sample["archive_gb"])
        self.assertFalse(list(self.root.rglob("world.json")))

    def test_stop_only_on_explicit_request_even_on_failure(self):
        with patch.object(overnight,"ROOT",self.root), patch.object(overnight.sys,"platform","linux"), \
                patch.object(overnight.signal,"signal"), patch.object(overnight,"stop_pod") as stop, \
                patch.object(overnight,"supervise",side_effect=RuntimeError), \
                patch.dict(overnight.os.environ,RUNPOD_POD_ID="abc",RUNPOD_API_KEY="test"), \
                patch.object(overnight.sys,"argv",["overnight.py","--hourly","1"]),redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                overnight.main()
            stop.assert_not_called()
            overnight.sys.argv.append("--stop-pod")
            with patch.object(overnight,"Path",return_value=self.root.parent):
                with self.assertRaises(RuntimeError):
                    overnight.main()
            stop.assert_called_once_with("abc","test")

    def test_stop_uses_only_stop_action(self):
        with patch.object(overnight.urllib.request,"urlopen") as post,redirect_stdout(io.StringIO()):
            overnight.stop_pod("abc","test")
        req = post.call_args.args[0]
        self.assertEqual(req.full_url,"https://api.runpod.io/v2/pods/abc/action")
        self.assertEqual(json.loads(req.data),{"action":"stop"})

    def test_deadline_stops_both_process_groups_and_keeps_key_private(self):
        from unittest.mock import Mock, call
        o = self.o
        o.hours, o.benchmark, o.model = 16, False, server.DEFAULT
        o.keep_warm = o.stop_pod = False
        o.archive_only = True
        llm, job = Mock(), Mock()
        llm.poll.return_value = job.poll.return_value = None
        job.wait.side_effect = overnight.subprocess.TimeoutExpired("run.py",10)
        (self.root/"runs").mkdir()
        models = io.BytesIO(json.dumps({"data":[{"id":o.model}]}).encode())
        with patch.object(overnight,"ROOT",self.root), patch.object(overnight,"end_group") as end, \
                patch.object(overnight.shutil,"which",return_value="vllm"), \
                patch.object(overnight.LOCAL,"open",side_effect=[
                    overnight.urllib.error.URLError(ConnectionRefusedError()), models]), \
                patch.dict(overnight.os.environ,RUNPOD_API_KEY="test"), \
                patch.object(overnight.subprocess,"Popen",side_effect=[llm,job]) as spawn, \
                redirect_stdout(io.StringIO()):
            overnight.supervise(o)
        self.assertEqual(end.call_args_list,[call(job),call(llm)])
        self.assertLessEqual(job.wait.call_args.kwargs["timeout"],16*3600)
        self.assertIn("--archive-only",spawn.call_args.args[0])
        self.assertEqual(spawn.call_args.kwargs["env"]["PATH"].split(overnight.os.pathsep)[0],
                         str(Path(overnight.sys.executable).parent))
        for process in spawn.call_args_list:
            self.assertNotIn("RUNPOD_API_KEY",process.kwargs["env"])
