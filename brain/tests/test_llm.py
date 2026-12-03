"""Isolated `claude -p` call: command line, result parsing and errors, without running claude."""
import json
import subprocess
from pathlib import Path

import pytest

from oq_brain import llm

OUT = {"type": "result", "is_error": False, "result": "", "total_cost_usd": 0.12, "duration_ms": 3400,
       "usage": {"input_tokens": 100, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 0,
                 "output_tokens": 50}, "structured_output": {"ok": True}}


def _fake(out, seen, code=0):
    def run(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        return subprocess.CompletedProcess(cmd, code, json.dumps(out), "stderr text")
    return run


def test_call_is_isolated_and_parses_cost_tokens_and_data():
    seen = {}
    r = llm.call("hi", system="S", model="claude-sonnet-5-5", schema={"type": "object"}, run=_fake(OUT, seen))
    assert (r.data, r.cost_usd, r.input_tokens, r.output_tokens, r.seconds) == ({"ok": True}, 0.12, 1000, 50, 3.4)
    cmd = seen["cmd"]
    assert {"-p", "--strict-mcp-config", "--no-session-persistence"} <= set(cmd)
    assert cmd[cmd.index("--setting-sources") + 1] == "project,local" and cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--model") + 1] == "claude-sonnet-5-5" and cmd[cmd.index("--system-prompt") + 1] == "S"
    assert json.loads(cmd[cmd.index("--json-schema") + 1]) == {"type": "object"}
    assert "--add-dir" not in cmd
    assert seen["input"] == "hi" and not Path(seen["cwd"]).exists()


def test_without_schema_data_is_none_and_text_is_kept():
    r = llm.call("x", system="S", model="m", run=_fake({**OUT, "result": "plain"}, {}))
    assert (r.data, r.text) == (None, "plain")


def test_missing_usage_fields_count_as_zero():
    out = {"is_error": False, "result": "ok"}
    r = llm.call("x", system="S", model="m", run=_fake(out, {}))
    assert (r.cost_usd, r.input_tokens, r.output_tokens, r.seconds) == (0.0, 0, 0, 0.0)


def test_read_dir_enables_only_read_on_that_folder(tmp_path):
    seen = {}
    llm.call("x", system="S", model="m", read_dir=tmp_path, run=_fake(OUT, seen))
    cmd = seen["cmd"]
    assert cmd[cmd.index("--tools") + 1] == "Read" and cmd[cmd.index("--add-dir") + 1] == str(tmp_path)


def test_error_result_raises():
    with pytest.raises(llm.LLMError, match="boom"):
        llm.call("x", system="S", model="m", run=_fake({**OUT, "is_error": True, "result": "boom"}, {}))


def test_nonzero_exit_without_json_raises_with_stderr_tail():
    def run(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 1, "", "line 1\nNot logged in")
    with pytest.raises(llm.LLMError, match="Not logged in"):
        llm.call("x", system="S", model="m", run=run)


def test_nonzero_exit_without_output_raises_with_exit_code():
    def run(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 3, "[]", "")
    with pytest.raises(llm.LLMError, match="exit code 3"):
        llm.call("x", system="S", model="m", run=run)


def test_timeout_raises_llm_error():
    def run(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    with pytest.raises(llm.LLMError, match="timed out"):
        llm.call("x", system="S", model="m", timeout=5, run=run)


@pytest.mark.parametrize("result, data", [
    ('```json\n{"a": 1}\n```', {"a": 1}),
    ('{"a": 2}', {"a": 2}),
    ('Here it is: {"a": 3} done', {"a": 3}),
])
def test_schema_without_structured_output_falls_back_to_result_text(result, data):
    out = {**OUT, "structured_output": None, "result": result}
    assert llm.call("x", system="S", model="m", schema={"type": "object"}, run=_fake(out, {})).data == data


@pytest.mark.parametrize("result", ["no idea", "[1, 2]"])
def test_schema_without_any_json_object_raises(result):
    out = {**OUT, "structured_output": None, "result": result}
    with pytest.raises(llm.LLMError, match="JSON"):
        llm.call("x", system="S", model="m", schema={"type": "object"}, run=_fake(out, {}))


def test_missing_claude_binary_is_llm_error():
    """Under a systemd timer PATH is short: a missing claude fails the unit, it does not crash the run."""
    def run(*a, **kw):
        raise FileNotFoundError(2, "No such file or directory", "claude")
    with pytest.raises(llm.LLMError, match="claude did not run"):
        llm.call("p", system="s", model="m", run=run)
