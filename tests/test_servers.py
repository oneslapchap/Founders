import contextlib
import io
import json
import tempfile
from argparse import Namespace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import run


class LocalServers(TestCase):
    def test_rotate_private_servers_and_close_on_exit(self):
        active = set()
        starts = []

        class FakeEngine:
            def __init__(self, threads, agent, resident, stores, model):
                self.agent = agent
                active.add(agent)
                starts.append((agent, len(active)))

            def ensure(self, tags, pull):
                pass

            def decide(self, req):
                if self.agent != req["agent"]:
                    raise AssertionError("Server belongs to a different villager")
                reply = {"action": "farm"}
                if req["partner"]:
                    reply["family"] = "no"
                return dict(agent=self.agent, model=req["model"], raw=json.dumps(reply), ms=1)

            def close(self):
                active.remove(self.agent)

        options = Namespace(mode="local", seed=42, until=2, threads=4, resident=True, servers=2)
        world = run.new_world(3)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "new_world", return_value=world), patch.object(run, "Engine", FakeEngine), \
                contextlib.redirect_stdout(io.StringIO()):
            run.run(options)
        self.assertEqual(starts, [(1, 1), (2, 2), (3, 2), (2, 2), (3, 2)])
        self.assertFalse(active)

    def test_qwen_private_models(self):
        events = []
        class Server:
            def __init__(self, threads, agent, resident, stores, model):
                self.agent = agent
                events.append(("open", agent, resident, model))

            def ensure(self, tags, pull):
                pass

            def decide(self, req):
                reply = {"action": "farm"}
                if req["partner"]:
                    reply["family"] = "yes"
                return dict(agent=self.agent, model="qwen3:14b", raw=json.dumps(reply), ms=1,
                            in_tokens=1, out_tokens=1)

            def close(self):
                events.append(("close", self.agent))

        options = Namespace(mode="qwen", seed=42, until=3, threads=4, resident=True, servers=4)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "Engine", Server), patch.object(run, "cloud") as paid, \
                contextlib.redirect_stdout(io.StringIO()):
            w = run.run(options)
            paid.assert_not_called()
            self.assertEqual([a["model"] for a in w["agents"]], ["qwen3:14b"] * 3)
            self.assertEqual(events, [("open", 1, False, "qwen3:14b"), ("close", 1),
                                      ("open", 2, False, "qwen3:14b"), ("close", 2)] * 3)
            from report import render
            render(w, Path(tmp)/"runs"/"42"/"qwen")

    def test_independent_weights(self):
        import engines
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            installed = root / "installed"
            manifest = installed / engines.manifest_path(engines.SMOL)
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
                    engine = engines.Engine(4, agent, True, root / "stores")
                    return Path(popen.call_args.kwargs["env"]["OLLAMA_MODELS"]) / blob

                first, second = start(1), start(2)
                self.assertFalse(first.samefile(second))
                self.assertFalse(first.samefile(installed / blob))
                first.write_bytes(b"mine")
                self.assertEqual(start(1).read_bytes(), b"mine")
                self.assertEqual(second.read_bytes(), b"base")
                self.assertEqual((installed / blob).read_bytes(), b"base")
