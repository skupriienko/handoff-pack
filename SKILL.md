---
name: handoff-pack
description: Prevent silent multi-agent failures at handoff boundaries: HMAC-SHA256 handoff packets, L0-L4 context-cascade knapsack packer, secret-redacting repo bundler, and Symbios contract reconciliation.
---

# Skill: handoff-pack (Agent-Ops Context & Handoff)

Use `handoff-pack` for signed multi-agent handoffs, hierarchical `L0-L4` token-budget packing, secret-redacted repository bundling, and Symbios inter-agent contract reconciliation.

## CLI Commands

```bash
# 1. Verify an HMAC-SHA256 signed handoff packet (TTL + capability scopes)
handoff-pack verify-handoff packet.json --secret-env HANDOFF_SECRET --json

# 2. Detect deadlock cycles in a handoff graph
handoff-pack check-cycles graph.json --json

# 3. Pack L0-L4 context items into a token budget
handoff-pack pack-context items.json --budget 4096 --json

# 4. Bundle a repo directory deterministically with secret redaction
handoff-pack bundle-repo ./src --max-bytes 65536 --json

# 5. Reconcile two Symbios agent state/contract snapshots
handoff-pack reconcile state_a.json state_b.json --json

# 6. Start MCP 2026-07-28 stdio server
handoff-pack-mcp
```
