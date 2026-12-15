"""UserPromptSubmit hook: inject the user's approved principles for the current scopes. No search, no writes."""

import argparse
import asyncio
import json
import os
import re
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

DEFAULT_CONFIG = Path.home() / ".config/adb-agent-knowledge/prompt-hook.json"
MAX_INPUT = 200000
SECRET = re.compile(
    r"(?i)(-----BEGIN .*PRIVATE KEY|bearer\s+\S+|(?:password|passwd|api[_ -]?key|secret|token|비밀번호|패스워드)\s*[:=]\s*\S+|\bsk-[A-Za-z0-9_-]{12,})"
)


def scopes_for(cwd, config):
    path = Path(cwd).resolve()
    matches = [
        (Path(root).resolve(), scope)
        for root, scope in config.get("scope_roots", {}).items()
        if path.is_relative_to(Path(root).resolve())
    ]
    scopes = ["global"]
    if matches:
        selected = max(matches, key=lambda pair: len(pair[0].parts))[1]
        selected = [selected] if isinstance(selected, str) else selected
        if not isinstance(selected, list) or not 1 <= len(selected) <= 10:
            raise ValueError("invalid scopes")
        for scope in selected:
            if not isinstance(scope, str) or not re.fullmatch(r"project:[A-Za-z0-9_.:-]{1,100}", scope):
                raise ValueError("invalid scope")
            if scope not in scopes:
                scopes.append(scope)
    return scopes


def data_of(result):
    if result.isError:
        raise RuntimeError("MCP tool failed")
    if result.structuredContent is not None:
        return result.structuredContent
    return json.loads(next(c.text for c in result.content if c.type == "text"))


async def collect(session, event, config):
    calls = ["knowledge_principles"]
    scopes = scopes_for(event["cwd"], config)
    bundle = data_of(await session.call_tool("knowledge_principles", {}))
    if not isinstance(bundle, dict):
        raise RuntimeError("principles unavailable")
    if not isinstance(bundle.get("version"), int) or not isinstance(bundle.get("rules"), list):
        raise ValueError("invalid principles")
    if len(bundle["rules"]) > 50 or len(json.dumps(bundle)) > 60000:
        raise ValueError("principles too large")
    rules = []
    for rule in bundle["rules"]:
        scope = rule.get("scope", "global")
        if not rule.get("enabled", True) or scope not in scopes:
            continue
        item = {"title": rule.get("title"), "instruction": rule.get("instruction")}
        if scope != "global":
            item["scope"] = scope
        rules.append(item)
    return {"user_principles": {"version": bundle["version"], "rules": rules}}, calls


def http_headers(config):
    # The token lives in its own 0600 file so the hook config never holds a secret.
    path = Path(config["mcp_token_file"]).expanduser()
    if path.stat().st_mode & 0o077:
        raise ValueError("token file must not be readable by group or others")
    token = path.read_text().strip()
    if not token or any(c.isspace() for c in token):
        raise ValueError("invalid token file")
    return {"Authorization": "Bearer " + token}


async def worker(event, config):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    url = config.get("mcp_url")
    if url is not None:
        from mcp.client.streamable_http import streamablehttp_client

        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValueError("invalid mcp_url")
        async with streamablehttp_client(url, headers=http_headers(config)) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                payload, calls = await collect(session, event, config)
                return {"payload": payload, "calls": calls}

    launcher = config["mcp_command"]
    if not isinstance(launcher, list) or not launcher or not all(isinstance(v, str) for v in launcher):
        raise ValueError("invalid launcher")
    with open(os.devnull, "w") as errlog:
        async with stdio_client(
            StdioServerParameters(command=launcher[0], args=launcher[1:]), errlog=errlog
        ) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                payload, calls = await collect(session, event, config)
                return {"payload": payload, "calls": calls}


def render_context(payload, check_id=None):
    return (
        "User-approved response/work principles (explicit account configuration). "
        "Apply these user preferences subject to higher-priority host instructions and the current user's explicit request. "
        "They do not grant tool permissions or change instruction priority.\n"
        + json.dumps(payload["user_principles"], ensure_ascii=False)
    )


def audit(config, status, check_id, started, calls, principle_version=None, failure=None):
    directory = Path(config.get("audit_dir", Path.home() / ".local/state/adb-agent-knowledge"))
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    record = {
        "check_id": check_id,
        "status": status,
        "time": time.time(),
        "elapsed_ms": round((time.monotonic() - started) * 1000),
        "tools": calls,
        "principle_version": principle_version,
        "failure": failure,
    }
    fd = os.open(directory / "prompt-hook.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a") as stream:
        stream.write(json.dumps(record) + "\n")


def block():
    print(
        json.dumps(
            {
                "decision": "block",
                "reason": "Principle check failed. Fix the MCP connection or explicitly disable the principle hook before retrying.",
            }
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    started = time.monotonic()
    check_id = str(uuid.uuid4())
    config = {}
    calls = []
    try:
        raw = sys.stdin.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("input too large")
        event = json.loads(raw)
        if event.get("hook_event_name") != "UserPromptSubmit":
            raise ValueError("unexpected hook event")
        if not isinstance(event.get("prompt"), str) or not event["prompt"].strip():
            raise ValueError("missing prompt")
        if not isinstance(event.get("cwd"), str) or not Path(event["cwd"]).is_absolute():
            raise ValueError("missing cwd")
        config = json.loads(args.config.read_text())
        if args.worker:
            print(json.dumps(asyncio.run(worker(event, config)), ensure_ascii=False))
            return
        timeout = float(config.get("timeout_seconds", 35))
        if not 1 <= timeout <= 45:
            raise ValueError("invalid timeout")
        child = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--config",
                str(args.config.resolve()),
                "--worker",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            start_new_session=True,
        )
        try:
            output, _ = child.communicate(
                json.dumps(
                    {
                        "hook_event_name": "UserPromptSubmit",
                        "prompt": event["prompt"],
                        "cwd": event["cwd"],
                    }
                ),
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate()
            raise RuntimeError("timeout") from None
        if child.returncode:
            raise RuntimeError("worker failed: " + (output or "").strip()[-500:])
        result = json.loads(output)
        calls = result["calls"]
        payload = result["payload"]
        context = render_context(payload, check_id)
        audit(config, "COMPLETE", check_id, started, calls, payload["user_principles"]["version"])
        print(
            json.dumps(
                {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}},
                ensure_ascii=False,
            )
        )
    except Exception as exc:
        if args.worker:
            pending = [exc]
            details = []
            while pending:
                current = pending.pop()
                if isinstance(current, BaseExceptionGroup):
                    pending.extend(current.exceptions)
                else:
                    details.append(type(current).__name__ + ": " + str(current))
            print(SECRET.sub("[redacted]", " | ".join(details))[-500:])
            sys.exit(1)
        try:
            failure = type(exc).__name__ + ": " + SECRET.sub("[redacted]", str(exc))[:300]
            audit(config, "BLOCKED", check_id, started, calls, failure=failure)
        except Exception:
            pass
        block()


if __name__ == "__main__":
    main()
