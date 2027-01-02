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
                count=cleanup(folder)
                print(f"Removed {count} private model stores from {folder.parent.name}/{folder.name}.", flush=True)
        except OSError as error:
            print(f"Skipped busy or inaccessible run {folder} · {error}")


def clone_history(source, target, length):
    """Reuse unchanged APFS blocks when possible, otherwise copy in bounded chunks."""
    import sys
    if sys.platform=="darwin":
        import ctypes
        clone=getattr(ctypes.CDLL(None),"clonefile",None)
        if clone and clone(os.fsencode(source),os.fsencode(target),0)==0:
            return
    with source.open("rb") as src, target.open("wb") as dst:
        while length:
            chunk=src.read(min(length,1024*1024))
            if not chunk:
                raise OSError("Incomplete history file")
            dst.write(chunk)
            length-=len(chunk)


class HistoryFile:
    """Atomically extend an immutable prefix and replace the changing tail."""
    def __init__(self,path):
        self.path=path
        self.offset=0
        self.stamp=None

    def fingerprint(self):
        info=self.path.stat()
        return info.st_ino,info.st_size,info.st_mtime_ns

    def write(self,history,tail):
        import tempfile
        with tempfile.TemporaryDirectory(dir=self.path.parent) as tmp:
            stage=Path(tmp)/"next"
            if self.offset:
                if self.fingerprint()!=self.stamp:
                    raise RuntimeError(f"File changed during simulation: {self.path}")
                clone_history(self.path,stage,self.offset)
            with stage.open("r+b" if self.offset else "wb") as out:
                out.seek(self.offset)
                for chunk in history:
                    out.write(chunk)
                offset=out.tell()
                for chunk in tail:
                    out.write(chunk)
                out.truncate()
            stage.replace(self.path)
            self.offset=offset
            self.stamp=self.fingerprint()
