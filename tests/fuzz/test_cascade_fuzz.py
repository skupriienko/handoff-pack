"""Fuzz tests for zero/negative budgets, empty inputs, and MCP 4 MiB frame guard."""

from __future__ import annotations

import io
import json

from agent_handoff_cascade.engine import detect_handoff_cycles, pack_context_cascade, redact_secrets
from agent_handoff_cascade.mcp_server import MAX_MESSAGE_BYTES, serve_stdio
from agent_handoff_cascade.models import CascadeLayer, ContextItem


def test_fuzz_extreme_budgets_and_empty_inputs() -> None:
    assert detect_handoff_cycles([]) == []
    clean, hits = redact_secrets("")
    assert clean == "" and hits == 0
    packed = pack_context_cascade([ContextItem("a", CascadeLayer.L0_SYSTEM, "hello")], token_budget=-10)
    assert packed.l0_overflow is True
    assert packed.kept_ids == ["a"]


def test_fuzz_mcp_4mib_guard_and_bad_json() -> None:
    oversized = "x" * (MAX_MESSAGE_BYTES + 128)
    stdin = io.StringIO(oversized + "\n{bad-json}\n[]\n")
    stdout = io.StringIO()
    assert serve_stdio(stdin=stdin, stdout=stdout) == 0
    lines = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(lines) == 3
    assert lines[0]["error"]["code"] == -32600
    assert lines[1]["error"]["code"] == -32700
    assert lines[2]["error"]["code"] == -32600
