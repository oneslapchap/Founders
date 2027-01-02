"""Start, watch or continue a Founders experiment."""
import argparse
import json
import simtime
import subscription
import storage
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser

from engines import executable
from run import CODEX_WORKERS, lock_run, reserve_seed
from island import CODEX_MODES, FOUNDERS, LOCAL_MODELS

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
MODES = {"1": "smol", "2": "codex", "3": "codex-large"}
MENU = """
Founders · Pip and Bea start every village
 1  Local SmolLM 135M
 2  GPT via ChatGPT sign-in (Codex)
 3  GPT with longer memory (Codex, up to 500 villagers)
 4  Saved experiments · watch or continue
 5  Storage · inspect and remove private model copies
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
    launch(mode,seed,years)


def launch(mode,seed,years,saved=None):
    folder = RUNS / str(seed) / mode
    cmd = [sys.executable, "-B", "run.py", mode]
    if saved is not None:
        cmd.append("--resume")
        print("Continuing from",simtime.date(saved,saved["day"]),flush=True)
    cmd.extend(["--seed", str(seed), "--until", str(years)])
    print(f"Seed {seed} · {mode} · Target year {years} or extinction.", flush=True)
    if saved is None or saved.get("calendar")=="month":
        print(f"Up to {12*years-(saved or {}).get('done',0):,} monthly turns remaining.",flush=True)
    print("Replay URL after the first turn ·", (folder / "replay.html").resolve().as_uri(), flush=True)
    python = "py -3" if os.name == "nt" else "python3"
    print(f"Stop with Ctrl+C. To resume, run {python} run.py {mode} --resume --seed {seed} --until {years}", flush=True)
    if mode in CODEX_MODES:
        print(f"Up to {CODEX_WORKERS} independent Codex calls at once. Each reply saves immediately.",flush=True)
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


def saved_experiments():
    # Keep only a small summary in memory as each checkpoint can contain many years.
    entries=[]
    for path in RUNS.glob("*/*/world.json"):
        mode=path.parent.name
        if mode not in CODEX_MODES and mode not in LOCAL_MODELS:
            continue
        try:
            world=json.loads(path.read_bytes())
            seed=world["seed"]
            if world["lineup"]!=mode or path.parent.parent.name!=str(seed):
                raise ValueError("Checkpoint mismatch")
            alive=sum(a["alive"] for a in world["agents"])
            model=world["agents"][0]["model"]
            effort=" · Reasoning "+subscription.effort_label(world) if mode in CODEX_MODES else ""
            saved={key:world[key] for key in ("seed","lineup","done","day")}
            saved["calendar"]=world.get("calendar","day")
            del world
            date=simtime.date(saved,saved["done"]) if saved["done"] else "No completed turns"
            label=f"Seed {seed} · {mode} · {model}{effort} · {date} · {alive} alive"
            entries.append((path.stat().st_mtime,label,path.parent,saved,alive))
        except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
            print("Could not read",path,exc)
    if not entries:
        print("No saved experiments yet.")
        return
    entries.sort(key=lambda e:e[0], reverse=True)
    for i,(_,label,*_) in enumerate(entries,1):
        print(f" {i}  {label}")
    choice=input("Saved experiment number (Enter to go back) ").strip()
    if not choice.isdecimal() or not 1<=int(choice)<=len(entries):
        return
    _,label,folder,saved,alive=entries[int(choice)-1]
    mode,seed=saved["lineup"],saved["seed"]
    replay=folder/"replay.html"
    print(label)
    print("Replay ·",replay.resolve().as_uri())
    print("R rebuilds the replay with the current viewer without model calls." if saved["done"] else "Continue to finish the first turn.")
    if not alive:
        print("Village extinct. Replay only.")
    elif saved["calendar"]=="day":
        print("Legacy day recording. Replay only.")
    else:
        print("Next turn ·",simtime.date(saved,saved["day"]))
    while True:
        prompt="W to watch" if saved["done"] else "No replay yet"
        can_continue=alive and saved["calendar"]!="day"
        if can_continue:
            prompt+=" · C to continue"
        action=input(prompt+" · Enter to go back ").strip().lower()
        if not action:
            return
        if action in ("w","r") and saved["done"]:
            if action=="r" or not replay.exists():
                subprocess.run([sys.executable,"-B","run.py",mode,"--seed",str(seed),"--replay-only"],
                               cwd=ROOT,check=True)
            show(replay)
        elif action=="c" and can_continue:
            minimum=saved["done"]//simtime.period(saved)+1
            while True:
                value=input(f"Run through year ({minimum} or later, Enter to go back) ").strip()
                if not value:
                    break
                if value.isdecimal() and int(value)>=minimum:
                    launch(mode,seed,int(value),saved)
                    return
                print(f"Enter a whole target year of at least {minimum}.")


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
        if choice not in ("4","5") and choice not in MODES:
            print("Choose a listed experiment.")
            continue
        try:
            if choice=="5":
                storage.manage(RUNS,lock_run)
            elif choice=="4":
                saved_experiments()
            else:
                play(MODES[choice])
        except (OSError, subprocess.CalledProcessError) as err:
            print("Check the previous message.", err)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Stopped. Completed months are saved.")
