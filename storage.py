"""Remove only private Ollama stores owned by a local Founders run."""
import os
from pathlib import Path
import re
import shutil

from island import LOCAL_MODELS


def private_stores(folder):
    root = folder / "models"
    if folder.name not in (*LOCAL_MODELS, "local") or not folder.parent.name.isdecimal():
        return
    if not root.is_dir() or root.resolve() != root.absolute():
        return
    installed = Path(os.getenv("OLLAMA_MODELS") or Path.home()/".ollama/models").resolve()
    for store in root.iterdir():
        if not re.fullmatch(r"agent-[0-9]+|template", store.name):
            continue
        if not store.is_dir() or store.resolve() != store.absolute():
            continue
        if installed == store or store in installed.parents or installed in store.parents:
            continue
        if all(child.name in {"blobs","manifests","manifests-v2","metadata"} for child in store.iterdir()):
            yield store


def size(store):
    return sum(f.stat().st_size for f in store.rglob("*") if not f.is_symlink() and f.is_file())


def cleanup(folder, retired=None):
    count = 0
    try:
        for store in private_stores(folder):
            if retired is not None and store.name not in retired:
                continue
            shutil.rmtree(store)
            count += 1
    except OSError as error:
        print(f"Cleanup incomplete for {folder} · {error}")
    if count:
        print(f"Removed {count} private model stores from {folder.parent.name}/{folder.name}.", flush=True)
    return count


def manage(runs, lock_run):
    folders=[]
    total=0
    for root in sorted(runs.glob("*/*/models")):
        folder=root.parent
        try:
            stores=list(private_stores(folder))
            if not stores:
                continue
            used=sum(size(store) for store in stores)
        except OSError as error:
            print(f"Skipped {folder} · {error}")
            continue
        print(f"Seed {folder.parent.name} · {folder.name} · {len(stores)} copies · {used/1e9:.2f} GB")
        folders.append(folder)
        total+=used
    if not folders:
        print("No private model copies found.")
        return
    print(f"Total private models · {total/1e9:.2f} GB. Active runs are skipped.")
    print("Saves, replays and installed Ollama models stay on disk. Resuming may require a download.")
    if input("Type CLEAN to remove idle copies or press Enter to go back ").strip()!="CLEAN":
        return
    for folder in folders:
        try:
            with (folder.parent/(folder.name+".lock")).open("a+b") as lock:
                lock_run(lock)
                cleanup(folder)
        except OSError as error:
            print(f"Skipped busy or inaccessible run {folder} · {error}")
