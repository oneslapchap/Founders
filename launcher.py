"""Start a fresh experiment for a chosen number of days."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser

from engines import executable
from run import reserve_seed
from island import CLOUD_MODES, population_limit

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MODES = {"1": "local", "2": "cloud", "3": "cloud-large", "4": "qwen"}
MENU = """
Founders
 1  Local SmolLM2
 2  GPT (paid)
 3  GPT large village (paid, 20 founders)
 4  Local Qwen3 14B (one private model loaded at a time)
"""


def check():
    print("Python", sys.version.split()[0], flush=True)
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                   cwd=ROOT, check=True)
    print("Git:", shutil.which("git") or "optional, missing")
    try:
        print("Ollama:", executable())
    except RuntimeError as err:
        print(err)


def show(path):
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=True)
    elif os.name == "nt":
        os.startfile(str(path))
    else:
        webbrowser.open(path.as_uri())


def play(mode):
    founders = 20 if mode == "cloud-large" else 2
    if mode == "qwen":
        print("Each villager uses about 9.3 GB of disk, starting with 18.6 GB for two founders.")
    print(f"Fresh experiment · {founders} founders · Starting on day 1")
    while True:
        value = input("How many days? (Enter to go back) ").strip()
        if not value:
            return
        if value.isdecimal() and int(value) > 0:
            days = int(value)
            break
        print("Enter a positive whole number.")

    options = []
    if mode in CLOUD_MODES:
        if mode == "cloud-large":
            options += ["--founders", str(founders)]
        # At most one birth per pair every three days.
        limit = population_limit(mode)
        possible = founders
        maximum = 0
        for offset in range(0, days, 3):
            maximum += possible * min(3, days - offset)
            if maximum >= 10000:
                maximum = 10000
                break
            possible = min(limit, possible + possible // 2)
        print(f"One paid OpenAI request per living villager per day through day {days}.")
        print(f"At most {maximum} attempts. No dollar cap.")
        if input("Type PAID to confirm: ").strip() != "PAID":
            return
        options += ["--paid", "--max-calls", str(maximum)]

    seed = reserve_seed(RUNS, mode)
    folder = RUNS / str(seed) / mode
    cmd = [sys.executable, "-B", "run.py", mode, "--seed", str(seed), "--until", str(days), *options]
    print(f"Seed {seed} · Fresh village · Target day {days} or extinction.", flush=True)
    if sys.platform == "darwin":
        cmd = ["caffeinate", "-i", *cmd]
        if mode == "local":
            cmd.append("--resident")
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    finally:
        if os.name == "nt":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
    show(folder / "replay.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run offline checks and exit")
    if parser.parse_args().check:
        return check()
    while True:
        print(MENU)
        choice = input("Experiment (Enter to quit) ").strip()
        if not choice or choice.upper() == "Q":
            return
        if choice not in MODES:
            print("Choose a listed experiment.")
            continue
        try:
            play(MODES[choice])
        except (OSError, subprocess.CalledProcessError) as err:
            print("Check the previous message.", err)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Stopped. Completed days are saved.")
