# handoff-pack

[![CI](https://github.com/skupriienko/handoff-pack/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/handoff-pack/actions/workflows/ci.yml)
![Version 1.0.1](https://img.shields.io/badge/version-1.0.1-blue.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg)
![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)
[![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

> Prevent silent multi-agent failures at handoff boundaries: HMAC-SHA256 signed handoff packets, L0-L4 context-cascade knapsack packing, secret-redacting repo bundling, and Symbios contract reconciliation.

## The Problem
Multi-agent pipelines fail silently at handoff boundaries. Capabilities leak across trust zones, circular delegations deadlock, token budgets overflow critical invariants, and raw secrets slip into prompt bundles. `handoff-pack` replaces ad-hoc JSON blobs with deterministic cryptographic signing, cycle detection, hierarchical knapsack packing, and contract reconciliation—with zero runtime dependencies.

## Installation

```bash
pip install "git+https://github.com/skupriienko/handoff-pack.git"
```

## Quickstart

### CLI

```bash
handoff-pack healthcheck --json
handoff-pack verify-handoff packet.json --secret-env HANDOFF_SECRET --json
handoff-pack check-cycles graph.json --json
handoff-pack pack-context items.json --budget 4096 --json
handoff-pack bundle-repo . --max-bytes 65536 --json
handoff-pack reconcile state_a.json state_b.json --json
```

## Python API Quickstart

See the runnable [`examples/quickstart.py`](examples/quickstart.py):

```python
from handoff_pack import (
    CascadeLayer,
    ContextItem,
    HandoffPacket,
    detect_handoff_cycles,
    pack_context_cascade,
    sign_handoff_packet,
    verify_handoff_packet,
)

cycles = detect_handoff_cycles([("planner", "coder"), ("coder", "reviewer")])
packed = pack_context_cascade(
    [
        ContextItem(
            item_id="inv-1",
            layer=CascadeLayer.L0_SYSTEM,
            content="Never mutate prod",
            priority=100.0,
        ),
    ],
    token_budget=1024,
)
```

## MCP Server Configuration

Add `handoff-pack-mcp` (`protocolVersion: 2026-07-28`) to any stdio-compatible MCP client:

```json
{
  "mcpServers": {
    "handoff-pack": {
      "command": "handoff-pack-mcp",
      "args": []
    }
  }
}
```

## Technical Architecture & Specialist Reference

Full technical specification: [`docs/spec.md`](docs/spec.md).

- **`models.py`**: Immutable dataclasses (`HandoffPacket`, `HandoffVerifyResult`, `ContextItem`, `PackedCascadeResult`, `RepoBundleResult`, `SymbiosReconcileResult`, `ValidationFinding`) and enums (`CascadeLayer`, `Severity`).
- **`engine.py`**:
  - `sign_handoff_packet` / `verify_handoff_packet` — `HMAC-SHA256` signed handoff envelopes with TTL expiry and least-privilege `allowed_tools` / `allowed_paths` checks.
  - `detect_handoff_cycles` — Deterministic DFS cycle detector over `(from_agent, to_agent)` delegation graphs.
  - `pack_context_cascade` — `L0-L4` hierarchical token-budget packer preserving pinned `L0_SYSTEM` invariants via greedy 0/1 knapsack pruning.
  - `bundle_repo_context` / `redact_secrets` — Deterministic repository bundler with regex secret redaction (`AKIA...`, `gh[pousr]_...`, `sk-...`, `Bearer` tokens, private keys, key/value secrets).
  - `reconcile_symbios_contracts` — Major schema version, `required_keys`, and `owned_paths` conflict checker.
- **`cli.py` & `mcp_server.py`**: 6 CLI subcommands (`verify-handoff`, `check-cycles`, `pack-context`, `bundle-repo`, `reconcile`, `healthcheck`) and 5 MCP tools (`protocolVersion: 2026-07-28`, 4 MiB line guard).

## Competitive Comparison Matrix

| Capability | `handoff-pack` | `OpenAI Agents SDK` | `Google A2A` | `Repomix` | `Gitleaks` / `TruffleHog` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| HMAC-SHA256 signed handoff envelopes | Yes | No (tool handoff) | Network gateway | No | No |
| Delegation cycle detection (DFS) | Yes | No | No | No | No |
| `L0-L4` knapsack context packing | Yes | Full history | Opaque task | Full pack | No |
| Regex secret redaction in bundles | Yes | Guardrails | DLP middleware | Ignore rules | Detection only |
| Zero external runtime dependencies | Yes (`stdlib`) | OpenAI SDK | HTTP/gRPC stack | Node.js | Go binary |

## When NOT to Use

- **Asymmetric PKI / multi-tenant untrusted identity**: `handoff-pack` uses symmetric `HMAC-SHA256` shared secrets, not Ed25519/X.509 certificates.
- **Exact model-specific BPE token counting**: `ContextItem.estimated_tokens()` uses a fast deterministic `ceil(len / 4)` heuristic unless `token_estimate` is supplied explicitly.
- **Distributed lock management or message brokering**: `handoff-pack` validates contracts, graphs, and bundles synchronously in-process without a network daemon.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Released under the **Apache-2.0** License. See [`LICENSE`](LICENSE) for full terms.
