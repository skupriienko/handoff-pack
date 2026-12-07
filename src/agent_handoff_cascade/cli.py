"""Command-line interface for agent-handoff-cascade."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from agent_handoff_cascade import __version__
from agent_handoff_cascade.engine import (
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    verify_handoff_packet,
)
from agent_handoff_cascade.models import CascadeLayer, ContextItem, HandoffPacket


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-handoff-cascade",
        description="Agent-Ops Context & Handoff Suite (Handoff, Context-Cascade, Repo-Bundler, Symbios)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_vh = sub.add_parser("verify-handoff", help="Verify an HMAC-SHA256 signed handoff packet JSON")
    p_vh.add_argument("packet_path", type=Path, help="Path to handoff packet JSON")
    p_vh.add_argument("--secret-env", default="HANDOFF_SECRET", help="Env var holding HMAC secret")
    p_vh.add_argument("--tool", default=None, help="Requested tool to check against allowed_tools")
    p_vh.add_argument("--path", default=None, help="Requested path to check against allowed_paths")
    p_vh.add_argument("--now", type=int, default=None, help="Override current epoch seconds")
    p_vh.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_cy = sub.add_parser("check-cycles", help="Detect deadlock cycles in a handoff graph JSON")
    p_cy.add_argument("graph_path", type=Path, help="Path to JSON list of [from_agent, to_agent] edges")
    p_cy.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_pk = sub.add_parser("pack-context", help="Pack L0-L4 context items JSON into token budget")
    p_pk.add_argument("items_path", type=Path, help="Path to JSON list of context items")
    p_pk.add_argument("--budget", type=int, default=4096, help="Token budget")
    p_pk.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_bd = sub.add_parser("bundle-repo", help="Deterministically bundle repository files with secret redaction")
    p_bd.add_argument("root_dir", type=Path, help="Repository directory to bundle")
    p_bd.add_argument("--max-bytes", type=int, default=131072, help="Maximum bundle byte size")
    p_bd.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_rc = sub.add_parser("reconcile", help="Reconcile two Symbios agent state/contract JSON files")
    p_rc.add_argument("source_path", type=Path, help="Source agent contract JSON")
    p_rc.add_argument("target_path", type=Path, help="Target agent contract JSON")
    p_rc.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    p_hc = sub.add_parser("healthcheck", help="Check CLI readiness")
    p_hc.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    return parser


def _packet_from_dict(data: dict[str, Any]) -> HandoffPacket:
    return HandoffPacket(
        packet_id=str(data["packet_id"]),
        from_agent=str(data["from_agent"]),
        to_agent=str(data["to_agent"]),
        issued_at_epoch=int(data["issued_at_epoch"]),
        ttl_seconds=int(data["ttl_seconds"]),
        allowed_tools=tuple(str(x) for x in data.get("allowed_tools", [])),
        allowed_paths=tuple(str(x) for x in data.get("allowed_paths", [])),
        payload=dict(data.get("payload", {})),
        signature_hex=str(data.get("signature_hex", "")),
    )


def main(argv: list[str] | None = None) -> int:
    """Entry point for agent-handoff-cascade CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "healthcheck":
        payload = {"status": "ok", "version": __version__, "pillars": ["handoff", "cascade", "bundler", "symbios"]}
        if args.as_json:
            print(json.dumps(payload))
        else:
            print(f"agent-handoff-cascade {__version__} OK")
        return 0

    if args.command == "verify-handoff":
        if not args.packet_path.is_file():
            print(f"Error: file not found: {args.packet_path}", file=sys.stderr)
            return 2
        pkt = _packet_from_dict(json.loads(args.packet_path.read_text(encoding="utf-8")))
        secret = os.environ.get(args.secret_env, "")
        res = verify_handoff_packet(
            pkt,
            secret,
            now_epoch=args.now,
            requested_tool=args.tool,
            requested_path=args.path,
        )
        if args.as_json:
            print(json.dumps(res.to_dict()))
        else:
            print(f"Handoff {res.packet_id}: {'VALID' if res.valid else 'INVALID'}")
        return 0 if res.valid else 1

    if args.command == "check-cycles":
        if not args.graph_path.is_file():
            print(f"Error: file not found: {args.graph_path}", file=sys.stderr)
            return 2
        raw_edges = json.loads(args.graph_path.read_text(encoding="utf-8"))
        edges = [(str(e[0]), str(e[1])) for e in raw_edges]
        cycles = detect_handoff_cycles(edges)
        out = {"cycle_free": len(cycles) == 0, "cycles": cycles}
        if args.as_json:
            print(json.dumps(out))
        else:
            print(f"Cycles found: {len(cycles)}")
        return 0 if not cycles else 1

    if args.command == "pack-context":
        if not args.items_path.is_file():
            print(f"Error: file not found: {args.items_path}", file=sys.stderr)
            return 2
        raw_items = json.loads(args.items_path.read_text(encoding="utf-8"))
        items = [
            ContextItem(
                item_id=str(it["item_id"]),
                layer=CascadeLayer(int(it["layer"])),
                content=str(it["content"]),
                priority=float(it.get("priority", 1.0)),
                token_estimate=int(it["token_estimate"]) if it.get("token_estimate") is not None else None,
            )
            for it in raw_items
        ]
        packed = pack_context_cascade(items, token_budget=args.budget)
        if args.as_json:
            print(json.dumps(packed.to_dict()))
        else:
            print(packed.packed_text)
        return 0

    if args.command == "bundle-repo":
        if not args.root_dir.is_dir():
            print(f"Error: directory not found: {args.root_dir}", file=sys.stderr)
            return 2
        bundled = bundle_repo_context(args.root_dir, max_bytes=args.max_bytes)
        if args.as_json:
            print(json.dumps(bundled.to_dict()))
        else:
            print(bundled.bundle_text)
        return 0

    if args.command == "reconcile":
        if not args.source_path.is_file() or not args.target_path.is_file():
            print("Error: contract file not found.", file=sys.stderr)
            return 2
        src = json.loads(args.source_path.read_text(encoding="utf-8"))
        tgt = json.loads(args.target_path.read_text(encoding="utf-8"))
        rec = reconcile_symbios_contracts(src, tgt)
        if args.as_json:
            print(json.dumps(rec.to_dict()))
        else:
            print(f"Symbios Compatible: {rec.compatible}")
        return 0 if rec.compatible else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
