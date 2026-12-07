# agent-handoff-cascade

Zero-dependency **Agent-Ops Context & Handoff Suite** (Apache-2.0) unifying four pillars:

1. **`agent-handoff`**: Cryptographically signed `HMAC-SHA256` handoff packets, least-privilege capability scoping, TTL expiry enforcement, and DFS deadlock cycle detection.
2. **`context-cascade`**: `L0-L4` hierarchical token-budget packer with pinned `L0` invariants and greedy knapsack pruning.
3. **`Context_prompt` Bundler**: Deterministic repository context bundler with automatic secret redaction (`AKIA...`, `ghp_...`, `sk-...`, Bearer tokens, private keys, generic `API_KEY`/`TOKEN` assignments).
4. **`Symbios` Reconciliation**: Inter-agent state continuity & contract reconciliation checking schema version compatibility, missing keys, and conflicting artifact ownership.

## Usage

Requires Python `>= 3.11` with zero third-party runtime dependencies.

```bash
agent-handoff-cascade verify-handoff packet.json --json
agent-handoff-cascade pack-context items.json --budget 4096 --json
agent-handoff-cascade bundle-repo ./src --json
agent-handoff-cascade reconcile state_a.json state_b.json --json
agent-handoff-cascade-mcp
```

## License

Apache License, Version 2.0 ([LICENSE](LICENSE)).
