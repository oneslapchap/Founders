from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import tempfile
import launcher
import run

class Launcher(TestCase):
    def test_paid_cancel(self):
        with patch("builtins.input",return_value=""),patch("launcher.subprocess.run") as proc:
            for option in ("5","6","7"):
                launcher.choose(option)
            proc.assert_not_called()

    def test_pilot_limits(self):
        with patch("builtins.input",return_value="PAID"),patch("launcher.subprocess.run") as proc,patch("launcher.show"):
            launcher.choose("5")
            self.assertEqual(proc.call_args.args[0][-6:],["cloud","--until","1","--paid","--max-calls","2"])

    @patch("launcher.sys.platform", "linux")
    def test_local_command(self):
        with patch("launcher.subprocess.run") as proc,patch("launcher.show"):
            launcher.choose("3")
            self.assertEqual(proc.call_args.args[0][-3:],["local","--until","10"])

    @patch("launcher.sys.platform", "darwin")
    def test_mac_local_command(self):
        with patch("launcher.subprocess.run") as proc, patch("launcher.show"):
            launcher.choose("3")
            cmd = proc.call_args.args[0]
            self.assertEqual(cmd[:2], ["caffeinate", "-i"])
            self.assertEqual(cmd[-4:], ["local", "--until", "10", "--resident"])

    def test_exclusive_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.lock"
            with path.open("a+b") as a,path.open("a+b") as b:
                run.lock_run(a)
                with self.assertRaises(OSError):
                    run.lock_run(b)
            with path.open("a+b") as c:
                run.lock_run(c)

    def test_large_village(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(launcher, "RUNS", Path(tmp)), \
                patch("builtins.input", side_effect=["20","1","20","PAID"]), \
                patch("launcher.subprocess.run") as proc, patch("launcher.show") as show:
            launcher.choose("B")
            self.assertEqual(proc.call_args.args[0][-8:],
                             ["cloud-large","--until","1","--founders","20","--paid","--max-calls","20"])
            show.assert_called_once_with(Path(tmp)/"cloud-large"/"replay.html")
