"""Small synthetic checks against exhaustive fixed-plan coupling LPs."""

from __future__ import annotations

from itertools import product
from math import inf
from random import Random

import pytest

from typhoon_cooutage_hardening import investment_planning as ip

EMPTY = frozenset()


def _states(n: int) -> list[ip.State]:
    return [
        frozenset(i for i, present in enumerate(bits) if present)
        for bits in product((0, 1), repeat=n)
    ]


def _check_planning(problem: ip.PlanningProblem) -> dict[ip.State, ip.Interval]:
    intervals = problem.enumerate_plans()
    feasible = {
        h
        for h in _states(len(problem.costs))
        if problem.affordable(h) and all(problem.rho[i] > 0 for i in h)
    }
    assert intervals.keys() == feasible
    best = min(bounds.upper for bounds in intervals.values())
    tol = 1e-9 * (1 + abs(best))
    minimizers = {h for h, bounds in intervals.items() if bounds.upper <= best + 1e-10}
    regrets = ip.worst_case_regrets(intervals)

    def tie_break(h: ip.State):
        return sum(problem.costs[i] for i in h), tuple(
            i not in h for i in problem.lines
        )

    for plan, bounds in intervals.items():
        assert bounds.lower <= bounds.upper + tol
        assert regrets[plan] == pytest.approx(
            max(
                [0.0]
                + [bounds.upper - b.lower for h, b in intervals.items() if h != plan]
            ),
            abs=tol,
        )

    for formulation in ("direct", "recursive"):
        cert = problem.certificate(formulation)
        result = cert.optimum
        assert result.upper == pytest.approx(best, abs=tol)
        assert result.milp_upper == pytest.approx(best, abs=tol)
        assert result.plan == min(minimizers, key=tie_break)
        assert result.excluded_inert == {
            i for i in problem.lines if problem.rho[i] == 0
        }
        assert result.upper == intervals[result.plan].upper
        others = feasible - {result.plan}
        lower = min((intervals[h].lower for h in others), default=inf)
        if others:
            assert cert.alternative == min(
                (h for h in others if intervals[h].lower <= lower + 1e-10),
                key=tie_break,
            )
            assert cert.lower_alt == intervals[cert.alternative].lower
            assert intervals[cert.alternative].lower == pytest.approx(lower, abs=tol)
        else:
            assert cert.alternative is None
        assert cert.lower_alt == pytest.approx(lower, abs=tol)
        assert cert.milp_lower_alt == pytest.approx(lower, abs=tol)
        assert cert.regret == pytest.approx(regrets[result.plan], abs=tol)
        if lower > best + tol:
            assert cert.classification == "unique-optimal"
        elif lower < best - tol:
            assert cert.classification == "reversible"
        else:
            assert cert.classification == "tie"
    return intervals


