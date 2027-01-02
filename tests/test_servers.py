import contextlib
import io
import json
import tempfile
import time
from threading import Barrier
from argparse import Namespace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import run
from island import SMOL, QWEN32


class LocalServers(TestCase):
    def test_mac_pressure_backs_off_and_recovers(self):
        from unittest.mock import Mock
        with patch("run.mac_value",return_value=16*1024**3):
            limits=run.MacPool(8,True)
            self.assertEqual(run.MacPool(2,False).capacity,2)
        cache={i:Mock() for i in range(16)}
        self.assertEqual(limits.tune(cache,1),(8,16))
        self.assertEqual(limits.tune(cache,2),(8,8))
        self.assertEqual(len(cache),8)
        self.assertEqual(limits.tune(cache,2),(4,4))
        with patch("run.mac_value",side_effect=[4,1]), patch("run.time.sleep") as sleep:
            self.assertEqual(limits.tune(cache,4),(1,1))
            self.assertEqual(sleep.call_count,2)
        self.assertFalse(cache)
        for _ in range(6):
            limits.tune(cache,1)
        self.assertEqual(limits.capacity,2)

    def test_mid_month_pressure_preserves_finished_replies(self):
        world=run.new_world(5)
        cache={}
        calls=[]
        class Server:
            def __init__(self,threads,agent,stores,model):
                self.agent=agent
            def ensure(self):
                pass
            def decide(self,req):
                calls.append(self.agent)
                reply={k:v["enum"][0] for k,v in run.decision_schema(req)["properties"].items()}
                return dict(agent=self.agent,model=SMOL,raw=json.dumps(reply))
            def close(self):
                pass
        with tempfile.TemporaryDirectory() as tmp, patch("run.Engine",Server), patch("run.mac_value",return_value=16*1024**3):
            limits=run.MacPool(1,True)
            with patch("run.time.monotonic",side_effect=[0,0,1]), patch("run.mac_value",return_value=2):
                with self.assertRaises(run.ReducePool):
                    run.parallel_turn(world,Path(tmp),0,1,1,cache,limits)
            self.assertEqual(calls,[1])
            limits.tune(cache,2)
            result=run.parallel_turn(world,Path(tmp),0,1,1,cache,limits)
            self.assertEqual(calls,[1,2,3,4,5])
            self.assertEqual([d["agent"] for d in result],calls)
            run.close_servers(cache,list(cache))

    def test_checkpoint_interrupted_then_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"world.json"
            checkpoint=run.Checkpoint(path)
            world={"log":[{"name":"Bea"}],"day":1,"agents":[{"memory":["long"*100]}]}
            checkpoint.save(world)
            previous=path.read_bytes()
            world.update(day=2,agents=[{"memory":["short"]}])
            world["log"].append({"name":"Pip"})
            with patch("run.json.dumps",side_effect=KeyboardInterrupt),self.assertRaises(KeyboardInterrupt):
                checkpoint.save(world)
            self.assertEqual(path.read_bytes(),previous)
            checkpoint.save(world)
            self.assertEqual(json.loads(path.read_bytes()),world)

    def test_windows_threads_follow_active_workers(self):
        with patch("run.os.name","nt"), patch("run.os.cpu_count",return_value=6):
            self.assertEqual(run.smol_threads(16, 3), 2)
            self.assertEqual(run.smol_threads(16, 4), 1)
            self.assertEqual(run.smol_threads(2, 10), 2)

    def test_smol_private_models(self):
        events = []
        class Server:
            def __init__(self, threads, agent, stores, model):
                self.model = model
                self.agent = agent
                events.append(("open", agent))

            def ensure(self):
                pass

            def decide(self, req):
                reply = {"action": "ask" if "ask" in req["choices"] else "farm"}
                if reply["action"] not in req["choices"]:
                    reply["action"]=req["choices"][0]
                reply["say"]=req["speech"][0]
                if "front" in req:
                    reply["formation"]="peace"
                if "ballot" in req:
                    reply["chief"]=req["ballot"][0]
                if req["partner"]:
                    reply["family"] = "yes" if req["messages"][1]["content"].startswith("Year 1 · Jan.") else "no"
                return dict(agent=self.agent, model=self.model, raw=json.dumps(reply), ms=1,
                            in_tokens=1, out_tokens=1)

            def close(self):
                events.append(("close", self.agent))

        options = Namespace(mode="smol", seed=42, until=2, threads=2, workers=12)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "Engine", Server), patch.object(run, "cloud") as paid, patch("run.mac_value",side_effect=lambda key:16*1024**3 if key=="hw.memsize" else 1), \
                contextlib.redirect_stdout(io.StringIO()):
            w = run.run(options)
            paid.assert_not_called()
            self.assertEqual([a["model"] for a in w["agents"]], [SMOL] * 9)
            sequence = range(1,10)
            self.assertCountEqual(events, [(event,i) for i in sequence for event in ("open","close")])
            from report import render
            render(w, Path(tmp)/"runs"/"42"/"smol")

    def test_warm_servers_stay_private_and_bounded(self):
        world = run.new_world(5, lineup="smol")
        active, cache, starts = set(), {}, []
        test = self

        class Server:
            def __init__(self, threads, agent, stores, model):
                self.agent = agent
                starts.append(agent)
                active.add(agent)
                test.assertLessEqual(len(active), 2)

            def ensure(self):
                pass

            def decide(self, req):
                test.assertEqual(req["agent"], self.agent)
                if self.agent == 1 and world["day"] == 1:
                    # Let a retained server finish before the first slot is free.
                    time.sleep(.15)
                reply = {k:v.get("enum", ["Hello"])[0]
                         for k,v in run.decision_schema(req)["properties"].items()}
                return dict(agent=self.agent, model=SMOL, raw=json.dumps(reply))

            def close(self):
                active.remove(self.agent)

        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "Engine", Server):
            for day in (1,2,3):
                world["day"] = day
                turns = run.parallel_turn(world, Path(tmp), 0, 2, 1, cache)
                self.assertEqual([d["agent"] for d in turns], [1,2,3,4,5])
                self.assertEqual(active, set(cache))
                self.assertEqual(len(cache), 2)
            self.assertEqual(len(starts), 5 + 3 + 3)
            run.close_servers(cache, list(cache))
            self.assertFalse(active)

    def test_smol_parallel_resume(self):
        world = run.new_world(4, lineup="smol")
        world["calendar"] = "month"
        world["campaign"] = True
        run.chronicle.begin(world)
        run.travel.begin(world)
        barrier = Barrier(4, timeout=5)
        opened, closed = [], []

        class Server:
            def __init__(self, threads, agent, stores, model):
                self.agent = agent
                opened.append((agent, threads))

            def ensure(self):
                pass

            def decide(self, req):
                if len(opened) <= 4:
                    barrier.wait()
                    if self.agent == 1:
                        raise RuntimeError("interrupted")
                reply = {k:v.get("enum", ["Hello"])[0]
                         for k,v in run.decision_schema(req)["properties"].items()}
                return dict(agent=self.agent, model=SMOL, raw=json.dumps(reply))

            def close(self):
                closed.append(self.agent)

        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "Engine", Server):
            folder = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                run.parallel_turn(world, folder, 4, 4, 2)
            self.assertCountEqual(closed, [1,2,3,4])
            decisions = run.parallel_turn(world, folder, 0, 1, 3)
            self.assertEqual([d["agent"] for d in decisions], [1,2,3,4])
            self.assertCountEqual(opened, [(1,2),(2,2),(3,2),(4,2),(1,3)])
            self.assertEqual(len(closed), 5)

    def test_ollama_server_errors_are_transient(self):
        import engines
        import urllib.error
        engine = engines.Engine.__new__(engines.Engine)
        engine.base = "http://127.0.0.1:1234"
        for code in (400, 500, 503):
            error = urllib.error.HTTPError(engine.base, code, "error", {}, io.BytesIO(b"EOF"))
            with patch.object(engines.LOCAL, "open", side_effect=error), self.assertRaises(RuntimeError) as caught:
                engine.api("chat", {})
            self.assertEqual(isinstance(caught.exception, engines.TemporaryOllamaError), code >= 500)

    def test_retry_only_failed_villager_and_limit_restarts(self):
        world = run.new_world(2, lineup="smol")
        calls = []
        closed = []
        cache = {}

        class Server:
            def __init__(self, threads, agent, stores, model):
                self.agent = agent

            def ensure(self):
                pass

            def decide(self, req):
                calls.append(req)
                if self.agent == 2 and len(calls) <= 4:
                    raise run.TemporaryOllamaError("Ollama HTTP 500")
                reply = {k:v.get("enum", ["Hello"])[0]
                         for k,v in run.decision_schema(req)["properties"].items()}
                return dict(agent=self.agent, model=SMOL, raw=json.dumps(reply))

            def close(self):
                closed.append(self.agent)

        with tempfile.TemporaryDirectory() as tmp, patch("run.Engine", Server), patch("run.Event") as event:
            event.return_value.wait.return_value = False
            folder = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, "3 attempts"):
                run.parallel_turn(world, folder, 0, 1, 1, cache)
            self.assertEqual(closed, [1,2,2,2])
            self.assertEqual(event.return_value.wait.call_count, 2)
            self.assertFalse(cache)
            results = run.parallel_turn(world, folder, 0, 1, 1, cache)
            self.assertEqual([d["agent"] for d in results], [1,2])
            self.assertEqual([r["agent"] for r in calls], [1,2,2,2,2])
            self.assertEqual(calls[1:], [calls[1]]*4)
            run.close_servers(cache, list(cache))

    def test_local_cli_defaults(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch("run.run") as simulate, patch("report.write_stats"):
            for args, expected in [(["smol"], (8,1)), (["smol","--workers","2","--threads","3"], (2,3))]:
                with patch("sys.argv", ["run.py", *args]):
                    run.main()
                opts = simulate.call_args.args[0]
                self.assertEqual((opts.workers, opts.threads), expected)
                self.assertEqual(opts.auto_threads, "--threads" not in args)

    def test_machine_worker_count_and_override(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch("run.run") as simulate, patch("report.write_stats"):
            path = Path(tmp)/"runs"/"smol-workers.txt"
            path.parent.mkdir()
            path.write_text("16\n", encoding="utf-8-sig")
            for args, count in [([],16), (["--workers","4"],4)]:
                with patch("sys.argv", ["run.py","smol",*args]):
                    run.main()
                self.assertEqual(simulate.call_args.args[0].workers, count)
            path.write_text("17")
            with self.assertRaisesRegex(ValueError, "worker count"):
                run.smol_workers()

    def test_checkout_model_cache(self):
        import engines
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", OLLAMA_MODELS=""), \
                patch("engines.__file__", str(Path(tmp)/"engines.py")):
            local = Path(tmp).resolve()/"models"
            tag = local/engines.manifest_path(SMOL)
            tag.parent.mkdir(parents=True)
            tag.touch()
            self.assertEqual(engines.installed_models(SMOL), local)
            self.assertNotEqual(engines.installed_models(QWEN32), local)
            with patch.dict("os.environ", OLLAMA_MODELS=tmp):
                self.assertEqual(engines.installed_models(SMOL), Path(tmp))

    def test_registry_paths(self):
        from engines import manifest_path
        self.assertEqual(manifest_path(QWEN32),
                         Path("manifests/hf.co/unsloth/Qwen3-32B-GGUF/UD-IQ2_M"))
        self.assertEqual(manifest_path("smollm:135m"),
                         Path("manifests/registry.ollama.ai/library/smollm/135m"))
        with self.assertRaises(ValueError):
            manifest_path("hf.co/../unknown:latest")

    def test_independent_weights(self):
        import engines
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            installed = root / "installed"
            manifest = installed / engines.manifest_path(SMOL)
            manifest.parent.mkdir(parents=True)
            blob = Path("blobs") / ("sha256-" + "a"*64)
            (installed / blob).parent.mkdir()
            (installed / blob).write_bytes(b"base")
            manifest.write_text(json.dumps({"config": {"digest": "sha256:" + "a"*64, "size": 4},
                                            "layers": []}))
            with patch.dict("os.environ", OLLAMA_MODELS=str(installed)), \
                    patch("engines.__file__", str(root / "engines.py")), \
                    patch("engines.executable", return_value="ollama"), \
                    patch("engines.subprocess.Popen") as popen, \
                    patch.object(engines.Engine, "api", return_value={"version": "test"}):
                popen.return_value.poll.return_value = None
                def start(agent):
                    engines.Engine(4, agent, root / "stores")
                    self.assertEqual(popen.call_args.kwargs["env"]["LLAMA_ARG_CACHE_RAM"], "0")
                    return Path(popen.call_args.kwargs["env"]["OLLAMA_MODELS"]) / blob

                first, second = start(1), start(2)
                self.assertFalse(first.samefile(second))
                self.assertFalse(first.samefile(installed / blob))
                first.write_bytes(b"mine")
                self.assertEqual(start(1).read_bytes(), b"mine")
                self.assertEqual(second.read_bytes(), b"base")
                self.assertEqual((installed / blob).read_bytes(), b"base")

    def test_metadata_recovery(self):
        import engines
        import hashlib
        data = b"template"
        digest = hashlib.sha256(data).hexdigest()
        manifest = json.dumps({
            "config": {"digest": "sha256:"+digest, "size": len(data)},
            "layers": [{"digest": "sha256:"+"a"*64, "size": 11553366688}],
        }).encode()
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp)
            blob = store / "blobs" / ("sha256-"+digest)
            for payload in (b"tampered", data):
                with patch("engines.urllib.request.urlopen",
                           side_effect=[io.BytesIO(manifest), io.BytesIO(payload)]) as fetch:
                    if payload != data:
                        with self.assertRaises(ValueError):
                            engines.recover_metadata(store, QWEN32)
                        self.assertFalse(blob.exists())
                    else:
                        self.assertTrue(engines.recover_metadata(store, QWEN32))
                        self.assertEqual(blob.read_bytes(), data)
                    self.assertEqual(fetch.call_count, 2)
