"""Select an experiment and run additional days."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser

from engines import executable
from island import CLOUD_MODES, population_limit

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MODES = {"1": "local", "2": "cloud", "3": "cloud-large"}
MENU = """
Founders
 1  Local SmolLM2
 2  GPT (paid)
 3  GPT large village (paid, 20 founders)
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


def current_village(mode):
    seed = 42
    while True:
        path = RUNS / str(seed) / mode / "world.json"
        if not path.exists():
            return seed, None
        world = json.loads(path.read_text(encoding="utf-8"))
        if any(a["alive"] for a in world["agents"]):
            return seed, world
        seed += 1


def show(path):
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=True)
    elif os.name == "nt":
        os.startfile(str(path))
    else:
        webbrowser.open(path.as_uri())


def play(mode):
    seed, world = current_village(mode)
    folder = RUNS / str(seed) / mode
    done = world["done"] if world else 0
    founders = 20 if mode == "cloud-large" else 2
    alive = sum(a["alive"] for a in world["agents"]) if world else founders
    if not world and seed > 42:
        print(f"Previous village extinct. Replay saved in runs/{seed-1}/{mode}/.")
    print(f"Seed {seed} · {done} days completed · {alive} villagers")
    while True:
        value = input("How many additional days? (Enter to go back) ").strip()
        if not value:
            return
        if value.isdecimal() and int(value) > 0:
            days = int(value)
            break
        print("Enter a positive whole number.")

    cmd = [sys.executable, "-B", "run.py", mode, "--seed", str(seed), "--days", str(days)]
    if mode in CLOUD_MODES:
        if mode == "cloud-large" and not world:
            cmd += ["--founders", str(founders)]
        meter = folder / "attempts.json"
        used = json.loads(meter.read_text()) if meter.exists() else 0
        if used >= 10000:
            print("Request limit reached. Review usage before changing --max-calls in run.py.")
            return
        # Births take three days. Include pending children, then bound new
        # births by one per pair in each three-day interval.
        limit = population_limit(mode)
        possible = alive + (len(world["pending"]) if world else 0)
        maximum = 0
        for offset in range(days):
            if offset and offset % 3 == 0:
                possible = min(limit, possible + possible // 2)
            maximum += possible if offset else alive
            if maximum >= 10000 - used:
                maximum = 10000 - used
                break
        print(f"Days {done+1}–{done+days} send one paid OpenAI request per living villager each day.")
        print(f"At most {maximum} more attempts. No dollar cap.")
        if input("Type PAID to confirm: ").strip() != "PAID":
            return
        cmd += ["--paid", "--max-calls", str(used + maximum)]
    print(f"Running days {done+1} through {done+days}, or until extinction.", flush=True)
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
