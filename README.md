# agent-handoff-cascade

[![CI](https://github.com/skupriienko/agent-handoff-cascade/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/agent-handoff-cascade/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg)
![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-green.svg)
[![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

> Zero-dependency Agent-Ops Context & Handoff Suite: HMAC-SHA256 handoff packets, L0-L4 context-cascade knapsack packing, secret-redacting repo bundling, and Symbios contract reconciliation.

## Why It Exists

Multi-agent pipelines fail silently at handoff boundaries: capabilities leak across trust zones, circular delegations deadlock, token budgets overflow critical invariants, and raw secrets slip into prompt bundles. `agent-handoff-cascade` replaces ad-hoc JSON blobs with deterministic cryptographic signing, cycle detection, hierarchical knapsack packing, and contract reconciliation.

## First-Principles Architecture

- **`models.py`**: Immutable dataclasses for `HandoffPacket`, `ContextSlice`, `BundleReport`, and `SymbiosContract`.
- **`engine.py`**:
  - `sign_handoff_packet` / `verify_handoff_packet` — `HMAC-SHA256` signed handoff envelopes with TTL expiry and least-privilege capability intersection.
  - `detect_handoff_cycles` — DFS cycle detector over delegation graphs to prevent infinite agent loops.
  - `pack_context_cascade` — `L0-L4` hierarchical token-budget packer preserving pinned `L0` invariants via greedy knapsack pruning.
  - `bundle_repo_context` — Deterministic repository bundler with regex secret redaction (`AKIA...`, `ghp_...`, `sk-...`, Bearer tokens, private keys).
  - `reconcile_symbios_contracts` — Schema version, missing-key, and artifact-ownership conflict checker.
- **`cli.py` & `mcp_server.py`**: 6 CLI subcommands (`verify-handoff`, `check-cycles`, `pack-context`, `bundle-repo`, `reconcile`, `healthcheck`) and 6 MCP tools (`protocolVersion 2026-07-28`).

## Installation

```bash
pip install "git+https://github.com/skupriienko/agent-handoff-cascade.git"
```

## CLI Quickstart

```bash
agent-handoff-cascade healthcheck --json
agent-handoff-cascade verify-handoff packet.json --secret "$HANDOFF_SECRET"
agent-handoff-cascade check-cycles graph.json
agent-handoff-cascade pack-context slices.json --budget 4096
agent-handoff-cascade bundle-repo . --max-bytes 65536
agent-handoff-cascade reconcile contracts.json
```

## Python API Quickstart

```python
from agent_handoff_cascade import (
    detect_handoff_cycles,
    pack_context_cascade,
    reconcile_symbios_contracts,
)

cycles = detect_handoff_cycles([("planner", "coder"), ("coder", "reviewer")])
packed = pack_context_cascade(
    [{"id": "inv-1", "layer": "L0", "tokens": 120, "priority": 100, "text": "Never mutate prod"}],
    budget=1024,
)
```

## MCP Server Configuration

Add `agent-handoff-cascade-mcp` (`protocolVersion: 2026-07-28`) to any stdio-compatible MCP client:

```json
{
  "mcpServers": {
    "agent-handoff-cascade": {
      "command": "agent-handoff-cascade-mcp",
      "args": []
    }
  }
}
```

## License

Released under the **Apache-2.0** License. See [`LICENSE`](LICENSE) for full terms.
