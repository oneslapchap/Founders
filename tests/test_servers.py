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
    def test_qwen_private_models(self):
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
                if req["partner"]:
                    reply["family"] = "yes" if req["messages"][1]["content"].startswith("Year 1.") else "no"
                return dict(agent=self.agent, model=self.model, raw=json.dumps(reply), ms=1,
                            in_tokens=1, out_tokens=1)

            def close(self):
                events.append(("close", self.agent))

        options = Namespace(mode="qwen", seed=42, until=3, threads=4)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "Engine", Server), patch.object(run, "cloud") as paid, \
                contextlib.redirect_stdout(io.StringIO()):
            w = run.run(options)
            paid.assert_not_called()
            self.assertEqual([a["model"] for a in w["agents"]], ["qwen3:8b"] * 3)
            sequence = [1,2, 1,2,3, 1,2,3]
            self.assertEqual(events, [(event,i) for i in sequence for event in ("open","close")])
            from report import render
            render(w, Path(tmp)/"runs"/"42"/"qwen")

    def test_independent_weights(self):
        import engines
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            installed = root / "installed"
            manifest = installed / engines.manifest_path("qwen3:8b")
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
                    return Path(popen.call_args.kwargs["env"]["OLLAMA_MODELS"]) / blob

                first, second = start(1), start(2)
                self.assertFalse(first.samefile(second))
                self.assertFalse(first.samefile(installed / blob))
                first.write_bytes(b"mine")
                self.assertEqual(start(1).read_bytes(), b"mine")
                self.assertEqual(second.read_bytes(), b"base")
                self.assertEqual((installed / blob).read_bytes(), b"base")
