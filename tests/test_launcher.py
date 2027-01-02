from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import io
import tempfile
import launcher
import run


class Launcher(TestCase):
    def test_quick_edit_only_disabled_during_run(self):
        from unittest.mock import Mock
        kernel = Mock()
        def read_mode(handle, pointer):
            pointer._obj.value = 0xc7
            return True
        kernel.GetConsoleMode.side_effect = read_mode
        restore = launcher.suspend_quick_edit(kernel, 42)
        kernel.SetConsoleMode.assert_called_once_with(42, 0x87)
        restore()
        kernel.SetConsoleMode.assert_called_with(42, 0xc7)
        kernel.GetConsoleMode.side_effect = None
        kernel.GetConsoleMode.return_value = False
        self.assertIsNone(launcher.suspend_quick_edit(kernel, 42))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        runs = patch.object(launcher, "RUNS", self.root)
        runs.start()
        self.addCleanup(runs.stop)

    @patch("launcher.sys.platform", "darwin")
    def test_smol_fresh(self):
        with patch("launcher.subprocess.run") as proc, patch("launcher.show") as show, \
                patch("builtins.input", side_effect=["2", "7"]):
            launcher.play(launcher.MODES["1"])
            launcher.play(launcher.MODES["1"])
        for call, seed, days in zip(proc.call_args_list, ["42", "43"], ["2", "7"]):
            self.assertEqual(call.args[0][-5:], ["smol", "--seed", seed, "--until", days])
            self.assertNotIn("--resident", call.args[0])
            self.assertNotIn("--paid", call.args[0])
        show.assert_called_with(self.root/"43"/"smol"/"replay.html")

    @patch("launcher.sys.platform", "darwin")
    def test_resume_retries_errno_35(self):
        with patch("launcher.subprocess.run",side_effect=[OSError(35,"Resource temporarily unavailable"),None]) as proc, patch("launcher.show") as show:
            launcher.launch("codex-large",49,1000, saved={"done":604})
        self.assertEqual(proc.call_count,2)
        show.assert_called_once_with(self.root/"49"/"codex-large"/"replay.html")

    def test_gpu_new_skips_reserved_seeds_and_cancel_does_not_reserve(self):
        (self.root/"42"/"server").mkdir(parents=True)
        with patch("builtins.input", side_effect=["1", "", "1", "1000"]), \
                patch("launcher.os.execl", side_effect=SystemExit) as start, \
                self.assertRaises(SystemExit):
            launcher.gpu_menu()
        self.assertEqual(start.call_args.args[-4:], ("--job","43","1000","Qwen/Qwen3-8B"))
        self.assertTrue((self.root/"43"/"server").is_dir())

    def test_gpu_resume_uses_selected_seed_model_and_absolute_target(self):
        folder = self.root/"59"/"server"
        folder.mkdir(parents=True)
        run.save(folder/"world.json", dict(seed=59, lineup="server", calendar="month",
                 done=12, day=13, agents=[dict(alive=True,model="Qwen/Qwen3-4B")]))
        with patch("builtins.input", side_effect=["4", "1", "c", "1", "8"]), \
                patch("launcher.os.execl", side_effect=SystemExit) as start, \
                self.assertRaises(SystemExit):
            launcher.gpu_menu()
        self.assertEqual(start.call_args.args[-4:], ("--job","59","8","Qwen/Qwen3-4B"))
        self.assertFalse((self.root/"42").exists())

    def test_modes(self):
        self.assertEqual(launcher.MODES, {"1": "smol", "2": "codex", "3": "codex-large"})
        for mode in launcher.MODES.values():
            w = run.new_world(lineup=mode)
            self.assertEqual([a["name"] for a in w["agents"]], ["Pip", "Bea", "Theo", "Rose", "Milo", "Juno"])

    def test_subscription_only_asks_years(self):
        for mode in ("codex", "codex-large"):
            with patch("builtins.input", side_effect=["10"]), patch("launcher.show") as show, \
                    patch("launcher.subprocess.run") as proc:
                launcher.play(mode)
                self.assertEqual(proc.call_args.args[0][-5:], [mode,"--seed","42","--until","10"])
                show.assert_called_once_with(self.root/"42"/mode/"replay.html")

    @patch("launcher.sys.platform", "darwin")
    def test_mac_local_command(self):
        with patch("launcher.subprocess.run") as proc, patch("launcher.show") as show, \
                patch("builtins.input", side_effect=["0","-3","oops","1000"]):
            launcher.play("smol")
            cmd = proc.call_args.args[0]
            self.assertEqual(cmd[:2], ["caffeinate", "-i"])
            self.assertEqual(cmd[-5:], ["smol","--seed","42","--until","1000"])
            show.assert_called_once_with(self.root/"42"/"smol"/"replay.html")

    def test_fresh_runs_skip_living_and_partial_saves(self):
        old = self.root/"42"/"smol"/"world.json"
        old.parent.mkdir(parents=True)
        original = '{"agents":[{"alive":true}],"done":20}'
        old.write_text(original)
        (self.root/"43"/"smol").mkdir(parents=True)
        with patch("builtins.input", side_effect=["5","2"]), patch("launcher.show") as show, \
                patch("launcher.subprocess.run") as proc:
            launcher.play("smol")
            launcher.play("smol")
        for call, seed, days in zip(proc.call_args_list, ["44","45"], ["5","2"]):
            cmd = call.args[0]
            self.assertEqual(cmd[cmd.index("--seed"):][:4], ["--seed",seed,"--until",days])
        show.assert_called_with(self.root/"45"/"smol"/"replay.html")
        self.assertEqual(old.read_text(), original)
        self.assertEqual(run.reserve_seed(self.root, "cloud"), 42)

    def test_busy_resume_and_rebuild_explain_lock_without_running(self):
        folder = self.root/"runs"/"49"
        folder.mkdir(parents=True)
        with (folder/"codex-large.lock").open("a+b") as lock, patch.object(run,"ROOT",self.root), \
                patch("run.run") as simulate:
            run.lock_run(lock)
            for option in ("--resume","--replay-only"):
                with patch("sys.argv",["run.py","codex-large","--seed","49",option]), \
                        patch("sys.stderr",new_callable=io.StringIO) as errors, \
                        self.assertRaises(SystemExit) as stopped:
                    run.main()
                self.assertEqual(stopped.exception.code,run.RUN_BUSY)
                self.assertIn("Seed 49 · codex-large is already open",errors.getvalue())
            simulate.assert_not_called()

    def test_exclusive_lock(self):
        path = self.root/"test.lock"
        with path.open("a+b") as a,path.open("a+b") as b:
            run.lock_run(a)
            with self.assertRaises(OSError):
                run.lock_run(b)
        with path.open("a+b") as c:
            run.lock_run(c)
