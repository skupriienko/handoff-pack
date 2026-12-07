"""Unit tests for HMAC-SHA256 handoff, cycles, L0-L4 cascade, redaction, and Symbios."""

from __future__ import annotations

from pathlib import Path

from agent_handoff_cascade.engine import (
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    redact_secrets,
    verify_handoff_packet,
)
from agent_handoff_cascade.license_guard import check_license
from agent_handoff_cascade.models import CascadeLayer, ContextItem, HandoffPacket


def test_signed_handoff_verifies_within_ttl_and_scope(signed_packet: HandoffPacket, sample_secret: str) -> None:
    res = verify_handoff_packet(
        signed_packet,
        sample_secret,
        now_epoch=1770000100,
        requested_tool="read_file",
        requested_path="src/app/main.py",
    )
    assert res.valid is True
    assert res.findings == []


def test_cycle_detection_finds_deadlock() -> None:
    cycles = detect_handoff_cycles([("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")])
    assert len(cycles) == 1
    assert cycles[0] == ["a", "b", "c", "a"]


def test_context_cascade_pins_l0_and_prunes_l4() -> None:
    items = [
        ContextItem("sys", CascadeLayer.L0_SYSTEM, "A" * 40, priority=1.0),
        ContextItem("spec", CascadeLayer.L2_SPEC, "B" * 40, priority=2.0),
        ContextItem("scratch", CascadeLayer.L4_SCRATCH, "C" * 80, priority=0.5),
    ]
    packed = pack_context_cascade(items, token_budget=25)
    assert packed.l0_overflow is False
    assert "sys" in packed.kept_ids
    assert "spec" in packed.kept_ids
    assert "scratch" in packed.pruned_ids
    assert packed.used_tokens <= 25


def test_secret_redaction_and_repo_bundler(tmp_path: Path) -> None:
    aws_sample = "AKIA" + "IOSFODNN7EXAMPLE"
    gh_sample = "ghp_" + "1234567890abcdefghij123456"
    (tmp_path / "app.py").write_text(
        f'AWS="{aws_sample}"\nGH="{gh_sample}"\n',
        encoding="utf-8",
    )
    bundled = bundle_repo_context(tmp_path)
    assert bundled.file_count == 1
    assert bundled.redaction_count == 2
    assert aws_sample not in bundled.bundle_text
    assert "[REDACTED_SECRET]" in bundled.bundle_text

    clean, hits = redact_secrets("Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9")
    assert hits == 1
    assert "[REDACTED_SECRET]" in clean


def test_symbios_reconciliation_detects_conflicts_and_missing_keys() -> None:
    src = {
        "schema_version": "1.2",
        "required_keys": ["artifact_hash", "status"],
        "owned_paths": ["src/engine.py"],
        "state": {"artifact_hash": "abc", "status": "done"},
    }
    tgt = {
        "schema_version": "1.0",
        "owned_paths": ["src/engine.py", "tests/test_a.py"],
        "state": {"status": "ready"},
    }
    rec = reconcile_symbios_contracts(src, tgt)
    assert rec.compatible is False
    assert rec.missing_in_target == ["artifact_hash"]
    assert rec.ownership_conflicts == ["src/engine.py"]


def test_oss_license_guard() -> None:
    lic = check_license()
    assert lic.authorized is True
    assert lic.tier == "apache-2.0-oss"
