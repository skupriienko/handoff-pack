"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for agent-handoff-cascade."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from agent_handoff_cascade import __version__
from agent_handoff_cascade.engine import (
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    sign_handoff_packet,
    verify_handoff_packet,
)
from agent_handoff_cascade.models import CascadeLayer, ContextItem, HandoffPacket

PROTOCOL_VERSION = "2026-07-28"
MAX_MESSAGE_BYTES = 4 * 1024 * 1024  # 4 MiB guard

TOOLS: list[dict[str, Any]] = [
    {
        "name": "handoff_sign_and_verify",
        "description": "Sign an inter-agent HandoffPacket with HMAC-SHA256 or verify its signature, TTL, and scopes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["sign", "verify"], "default": "verify"},
                "packet": {"type": "object", "description": "HandoffPacket JSON object."},
                "secret": {"type": "string", "description": "HMAC-SHA256 shared secret."},
                "now_epoch": {"type": "integer"},
                "requested_tool": {"type": "string"},
                "requested_path": {"type": "string"},
            },
            "required": ["packet", "secret"],
        },
    },
    {
        "name": "handoff_detect_cycles",
        "description": "Detect deadlock cycles in a directed multi-agent handoff dependency graph.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "edges": {
                    "type": "array",
                    "items": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2},
                },
            },
            "required": ["edges"],
        },
    },
    {
        "name": "context_cascade_pack",
        "description": "Pack L0-L4 context items into a token budget using pinned L0 + greedy knapsack pruning.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"type": "object"}},
                "token_budget": {"type": "integer", "default": 4096},
            },
            "required": ["items", "token_budget"],
        },
    },
    {
        "name": "context_bundle_repo",
        "description": "Deterministically bundle repository files under root_dir with automatic secret redaction.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "root_dir": {"type": "string"},
                "max_bytes": {"type": "integer", "default": 131072},
            },
            "required": ["root_dir"],
        },
    },
    {
        "name": "symbios_reconcile_contracts",
        "description": "Reconcile two Symbios inter-agent state/contract snapshots for compatibility and conflicts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "object"},
                "target": {"type": "object"},
            },
            "required": ["source", "target"],
        },
    },
]


def _jsonrpc_result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_result(payload: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload)}],
        "isError": is_error,
    }


def _dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "handoff_sign_and_verify":
        p_raw = dict(args.get("packet") or {})
        pkt = HandoffPacket(
            packet_id=str(p_raw["packet_id"]),
            from_agent=str(p_raw["from_agent"]),
            to_agent=str(p_raw["to_agent"]),
            issued_at_epoch=int(p_raw["issued_at_epoch"]),
            ttl_seconds=int(p_raw["ttl_seconds"]),
            allowed_tools=tuple(str(x) for x in p_raw.get("allowed_tools", [])),
            allowed_paths=tuple(str(x) for x in p_raw.get("allowed_paths", [])),
            payload=dict(p_raw.get("payload", {})),
            signature_hex=str(p_raw.get("signature_hex", "")),
        )
        secret = str(args.get("secret", ""))
        mode = str(args.get("mode", "verify"))
        if mode == "sign":
            signed = sign_handoff_packet(pkt, secret)
            return _tool_text_result(signed.to_dict(), is_error=False)
        res = verify_handoff_packet(
            pkt,
            secret,
            now_epoch=int(args["now_epoch"]) if args.get("now_epoch") is not None else None,
            requested_tool=str(args["requested_tool"]) if args.get("requested_tool") is not None else None,
            requested_path=str(args["requested_path"]) if args.get("requested_path") is not None else None,
        )
        return _tool_text_result(res.to_dict(), is_error=not res.valid)

    if name == "handoff_detect_cycles":
        edges = [(str(e[0]), str(e[1])) for e in (args.get("edges") or [])]
        cycles = detect_handoff_cycles(edges)
        return _tool_text_result({"cycle_free": len(cycles) == 0, "cycles": cycles}, is_error=bool(cycles))

    if name == "context_cascade_pack":
        items = [
            ContextItem(
                item_id=str(it["item_id"]),
                layer=CascadeLayer(int(it["layer"])),
                content=str(it["content"]),
                priority=float(it.get("priority", 1.0)),
                token_estimate=int(it["token_estimate"]) if it.get("token_estimate") is not None else None,
            )
            for it in (args.get("items") or [])
        ]
        packed = pack_context_cascade(items, token_budget=int(args.get("token_budget", 4096)))
        return _tool_text_result(packed.to_dict(), is_error=False)

    if name == "context_bundle_repo":
        bundled = bundle_repo_context(
            Path(str(args.get("root_dir", "."))),
            max_bytes=int(args.get("max_bytes", 131072)),
        )
        return _tool_text_result(bundled.to_dict(), is_error=False)

    if name == "symbios_reconcile_contracts":
        rec = reconcile_symbios_contracts(dict(args.get("source") or {}), dict(args.get("target") or {}))
        return _tool_text_result(rec.to_dict(), is_error=not rec.compatible)

    raise KeyError(f"Unknown tool: {name}")


def handle_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Handle a single JSON-RPC 2.0 MCP request."""
    method = msg.get("method")
    req_id = msg.get("id")

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "agent-handoff-cascade", "version": __version__},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        params = msg.get("params")
        if not isinstance(params, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid params: expected object.")
        tool_name = params.get("name")
        if not isinstance(tool_name, str):
            return _jsonrpc_error(req_id, -32602, "Invalid params: missing tool name.")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid params: arguments must be an object.")
        try:
            result = _dispatch_tool(tool_name, arguments)
        except KeyError as exc:
            return _jsonrpc_error(req_id, -32601, str(exc))
        except (ValueError, TypeError) as exc:
            return _jsonrpc_error(req_id, -32602, str(exc))
        return _jsonrpc_result(req_id, result)

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> int:
    """Run the MCP stdio JSON-RPC 2.0 loop with a 4 MiB line guard."""
    for raw_line in stdin:
        if len(raw_line.encode("utf-8", errors="replace")) > MAX_MESSAGE_BYTES:
            err = _jsonrpc_error(None, -32600, f"Message exceeds {MAX_MESSAGE_BYTES} bytes limit.")
            stdout.write(json.dumps(err) + "\n")
            stdout.flush()
            continue

        stripped = raw_line.strip()
        if not stripped:
            continue

        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError as exc:
            err = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
            stdout.write(json.dumps(err) + "\n")
            stdout.flush()
            continue

        if not isinstance(payload, dict):
            err = _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")
            stdout.write(json.dumps(err) + "\n")
            stdout.flush()
            continue

        response = handle_request(payload)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()

    return 0


def main() -> int:
    """Entry point for agent-handoff-cascade-mcp."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
