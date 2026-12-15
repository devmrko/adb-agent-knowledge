import asyncio
import json
import subprocess
import sys
from types import SimpleNamespace

from scripts.install_memory_hook import configure
from scripts.memory_prompt_hook import collect, scopes_for


class Session:
    def __init__(self, fail=False, rules=None):
        self.calls = []
        self.fail = fail
        self.rules = (
            rules
            if rules is not None
            else [
                {
                    "id": "formal",
                    "title": "존댓말",
                    "instruction": "존댓말을 사용한다",
                    "scope": "global",
                    "enabled": True,
                },
                {
                    "id": "p",
                    "title": "프로젝트",
                    "instruction": "프로젝트 규칙",
                    "scope": "project:test",
                    "enabled": True,
                },
                {
                    "id": "off",
                    "title": "꺼짐",
                    "instruction": "꺼진 규칙",
                    "scope": "global",
                    "enabled": False,
                },
            ]
        )

    async def call_tool(self, name, args):
        self.calls.append((name, args))
        result = {"knowledge_principles": {"version": 2, "rules": self.rules}}[name]
        return SimpleNamespace(isError=self.fail, structuredContent=result)


def test_only_principles_for_current_scopes_without_sending_prompt():
    config = {"scope_roots": {"/work/project": "project:test"}}
    session = Session()
    result, calls = asyncio.run(
        collect(session, {"prompt": "password=do-not-send", "cwd": "/work/project"}, config)
    )
    assert calls == ["knowledge_principles"]
    assert session.calls == [("knowledge_principles", {})]
    assert result == {
        "user_principles": {
            "version": 2,
            "rules": [
                {"title": "존댓말", "instruction": "존댓말을 사용한다"},
                {"title": "프로젝트", "instruction": "프로젝트 규칙", "scope": "project:test"},
            ],
        }
    }
    result, _ = asyncio.run(collect(Session(), {"prompt": "x", "cwd": "/work"}, config))
    assert [r["title"] for r in result["user_principles"]["rules"]] == ["존댓말"]
    assert scopes_for("/work/project-other", config) == ["global"]


def test_merge_uninstall_preserve_other_hooks(tmp_path):
    p = tmp_path / "settings.json"
    p.write_text(
        json.dumps(
            {
                "other": "keep",
                "hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "existing"}]}]},
            }
        )
    )
    command = "/python /repo/scripts/memory_prompt_hook.py"
    configure(p, command)
    configure(p, command)
    data = json.loads(p.read_text())
    assert data["other"] == "keep"
    assert len(data["hooks"]["UserPromptSubmit"]) == 2
    configure(p, command, remove=True)
    assert json.loads(p.read_text())["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"] == "existing"


def test_invalid_input_and_dead_mcp_block_without_secret_leak(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps({"mcp_command": ["/nonexistent/private-secret"], "audit_dir": str(tmp_path)})
    )
    for payload in [
        "{",
        json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "hello", "cwd": "/work"}),
    ]:
        result = subprocess.run(
            [sys.executable, "scripts/memory_prompt_hook.py", "--config", str(config)],
            input=payload,
            text=True,
            capture_output=True,
            timeout=15,
        )
        assert json.loads(result.stdout)["decision"] == "block"
        assert "private-secret" not in result.stdout + result.stderr
    audit = (tmp_path / "prompt-hook.jsonl").read_text()
    assert "hello" not in audit


def test_timeout_blocks(tmp_path):
    launcher = tmp_path / "hang.py"
    launcher.write_text("import time; time.sleep(30)")
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(
            {"mcp_command": [sys.executable, str(launcher)], "timeout_seconds": 1, "audit_dir": str(tmp_path)}
        )
    )
    result = subprocess.run(
        [sys.executable, "scripts/memory_prompt_hook.py", "--config", str(config)],
        input=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "hello", "cwd": "/work"}),
        text=True,
        capture_output=True,
        timeout=8,
    )
    assert json.loads(result.stdout)["decision"] == "block"


def test_explicit_related_scopes_and_validation():
    import pytest

    config = {
        "scope_roots": {
            "/work": ["project:legacy", "project:public", "project:legacy"],
            "/work/independent": "project:other",
        }
    }
    assert scopes_for("/work/child", config) == ["global", "project:legacy", "project:public"]
    assert scopes_for("/work/independent", config) == ["global", "project:other"]
    assert scopes_for("/elsewhere", config) == ["global"]
    for value in [[], [None], ["global"], ["project:"], ["project:has space"], ["project:x"] * 11]:
        with pytest.raises(ValueError):
            scopes_for("/work", {"scope_roots": {"/work": value}})


def test_http_token_file_must_be_private(tmp_path):
    import pytest

    from scripts.memory_prompt_hook import http_headers

    token = tmp_path / "token"
    token.write_text("km-abc\n")
    token.chmod(0o600)
    assert http_headers({"mcp_token_file": str(token)}) == {"Authorization": "Bearer km-abc"}
    token.chmod(0o644)
    with pytest.raises(ValueError):
        http_headers({"mcp_token_file": str(token)})
    token.write_text("\n")
    token.chmod(0o600)
    with pytest.raises(ValueError):
        http_headers({"mcp_token_file": str(token)})
