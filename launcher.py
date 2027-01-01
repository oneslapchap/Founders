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
from island import BIRTH_YEARS, CLOUD_MODES, FOUNDERS, population_limit

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MODES = {"1": "qwen", "2": "cloud", "3": "cloud-large"}
MENU = """
Founders · Pip and Bea start every village
 1  Local Qwen3 32B (UD-IQ2_M)
 2  GPT (paid)
 3  GPT with longer memory (paid, up to 500 villagers)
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
    if mode == "qwen":
        print("Allow 11.6 GB per villager on disk, plus 11.6 GB for the base model. Two founders need about 35 GB total.")
    print(f"Fresh experiment · {FOUNDERS} founders · Starting in year 1")
    while True:
        value = input("How many years? (Enter to go back) ").strip()
        if not value:
            return
        if value.isdecimal() and int(value) > 0:
            years = int(value)
            break
        print("Enter a positive whole number.")

    options = []
    if mode in CLOUD_MODES:
        # At most one birth per pair during each birth interval.
        limit = population_limit(mode)
        possible = FOUNDERS
        maximum = 0
        for offset in range(0, years, BIRTH_YEARS):
            maximum += possible * min(BIRTH_YEARS, years - offset)
            if maximum >= 10000:
                maximum = 10000
                break
            possible = min(limit, possible + possible // 2)
        print(f"One paid OpenAI request per living villager per year through year {years}.")
        print(f"At most {maximum} attempts. No dollar cap.")
        if input("Type PAID to confirm: ").strip() != "PAID":
            return
        options += ["--paid", "--max-calls", str(maximum)]

    seed = reserve_seed(RUNS, mode)
    folder = RUNS / str(seed) / mode
    cmd = [sys.executable, "-B", "run.py", mode, "--seed", str(seed), "--until", str(years), *options]
    print(f"Seed {seed} · Fresh village · Target year {years} or extinction.", flush=True)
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
        print("Stopped. Completed years are saved.")
