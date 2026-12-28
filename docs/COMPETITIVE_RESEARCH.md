# Competitive Research — `handoff-pack` (`v1.0.1`)

## Executive Summary

Multi-agent handoffs sit at the intersection of three distinct tooling ecosystems: **agent handoff protocols** (**`OpenAI Agents SDK`**, **`Google A2A`**, **`LangGraph`**), **repository context packers** (**`Repomix`**, **`Gitingest`**), and **secret scanners** (**`Gitleaks`**, **`TruffleHog`**). Each excels within its own layer, yet none combine **HMAC-SHA256 signed handoff packets with TTL and least-privilege scopes**, **DFS delegation-cycle detection**, **`L0–L4` knapsack context packing**, **inline secret redaction**, and **Symbios contract reconciliation** inside a single zero-dependency Python library and stdio MCP `2026-07-28` server.

## Key Research Findings

1. **`OpenAI Agents SDK` Exposes Handoffs as Dynamic Tools:** Derived from OpenAI's *Swarm* experiment (`https://github.com/openai/openai-agents-python`), it passes the full conversation history by default during tool-based handoffs (e.g., `transfer_to_billing_agent`), relying on optional Guardrails for input/output validation. Unpruned histories inflate token budgets quickly on long delegation chains.
2. **`Google A2A` Standardizes Network-Level Cross-Vendor Handoffs:** Managed under the Linux Foundation / Agentic AI Foundation (`https://github.com/a2aproject/A2A`), A2A publishes **Agent Cards** (`/.well-known/agent-card.json`) and enforces opaque execution boundaries over HTTP/gRPC/SSE. Fine-grained authorization and DLP/secret scanning are delegated to external API gateways.
3. **`LangGraph` Models Handoffs as Explicit Graph Edges:** `langchain-ai/langgraph` (`https://github.com/langchain-ai/langgraph`) uses typed state schemas, checkpointers, and `Command` objects to route control deterministically between nodes. Developers manually implement secret redaction, cycle prevention, and knapsack token pruning inside node code.
4. **`Repomix` & `Gitingest` Pack Repositories Without Agent-Handoff Signing:** `yamadashy/repomix` (`https://github.com/yamadashy/repomix`, Node.js CLI) packs local codebases into XML/Markdown/JSON with token counts and ignore rules, while `cyclotruc/gitingest` (`https://github.com/cyclotruc/gitingest`) converts GitHub URLs into plain-text digests. Neither enforces HMAC-signed handoff envelopes or `L0–L4` pinned-invariant knapsack packing.
5. **`Gitleaks` & `TruffleHog` Detect Secrets Rather Than Packing Context:** `gitleaks/gitleaks` (`https://github.com/gitleaks/gitleaks`) runs fast deterministic regex + Shannon entropy checks ideal for pre-commit hooks, while `trufflesecurity/trufflehog` (`https://github.com/trufflesecurity/trufflehog`) adds live API verification to eliminate dead/fake keys. Neither bundles repos or reconciles multi-agent `owned_paths` contracts.
6. **Least-Privilege & `L0` Invariant Pinning Prevent Silent Handoff Failures:** Without explicit TTL, `allowed_tools`, `allowed_paths`, and pinned `L0_SYSTEM` invariants, token-budget truncation or prompt injection at Agent B can drop safety rules emitted by Agent A.

## Competitor Profiles

### 1. `OpenAI Agents SDK` (`openai/openai-agents-python`)
- **URL:** `https://github.com/openai/openai-agents-python`
- **Strengths:** Ergonomic Python handoff tools (`transfer_to_*`), built-in Guardrails, and streamlined session management.
- **Limitations vs `handoff-pack`:** Passes full conversation history by default; lacks HMAC-SHA256 TTL packets, DFS cycle detection, `L0–L4` knapsack packing, and secret-redacting repo bundling.

### 2. `Google A2A Protocol` (`a2aproject/A2A`)
- **URL:** `https://github.com/a2aproject/A2A`
- **Strengths:** Cross-vendor, cross-language interoperability via Agent Cards and HTTP/gRPC/SSE `Task` objects; enforces opaque internal memory boundaries.
- **Limitations vs `handoff-pack`:** Network protocol layer requiring gateways for auth/DLP; no built-in local repo bundler, knapsack packer, or Symbios contract reconciler.

