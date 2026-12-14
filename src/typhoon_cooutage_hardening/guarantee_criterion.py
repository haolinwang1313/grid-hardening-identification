"""Guaranteed reductions in the finite, state-consistent coupling model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import combinations
from math import fsum

from scipy.optimize import linprog
from scipy.sparse import csr_matrix

from .investment_planning import PlanningProblem, State


@dataclass(frozen=True)
class LineCriterion:
    """Unconditional masses. The threshold interpretation requires monotonicity."""

    benefit: float
    neutral_mass: float
    zero_loss_mass: float
    critical_mass: float
    min_positive_gain: float | None
    critical_efficacy: float | None


def single_line(problem: PlanningProblem, i: int, s_lo: float = 0.0) -> LineCriterion:
    """Fill the signed lower tail, reserving s_lo mass for strictly positive gains.

    This is budget independent. Exact equality of supplied consequences defines
    neutrality. The critical efficacy is undefined for absent or harmful edges
    on the baseline support.
    """
    if i not in problem.lines:
        raise ValueError(f"unknown line {i}")
    edges = sorted(
        (problem.q[f] - problem.q[f - {i}], mass)
        for f, mass in problem.law.items() if i in f
    )
    positive = [(gain, mass) for gain, mass in edges if gain > 0]
    critical = fsum(mass for _, mass in positive)
    neutral = fsum(mass for gain, mass in edges if gain == 0)
    zero = fsum(p for f, p in problem.law.items() if i in f and problem.q[f] == 0)
    rho = problem.rho[i]
    if not 0 <= s_lo <= min(rho, critical):
        raise ValueError(f"infeasible critical rescue lower bound for line {i}")

    # Sum neutral capacity before subtraction to keep exact threshold ties.
    def tail(items: list[tuple[float, float]], remaining: float) -> float:
        terms = []
        for gain, mass in items:
            if remaining <= 0:
                break
            take = min(mass, remaining)
            terms.append(take * gain)
            remaining -= take
        return fsum(terms)

    negative = [(g, m) for g, m in edges if g < 0]
    capacity = fsum(m for g, m in edges if g <= 0)
    required = max(s_lo, rho - capacity)
    benefit = tail(positive, required) + tail(negative, rho - required)
    return LineCriterion(
        benefit, neutral, zero, critical, positive[0][0] if positive else None,
        neutral / problem.p[i] if edges and edges[0][0] >= 0 else None,
    )


def max_descendant_increase(problem: PlanningProblem) -> float:
    """Bound U(H)-V0 for every H, using the worst descendant in each row."""
    worst = {}
    for f in sorted(problem.q, key=len):
        worst[f] = max([problem.q[f]] + [worst[f - {i}] for i in f])
    return fsum(p * (worst[f] - problem.q[f]) for f, p in problem.law.items())


def neutral_union_holds(q: Mapping[State, float], f: State, plan: State) -> bool:
    """Under monotone recovery, test union closure on one row for a given plan."""
    neutral = {i for i in f & plan if q[f - {i}] == q[f]}
    return q[f - neutral] == q[f]


def portfolio_dual(
    problem: PlanningProblem, plan: State, *, neutral_only: bool = False
) -> float:
    """Small-instance portfolio dual, independent of the fixed-plan primal.

    Default value is the signed guaranteed benefit. With neutral_only, minimize
    mass outside the neutral sets instead. Zero then tests Minkowski membership,
    which certifies equality to V0 only under monotone recovery.
    """
    if not plan.issubset(problem.lines) or not problem.affordable(plan):
        raise ValueError(f"invalid or unaffordable plan {plan}")
    lines = sorted(plan)
    line_column = {i: len(problem.law) + j for j, i in enumerate(lines)}
    columns = []
    starts = [0]
    rhs = []
    for k, f in enumerate(problem.law):
        eligible = sorted(f & plan)
        for size in range(len(eligible) + 1):
            for rescued in combinations(eligible, size):
                gain = problem.q[f] - problem.q[f.difference(rescued)]
                columns.append(k)
                columns.extend(line_column[i] for i in rescued)
                starts.append(len(columns))
                rhs.append(float(gain != 0) if neutral_only else gain)
    weights = [*problem.law.values(), *(problem.rho[i] for i in lines)]
    rows = csr_matrix(
        ([1.0] * len(columns), columns, starts), shape=(len(rhs), len(weights))
    )
    result = linprog(
        [-w for w in weights], A_ub=rows, b_ub=rhs, bounds=(None, None),
        method="highs", options={"dual_feasibility_tolerance": 1e-10},
    )
    if not result.success:
        raise RuntimeError(f"portfolio dual for {plan}: {result.message}")
    return -float(result.fun)
