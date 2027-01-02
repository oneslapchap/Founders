"""One dedicated Ollama server per agent, fresh message list for every decision."""
import hashlib
import http.client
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

from island import LOCAL_MODELS, SMOL, QWEN32, schema as decision_schema

LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class TemporaryOllamaError(RuntimeError):
    """The private server or its runner failed during a request."""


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
    # Ollama stores explicit registry names and namespaces in the manifest tree.
    name, tag = model.rsplit(":", 1)
    if "/" not in name:
        name = "registry.ollama.ai/library/" + name
    return Path("manifests") / name / tag


def copy_weights(source, destination, model=SMOL):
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


def recover_metadata(store, model):
    """Some Ollama versions expect redirects even for small inline HF blobs."""
    if model != QWEN32:
        return False
    name, tag = model.removeprefix("hf.co/").split(":")
    registry = f"https://hf.co/v2/{name}"
    with urllib.request.urlopen(f"{registry}/manifests/{tag}", timeout=30) as response:
        manifest = json.loads(response.read(65536))
    restored = False
    for layer in [manifest["config"], *manifest["layers"]]:
        digest, size = layer["digest"], layer["size"]
        if not re.fullmatch("sha256:[0-9a-f]{64}", digest) or not 0 < size <= 65536:
            continue
        path = store / "blobs" / digest.replace(":", "-")
        if path.exists():
            continue
        with urllib.request.urlopen(f"{registry}/blobs/{digest}", timeout=30) as response:
            data = response.read(size+1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest[7:]:
            raise ValueError("Invalid Ollama metadata download")
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=store) as tmp:
            stage = Path(tmp) / "metadata"
            stage.write_bytes(data)
            stage.replace(path)
        restored = True
    return restored


def installed_models(model=SMOL):
    local = Path(__file__).resolve().parent / "models"
    if not os.getenv("OLLAMA_MODELS") and (local / manifest_path(model)).is_file():
        return local
    return Path(os.getenv("OLLAMA_MODELS") or Path.home() / ".ollama/models")


class Engine:
    def __init__(self, threads, agent, stores, model=SMOL):
        self.model = model
        self.manifest = manifest_path(model)
        self.store = stores / ("agent-%02d" % agent)
        self.template = stores / "template"
        if not (self.store / self.manifest).exists():
            installed = installed_models(model)
            for source in (self.template, installed):
                if (source / self.manifest).is_file():
                    copy_weights(source, self.store, model)
                    break
            self.store.mkdir(parents=True, exist_ok=True)
        self.agent = agent

        self.keep_alive = 0
        self.calls = 0
        self.threads = threads
        self.port = local_port()
        self.base = "http://127.0.0.1:%s" % self.port
        # Each private runner would otherwise cache many previous prompts
        # (up to 8 GiB each on Windows). The game supplies its own memory.
        self.env = dict(os.environ, OLLAMA_HOST="127.0.0.1:%d" % self.port,
                        LLAMA_ARG_CACHE_RAM="0",
                        OLLAMA_MODELS=str(self.store.resolve()),
                        OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_NUM_PARALLEL="1",
                        OLLAMA_NO_CLOUD="1", OLLAMA_NOPRUNE="1",
                        OLLAMA_CONTEXT_LENGTH="512", OLLAMA_KEEP_ALIVE="0")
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
            with error:
                if 500 <= error.code < 600:
                    raise TemporaryOllamaError(f"Ollama HTTP {error.code}") from error
                raise RuntimeError("Ollama %s: %s" % (error.code, error.read(450).decode(errors="replace"))) from error
        except (OSError, http.client.IncompleteRead, json.JSONDecodeError) as error:
            raise TemporaryOllamaError(f"Ollama connection failed ({type(error).__name__})") from error

    def ensure(self):
        if self.model in {m["name"] for m in self.api("tags")["models"]}:
            return
        command = [executable(), "pull", self.model]
        try:
            subprocess.run(command, env=self.env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            if not recover_metadata(self.store, self.model):
                raise
            # Let Ollama verify and publish the complete model.
            subprocess.run(command, env=self.env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not (self.template / self.manifest).exists():
            copy_weights(self.store, self.template, self.model)

    def decide(self, request):
        if request["agent"] != self.agent or request["model"] != self.model:
            raise ValueError("Wrong agent or model.")
        schema = decision_schema(request)
        body = {"model": request["model"], "messages": request["messages"], "stream": False,
                "format": schema, "keep_alive": self.keep_alive, "think": False,
                "options": {"seed": request["seed"], "num_predict": 160 if "speech" in request else 80, "num_ctx": 2048,
                            "temperature": .82, "num_thread": self.threads}}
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


