"""One isolated Codex CLI session per villager, using ChatGPT sign-in."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from island import schema, valid_reply


class TemporaryFailure(RuntimeError):
    """Retry only the outstanding request, never a saved decision."""


def failure(result):
    # Never print raw CLI output, which may contain the villager's whole prompt.
    detail = str(result.stderr).lower() + " " + str(result.stdout).lower()
    for markers, reason in [
        (("usage limit", "usage_limit", "quota", "out of credits", "plan limit"), "usage limit reached"),
        (("unauthorized", "invalid_grant", "authentication failed", "401 unauthorized", "please log in"), "sign in again with codex login"),
        (("unsupported", "not supported", "invalid model", "model not found", "unexpected argument", "invalid value"), "check model, effort and CLI version"),
    ]:
        if any(m in detail for m in markers):
            raise RuntimeError("Codex decision failed · "+reason)
    reason="rate limited" if "429" in detail or "rate limit" in detail else "CLI exit "+str(result.returncode)
    raise TemporaryFailure("Codex decision failed · "+reason)


def recover(req, log_path, stop):
    delays=(5,15,45,120,300)
    def record(message):
        line=f"{time.strftime('%Y-%m-%d %H:%M:%S')} · villager {req['agent']} · request {req['seed']} · {message}"
        try:
            with log_path.open("a",encoding="utf-8") as log:
                print(line,file=log)
        except OSError:
            print("Could not write the Codex recovery log.",flush=True)

    for attempt in range(len(delays)+1):
        try:
            if stop.is_set():
                raise RuntimeError("Turn paused")
            answer=decide(req)
            try:
                reply=json.loads(answer["raw"])
            except (ValueError,TypeError):
                reply=None
            if not valid_reply(req,reply):
                raise TemporaryFailure("Codex returned an invalid decision")
            if attempt:
                record(f"Recovered on attempt {attempt+1}")
            return answer
        except TemporaryFailure as error:
            record(f"Attempt {attempt+1} · {error}")
            if attempt==len(delays):
                raise RuntimeError(f"{error}. Paused after {attempt+1} attempts.") from error
            delay=delays[attempt]
            print(f"{error} · retry {attempt+1}/{len(delays)} in {delay}s · Ctrl+C to pause",flush=True)
            if stop.wait(delay):
                raise RuntimeError("Turn paused") from error
        except RuntimeError as error:
            record(f"Paused · {error}")
            raise


def setting(key):
    config = Path(os.getenv("CODEX_HOME") or Path.home()/".codex")/"config.toml"
    if config.is_file():
        source = config.read_text(encoding="utf-8")
        try:
            import tomllib
        except ImportError:
            # Python 3.9/3.10 support the usual quoted top-level model setting.
            top = re.split(r"(?m)^\s*\[", source, maxsplit=1)[0]
            match = re.search(rf"""(?m)^\s*{key}\s*=\s*["']([^"']+)["']""", top)
            return match.group(1) if match else None
        else:
            return tomllib.loads(source).get(key)


def selected_effort():
    effort = os.getenv("FOUNDERS_EFFORT") or setting("model_reasoning_effort")
    if effort is None:
        return None
    if not isinstance(effort,str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", effort):
        raise ValueError("Invalid reasoning effort")
    return effort.lower()


def effort_label(world):
    if "reasoning_effort" not in world:
        return "CLI default (unrecorded)"
    return world["reasoning_effort"] or "CLI default"


def selected_model():
    model = os.getenv("FOUNDERS_MODEL") or setting("model")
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
        raise TemporaryFailure("Codex timed out") from None


def check_login(directory):
    status = invoke(["login", "status"], directory)
    if status.returncode and "not logged in" not in (status.stdout+status.stderr).lower():
        failure(status)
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
        effort = req.get("reasoning_effort")
        effort_args = ["--effort", effort] if effort else []
        result = invoke(["exec", *effort_args, "--ignore-user-config", "-c", 'forced_login_method="chatgpt"',
                         "--model", req["model"], "--ephemeral", "--no-read-memories",
                         "--no-subagents", "--web-search", "disabled", "--sandbox", "read-only",
                         "--skip-git-repo-check", "--output-schema", str(spec),
                         "--output-last-message", str(output), "-"], directory, prompt)
        if result.returncode or not output.is_file():
            failure(result)
        raw = output.read_text(encoding="utf-8")
    return dict(raw=raw, agent=req["agent"], model=req["model"], version="ChatGPT via Codex",
                call=req["seed"], pid=None, ms=round(1000*(time.monotonic()-start)),
                in_tokens=None, out_tokens=None)
