"""Property-based tests for context-cascade budget invariants and DAG cycle freedom."""

from __future__ import annotations

from agent_handoff_cascade.engine import detect_handoff_cycles, pack_context_cascade
from agent_handoff_cascade.models import CascadeLayer, ContextItem


def test_property_cascade_never_exceeds_budget_when_l0_fits() -> None:
    items = [
        ContextItem(f"l0-{i}", CascadeLayer.L0_SYSTEM, "X" * 16, priority=1.0)
        for i in range(2)
    ] + [
        ContextItem(f"l3-{i}", CascadeLayer(1 + (i % 4)), "Y" * (12 + i * 4), priority=float(i % 5 + 1))
        for i in range(15)
    ]
    for budget in (10, 20, 40, 80, 150):
        res = pack_context_cascade(items, token_budget=budget)
        assert res.l0_overflow is False
        assert res.used_tokens <= budget
        assert set(res.kept_ids).isdisjoint(set(res.pruned_ids))


def test_property_dag_edges_always_cycle_free() -> None:
    edges = [(f"agent-{i}", f"agent-{j}") for i in range(6) for j in range(i + 1, 6)]
    assert detect_handoff_cycles(edges) == []
