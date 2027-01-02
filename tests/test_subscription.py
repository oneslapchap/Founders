import io
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import island
import report
import run
import subscription


class Subscription(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root/"config.toml"
        self.config.write_text('model = "gpt-6-luna"\n[profiles.test]\nmodel = "other"')
        for mock in (patch.object(run,"ROOT",self.root),
                     patch.dict(os.environ, CODEX_HOME=tmp.name, FOUNDERS_MODEL="",
                                OPENAI_API_KEY="unused", CODEX_API_KEY="unused"),
                     patch("subscription.shutil.which",return_value="codex"),
                     patch("run.cloud",side_effect=AssertionError),
                     patch("run.getpass.getpass",side_effect=AssertionError)):
            mock.start()
            self.addCleanup(mock.stop)

    def test_model_override(self):
        self.assertEqual(subscription.selected_model(),"gpt-6-luna")
        with patch.dict(os.environ,FOUNDERS_MODEL="override"):
            self.assertEqual(subscription.selected_model(),"override")

    def test_login_rejects_api(self):
        for status in ("Logged in using an API key", "Not logged in"):
            with patch("subscription.subprocess.run", return_value=subprocess.CompletedProcess([],0,"",status)) as proc:
                with self.assertRaisesRegex(RuntimeError, "codex login"):
                    subscription.decide({})
                proc.assert_called_once()

    def test_resume_and_replay(self):
        for mode in island.CODEX_MODES:
            self.assertEqual(island.population_limit(mode),500 if mode=="codex-large" else 100)
            prompts = []
            def fake(cmd, **kwargs):
                self.assertNotIn("OPENAI_API_KEY",kwargs["env"])
                self.assertNotIn("CODEX_API_KEY",kwargs["env"])
                if cmd[1]=="login":
                    return subprocess.CompletedProcess(cmd,0,"","Logged in using ChatGPT\n")
                self.assertIn('forced_login_method="chatgpt"',cmd)
                self.assertIn("--ephemeral",cmd)
                self.assertIn("read-only",cmd)
                self.assertEqual(cmd[cmd.index("--model")+1],"gpt-6-luna")
                prompts.append(kwargs["input"])
                if len(prompts)==2:
                    raise KeyboardInterrupt
                spec=json.loads(Path(cmd[cmd.index("--output-schema")+1]).read_text())
                choice={k:v.get("enum",["I want to build a house."])[0] for k,v in spec["properties"].items()}
                Path(cmd[cmd.index("--output-last-message")+1]).write_text(json.dumps(choice))
                return subprocess.CompletedProcess(cmd,0,"","")
            opts=SimpleNamespace(seed=42,mode=mode,until=1)
            with patch("subscription.subprocess.run",side_effect=fake):
                with self.assertRaises(KeyboardInterrupt):
                    run.run(opts)
                with patch.dict(os.environ, FOUNDERS_MODEL="changed"):
                    world=run.run(opts)
            self.assertEqual(len(prompts),1+sum(len(r["decisions"]) for r in world["log"]))
            self.assertIn(prompts[1],prompts[2:])
            for name in island.NAMES[:6]:
                self.assertTrue(any("You are "+name in prompt for prompt in prompts))
            self.assertEqual("Village census" in prompts[0], mode=="codex-large")
            self.assertEqual(world["done"],12)
            report.render(world,self.root/"runs"/"42"/mode)

    def test_partial_month_stays_out_of_live_replay(self):
        for seed,error in enumerate((KeyboardInterrupt(),RuntimeError("usage limit")),42):
            opts=SimpleNamespace(seed=seed,mode="codex-large",until=1000)
            folder=self.root/"runs"/str(seed)/opts.mode
            def decide(req):
                if decide.calls==7 and opts.until==1000:
                    raise error
                decide.calls+=1
                reply={k:v.get("enum",["A fine day."])[0] for k,v in island.schema(req)["properties"].items()}
                if "farm" in req["choices"]:
                    reply["action"]="farm"
                if "family" in reply:
                    reply["family"]="no"
                if "formation" in reply:
                    reply["formation"]="peace"
                return dict(raw=json.dumps(reply),agent=req["agent"],model=req["model"],ms=1,in_tokens=None,out_tokens=None)
            decide.calls=0
            with patch("run.CODEX_WORKERS",1),patch("subscription.decide",side_effect=decide),self.assertRaises(type(error)):
                run.run(opts)
            self.assertEqual(json.loads((folder/"world.json").read_text())["done"],1)
            self.assertTrue((folder/"d002-a01.json").exists())
            self.assertIn(f"{seed}/codex-large/replay.html",(self.root/"runs/latest.html").read_text())
            first=(folder/"replay.html").read_bytes()
            self.assertIn(b'"done":1',first)
            self.assertNotIn(b'"done":2',first)
            decide.calls=0
            opts.until=1
            with patch("subscription.decide",side_effect=decide):
                with redirect_stdout(io.StringIO()) as output:
                    world=run.run(opts)
            ticks=[line for line in output.getvalue().splitlines() if " | codex-large | " in line]
            self.assertEqual(len(ticks),65)
            for tick in ticks:
                self.assertRegex(tick,r"^Year 1 · [A-Za-z]{3} \| codex-large \| (Pip|Bea|Theo|Rose|Milo|Juno)$")
            self.assertEqual(json.loads(world["log"][-1]["decisions"][0]["raw"])["say"],"A fine day.")
            self.assertEqual(decide.calls,65)
            live=(folder/"replay.html").read_bytes()
            self.assertIn(b'"done":12',live)
            report.render(world,folder)
            self.assertEqual(live,(folder/"replay.html").read_bytes())

    def test_failure_stops(self):
        req=island.request((w:=island.new_world(lineup="codex")), w["agents"][0])
        with patch("subscription.check_login"), patch("subscription.invoke") as invoke:
            invoke.return_value.returncode=1
            with self.assertRaisesRegex(RuntimeError,"Codex decision failed"):
                subscription.decide(req)
            invoke.assert_called_once()
