from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import tempfile
import launcher
import run


class Launcher(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        runs = patch.object(launcher, "RUNS", self.root)
        runs.start()
        self.addCleanup(runs.stop)

    @patch("launcher.sys.platform", "darwin")
    def test_qwen_fresh(self):
        with patch("launcher.subprocess.run") as proc, patch("launcher.show") as show, \
                patch("builtins.input", side_effect=["2", "7"]):
            launcher.play(launcher.MODES["1"])
            launcher.play(launcher.MODES["1"])
        for call, seed, days in zip(proc.call_args_list, ["42", "43"], ["2", "7"]):
            self.assertEqual(call.args[0][-5:], ["qwen", "--seed", seed, "--until", days])
            self.assertNotIn("--resident", call.args[0])
            self.assertNotIn("--paid", call.args[0])
        show.assert_called_with(self.root/"43"/"qwen"/"replay.html")

    def test_modes(self):
        self.assertEqual(launcher.MODES, {"1": "qwen", "2": "cloud", "3": "cloud-large"})
        for mode in launcher.MODES.values():
            w = run.new_world(lineup=mode)
            self.assertEqual([a["name"] for a in w["agents"]], ["Pip", "Bea"])

    def test_paid_cancel(self):
        for mode in ("cloud", "cloud-large"):
            with patch("builtins.input",side_effect=["10",""]),patch("launcher.subprocess.run") as proc:
                launcher.play(mode)
                proc.assert_not_called()
                self.assertEqual(list(self.root.iterdir()), [])

    def test_paid_duration(self):
        with patch("builtins.input",side_effect=["1","PAID"]),patch("launcher.subprocess.run") as proc,patch("launcher.show"):
            launcher.play("cloud")
            self.assertEqual(proc.call_args.args[0][-8:],["cloud","--seed","42","--until","1","--paid","--max-calls","2"])

    @patch("launcher.sys.platform", "darwin")
    def test_mac_local_command(self):
        with patch("launcher.subprocess.run") as proc, patch("launcher.show") as show, \
                patch("builtins.input", side_effect=["0","-3","oops","1000"]):
            launcher.play("qwen")
            cmd = proc.call_args.args[0]
            self.assertEqual(cmd[:2], ["caffeinate", "-i"])
            self.assertEqual(cmd[-5:], ["qwen","--seed","42","--until","1000"])
            show.assert_called_once_with(self.root/"42"/"qwen"/"replay.html")

    def test_fresh_runs_skip_living_and_partial_saves(self):
        old = self.root/"42"/"qwen"/"world.json"
        old.parent.mkdir(parents=True)
        original = '{"agents":[{"alive":true}],"done":20}'
        old.write_text(original)
        (self.root/"43"/"qwen").mkdir(parents=True)
        with patch("builtins.input", side_effect=["5","2"]), patch("launcher.show") as show, \
                patch("launcher.subprocess.run") as proc:
            launcher.play("qwen")
            launcher.play("qwen")
        for call, seed, days in zip(proc.call_args_list, ["44","45"], ["5","2"]):
            cmd = call.args[0]
            self.assertEqual(cmd[cmd.index("--seed"):][:4], ["--seed",seed,"--until",days])
        show.assert_called_with(self.root/"45"/"qwen"/"replay.html")
        self.assertEqual(old.read_text(), original)
        self.assertEqual(run.reserve_seed(self.root, "cloud"), 42)

    def test_large_village(self):
        with patch("builtins.input", side_effect=["1","PAID"]), \
                patch("launcher.subprocess.run") as proc, patch("launcher.show") as show:
            launcher.play("cloud-large")
            self.assertEqual(proc.call_args.args[0][-8:],
                             ["cloud-large","--seed","42","--until","1","--paid","--max-calls","2"])
            show.assert_called_once_with(self.root/"42"/"cloud-large"/"replay.html")

    def test_exclusive_lock(self):
        path = self.root/"test.lock"
        with path.open("a+b") as a,path.open("a+b") as b:
            run.lock_run(a)
            with self.assertRaises(OSError):
                run.lock_run(b)
        with path.open("a+b") as c:
            run.lock_run(c)
