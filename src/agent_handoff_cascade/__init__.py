"""Agent-Ops Context & Handoff Suite: handoff, context-cascade, repo-bundler, Symbios."""

from __future__ import annotations

from agent_handoff_cascade.engine import (
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    redact_secrets,
    sign_handoff_packet,
    verify_handoff_packet,
)
from agent_handoff_cascade.license_guard import LicenseStatus, check_license
from agent_handoff_cascade.models import (
    CascadeLayer,
    ContextItem,
    HandoffPacket,
    HandoffVerifyResult,
    PackedCascadeResult,
    RepoBundleResult,
    Severity,
    SymbiosReconcileResult,
    ValidationFinding,
)

__version__ = "1.0.0"

__all__ = [
    "CascadeLayer",
    "ContextItem",
    "HandoffPacket",
    "HandoffVerifyResult",
    "LicenseStatus",
    "PackedCascadeResult",
    "RepoBundleResult",
    "Severity",
    "SymbiosReconcileResult",
    "ValidationFinding",
    "__version__",
    "bundle_repo_context",
    "check_license",
    "detect_handoff_cycles",
    "pack_context_cascade",
    "reconcile_symbios_contracts",
    "redact_secrets",
    "sign_handoff_packet",
    "verify_handoff_packet",
]
