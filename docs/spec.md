# handoff-pack Technical Specification

**Version:** 1.0.1
**License:** Apache-2.0
**Runtime:** Python >= 3.11 (zero runtime dependencies)

## 1. Purpose

`handoff-pack` prevents silent multi-agent failures at handoff boundaries by providing four deterministic, zero-dependency primitives:

1. **Signed Handoff Packets (`sign_handoff_packet`, `verify_handoff_packet`)**
   - Canonical JSON serialization (`sort_keys=True`, `separators=(",", ":")`) signed with `HMAC-SHA256`.
   - Enforces TTL expiry (`ttl_seconds > 0` and `now_epoch <= issued_at_epoch + ttl_seconds`).
   - Enforces least-privilege `allowed_tools` membership and `allowed_paths` prefix containment (rejecting `..` traversal).
2. **Delegation Cycle Detection (`detect_handoff_cycles`)**
   - Deterministic DFS over sorted adjacency lists of `(from_agent, to_agent)` edges.
   - Returns all detected elementary cycles; empty list indicates a DAG.
3. **L0-L4 Context-Cascade Packing (`pack_context_cascade`)**
   - Five hierarchical layers: `L0_SYSTEM (0)` through `L4_SCRATCH (4)`.
   - `L0_SYSTEM` items are always pinned; if their total exceeds `token_budget`, `l0_overflow=True` is reported.
   - Remaining items (`L1`–`L4`) are packed via greedy 0/1 knapsack ordered by `(priority * (5 - layer)) / tokens`.
   - Token estimation defaults to `ceil(len(content) / 4)` (minimum `1` for non-empty content) unless `token_estimate` is explicitly provided.
4. **Deterministic Repo Bundler (`bundle_repo_context`, `redact_secrets`)**
   - Walks `root_dir` sorted by POSIX relative path, skipping `.git`, `__pycache__`, `.venv`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `node_modules`, `dist`, and `build`.
   - Redacts private keys, AWS access keys (`AKIA...`), GitHub tokens (`gh[pousr]_...`), `sk-...` tokens, `Bearer` tokens, and key/value secret assignments (`api_key`, `secret_key`, `access_token`, `password`) with `[REDACTED_SECRET]`.
   - Stops deterministically before exceeding `max_bytes`.
5. **Symbios Contract Reconciliation (`reconcile_symbios_contracts`)**
   - Checks major schema version compatibility (`schema_version` major component).
   - Verifies all `required_keys` from `source` exist in `target.state`.
   - Detects overlapping `owned_paths` between `source` and `target`.

## 2. Interfaces

### CLI (`handoff-pack`)
- `handoff-pack healthcheck [--json]`
- `handoff-pack verify-handoff <packet_path> [--secret-env HANDOFF_SECRET] [--tool TOOL] [--path PATH] [--now EPOCH] [--json]`
- `handoff-pack check-cycles <graph_path> [--json]`
- `handoff-pack pack-context <items_path> [--budget 4096] [--json]`
- `handoff-pack bundle-repo <root_dir> [--max-bytes 131072] [--json]`
- `handoff-pack reconcile <source_path> <target_path> [--json]`

### MCP Server (`handoff-pack-mcp`)
- Stdio JSON-RPC 2.0 server (`protocolVersion: 2026-07-28`, 4 MiB line guard).
- Exposes 5 tools: `handoff_sign_and_verify`, `handoff_detect_cycles`, `context_cascade_pack`, `context_bundle_repo`, `symbios_reconcile_contracts`.
