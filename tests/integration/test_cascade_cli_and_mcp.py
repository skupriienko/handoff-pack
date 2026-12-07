"""Integration tests for CLI commands and MCP 2026-07-28 stdio JSON-RPC 2.0 server."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from agent_handoff_cascade import cli
from agent_handoff_cascade.mcp_server import PROTOCOL_VERSION, serve_stdio
from agent_handoff_cascade.models import HandoffPacket


def test_cli_all_subcommands(
    tmp_path: Path,
    signed_packet: HandoffPacket,
    sample_secret: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("HANDOFF_SECRET", sample_secret)
    pkt_file = tmp_path / "packet.json"
    pkt_file.write_text(json.dumps(signed_packet.to_dict()), encoding="utf-8")

    graph_file = tmp_path / "graph.json"
    graph_file.write_text(json.dumps([["a", "b"], ["b", "c"]]), encoding="utf-8")

    items_file = tmp_path / "items.json"
    items_file.write_text(
        json.dumps([{"item_id": "x", "layer": 0, "content": "rule"}]),
        encoding="utf-8",
    )

    src_file = tmp_path / "src.json"
    tgt_file = tmp_path / "tgt.json"
    src_file.write_text(json.dumps({"schema_version": "1.0", "required_keys": ["k"], "state": {"k": 1}}))
    tgt_file.write_text(json.dumps({"schema_version": "1.0", "state": {"k": 1}}))

    assert cli.main(["healthcheck", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "ok"

    assert cli.main(["verify-handoff", str(pkt_file), "--now", "1770000100", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True

    assert cli.main(["check-cycles", str(graph_file), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["cycle_free"] is True

    assert cli.main(["pack-context", str(items_file), "--budget", "100", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["kept_ids"] == ["x"]

    assert cli.main(["bundle-repo", str(tmp_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["file_count"] >= 4

    assert cli.main(["reconcile", str(src_file), str(tgt_file), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["compatible"] is True


def test_mcp_stdio_full_session(signed_packet: HandoffPacket, sample_secret: str) -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": PROTOCOL_VERSION}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "handoff_sign_and_verify",
                "arguments": {
                    "mode": "verify",
                    "packet": signed_packet.to_dict(),
                    "secret": sample_secret,
                    "now_epoch": 1770000100,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "handoff_detect_cycles",
                "arguments": {"edges": [["a", "b"], ["b", "c"]]},
            },
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout = io.StringIO()
    assert serve_stdio(stdin=stdin, stdout=stdout) == 0

    responses = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(responses) == 5
    assert responses[0]["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert responses[1]["result"] == {}
    assert len(responses[2]["result"]["tools"]) >= 4

    ver_payload = json.loads(responses[3]["result"]["content"][0]["text"])
    assert ver_payload["valid"] is True

    cyc_payload = json.loads(responses[4]["result"]["content"][0]["text"])
    assert cyc_payload["cycle_free"] is True
