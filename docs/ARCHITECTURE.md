# Architecture — `handoff-pack` (`v1.0.1`)

`handoff-pack` is a deterministic, zero-runtime-dependency Python `3.11+` library, 6-subcommand CLI (`handoff-pack`), and stdio JSON-RPC 2.0 MCP `2026-07-28` server (`handoff-pack-mcp`) that secures multi-agent handoff boundaries using **HMAC-SHA256 signed handoff envelopes**, **DFS delegation-cycle detection**, **`L0–L4` context-cascade knapsack packing**, **secret-redacting repo bundling**, and **Symbios contract reconciliation**.

## Multi-Agent Handoff Security Pipeline

```text
  HandoffPacket / Graph / ContextItems / Repo Dir / Symbios States
                                |
                                v
  +-------------------------------------------------------------------+
  |  src/handoff_pack/engine.py (Zero-Dependency Python 3.11+ Stdlib) |
  |  1. sign_handoff_packet / verify_handoff_packet (HMAC-SHA256+TTL) |
  |  2. detect_handoff_cycles()    (deterministic DFS cycle check)    |
  |  3. pack_context_cascade()     (L0-L4 greedy 0/1 knapsack)        |
  |  4. bundle_repo_context()      (redact_secrets regex filter)      |
  |  5. reconcile_symbios_contracts() (schema, keys, owned_paths)     |
  +-------------------------------------------------------------------+
                                |
                                v
  +-------------------------------------------------------------------+
  |  models.py (Immutable Dataclasses & Enums)                        |
  |  cli.py (6 subcommands) | mcp_server.py (5 tools, 4 MiB guard)    |
  +-------------------------------------------------------------------+
```

## Module Breakdown (`src/handoff_pack/`)

| Module | Primary Symbols | Responsibility |
| :--- | :--- | :--- |
| `src/handoff_pack/models.py` | `HandoffPacket`, `HandoffVerifyResult`, `ContextItem`, `PackedCascadeResult`, `RepoBundleResult`, `SymbiosReconcileResult`, `ValidationFinding`, `CascadeLayer`, `Severity` | Immutable dataclasses and enums enforcing strict handoff schemas |
| `src/handoff_pack/engine.py` | `sign_handoff_packet`, `verify_handoff_packet`, `detect_handoff_cycles`, `pack_context_cascade`, `bundle_repo_context`, `redact_secrets`, `reconcile_symbios_contracts` | Cryptographic signing, cycle detection, `L0–L4` knapsack packing, secret redaction, and contract reconciliation |
| `src/handoff_pack/cli.py` | `verify-handoff`, `check-cycles`, `pack-context`, `bundle-repo`, `reconcile`, `healthcheck` | Scriptable CLI interface with `--json` output |
| `src/handoff_pack/mcp_server.py` | `handoff-pack-mcp` | Stdio JSON-RPC 2.0 MCP server (`protocolVersion: 2026-07-28`, `4 MiB` line guard, 5 tools) |

## Security & Packing Semantics

1. **HMAC-SHA256 Handoff Envelopes:** `sign_handoff_packet()` and `verify_handoff_packet()` verify shared-secret HMAC-SHA256 signatures, TTL expiry, and least-privilege `allowed_tools` / `allowed_paths` scopes.
2. **DFS Delegation-Cycle Detection:** `detect_handoff_cycles()` traverses `(from_agent, to_agent)` directed edges deterministically to catch circular handoff deadlocks before execution.
3. **`L0–L4` Hierarchical Knapsack Packing:** `pack_context_cascade()` pins critical `CascadeLayer.L0_SYSTEM` invariants and applies greedy 0/1 knapsack pruning within `token_budget`. `ContextItem.estimated_tokens()` uses a fast deterministic `ceil(len / 4)` heuristic unless `token_estimate` is supplied explicitly.
4. **Secret-Redacting Repo Bundling:** `bundle_repo_context()` and `redact_secrets()` strip sensitive tokens (`AKIA...`, `gh[pousr]_...`, `sk-...`, `Bearer` tokens, private keys, and key/value secrets) before bundles enter agent prompts.
5. **Symbios Contract Reconciliation:** `reconcile_symbios_contracts()` checks major schema versions, `required_keys`, and `owned_paths` conflicts between cooperating agents.

