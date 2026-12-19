"""Quickstart demonstrating all four pillars of handoff-pack."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from handoff_pack import (
    CascadeLayer,
    ContextItem,
    HandoffPacket,
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    sign_handoff_packet,
    verify_handoff_packet,
)


def main() -> None:
    secret = "demo-shared-handoff-secret"  # noqa: S105
    now = int(time.time())

    # 1. Signed Handoff Packet + Least-Privilege Verification
    unsigned = HandoffPacket(
        packet_id="pkt-001",
        from_agent="planner",
        to_agent="coder",
        issued_at_epoch=now,
        ttl_seconds=300,
        allowed_tools=("read_file", "edit_file"),
        allowed_paths=("src/handoff_pack",),
        payload={"task": "implement feature"},
    )
    signed = sign_handoff_packet(unsigned, secret)
    ok = verify_handoff_packet(
        signed,
        secret,
        now_epoch=now + 10,
        requested_tool="edit_file",
        requested_path="src/handoff_pack/engine.py",
    )
    assert ok.valid, f"Expected valid handoff, got: {ok.findings}"  # noqa: S101

    denied = verify_handoff_packet(
        signed,
        secret,
        now_epoch=now + 10,
        requested_tool="run_shell",
    )
    assert not denied.valid  # noqa: S101

    # 2. Delegation Cycle Detection
    assert detect_handoff_cycles([("planner", "coder"), ("coder", "reviewer")]) == []  # noqa: S101
    cycles = detect_handoff_cycles([("planner", "coder"), ("coder", "planner")])
    assert len(cycles) == 1  # noqa: S101

    # 3. L0-L4 Context-Cascade Knapsack Packing
    items = [
        ContextItem(item_id="inv-1", layer=CascadeLayer.L0_SYSTEM, content="Never mutate prod", priority=100.0),
        ContextItem(item_id="spec-1", layer=CascadeLayer.L2_SPEC, content="API contract details", priority=5.0),
        ContextItem(item_id="scratch-1", layer=CascadeLayer.L4_SCRATCH, content="x" * 2000, priority=1.0),
    ]
    packed = pack_context_cascade(items, token_budget=64)
    assert "inv-1" in packed.kept_ids  # noqa: S101
    assert "scratch-1" in packed.pruned_ids  # noqa: S101
    assert not packed.l0_overflow  # noqa: S101

    # 4. Deterministic Repo Bundling with Secret Redaction
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text('API_KEY = "EXAMPLE_PLACEHOLDER_TOKEN"\nprint("ok")\n', encoding="utf-8")
        bundle = bundle_repo_context(root, max_bytes=8192)
        assert bundle.file_count == 1  # noqa: S101
        assert bundle.redaction_count == 1  # noqa: S101
        assert "[REDACTED_SECRET]" in bundle.bundle_text  # noqa: S101

    # 5. Symbios Contract Reconciliation
    source = {
        "schema_version": "1.0",
        "required_keys": ["repo_path", "branch"],
        "owned_paths": ["src/handoff_pack/engine.py"],
        "state": {"repo_path": ".", "branch": "main"},
    }
    target = {
        "schema_version": "1.1",
        "owned_paths": ["tests/unit/test_pillars.py"],
        "state": {"repo_path": ".", "branch": "main"},
    }
    rec = reconcile_symbios_contracts(source, target)
    assert rec.compatible  # noqa: S101
    assert rec.shared_keys == ["branch", "repo_path"]  # noqa: S101

    print("handoff-pack quickstart passed all 5 checks.")


if __name__ == "__main__":
    main()
