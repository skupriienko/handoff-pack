"""Shared fixtures for agent-handoff-cascade test suite."""

from __future__ import annotations

import pytest

from agent_handoff_cascade.engine import sign_handoff_packet
from agent_handoff_cascade.models import HandoffPacket


@pytest.fixture
def sample_secret() -> str:
    """Return a test HMAC secret."""
    return "test-handoff-hmac-secret-2026"


@pytest.fixture
def signed_packet(sample_secret: str) -> HandoffPacket:
    """Return a valid signed HandoffPacket."""
    raw = HandoffPacket(
        packet_id="pkt-001",
        from_agent="coordinator",
        to_agent="squad-4",
        issued_at_epoch=1770000000,
        ttl_seconds=3600,
        allowed_tools=("read_file", "edit_file"),
        allowed_paths=("src/app", "tests"),
        payload={"task": "patch"},
    )
    return sign_handoff_packet(raw, sample_secret)
