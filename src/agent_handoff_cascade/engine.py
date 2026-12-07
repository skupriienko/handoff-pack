"""Core 4-pillar engine: agent-handoff, context-cascade, repo-bundler, and Symbios."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from pathlib import Path
from typing import Any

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

_SKIP_DIRS = frozenset(
    {
        ".git",
        "__pycache__",
        ".venv",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "node_modules",
        "dist",
        "build",
    }
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}\b"),
    re.compile(r"(?i)\b(api_key|secret_key|access_token|password)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{8,}['\"]?"),
)


def _canonical_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign_handoff_packet(packet: HandoffPacket, secret: str) -> HandoffPacket:
    """Sign a HandoffPacket using HMAC-SHA256 over its canonical JSON body."""
    if not secret:
        raise ValueError("Signing secret must be non-empty.")
    sig = hmac.new(secret.encode("utf-8"), _canonical_json(packet.canonical_body()), hashlib.sha256).hexdigest()
    return HandoffPacket(
        packet_id=packet.packet_id,
        from_agent=packet.from_agent,
        to_agent=packet.to_agent,
        issued_at_epoch=packet.issued_at_epoch,
        ttl_seconds=packet.ttl_seconds,
        allowed_tools=packet.allowed_tools,
        allowed_paths=packet.allowed_paths,
        payload=packet.payload,
        signature_hex=sig,
    )


def verify_handoff_packet(
    packet: HandoffPacket,
    secret: str,
    *,
    now_epoch: int | None = None,
    requested_tool: str | None = None,
    requested_path: str | None = None,
) -> HandoffVerifyResult:
    """Verify HMAC-SHA256 signature, TTL, and capability scoping on a HandoffPacket."""
    findings: list[ValidationFinding] = []
    if not secret:
        findings.append(
            ValidationFinding(
                code="HANDOFF_MISSING_SECRET",
                severity=Severity.ERROR,
                message="Verification secret is empty.",
            )
        )
        return HandoffVerifyResult(valid=False, packet_id=packet.packet_id, findings=findings)

    expected_sig = hmac.new(
        secret.encode("utf-8"),
        _canonical_json(packet.canonical_body()),
        hashlib.sha256,
    ).hexdigest()
    if not packet.signature_hex or not hmac.compare_digest(packet.signature_hex, expected_sig):
        findings.append(
            ValidationFinding(
                code="HANDOFF_INVALID_SIGNATURE",
                severity=Severity.ERROR,
                message="HMAC-SHA256 signature verification failed.",
            )
        )

    current_time = int(time.time()) if now_epoch is None else now_epoch
    if packet.ttl_seconds <= 0 or current_time > packet.issued_at_epoch + packet.ttl_seconds:
        findings.append(
            ValidationFinding(
                code="HANDOFF_TTL_EXPIRED",
                severity=Severity.ERROR,
                message=(
                    f"Handoff packet expired (issued={packet.issued_at_epoch}, "
                    f"ttl={packet.ttl_seconds}, now={current_time})."
                ),
            )
        )

    if requested_tool is not None and requested_tool not in packet.allowed_tools:
        findings.append(
            ValidationFinding(
                code="HANDOFF_TOOL_SCOPE_DENIED",
                severity=Severity.ERROR,
                message=f"Tool '{requested_tool}' is outside allowed_tools {list(packet.allowed_tools)}.",
            )
        )

    if requested_path is not None:
        norm_req = requested_path.replace("\\", "/")
        if ".." in norm_req.split("/") or not any(
            norm_req == p or norm_req.startswith(p.rstrip("/") + "/") for p in packet.allowed_paths
        ):
            findings.append(
                ValidationFinding(
                    code="HANDOFF_PATH_SCOPE_DENIED",
                    severity=Severity.ERROR,
                    message=f"Path '{requested_path}' is outside allowed_paths {list(packet.allowed_paths)}.",
                )
            )

    return HandoffVerifyResult(
        valid=not any(f.severity == Severity.ERROR for f in findings),
        packet_id=packet.packet_id,
        findings=findings,
    )


def detect_handoff_cycles(edges: list[tuple[str, str]]) -> list[list[str]]:
    """Detect deadlock cycles in a directed (from_agent, to_agent) handoff graph."""
    adj: dict[str, list[str]] = {}
    nodes: set[str] = set()
    for src, dst in edges:
        adj.setdefault(src, []).append(dst)
        nodes.add(src)
        nodes.add(dst)

    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    stack: list[str] = []
    cycles: list[list[str]] = []

    def _dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in sorted(adj.get(node, [])):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                idx = stack.index(nxt)
                cycles.append([*stack[idx:], nxt])
            elif nxt_state == 0:
                _dfs(nxt)
        stack.pop()
        state[node] = 2

    for n in sorted(nodes):
        if state.get(n, 0) == 0:
            _dfs(n)

    return cycles


def pack_context_cascade(items: list[ContextItem], token_budget: int) -> PackedCascadeResult:
    """Pack L0-L4 ContextItems into token_budget using pinned L0 + greedy knapsack pruning."""
    budget = max(0, token_budget)
    l0_items = sorted(
        [it for it in items if it.layer == CascadeLayer.L0_SYSTEM],
        key=lambda x: (-x.priority, x.item_id),
    )
    other_items = [it for it in items if it.layer != CascadeLayer.L0_SYSTEM]

    kept: list[ContextItem] = []
    pruned: list[ContextItem] = []
    used = 0
    l0_overflow = False

    for it in l0_items:
        toks = it.estimated_tokens()
        kept.append(it)
        used += toks
    if used > budget:
        l0_overflow = True

    remaining = max(0, budget - used)

    # Greedy 0/1 knapsack by hierarchical value density: higher layer weight + priority per token
    def _knapsack_key(it: ContextItem) -> tuple[float, float, str]:
        toks = max(1, it.estimated_tokens())
        layer_weight = float(5 - int(it.layer))
        value = it.priority * layer_weight
        return (-(value / toks), -value, it.item_id)

    for it in sorted(other_items, key=_knapsack_key):
        toks = it.estimated_tokens()
        if toks <= remaining:
            kept.append(it)
            used += toks
            remaining -= toks
        else:
            pruned.append(it)

    kept_ordered = sorted(kept, key=lambda x: (int(x.layer), x.item_id))
    packed_sections = [f"[{it.layer.name}:{it.item_id}]\n{it.content}" for it in kept_ordered]

    return PackedCascadeResult(
        token_budget=budget,
        used_tokens=used,
        kept_ids=[it.item_id for it in kept_ordered],
        pruned_ids=[it.item_id for it in sorted(pruned, key=lambda x: x.item_id)],
        l0_overflow=l0_overflow,
        packed_text="\n\n".join(packed_sections),
    )


def redact_secrets(text: str) -> tuple[str, int]:
    """Redact common API keys, tokens, and private keys from text."""
    redacted = text
    total_hits = 0
    for pattern in _SECRET_PATTERNS:
        redacted, hits = pattern.subn("[REDACTED_SECRET]", redacted)
        total_hits += hits
    return redacted, total_hits


def bundle_repo_context(
    root_dir: Path,
    *,
    max_bytes: int = 131072,
    extensions: tuple[str, ...] = (".py", ".md", ".toml", ".json", ".yaml", ".yml"),
) -> RepoBundleResult:
    """Deterministically bundle repository files with secret redaction."""
    if not root_dir.is_dir():
        raise ValueError(f"Directory does not exist: {root_dir}")

    candidates: list[Path] = []
    for path in root_dir.rglob("*"):
        if not path.is_file():
            continue
        if any(part in _SKIP_DIRS for part in path.relative_to(root_dir).parts):
            continue
        if extensions and path.suffix.lower() not in extensions:
            continue
        candidates.append(path)

    candidates.sort(key=lambda p: p.relative_to(root_dir).as_posix())

    bundled_files: list[str] = []
    chunks: list[str] = []
    total_bytes = 0
    redaction_count = 0

    for path in candidates:
        rel = path.relative_to(root_dir).as_posix()
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        clean_text, hits = redact_secrets(raw_text)
        section = f"=== FILE: {rel} ===\n{clean_text}\n"
        sec_bytes = len(section.encode("utf-8"))
        if total_bytes + sec_bytes > max_bytes:
            break
        bundled_files.append(rel)
        chunks.append(section)
        total_bytes += sec_bytes
        redaction_count += hits

    return RepoBundleResult(
        file_count=len(bundled_files),
        total_bytes=total_bytes,
        redaction_count=redaction_count,
        files=bundled_files,
        bundle_text="\n".join(chunks),
    )


def reconcile_symbios_contracts(source: dict[str, Any], target: dict[str, Any]) -> SymbiosReconcileResult:
    """Reconcile two Symbios inter-agent state/contract snapshots."""
    findings: list[ValidationFinding] = []

    src_ver = str(source.get("schema_version", "1.0"))
    tgt_ver = str(target.get("schema_version", "1.0"))
    if src_ver.split(".")[0] != tgt_ver.split(".")[0]:
        findings.append(
            ValidationFinding(
                code="SYMBIOS_SCHEMA_MAJOR_MISMATCH",
                severity=Severity.ERROR,
                message=f"Incompatible contract major versions: source={src_ver} vs target={tgt_ver}.",
            )
        )

    src_state = dict(source.get("state") or {})
    tgt_state = dict(target.get("state") or {})
    req_keys = [str(k) for k in (source.get("required_keys") or [])]

    shared_keys = sorted(set(src_state.keys()) & set(tgt_state.keys()))
    missing_in_target = sorted([k for k in req_keys if k not in tgt_state])
    for mk in missing_in_target:
        findings.append(
            ValidationFinding(
                code="SYMBIOS_MISSING_REQUIRED_KEY",
                severity=Severity.ERROR,
                message=f"Target agent state is missing required contract key '{mk}'.",
            )
        )

    src_owned = {str(p) for p in (source.get("owned_paths") or [])}
    tgt_owned = {str(p) for p in (target.get("owned_paths") or [])}
    ownership_conflicts = sorted(src_owned & tgt_owned)
    for conflict in ownership_conflicts:
        findings.append(
            ValidationFinding(
                code="SYMBIOS_OWNERSHIP_CONFLICT",
                severity=Severity.ERROR,
                message=f"Artifact/path ownership conflict on '{conflict}' between agents.",
            )
        )

    return SymbiosReconcileResult(
        compatible=not any(f.severity == Severity.ERROR for f in findings),
        shared_keys=shared_keys,
        missing_in_target=missing_in_target,
        ownership_conflicts=ownership_conflicts,
        findings=findings,
    )