def _random_problem(n: int, full: bool, seed: int) -> ip.PlanningProblem:
    rng = Random(seed)
    states = _states(n)
    # The sparse cases omit the last line even if its efficacy is positive.
    support = states if full else rng.sample(_states(n - 1), n + 1)
    weights = [rng.randint(1, 20) for _ in support]
    law = {g: w / sum(weights) for g, w in zip(support, weights)}
    efficacy = [rng.random() for _ in range(n)]
    if seed % 2 == 0:
        efficacy[:2] = [0.0, 1.0]
    q = {g: rng.uniform(0, 30) for g in states}
    costs = [rng.randint(1, 4) for _ in range(n)]
    return ip.PlanningProblem(law, efficacy, q, costs, sum(costs) // 2)


@pytest.mark.parametrize("n", range(3, 7))
@pytest.mark.parametrize("full", [False, True], ids=["sparse", "full"])
@pytest.mark.parametrize("seed", [101, 202, 303])
def test_randomized_formulations(n: int, full: bool, seed: int) -> None:
    problem = _random_problem(n, full, seed)
    if not full:
        assert problem.p[-1] == problem.rho[-1] == 0
        assert problem.increments[-1] == (0, 0)
    _check_planning(problem)


def test_regret_and_minimum_worst_consequence_choose_different_lines() -> None:
    # The example numbers lines from 1. Use zero-based indices here.
    first, second = frozenset({0}), frozenset({1})
    pair, triple = frozenset({0, 1}), frozenset({0, 1, 2})
    q = dict.fromkeys(_states(3), 10.0)
    q[second], q[second | {2}] = 0, 10
    q[first], q[first | {2}] = 6, 8
    problem = ip.PlanningProblem(
        {pair: 0.5, triple: 0.5}, [0.5, 0.5, 1], q, [1, 1, 2], 1
    )
    intervals = _check_planning(problem)
    assert intervals == {EMPTY: (10, 10), first: (5, 10), second: (8, 9)}
    regrets = ip.worst_case_regrets(intervals)
    assert regrets == {EMPTY: 5, first: 2, second: 4}
    assert min(regrets, key=regrets.get) == first
    cert = problem.certificate()
    assert cert.optimum.plan == second
    assert cert.alternative == first
    assert cert.classification == "reversible"


def test_zero_mass_intermediate_states_change_increment_bounds_and_optimum() -> None:
    pair = frozenset({0, 1})
    law = {pair: 1.0, frozenset({2}): 0.0}
    q = dict.fromkeys(_states(2), 10.0)
    q[EMPTY] = 0
    assert ip.downward_closure(law) == set(q)
    problem = ip.PlanningProblem(law, [0.75, 0.75, 1], q, [1, 1, 3], 2)
    assert problem.increments == ((-10, 0), (-10, 0), (0, 0))
    intervals = _check_planning(problem)
    assert intervals[pair] == pytest.approx((2.5, 5))
    for formulation in ("direct", "recursive"):
        solution = problem.optimize(formulation)
        assert solution.plan == pair
        assert solution.upper == pytest.approx(5)
    # Core rows 4 vs 4+4, plus 2n bounds and one budget row. Both upper
    # increments vanish, so the edge rows have no x coefficient.
    direct, recursive = problem.optimize("direct"), problem.optimize("recursive")
    assert (direct.rows, direct.nonzeros) == (11, 19)
    assert (recursive.rows, recursive.nonzeros) == (15, 27)


def test_zero_investment_strictly_optimal_despite_available_budget() -> None:
    state = frozenset({0, 1, 2})
    q = {g: 3 - len(g) for g in _states(3)}
    problem = ip.PlanningProblem({state: 1}, [1] * 3, q, [2] * 3, 3)
    intervals = _check_planning(problem)
    assert intervals[EMPTY] == (0, 0)
    assert problem.certificate().optimum.plan == EMPTY
    assert problem.certificate().classification == "unique-optimal"


def test_unaffordable_investments_leave_no_alternative() -> None:
    problem = ip.PlanningProblem({EMPTY: 1}, [0, 1, 0.5], {EMPTY: 7}, [2, 3, 4], 1)
    assert _check_planning(problem) == {EMPTY: (7, 7)}
    with pytest.raises(ValueError, match="exceeds budget"):
        problem.fixed_plan(frozenset({0}))


def test_zero_efficacy_and_zero_probability_lines_are_inert_even_when_free() -> None:
    line = frozenset({0})
    problem = ip.PlanningProblem({line: 1}, [0, 1], {line: 10, EMPTY: 1}, [0, 0], 0)
    assert _check_planning(problem) == {EMPTY: (10, 10)}
    assert problem.fixed_plan(frozenset({0, 1})) == (10, 10)
    cert = problem.certificate()
    assert cert.optimum.excluded_inert == {0, 1}
    assert cert.classification == "unique-optimal"
    assert cert.alternative is None


@pytest.mark.parametrize("costs,chosen,other", [([1, 1, 1], 0, 1), ([3, 2, 2], 1, 2)])
def test_genuine_tie_prefers_minimum_cost_then_lowest_index(
    costs, chosen, other
) -> None:
    lines = [frozenset({i}) for i in range(3)]
    q = dict.fromkeys(lines, 11.7)
    q[EMPTY] = 0.3
    problem = ip.PlanningProblem(
        dict.fromkeys(lines, 1 / 3), [0.37] * 3, q, costs, max(costs)
    )
    # Equal benefits from different lines, with the budget allowing only one.
    intervals = _check_planning(problem)
    assert len(intervals) == 4
    for formulation in ("direct", "recursive"):
        cert = problem.certificate(formulation)
        assert cert.optimum.plan == lines[chosen]
        assert cert.alternative == lines[other]
        assert cert.lower_alt == pytest.approx(11.7 - 11.4 * 0.37 / 3)
        assert cert.classification == "tie"


def test_certificate_uses_lp_endpoints_despite_milp_roundoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a, b = frozenset({0}), frozenset({1})
    problem = ip.PlanningProblem(
        {a: 0.5, b: 0.5}, [0.3, 0.3], {a: 10, b: 10, EMPTY: 0}, [1, 1], 1
    )
    solve = problem._solve_milp

    def noisy_objective(rows, objective, continuous_lb, *args):
        plan, value, count, nnz = solve(rows, objective, continuous_lb, *args)
        return plan, value + (1e-7 if continuous_lb < 0 else -1e-7), count, nnz

    monkeypatch.setattr(problem, "_solve_milp", noisy_objective)
    cert = problem.certificate()
    assert cert.optimum.milp_upper > cert.milp_lower_alt + 1e-7
    assert cert.optimum.upper == cert.lower_alt == 8.5
    assert cert.classification == "tie"
    assert cert.regret == 0


def test_file_rounding_and_fractional_costs() -> None:
    pair = frozenset({0, 1})
    problem = ip.PlanningProblem(
        {pair: 1 - 5e-10}, [1, 1], {h: len(h) for h in _states(2)}, [0.1, 0.2], 0.3
    )
    assert _check_planning(problem)[pair] == (0, 0)
    with pytest.raises(ValueError, match="probabilities"):
        ip.PlanningProblem({EMPTY: 1 + 2e-9}, [1], {EMPTY: 1}, [1], 1)


def test_exact_cardinality_forces_a_costly_second_line() -> None:
    pair = frozenset({0, 1})
    problem = ip.PlanningProblem(
        {pair: 1},
        [1, 1],
        {pair: 3, frozenset({0}): 4, frozenset({1}): 1, EMPTY: 2},
        [1, 1],
        2,
    )
    assert problem.optimize().plan == {0}
    for formulation in ("direct", "recursive"):
        result = problem.optimize(formulation, cardinality=2)
        assert result.plan == pair
        assert result.upper == pytest.approx(2)
    with pytest.raises(RuntimeError, match="planning MILP"):
        problem.optimize(cardinality=3)


def test_missing_descendant_is_rejected_even_if_unaffordable() -> None:
    line = frozenset({0})
    with pytest.raises(ValueError, match="consequence for frozenset"):
        ip.PlanningProblem({line: 1}, [0], {line: 5}, [1], 0)


@pytest.mark.parametrize(
    "law,efficacy,costs,budget,error",
    [
        ({EMPTY: 0.9}, [1], [1], 1, "probabilities"),
        ({EMPTY: 2, frozenset({0}): -1}, [1], [1], 1, "probabilities"),
        ({frozenset({1}): 1}, [1], [1], 1, "unknown line"),
        ({EMPTY: 1}, [1.01], [1], 1, "efficacy"),
        ({EMPTY: 1}, [], [1], 1, "efficacy"),
        ({EMPTY: 1}, [1], [-1], 1, "costs"),
        ({EMPTY: 1}, [1], [1], -1, "budget"),
    ],
)
def test_invalid_inputs(law, efficacy, costs, budget, error) -> None:
    with pytest.raises(ValueError, match=error):
        ip.PlanningProblem(law, efficacy, {EMPTY: 0}, costs, budget)


def test_failed_solves_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    from scipy.optimize import OptimizeResult

    problem = _random_problem(3, True, 101)
    failure = OptimizeResult(success=False, status=2, message="infeasible")
    monkeypatch.setattr(ip, "linprog", lambda *args, **kwargs: failure)
    with pytest.raises(RuntimeError, match="coupling LP for plan .*infeasible"):
        problem.enumerate_plans()
    monkeypatch.setattr(ip, "milp", lambda *args, **kwargs: failure)
    with pytest.raises(RuntimeError, match="planning MILP.*infeasible"):
        problem.certificate()


@pytest.mark.parametrize("mass", [1e-6, 1e-8])
def test_rare_event_can_determine_the_best_alternative(mass: float) -> None:
    rare, common = frozenset({0}), frozenset({1})
    problem = ip.PlanningProblem(
        {rare: mass, common: 1 - mass},
        [1, 1],
        {rare: 10, common: 10, EMPTY: 0},
        [1, 1],
        1,
    )
    _check_planning(problem)
    cert = problem.certificate()
    assert cert.optimum.plan == common
    assert cert.alternative == rare
    assert cert.lower_alt == pytest.approx(10 * (1 - mass), abs=1e-10)
