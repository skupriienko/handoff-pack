"""Data models for Agent-Handoff, Context-Cascade, Repo Bundler, and Symbios Reconciliation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import IntEnum, StrEnum
from typing import Any


class Severity(StrEnum):
    """Validation finding severity."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class CascadeLayer(IntEnum):
    """Hierarchical context-cascade layers L0 (pinned invariants) to L4 (optional)."""

    L0_SYSTEM = 0
    L1_DOMAIN = 1
    L2_SPEC = 2
    L3_CODE = 3
    L4_SCRATCH = 4


@dataclass(frozen=True, slots=True)
class ValidationFinding:
    """Single deterministic validation finding."""

    code: str
    severity: Severity
    message: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding."""
        return {"code": self.code, "severity": self.severity.value, "message": self.message}


@dataclass(frozen=True, slots=True)
class HandoffPacket:
    """Signed inter-agent handoff packet with capability scoping and TTL."""

    packet_id: str
    from_agent: str
    to_agent: str
    issued_at_epoch: int
    ttl_seconds: int
    allowed_tools: tuple[str, ...]
    allowed_paths: tuple[str, ...]
    payload: dict[str, Any]
    signature_hex: str = ""

    def canonical_body(self) -> dict[str, Any]:
        """Return deterministic unsigned body for HMAC-SHA256 signing."""
        return {
            "packet_id": self.packet_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "issued_at_epoch": self.issued_at_epoch,
            "ttl_seconds": self.ttl_seconds,
            "allowed_tools": list(self.allowed_tools),
            "allowed_paths": list(self.allowed_paths),
            "payload": self.payload,
        }

    def to_dict(self) -> dict[str, Any]:
        """Serialize full signed packet."""
        body = self.canonical_body()
        body["signature_hex"] = self.signature_hex
        return body


@dataclass(frozen=True, slots=True)
class HandoffVerifyResult:
    """Result of verifying an HMAC-SHA256 handoff packet."""

    valid: bool
    packet_id: str
    findings: list[ValidationFinding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize verification result."""
        return {
            "valid": self.valid,
            "packet_id": self.packet_id,
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass(frozen=True, slots=True)
class ContextItem:
    """Single context chunk for L0-L4 context-cascade packing."""

    item_id: str
    layer: CascadeLayer
    content: str
    priority: float = 1.0
    token_estimate: int | None = None

    def estimated_tokens(self) -> int:
        """Return deterministic token estimate (ceil(len / 4), min 1 if non-empty)."""
        if self.token_estimate is not None:
            return max(0, self.token_estimate)
        if not self.content:
            return 0
        return max(1, (len(self.content) + 3) // 4)


@dataclass(frozen=True, slots=True)
class PackedCascadeResult:
    """Result of L0-L4 greedy knapsack context packing."""

    token_budget: int
    used_tokens: int
    kept_ids: list[str]
    pruned_ids: list[str]
    l0_overflow: bool
    packed_text: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize packed cascade result."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class RepoBundleResult:
    """Result of deterministic repo-context bundling with secret redaction."""

    file_count: int
    total_bytes: int
    redaction_count: int
    files: list[str]
    bundle_text: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize repo bundle result."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SymbiosReconcileResult:
    """Result of Symbios inter-agent state continuity & contract reconciliation."""

    compatible: bool
    shared_keys: list[str]
    missing_in_target: list[str]
    ownership_conflicts: list[str]
    findings: list[ValidationFinding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize reconciliation result."""
        return {
            "compatible": self.compatible,
            "shared_keys": self.shared_keys,
            "missing_in_target": self.missing_in_target,
            "ownership_conflicts": self.ownership_conflicts,
            "findings": [f.to_dict() for f in self.findings],
        }
