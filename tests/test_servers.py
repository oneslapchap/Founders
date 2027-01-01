import contextlib
import io
import json
import tempfile
from argparse import Namespace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import run
from island import SMOL, QWEN32


class LocalServers(TestCase):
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
                reply["say"]=req["speech"][0]
                if req["partner"]:
                    reply["family"] = "yes" if req["messages"][1]["content"].startswith("Year 1 · Jan.") else "no"
                return dict(agent=self.agent, model=self.model, raw=json.dumps(reply), ms=1,
                            in_tokens=1, out_tokens=1)

            def close(self):
                events.append(("close", self.agent))

        options = Namespace(mode="smol", seed=42, until=2, threads=4)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "Engine", Server), patch.object(run, "cloud") as paid, \
                contextlib.redirect_stdout(io.StringIO()):
            w = run.run(options)
            paid.assert_not_called()
            self.assertEqual([a["model"] for a in w["agents"]], [SMOL] * 3)
            sequence = [1,2]*12+[1,2,3]*12
            self.assertEqual(events, [(event,i) for i in sequence for event in ("open","close")])
            from report import render
            render(w, Path(tmp)/"runs"/"42"/"smol")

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
