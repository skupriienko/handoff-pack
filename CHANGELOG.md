# Changelog

All notable changes to `handoff-pack` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.1] - 2026-12-08

### Changed
- Renamed package and distribution from `agent-handoff-cascade` (`agent_handoff_cascade`) to `handoff-pack` (`handoff_pack`).
- Updated CLI entrypoints to `handoff-pack` and `handoff-pack-mcp`.
- Updated `pyproject.toml` description to lead with the multi-agent handoff boundary failure problem.
- Polished `README.md` with verified CLI/Python examples, technical architecture reference, non-goals, and maintainer metadata.

### Added
- `examples/quickstart.py` demonstrating all four pillars (signed handoffs, cycle detection, L0-L4 context packing, secret-redacted bundling, and Symbios reconciliation).
- `docs/spec.md` technical specification.
- `CHANGELOG.md`.

## [1.0.0] - 2026-09-05

### Added
- Initial release with HMAC-SHA256 handoff packets, delegation cycle detection, L0-L4 context-cascade packing, secret-redacting repo bundler, Symbios contract reconciliation, CLI, and MCP 2026-07-28 server.