### 3. `Repomix` (`yamadashy/repomix`) & `Gitingest` (`cyclotruc/gitingest`)
- **URLs:** `https://github.com/yamadashy/repomix`, `https://github.com/cyclotruc/gitingest`
- **Strengths:** Excellent DX for bundling codebases into LLM-friendly XML/Markdown/JSON/text digests (locally in `Repomix`, via URL in `Gitingest`).
- **Limitations vs `handoff-pack`:** Context-packing tools only; do not sign handoff packets, detect delegation cycles, or reconcile multi-agent `owned_paths` contracts.

### 4. `Gitleaks` (`gitleaks/gitleaks`) & `TruffleHog` (`trufflesecurity/trufflehog`)
- **URLs:** `https://github.com/gitleaks/gitleaks`, `https://github.com/trufflesecurity/trufflehog`
- **Strengths:** Industry-standard credential detection—`Gitleaks` for fast local pre-commit blocking, `TruffleHog` for deep history scans with live API key verification.
- **Limitations vs `handoff-pack`:** Detection/auditing scanners, not in-process secret-redacting repo bundlers or multi-agent handoff verifiers.

## Multi-Dimensional Comparison Matrix

| Dimension | `handoff-pack` | `OpenAI Agents SDK` | `Google A2A` | `Repomix` | `Gitleaks` | `TruffleHog` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Zero External Runtime Deps** | Yes (`stdlib`) | No (SDK) | No (HTTP/gRPC) | Node.js | Go bin | Go bin |
| **HMAC-SHA256 TTL Handoff Packets** | Yes | No | Gateway layer | No | No | No |
| **DFS Delegation Cycle Detection** | Yes | No | No | No | No | No |
| **`L0–L4` Knapsack Context Packing** | Yes | Full history | Opaque task | Full pack | No | No |
| **Inline Secret Redaction in Bundles** | Yes | Guardrails | DLP middleware | Ignore rules | Detect only | Detect only |
| **Live API Key Verification** | No | No | No | No | No | Yes |
| **Cross-Vendor Network Transport** | No (in-process) | Tool-based | Yes (HTTP/gRPC) | No | No | No |
| **Symbios `owned_paths` Reconciliation** | Yes | No | No | No | No | No |
| **Built-In Stdio MCP Server** | Yes (5 tools) | Adapter | Separate | Optional | No | No |

## When Competitors Are Strictly Superior

- **Choose `OpenAI Agents SDK`** when building lightweight LLM agent loops directly on OpenAI's runtime with dynamic tool handoffs and Guardrails.
- **Choose `Google A2A`** when delegating tasks across heterogeneous **networked, cross-vendor** agent services over HTTP/gRPC/SSE.
- **Choose `Repomix` or `Gitingest`** for developer-facing codebase-to-XML/Markdown conversion (`Repomix` locally, `Gitingest` for public GitHub URLs).
- **Choose `Gitleaks`** for millisecond pre-commit secret blocking across Git repositories, and **`TruffleHog`** for deep history audits requiring live API key verification.

## Decision Summary

| Primary Need | Recommended Tool | Why |
| :--- | :--- | :--- |
| Signed handoff envelopes + cycles + `L0–L4` pack + redact via CLI/MCP | `handoff-pack` (`v1.0.1`) | Zero deps, unified in-process boundary guard |
| Networked cross-vendor agent delegation | `Google A2A` | Open HTTP/gRPC/SSE Agent Card protocol |
| Repo-to-prompt XML/Markdown export | `Repomix` / `Gitingest` | Optimized developer UX & formatting |
| Pre-commit / history secret scanning | `Gitleaks` / `TruffleHog` | Dedicated regex/entropy + live verification |

## Frequently Asked Questions

- **Does `handoff-pack` replace `Gitleaks` or `TruffleHog`?** No. Use `Gitleaks` in pre-commit hooks and `TruffleHog` for deep history audits; `redact_secrets()` protects outgoing repo bundles inline.
- **Does `handoff-pack` support asymmetric Ed25519/X.509 signing?** No. It uses symmetric `HMAC-SHA256` shared secrets for low-overhead intra-team handoffs.
- **Is token counting exact per LLM tokenizer?** No. `ContextItem.estimated_tokens()` uses `ceil(len / 4)` unless callers pass an explicit `token_estimate`.

