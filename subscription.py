"""One isolated Codex CLI session per villager, using ChatGPT sign-in."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from island import schema


def selected_model():
    model = os.getenv("FOUNDERS_MODEL")
    config = Path(os.getenv("CODEX_HOME") or Path.home()/".codex")/"config.toml"
    if not model and config.is_file():
        source = config.read_text(encoding="utf-8")
        try:
            import tomllib
        except ImportError:
            # Python 3.9/3.10 support the usual quoted top-level model setting.
            top = re.split(r"(?m)^\s*\[", source, maxsplit=1)[0]
            match = re.search(r"""(?m)^\s*model\s*=\s*["']([^"']+)["']""", top)
            model = match.group(1) if match else None
        else:
            model = tomllib.loads(source).get("model")
    if not model:
        raise RuntimeError("Set a default Codex model or set FOUNDERS_MODEL to your Codex model ID")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model):
        raise ValueError("Invalid Codex model ID")
    return model


def invoke(args, directory, prompt=None):
    cli = shutil.which("codex")
    if not cli:
        raise RuntimeError("Install the Codex CLI and run codex login with ChatGPT")
    env = {k:v for k,v in os.environ.items()
           if k == "CODEX_HOME" or not k.upper().startswith(("OPENAI_", "CODEX_", "AZURE_OPENAI_"))}
    try:
        return subprocess.run([cli, *args], cwd=directory, env=env, input=prompt,
                              capture_output=True, encoding="utf-8", errors="replace",
                              timeout=180 if prompt else 15)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Codex timed out. Check your connection and usage") from None


def check_login(directory):
    status = invoke(["login", "status"], directory)
    if status.returncode or "Logged in using ChatGPT" not in (status.stdout+"\n"+status.stderr).splitlines():
        raise RuntimeError("Run codex login and sign in with ChatGPT. API keys are disabled here")


def decide(req):
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as directory:
        check_login(directory)
        spec = Path(directory)/"schema.json"
        output = Path(directory)/"decision.json"
        spec.write_text(json.dumps(schema(req)), encoding="utf-8")
        prompt = "Choose a simulation move using only this information. Use no tools. Return only JSON.\n"
        prompt += "\n".join(m["content"] for m in req["messages"])
        result = invoke(["exec", "--ignore-user-config", "-c", 'forced_login_method="chatgpt"',
                         "--model", req["model"], "--ephemeral", "--no-read-memories",
                         "--no-subagents", "--web-search", "disabled", "--sandbox", "read-only",
                         "--skip-git-repo-check", "--output-schema", str(spec),
                         "--output-last-message", str(output), "-"], directory, prompt)
        if result.returncode or not output.is_file():
            raise RuntimeError("Codex decision failed. Check CLI version, model access and plan limits")
        raw = output.read_text(encoding="utf-8")
    return dict(raw=raw, agent=req["agent"], model=req["model"], version="ChatGPT via Codex",
                call=req["seed"], pid=None, ms=round(1000*(time.monotonic()-start)),
                in_tokens=None, out_tokens=None)
