---
name: agent-handoff-cascade
description: Zero-dependency Agent-Ops Context & Handoff Suite: HMAC-SHA256 handoff packets, L0-L4 context-cascade knapsack packer, secret-redacting repo bundler, and Symbios contract reconciliation.
---

# Skill: Agent-Handoff-Cascade (Agent-Ops Context & Handoff)

Use `agent-handoff-cascade` for signed multi-agent handoffs, hierarchical `L0-L4` token-budget packing, secret-redacted repository bundling, and Symbios inter-agent contract reconciliation.

## CLI Commands

```bash
# 1. Verify an HMAC-SHA256 signed handoff packet (TTL + capability scopes)
agent-handoff-cascade verify-handoff packet.json --secret-env HANDOFF_SECRET --json

# 2. Detect deadlock cycles in a handoff graph
agent-handoff-cascade check-cycles graph.json --json

# 3. Pack L0-L4 context items into a token budget
agent-handoff-cascade pack-context items.json --budget 4096 --json

# 4. Bundle a repo directory deterministically with secret redaction
agent-handoff-cascade bundle-repo ./src --max-bytes 65536 --json

# 5. Reconcile two Symbios agent state/contract snapshots
agent-handoff-cascade reconcile state_a.json state_b.json --json

# 6. Start MCP 2026-07-28 stdio server
agent-handoff-cascade-mcp
```