## Primary Sources

- `openai/openai-agents-python`: https://github.com/openai/openai-agents-python
- `a2aproject/A2A`: https://github.com/a2aproject/A2A
- `langchain-ai/langgraph`: https://github.com/langchain-ai/langgraph
- `yamadashy/repomix`: https://github.com/yamadashy/repomix
- `cyclotruc/gitingest`: https://github.com/cyclotruc/gitingest
- `gitleaks/gitleaks`: https://github.com/gitleaks/gitleaks
- `trufflesecurity/trufflehog`: https://github.com/trufflesecurity/trufflehog

## Research Methodology

- Multi-agent handoff protocols, context packers, and secret scanners were verified via targeted web searches.
- All `handoff-pack` modules (`models.py`, `engine.py`, `cli.py`, `mcp_server.py`) and symbols (`HandoffPacket`, `CascadeLayer`, `sign_handoff_packet`, `verify_handoff_packet`, `detect_handoff_cycles`, `pack_context_cascade`, `bundle_repo_context`, `redact_secrets`, `reconcile_symbios_contracts`) reflect the repository's `README.md`.
- Zero unverified benchmark figures or synthetic speedups are claimed in this document.

## Layer-by-Layer Positioning

| Layer | `handoff-pack` Role | Complementary Tool |
| :--- | :--- | :--- |
| Pre-Commit / History Secret Scan | Out of scope | `Gitleaks`, `TruffleHog` |
| Networked Cross-Vendor Transport | Out of scope | `Google A2A` |
| In-Process Signed Handoff & Context Pack | Core strength | `handoff-pack-mcp` |

## Related Documentation

- [README](../README.md)
- [Architecture](ARCHITECTURE.md)
- [Specification](spec.md)
- [Quickstart Example](../examples/quickstart.py)
- [License](../LICENSE)

## Glossary of Multi-Agent Handoff Terms

- **Handoff Packet:** Signed `HMAC-SHA256` envelope carrying TTL expiry, `allowed_tools`, and `allowed_paths` scopes between agents.
- **Delegation Cycle:** Circular handoff graph (`A -> B -> A`) caught deterministically by `detect_handoff_cycles()`.
- **`L0–L4` Context Cascade:** Hierarchical token-budget layout pinning `L0_SYSTEM` invariants via greedy 0/1 knapsack pruning.
- **Symbios Reconciliation:** Schema version, `required_keys`, and `owned_paths` conflict check across cooperating agents.
- **Agent Card:** Metadata descriptor (`/.well-known/agent-card.json`) used by Google A2A for cross-vendor discovery.
- **Inline Secret Redaction:** Regex scrubbing of `AKIA...`, `gh[pousr]_...`, `sk-...`, `Bearer` tokens, and private keys inside bundled prompts.

## Recommended Multi-Agent Security Pipeline

1. **`gitleaks detect`** — Block plain-text credentials at Git pre-commit time.
2. **`handoff-pack check-cycles`** — Reject circular agent delegation graphs before execution.
3. **`handoff-pack pack-context --budget 4096`** — Preserve pinned `L0_SYSTEM` invariants within strict token limits.
4. **`handoff-pack bundle-repo --max-bytes 65536`** — Bundle code context with inline `redact_secrets()` scrubbing.
5. **`handoff-pack verify-handoff`** & **`reconcile`** — Verify `HMAC-SHA256` TTL envelopes and `owned_paths` contracts.

## Maintenance & Re-Audit Cadence

- Review `OpenAI Agents SDK`, `Google A2A`, `Repomix`, `Gitingest`, `Gitleaks`, and `TruffleHog` releases annually.
- Confirm `handoff-pack` remains strictly zero-dependency on Python `3.11+` stdlib.
- Keep `handoff-pack-mcp` compliant with stdio JSON-RPC 2.0 (`protocolVersion: 2026-07-28`, `4 MiB` guard).
- Run `handoff-pack healthcheck --json` and `python examples/quickstart.py` before tagging any release.
- Re-verify `redact_secrets()` regex coverage against newly issued cloud/LLM API key prefixes.
- Confirm `detect_handoff_cycles()` catches both self-loops and multi-hop cycles before release.
- Check `reconcile_symbios_contracts()` behavior on major schema version mismatches.
