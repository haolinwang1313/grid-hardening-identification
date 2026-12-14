"""Boundary cases for the finite-state guaranteed-benefit criteria."""

from __future__ import annotations

import pytest

from typhoon_cooutage_hardening.guarantee_criterion import (
    max_descendant_increase,
    neutral_union_holds,
    portfolio_dual,
    single_line,
)
from typhoon_cooutage_hardening.investment_planning import PlanningProblem

EMPTY, A, B, AB = map(frozenset, ((), (0,), (1,), (0, 1)))


@pytest.mark.parametrize("e,gain", [(0, 0), (0.25, -0.5), (0.5, 0), (1, 1)])
def test_signed_tail_and_cancellation(e: float, gain: float) -> None:
    problem = PlanningProblem(
        {A: 0.25, AB: 0.75}, [e, 0], {EMPTY: 2, A: 0, B: 1, AB: 3}, [1, 1], 2
    )
    result = single_line(problem, 0)
    assert result.benefit == pytest.approx(gain)
    assert result.critical_efficacy is None
    assert portfolio_dual(problem, A) == pytest.approx(gain)
    assert portfolio_dual(problem, A, neutral_only=True) == pytest.approx(e)
    assert max_descendant_increase(problem) == pytest.approx(0.5)


def test_joint_rescue_cannot_hide_in_individually_neutral_states() -> None:
    problem = PlanningProblem(
        {AB: 1}, [0.8, 0.7], {EMPTY: 0, A: 1, B: 1, AB: 1}, [1, 1], 2
    )
    assert not neutral_union_holds(problem.q, AB, AB)
    assert neutral_union_holds(problem.q, AB, A)
    for i in AB:
        result = single_line(problem, i)
        assert result.neutral_mass == result.critical_efficacy == 1
        assert result.zero_loss_mass == result.benefit == 0
    assert portfolio_dual(problem, AB, neutral_only=True) == pytest.approx(0.5)
    assert portfolio_dual(problem, AB) == pytest.approx(0.5)


def test_neutral_box_on_positive_loss_rows() -> None:
    # A third failed line determines the loss, leaving both other lines neutral.
    abc = frozenset([0, 1, 2])
    q = {abc: 3, AB: 0, abc - A: 3, abc - B: 3, abc - AB: 3}
    assert neutral_union_holds(q, abc, abc)
    assert neutral_union_holds(q, abc, AB)
    assert neutral_union_holds(q, abc, EMPTY)


def test_overlapping_critical_events_are_not_additive() -> None:
    problem = PlanningProblem(
        {AB: 1}, [1, 1], {EMPTY: 0, A: 0, B: 0, AB: 1}, [1, 1], 2
    )
    assert sum(single_line(problem, i, 1).benefit for i in AB) == 2
    assert portfolio_dual(problem, AB) == 1


def test_information_constraint_and_neutral_boundary() -> None:
    problem = PlanningProblem(
        {A: 0.6, AB: 0.4}, [0.6, 0], {EMPTY: 0, A: 0, B: 2, AB: 5}, [1, 1], 1
    )
    result = single_line(problem, 0)
    assert result.benefit == 0
    assert result.critical_efficacy == result.zero_loss_mass == 0.6
    assert result.min_positive_gain == 3
    assert single_line(problem, 0, 0.2).benefit == pytest.approx(0.6)
    with pytest.raises(ValueError, match="infeasible critical"):
        single_line(problem, 0, 0.5)
    with pytest.raises(ValueError, match="unaffordable"):
        portfolio_dual(problem, AB)


def test_absent_line_and_zero_loss_simultaneous_rescues() -> None:
    problem = PlanningProblem(
        {AB: 1}, [1, 1, 1], dict.fromkeys([EMPTY, A, B, AB], 0), [1] * 3, 3
    )
    assert single_line(problem, 2).critical_efficacy is None
    assert single_line(problem, 2).min_positive_gain is None
    assert portfolio_dual(problem, AB, neutral_only=True) == 0
    with pytest.raises(ValueError, match="unknown line"):
        single_line(problem, 3)


def test_neutral_capacity_at_a_fractional_threshold() -> None:
    ac = frozenset([0, 2])
    law = {A: 0.1, AB: 0.2, ac: 0.7}
    q = {EMPTY: 0, A: 0, B: 0, AB: 0, frozenset([2]): 0, ac: 100}
    problem = PlanningProblem(law, [0.1 + 0.2, 0, 0], q, [1] * 3, 1)
    assert single_line(problem, 0).benefit == 0


def test_signed_minimum_can_equal_baseline_without_all_plans_tied() -> None:
    problem = PlanningProblem(
        {AB: 1}, [1, 1], {EMPTY: 0, A: 1, B: 2, AB: 1}, [1, 1], 1
    )
    gains = [portfolio_dual(problem, h) for h in (EMPTY, A, B)]
    assert max(gains) == 0
    assert min(gains) == -1
    assert portfolio_dual(problem, A, neutral_only=True) == 1
