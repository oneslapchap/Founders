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
            def __init__(self, threads, agent, resident, stores):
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
                return dict(agent=self.agent, model=run.SMOL, raw=json.dumps(reply), ms=1)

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

    def test_independent_weights(self):
        import engines
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            installed = root / "installed"
            manifest = installed / engines.MANIFEST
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
