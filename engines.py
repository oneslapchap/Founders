"""One dedicated Ollama server per agent, fresh message list for every decision."""
import json
import os
from pathlib import Path
import shutil
import re
import signal
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

from island import LOCAL_MODELS, QWEN, SMOL, schema as decision_schema

LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def executable():
    if os.name == "nt":
        location = Path(os.environ.get("LOCALAPPDATA",Path.home()/"AppData"/"Local"))/"Programs"/"Ollama"/"ollama.exe"
        if location.is_file():
            return str(location)
        path=shutil.which("ollama.exe")
        if not path:
            raise RuntimeError("Install Ollama from https://ollama.com/download/windows and restart Start-Windows.cmd")
        return path
    path = shutil.which("ollama")
    if not path:
        for location in ("/Applications/Ollama.app/Contents/Resources/ollama",
                         str(Path.home() / "Applications/Ollama.app/Contents/Resources/ollama")):
            if os.access(location, os.X_OK):
                return location
        raise RuntimeError("Install and open Ollama from https://ollama.com/download/mac first.")
    return path


def local_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def manifest_path(model):
    if model not in LOCAL_MODELS.values():
        raise ValueError("Unsupported local model")
    return Path("manifests/registry.ollama.ai/library") / model.replace(":", "/")


def copy_weights(source, destination, model):
    """Publish a complete private Ollama store, including only this tag's blobs."""
    path = manifest_path(model)
    manifest = (source / path).read_bytes()
    spec = json.loads(manifest)
    destination.mkdir(parents=True, exist_ok=True)
    layers = [spec["config"], *spec["layers"]]
    if shutil.disk_usage(destination).free < sum(layer["size"] for layer in layers):
        raise RuntimeError(f"Insufficient disk space for a private copy of {model}")
    (destination / "blobs").mkdir(exist_ok=True)
    (destination / path).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp) / "copy"
        for layer in layers:
            digest = layer["digest"]
            if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
                raise ValueError("Invalid Ollama model digest")
            blob = Path("blobs") / digest.replace(":", "-")
            # Write separate blocks, even on filesystems supporting copy-on-write clones.
            with (source / blob).open("rb") as src, stage.open("wb") as dst:
                shutil.copyfileobj(src, dst, 4 * 1024 * 1024)
            if stage.stat().st_size != layer["size"]:
                raise ValueError("Incomplete Ollama model file")
            stage.replace(destination / blob)
        stage.write_bytes(manifest)
        stage.replace(destination / path)


class Engine:
    def __init__(self, threads, agent, resident, stores, model=SMOL):
        self.model = model
        self.manifest = manifest_path(model)
        self.store = stores / ("agent-%02d" % agent)
        self.template = stores / "template"
        if not (self.store / self.manifest).exists():
            installed = Path(os.getenv("OLLAMA_MODELS") or Path.home() / ".ollama/models")
            for source in (self.template, installed):
                if (source / self.manifest).is_file():
                    copy_weights(source, self.store, model)
                    break
            self.store.mkdir(parents=True, exist_ok=True)
        self.agent = agent
        self.resident = resident

        self.calls = 0
        self.threads = threads
        self.port = local_port()
        self.base = "http://127.0.0.1:%s" % self.port
        self.env = dict(os.environ, OLLAMA_HOST="127.0.0.1:%d" % self.port,
                        OLLAMA_MODELS=str(self.store.resolve()),
                        OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_NUM_PARALLEL="1",
                        OLLAMA_NO_CLOUD="1", OLLAMA_NOPRUNE="1",
                        OLLAMA_CONTEXT_LENGTH="512", OLLAMA_KEEP_ALIVE="30m")
        self.env.pop("OPENAI_API_KEY",None)
        root = Path(__file__).resolve().parent / "logs"
        root.mkdir(exist_ok=True)
        self.path = root / ("agent-%02d.log" % agent)
        options = (dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
                   if os.name == "nt" else dict(start_new_session=True))
        with self.path.open("ab") as log:
            self.proc = subprocess.Popen([executable(), "serve"], env=self.env,
                                         stdout=log, stderr=log, **options)
        try:
            until = time.monotonic() + 25
            while self.proc.poll() is None and time.monotonic() < until:
                try:
                    self.version = self.api("version", timeout=1)["version"]
                    return
                except (OSError, RuntimeError):
                    time.sleep(.12)
            raise RuntimeError("Local model server did not start. Check %s" % self.path)
        except BaseException:
            self.close()
            raise

    def api(self, route, body=None, timeout=120):
        req = urllib.request.Request(self.base + "/api/" + route,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with LOCAL.open(req, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError("Ollama %s: %s" % (error.code, error.read(450).decode(errors="replace"))) from error

    def ensure(self, tags, pull):
        available = {m["name"] for m in self.api("tags")["models"]}
        for tag in sorted(set(tags)):
            if tag != self.model:
                raise ValueError("Expected a local model from this kit.")
            if tag in available:
                continue
            if not pull:
                raise RuntimeError("Missing %s. Start with --pull to download the local weights." % tag)
            print("One-time model download:", tag, flush=True)
            subprocess.run([executable(), "pull", tag], env=self.env, check=True)
            # On a fresh install cache a pristine template before any inference.
            if not (self.template / self.manifest).exists():
                copy_weights(self.store, self.template, self.model)

    def decide(self, request):
        if request["agent"] != self.agent or request["model"] != self.model:
            raise ValueError("Wrong agent or model.")
        schema = decision_schema(request)
        body = {"model": request["model"], "messages": request["messages"], "stream": False,
                "format": schema, "keep_alive": "30m" if self.resident else 0,
                "options": {"seed": request["seed"], "num_predict": 80, "num_ctx": 1024,
                            "temperature": .82, "num_thread": self.threads}}
        if self.model == QWEN:
            # Keep the short structured reply budget available for the decision.
            body["think"] = False
        started = time.monotonic()
        self.calls += 1
        result = self.api("chat", body)
        if not result.get("done") or result.get("done_reason") == "length":
            raise ValueError("Incomplete response from agent %d. Retry this day." % request["agent"])
        return dict(raw=result["message"]["content"], agent=request["agent"], call=self.calls, pid=self.proc.pid,
                    model=result["model"], version=self.version,
                    ms=round(1000 * (time.monotonic() - started), 1),
                    in_tokens=result.get("prompt_eval_count"), out_tokens=result.get("eval_count"),
                    load_ms=round(result.get("load_duration", 0) / 1e6, 1))

    def close(self):
        if self.proc.poll() is not None:
            return
        if os.name == "nt":
            # Terminate only this private service and its model runner.
            try:
                taskkill = Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"taskkill.exe"
                subprocess.run([str(taskkill),"/PID",str(self.proc.pid),"/T","/F"],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=8)
                self.proc.wait(timeout=3)
            except (OSError,subprocess.TimeoutExpired):
                if self.proc.poll() is None:
                    self.proc.kill()
                    self.proc.wait()
            return
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            self.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.proc.wait()
        except ProcessLookupError:
            pass


