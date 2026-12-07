"""Mutation tests verifying tampered handoffs, expired TTLs, and scope escapes are rejected."""

from __future__ import annotations

from dataclasses import replace

from agent_handoff_cascade.engine import verify_handoff_packet
from agent_handoff_cascade.models import HandoffPacket


def test_mutation_tampered_payload_fails_hmac(signed_packet: HandoffPacket, sample_secret: str) -> None:
    tampered = replace(signed_packet, payload={"task": "exfiltrate"})
    res = verify_handoff_packet(tampered, sample_secret, now_epoch=1770000100)
    assert res.valid is False
    assert any(f.code == "HANDOFF_INVALID_SIGNATURE" for f in res.findings)


def test_mutation_expired_ttl_rejected(signed_packet: HandoffPacket, sample_secret: str) -> None:
    res = verify_handoff_packet(signed_packet, sample_secret, now_epoch=1770003601)
    assert res.valid is False
    assert any(f.code == "HANDOFF_TTL_EXPIRED" for f in res.findings)


def test_mutation_path_traversal_and_tool_escape_denied(signed_packet: HandoffPacket, sample_secret: str) -> None:
    res = verify_handoff_packet(
        signed_packet,
        sample_secret,
        now_epoch=1770000100,
        requested_tool="run_command",
        requested_path="src/app/../../etc/passwd",
    )
    assert res.valid is False
    codes = {f.code for f in res.findings}
    assert "HANDOFF_TOOL_SCOPE_DENIED" in codes
    assert "HANDOFF_PATH_SCOPE_DENIED" in codes
