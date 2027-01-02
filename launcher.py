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
from run import RUN_BUSY, lock_run, reserve_seed
from island import CODEX_MODES, LOCAL_MODELS, MODELS

ROOT = Path(__file__).resolve().parent
RUNS = (ROOT / "runs").resolve()
MODES = {"1": "smol", "2": "codex", "3": "codex-large"}
MENU = """
Founders · Red, Blue and Gold start with two villagers each
 1  Local SmolLM 135M
 2  GPT via ChatGPT sign-in (Codex)
 3  GPT with longer memory (Codex, up to 340 villagers)
 4  Saved experiments · watch or continue
 5  Storage · inspect and remove private model copies
 6  Server civilization · requires vLLM on localhost:8000 (see SERVER.md)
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


def play(mode, *, gpu=False):
    while True:
        value = input("How many years? (Enter to go back) ").strip()
        if not value:
            return
        if value.isdecimal() and int(value) > 0:
            years = int(value)
            break
        print("Enter a positive whole number.")

    seed = reserve_seed(RUNS, mode)
    if gpu:
        return seed, years, MODELS[mode]
    launch(mode,seed,years)


def suspend_quick_edit(kernel, handle):
    """Prevent mouse selection in classic Windows consoles from blocking output."""
    import ctypes
    mode = ctypes.c_uint()
    quick_edit, extended = 0x40, 0x80
    if kernel.GetConsoleMode(handle, ctypes.byref(mode)) and mode.value & quick_edit:
        if kernel.SetConsoleMode(handle, (mode.value | extended) & ~quick_edit):
            return lambda: kernel.SetConsoleMode(handle, mode.value | extended)
    return None


def launch(mode,seed,years,saved=None):
    folder = RUNS / str(seed) / mode
    cmd = [sys.executable, "-B", "run.py", mode]
    if saved is not None:
        cmd.append("--resume")
    cmd.extend(["--seed", str(seed), "--until", str(years)])
    if sys.platform == "darwin":
        # Keep caffeinate as a parent process without introducing a shell or lock.
        cmd = ["caffeinate", "-i", *cmd]
    if os.name == "nt":
        import ctypes
        import msvcrt
        restore = None
        if sys.stdin and sys.stdin.isatty():
            handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdin.fileno()))
            restore = suspend_quick_edit(ctypes.windll.kernel32, handle)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        try:
            subprocess.run(cmd, cwd=ROOT, check=True)
        except OSError as error:
            if sys.platform != "darwin" or error.errno != 35:
                raise
            print("macOS could not start the resume process yet. Retrying once.",flush=True)
            subprocess.run(cmd, cwd=ROOT, check=True)
    finally:
        if os.name == "nt":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
            if restore:
                restore()
    show(replay_path(folder))


def replay_path(folder):
    return folder/("watch/index.html" if folder.name=="server" else "replay.html")


def saved_experiments(*, gpu=False):
    # Keep only a small summary in memory as each checkpoint can contain many years.
    entries=[]
    pattern = "*/server/world.json" if gpu else "*/*/world.json"
    for path in RUNS.glob(pattern):
        mode=path.parent.name
        if mode!="server" and mode not in CODEX_MODES and mode not in LOCAL_MODELS:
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
            if gpu:
                saved["model"] = model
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
    replay=replay_path(folder)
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
                    if gpu:
                        return seed, int(value), saved["model"]
                    launch(mode,seed,int(value),saved)
                    return
                print(f"Enter a whole target year of at least {minimum}.")


def gpu_menu():
    concurrency = os.environ.get("FOUNDERS_CONCURRENCY") or "256"
    while True:
        print(f"""
  1   New GPU simulation · first unused seed
  4   Saved GPU simulations · watch or resume
  M   Regular Founders menu
  Q   Quit

  Up to {concurrency} concurrent decisions · 48 hour limit · archive only
  Cost estimates assume USD 1.39/hour. Stop the rental separately.
""")
        choice = input("Choose [1/4/M/Q] ").strip().lower()
        if choice in ("", "q"):
            return
        if choice == "m":
            os.execl(sys.executable, sys.executable, "-B", "launcher.py")
        if choice == "1":
            job = play("server", gpu=True)
        elif choice == "4":
            job = saved_experiments(gpu=True)
        else:
            continue
        if job:
            seed, years, model = job
            os.execl("/bin/bash", "bash", str(ROOT/"Start-Linux.sh"),
                     "--job", str(seed), str(years), model)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run offline checks and exit")
    parser.add_argument("--gpu", action="store_true", help="Linux supervised GPU menu")
    args = parser.parse_args()
    if args.gpu:
        return gpu_menu()
    if args.check:
        return check()
    while True:
        print(MENU)
        choice = input("Experiment (Enter to quit) ").strip()
        if not choice or choice.upper() == "Q":
            return
        if choice not in ("4","5","6") and choice not in MODES:
            print("Choose a listed experiment.")
            continue
        try:
            if choice=="6":
                play("server")
            elif choice=="5":
                storage.manage(RUNS,lock_run)
            elif choice=="4":
                saved_experiments()
            else:
                play(MODES[choice])
        except (OSError, subprocess.CalledProcessError) as err:
            if isinstance(err, subprocess.CalledProcessError) and err.returncode == RUN_BUSY:
                continue
            print("Check the previous message.", err)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
