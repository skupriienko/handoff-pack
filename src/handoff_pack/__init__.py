"""Agent-Ops Context & Handoff Suite: handoff, context-cascade, repo-bundler, Symbios."""

from __future__ import annotations

from handoff_pack.engine import (
    bundle_repo_context,
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
    redact_secrets,
    sign_handoff_packet,
    verify_handoff_packet,
)
from handoff_pack.license_guard import LicenseStatus, check_license
from handoff_pack.models import (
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

__version__ = "1.0.1"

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
