"""Start a fresh experiment for a chosen number of years."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser

from engines import executable
from run import reserve_seed
from island import CODEX_MODES, FOUNDERS

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MODES = {"1": "smol", "2": "codex", "3": "codex-large"}
MENU = """
Founders · Pip and Bea start every village
 1  Local SmolLM 135M
 2  GPT via ChatGPT sign-in (Codex)
 3  GPT with longer memory (Codex, up to 500 villagers)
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
    if mode == "smol":
        print("Allow 92 MB per villager on disk, plus 92 MB for the base model. Two founders need about 276 MB total.")
    if mode in CODEX_MODES:
        print("Uses your ChatGPT plan’s Codex allowance once per living villager per month. Limits may interrupt play.")
    print(f"Fresh experiment · {FOUNDERS} founders · Starting in year 1")
    while True:
        value = input("How many years? (Enter to go back) ").strip()
        if not value:
            return
        if value.isdecimal() and int(value) > 0:
            years = int(value)
            break
        print("Enter a positive whole number.")

    seed = reserve_seed(RUNS, mode)
    folder = RUNS / str(seed) / mode
    cmd = [sys.executable, "-B", "run.py", mode, "--seed", str(seed), "--until", str(years)]
    print(f"Seed {seed} · Fresh village · Target year {years} · {12*years:,} monthly turns or extinction.", flush=True)
    print("Replay URL after month 1 ·", (folder / "replay.html").resolve().as_uri(), flush=True)
    python = "py -3" if os.name == "nt" else "python3"
    print(f"Stop with Ctrl+C. To resume, run {python} run.py {mode} --seed {seed} --until {years}", flush=True)
    if sys.platform == "darwin":
        cmd = ["caffeinate", "-i", *cmd]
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
        print("Stopped. Completed months are saved.")