## Failure Modes & Effects Analysis (AIAG-VDA FMEA)

| ID | Failure Mode | Effect | S | O | D | AP | Mitigation |
| :--- | :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| HP-01 | Secret leaked into repo prompt bundle | Credential exposure to LLM | 10 | 3 | 2 | High | `redact_secrets()` scrubs AWS/GitHub/Bearer/key patterns |
| HP-02 | Expired or tampered handoff packet | Replay or privilege escalation | 9 | 3 | 2 | High | `verify_handoff_packet()` checks HMAC-SHA256 & TTL |
| HP-03 | Circular agent delegation (`A -> B -> A`) | Infinite token-burning deadlock | 8 | 4 | 2 | High | `detect_handoff_cycles()` DFS catches cycles pre-flight |
| HP-04 | Token overflow drops system invariant | Unsafe agent mutation | 9 | 4 | 2 | High | `pack_context_cascade()` pins `L0_SYSTEM` items first |
| HP-05 | Two agents claim overlapping `owned_paths` | Conflicting repo edits | 8 | 4 | 2 | High | `reconcile_symbios_contracts()` flags path collisions |
| HP-06 | Oversized MCP stdio frame (`> 4 MiB`) | Host agent memory spike | 7 | 3 | 2 | Med | `mcp_server.py` enforces hard `4 MiB` line guard |

## Operational Runbook

```bash
# Install from checkout / git
pip install "git+https://github.com/skupriienko/handoff-pack.git"

# Verify health, signatures, cycles, context packing, bundling, and contracts
handoff-pack healthcheck --json
handoff-pack verify-handoff packet.json --secret-env HANDOFF_SECRET --json
handoff-pack check-cycles graph.json --json
handoff-pack pack-context items.json --budget 4096 --json
handoff-pack bundle-repo . --max-bytes 65536 --json
handoff-pack reconcile state_a.json state_b.json --json
```

## Explicit Architectural Non-Goals

- **Not Asymmetric PKI:** Uses symmetric `HMAC-SHA256` shared secrets, not Ed25519 or X.509 certificates for multi-tenant untrusted identity.
- **Not an Exact BPE Tokenizer:** Uses `ceil(len / 4)` unless callers provide `token_estimate`.
- **Not a Network Broker / Lock Daemon:** Runs synchronously in-process with zero persistent background daemon.

## Packaging & Security Posture

- Python `3.11+` with **zero third-party runtime dependencies**.
- Apache-2.0 licensed (`LICENSE`).
- Completely offline; safe for restricted CI environments and air-gapped agent harnesses.

## Example Invocation

```python
from handoff_pack import CascadeLayer, ContextItem, detect_handoff_cycles, pack_context_cascade

cycles = detect_handoff_cycles([("planner", "coder"), ("coder", "reviewer")])
packed = pack_context_cascade(
    [ContextItem(item_id="inv-1", layer=CascadeLayer.L0_SYSTEM, content="Never mutate prod", priority=100.0)],
    token_budget=1024,
)
```

## Related Documentation

- [README](../README.md)
- [Specification](spec.md)
- [Competitive Research](COMPETITIVE_RESEARCH.md)
- [Quickstart Example](../examples/quickstart.py)
- [License](../LICENSE)

## Compatibility & Testing Summary

- Python `3.11+` with zero external runtime dependencies (`stdlib` only).
- Immutable dataclasses in `src/handoff_pack/models.py` prevent accidental in-place mutation of signed handoff envelopes.
- `handoff-pack-mcp` exposes 5 tools over stdio JSON-RPC 2.0 (`protocolVersion: 2026-07-28`) with a `4 MiB` line guard.
- Run `handoff-pack healthcheck --json` and `python examples/quickstart.py` to verify local installation offline.
- Runs identically on Linux and macOS without a background daemon.
- Uses symmetric `HMAC-SHA256` shared secrets read from environment variables (e.g., `HANDOFF_SECRET`).
- All repo bundling outputs apply deterministic ordering and inline regex secret redaction.
