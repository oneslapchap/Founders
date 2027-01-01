"""Interactive Founders menu. All paths are relative to the extracted project."""
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from engines import executable

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs" / "42"
MENU = """
Founders  |  Seed 42
 1  Check installation and run offline tests
 2  Random demo (free)
 3  Private SmolLM2 models, two founders through day 10
 4  Finish or resume local
 5  Paid GPT comparison, two founders, day 1 (2 attempts total)
 6  Paid GPT through day 10 (100 attempts total)
 7  Finish or resume GPT (10,000 attempts total)
 8  Compare finished islands
 9  Open the included ten-day AI recording
 B  Separate large GPT village (paid, configurable starting population)
 L  Open saved local replay
 G  Open saved GPT replay
 F  Open results folder
 Q  Quit
"""
JOBS = {"2": ("demo",100,None),"3": ("local",10,None),"4": ("local",100,None),
        "5": ("cloud",1,2),"6": ("cloud",10,100),"7": ("cloud",100,10000),
        "8": ("compare",100,None)}

def show(path):
    if not path.exists():
        print("No recording here yet. Run the corresponding experiment first.")
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=True)
    elif os.name=="nt":
        os.startfile(str(path))
    else:
        webbrowser.open(path.as_uri())

def choose(choice):
    if choice=="1":
        print("Python",sys.version.split()[0],flush=True)
        subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests"],cwd=ROOT,check=True)
        print("Git:",shutil.which("git") or "optional, missing")
        try:
            print("Ollama:",executable())
        except RuntimeError as err:
            print(err)
        return
    if choice=="9":
        return show(ROOT/"examples"/"Founders-Pilot.html")
    if choice in ("L","G"):
        return show(RUNS/("local" if choice=="L" else "cloud")/"replay.html")
    if choice=="F":
        RUNS.mkdir(parents=True,exist_ok=True)
        return show(RUNS)
    if choice == "B":
        mode = "cloud-large"
        founders = None
        if not (RUNS / mode / "world.json").exists():
            founders = input("Starting adults (2–100, default 2): ").strip() or "2"
            if not founders.isdecimal() or not 2 <= int(founders) <= 100:
                print("Choose 2–100 adults.")
                return
        day = input("Run through day (1–100, default 1): ").strip() or "1"
        cap = input("Cumulative paid attempt limit for this village: ").strip()
        if not day.isdecimal() or not 1 <= int(day) <= 100 or not cap.isdecimal() or not int(cap):
            print("Choose a valid day and a positive attempt limit.")
            return
    elif choice not in JOBS:
        print("Select a listed option.")
        return
    else:
        mode,day,cap=JOBS[choice]
    cmd=[sys.executable,"-B","run.py",mode,"--until",str(day)]
    if choice == "B" and founders:
        cmd += ["--founders", founders]
    if sys.platform == "darwin":
        cmd = ["caffeinate", "-i", *cmd]
        if mode == "local":
            cmd.append("--resident")
    if cap:
        print(f"Paid OpenAI API requests through day {day}. Up to {cap} cumulative attempts for {mode}, seed 42. No dollar cap.")
        if input("Type PAID to proceed or press Enter to cancel: ").strip()!="PAID":
            return
        cmd+=["--paid","--max-calls",str(cap)]
    if os.name=="nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        subprocess.run(cmd,cwd=ROOT,check=True)
    finally:
        if os.name=="nt":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
    show(RUNS/"comparison.html" if mode=="compare" else RUNS/mode/"replay.html")

if __name__=="__main__":
    if len(sys.argv)>1:
        choose(sys.argv[1].upper())
    else:
        try:
            while True:
                print(MENU)
                option=input("Select: ").strip().upper()
                if option=="Q":
                    break
                try:
                    choose(option)
                except (OSError,subprocess.CalledProcessError) as err:
                    print("Check the previous message.",err)
        except (KeyboardInterrupt,EOFError):
            print("Stopped. Reopen the launcher to resume.")
