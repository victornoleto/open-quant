"""Isolated `claude -p` for the knowledge-base layers: no user hooks, plugins, output style or MCP, no saved
session, no tool (or only Read on one folder), in a temporary cwd. Uses the Claude Code login: `--bare` would
require an API key."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

FENCE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


class LLMError(RuntimeError):
    """The call failed: non-zero exit, model error, timeout or missing JSON."""


@dataclass
class Result:
    data: dict | None
    text: str
    cost_usd: float
    input_tokens: int     # input + cache_read + cache_creation
    output_tokens: int
    seconds: float


def _json_in(text: str) -> dict | None:
    """A JSON object in a text answer: the whole text, inside ```json```, or from the first `{` to the last `}`."""
    found = FENCE.search(text)
    for candidate in (text, found[1] if found else "", text[text.find("{"):text.rfind("}") + 1]):
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return None


def call(prompt: str, *, system: str, model: str, schema: dict | None = None, read_dir: Path | None = None,
         timeout: int = 1800, run=subprocess.run) -> Result:
    """One call; the prompt goes through stdin. With `schema`, `data` is the JSON validated by claude (or, when it
    does not come, the JSON found in the text). With `read_dir`, only the Read tool, and only on that folder."""
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--system-prompt", system,
           "--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence",
           "--tools", "Read" if read_dir else ""]
    if read_dir:
        cmd += ["--add-dir", str(read_dir)]
    if schema is not None:
        cmd += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="oq-brain-llm-") as cwd:
        try:
            proc = run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise LLMError(f"timed out ({timeout} s)") from e
        except OSError as e:
            raise LLMError(f"claude did not run: {e}; check that it is on PATH and logged in") from e
    try:
        out = json.loads(proc.stdout)
    except ValueError:
        out = None
    if not isinstance(out, dict) or proc.returncode != 0 or out.get("is_error"):
        detail = out.get("result") if isinstance(out, dict) else None
        raise LLMError(detail or (proc.stderr or "").strip()[-500:] or f"exit code {proc.returncode}")
    text = out.get("result") or ""
    data = out.get("structured_output") if schema is not None else None
    if schema is not None and not isinstance(data, dict):
        data = _json_in(text)
        if data is None:
            raise LLMError(f"answer without a JSON object: {text[:200]!r}")
    usage = out.get("usage") or {}
    return Result(data, text, float(out.get("total_cost_usd") or 0.0),
                  sum(int(usage.get(k) or 0) for k in
                      ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
                  int(usage.get("output_tokens") or 0), (out.get("duration_ms") or 0) / 1000)
