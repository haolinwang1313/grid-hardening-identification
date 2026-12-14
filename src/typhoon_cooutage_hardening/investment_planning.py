"""Finite-state BA planning with independent coupling choices across plans.

States and plans are frozensets of zero-based line indices. Consequences depend
only on the final state. All optimization is in memory, using SciPy/HiGHS.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from math import fsum, inf, isclose, isfinite
from typing import Literal, NamedTuple

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_matrix

State = frozenset[int]
Formulation = Literal["direct", "recursive"]

# Express probability mass in smaller units so a rare event (e.g. 1e-6)
# cannot disappear within the MILP's absolute feasibility tolerance.
# A power of two scales binary floats exactly. Convert objectives back to MW.
_MASS_UNITS = 2**20


class Interval(NamedTuple):
    lower: float
    upper: float


@dataclass(frozen=True)
class PlanningResult:
    """LP-checked minimizer of U and primary MILP diagnostics before presolve."""

    plan: State
    upper: float
    rows: int
    nonzeros: int
    milp_upper: float
    excluded_inert: State


@dataclass(frozen=True)
class PlanningCertificate:
    optimum: PlanningResult
    alternative: State | None
    lower_alt: float
    classification: Literal["unique-optimal", "tie", "reversible"]
    regret: float
    milp_lower_alt: float


def _subsets(lines: Iterable[int]) -> Iterator[State]:
    items = sorted(lines)
    for size in range(len(items) + 1):
        yield from map(frozenset, combinations(items, size))


def downward_closure(support: Iterable[State]) -> set[State]:
    """Include every descendant, even when its baseline probability is zero."""
    if isinstance(support, Mapping):
        support = [state for state, mass in support.items() if mass > 0]
    return {child for state in support for child in _subsets(state)}


def worst_case_regrets(intervals: Mapping[State, Interval]) -> dict[State, float]:
    """Exclude self-comparison, including when several lower endpoints tie."""
    ordered = sorted(intervals, key=lambda plan: intervals[plan].lower)
    regrets = {}
    for plan, bounds in intervals.items():
        index = int(plan == ordered[0])
        other = intervals[ordered[index]].lower if index < len(ordered) else inf
        regrets[plan] = max(0.0, bounds.upper - other)
    return regrets


class _Rows:
    """Sparse constraint rows, omitting zero coefficients from size counts."""

    def __init__(self) -> None:
        self.columns: list[int] = []
        self.values: list[float] = []
        self.starts = [0]
        self.lower: list[float] = []
        self.upper: list[float] = []

    def add(self, terms: dict[int, float], lower: float, upper: float = inf) -> None:
        for column, value in terms.items():
            if value:
                self.columns.append(column)
                self.values.append(value)
        self.starts.append(len(self.values))
        self.lower.append(lower)
        self.upper.append(upper)

    def matrix(self, width: int) -> csr_matrix:
        return csr_matrix(
            (self.values, self.columns, self.starts), shape=(len(self.lower), width)
        )


class PlanningProblem:
    """Build the plan-independent state space, marginals and increment bounds.

    File probabilities may sum to one within 1e-9 absolute, without rescaling.
    Planning, enumeration and certificates exclude lines with zero rescue mass.
    A supplied fixed plan can still be evaluated with those lines included.
    Ties within 1e-10 MW in either MILP are broken by minimum cost, then lexicographically
    by line rank (prefer inclusion at the first differing zero-based index).
    """

    def __init__(
        self,
        law: Mapping[State, float],
        efficacy: Sequence[float],
        consequence: Mapping[State, float],
        costs: Sequence[float],
        budget: float,
    ) -> None:
        self.costs = tuple(costs)
        self.budget = budget
        self.lines = range(len(costs))
        if not isfinite(budget) or budget < 0:
            raise ValueError("budget must be finite and nonnegative")
        if any(not isfinite(c) or c < 0 for c in costs):
            raise ValueError("costs must be finite and nonnegative")
        if len(efficacy) != len(costs) or any(not 0 <= e <= 1 for e in efficacy):
            raise ValueError("expected one efficacy in [0, 1] per line")
        if any(not isfinite(p) or p < 0 for p in law.values()) or not isclose(
            fsum(law.values()), 1.0, rel_tol=0, abs_tol=1e-9
        ):
            raise ValueError("baseline probabilities must be nonnegative and sum to 1")
        for state in law:
            if not state.issubset(self.lines):
                raise ValueError(f"unknown line in baseline state {state}")
        self.law = {state: p for state, p in law.items() if p > 0}
        self.q = {}
        for state in sorted(downward_closure(self.law), key=lambda s: sorted(s)):
            if state not in consequence or not isfinite(consequence[state]):
                raise ValueError(f"missing or nonfinite consequence for {state}")
            self.q[state] = consequence[state]
        self.p = tuple(
            fsum(p for state, p in self.law.items() if i in state) for i in self.lines
        )
        self.rho = tuple(self.p[i] * efficacy[i] for i in self.lines)
        self.excluded_inert = frozenset(i for i in self.lines if self.rho[i] == 0)
        self.active = tuple(i for i in self.lines if i not in self.excluded_inert)
        self.increments = tuple(self._increment_bounds(i) for i in self.lines)

    def _increment_bounds(self, i: int) -> Interval:
        # An absent line has no edges or rescue mass. Its t can be fixed at 0.
        if self.p[i] == 0:
            return Interval(0.0, 0.0)
        deltas = [self.q[g - {i}] - value for g, value in self.q.items() if i in g]
        return Interval(min(deltas), max(deltas))

    def affordable(self, plan: State) -> bool:
        cost = fsum(self.costs[i] for i in plan)
        return cost <= self.budget or isclose(cost, self.budget, rel_tol=1e-12)

    def _coupling(
        self, plan: State | None, cardinality: int | None = None
    ) -> tuple[_Rows, list[float]]:
        """Build mass equalities for a fixed plan, or for investment variables x."""
        joint = plan is None
        eligible = frozenset(self.lines) if plan is None else plan
        objective = [0.0] * len(self.lines) if joint else []
        rescued = {i: {} for i in sorted(eligible)}
        rows = _Rows()
        for state, mass in self.law.items():
            outgoing = {}
            for removed in _subsets(state & eligible):
                if cardinality is not None and len(removed) > cardinality:
                    break  # Subsets are ordered by size. These masses must vanish.
                column = len(objective)
                objective.append(self.q[state - removed])
                outgoing[column] = 1.0
                for i in removed:
                    rescued[i][column] = 1.0
            rows.add(outgoing, mass * _MASS_UNITS, mass * _MASS_UNITS)
        for i, terms in rescued.items():
            target = self.rho[i] * _MASS_UNITS
            if joint:
                # Nonnegative gamma and zero rescue mass forbid removing i if x_i=0.
                terms[i] = -target
                target = 0.0
            rows.add(terms, target, target)
        return rows, objective

    def fixed_plan(self, plan: State) -> Interval:
        """Solve the two coupling LPs. Surface any infeasible plan or LP failure."""
        if not plan.issubset(self.lines):
            raise ValueError(f"unknown line in plan {plan}")
        if not self.affordable(plan):
            raise ValueError(f"plan {plan} exceeds budget {self.budget}")
        rows, objective = self._coupling(plan)
        matrix = rows.matrix(len(objective))

        def endpoint(sign: int) -> float:
            result = linprog(
                sign * np.asarray(objective),
                A_eq=matrix,
                b_eq=rows.lower,
                method="highs",
                options={"dual_feasibility_tolerance": 1e-10},
            )
            if not result.success:
                raise RuntimeError(f"coupling LP for plan {plan}: {result.message}")
            return sign * float(result.fun) / _MASS_UNITS

        return Interval(endpoint(1), endpoint(-1))

    def enumerate_plans(self) -> dict[State, Interval]:
        """Exhaustive reference for small instances, including the empty plan."""
        return {
            h: self.fixed_plan(h) for h in _subsets(self.active) if self.affordable(h)
        }

    def _solve_milp(
        self,
        rows: _Rows,
        objective: list[float],
        continuous_lb: float,
        cardinality: int | None = None,
    ) -> tuple[State, float, int, int]:
        # In both models x comes first. The remaining columns are free dual
        # variables or nonnegative coupling masses, respectively.
        n = len(self.lines)
        m = len(objective) - n
        rows.add(dict(enumerate(self.costs)), -inf, self.budget)
        if cardinality is not None:
            rows.add(dict.fromkeys(self.active, 1), cardinality, cardinality)
        bounds = Bounds(
            [0] * n + [continuous_lb] * m,
            [int(i in self.active) for i in self.lines] + [inf] * m,
        )

        def solve(target: list[float]) -> tuple[State, float]:
            result = milp(
                target,
                integrality=[1] * n + [0] * m,
                bounds=bounds,
                constraints=LinearConstraint(
                    rows.matrix(n + m), rows.lower, rows.upper
                ),
                options={"mip_rel_gap": 0.0},
            )
            if not result.success:
                raise RuntimeError(f"planning MILP: {result.message}")
            return frozenset(i for i in self.lines if result.x[i] > 0.5), float(
                result.fun
            )

        size = len(rows.lower), len(rows.values)
        plan, primary = solve(objective)
        # Keep the primary objective separate from the secondary objectives.
        # Apply the policy comparison tolerance in the same units as the model.
        if self.active:
            rows.add(dict(enumerate(objective)), -inf, primary + 1e-10 * _MASS_UNITS)
            if cardinality is None or len(set(self.costs)) > 1:
                cheapest, _ = solve(list(self.costs) + [0.0] * m)
                rows.add(
                    dict(enumerate(self.costs)),
                    -inf,
                    fsum(self.costs[i] for i in cheapest),
                )
            rank = [float(-(1 << (n - 1 - i))) for i in self.lines]
            plan, _ = solve(rank + [0.0] * m)
        if not self.affordable(plan):
            raise RuntimeError(f"MILP returned over-budget plan {plan}")
        return plan, primary / _MASS_UNITS, *size

    def optimize(
        self, formulation: Formulation = "recursive", *, cardinality: int | None = None
    ) -> PlanningResult:
        """Minimize U within budget, optionally requiring exactly k active lines."""
        if formulation not in ("direct", "recursive"):
            raise ValueError(f"unknown formulation {formulation!r}")
        n = len(self.lines)
        states = self.law if formulation == "direct" else self.q
        a = {g: 2 * n + k for k, g in enumerate(states)}
        masses = [*self.rho, *(self.law.get(g, 0.0) for g in states)]
        objective = [0.0] * n + [p * _MASS_UNITS for p in masses]
        rows = _Rows()
        for i, (lo, hi) in enumerate(self.increments):
            rows.add({n + i: 1, i: -lo}, 0)
            rows.add({n + i: -1, i: hi}, 0)

        # Columns [n, 2n) are t. Move each constant d_i^+ to the RHS.
        for g in states:
            if formulation == "direct":
                for removed in _subsets(g):
                    terms = {a[g]: 1.0}
                    for i in removed:
                        terms[n + i] = 1.0
                        terms[i] = -self.increments[i].upper
                    rhs = self.q[g - removed] - fsum(
                        self.increments[i].upper for i in removed
                    )
                    rows.add(terms, rhs)
            else:
                rows.add({a[g]: 1.0}, self.q[g])
                for i in sorted(g):
                    hi = self.increments[i].upper
                    rows.add({a[g]: 1, a[g - {i}]: -1, n + i: 1, i: -hi}, -hi)
        plan, milp_upper, count, nnz = self._solve_milp(
            rows, objective, -inf, cardinality
        )
        upper = self.fixed_plan(plan).upper
        return PlanningResult(plan, upper, count, nnz, milp_upper, self.excluded_inert)

    def certificate(
        self, formulation: Formulation = "recursive", *, cardinality: int | None = None
    ) -> PlanningCertificate:
        """Compare the minimax plan to the best distinct attainable alternative.

        With no alternative, min(empty) is +infinity. Otherwise one joint MILP
        minimizes L over all other plans. Equality uses 1e-9 * (1 + |U|).
        """
        optimum = self.optimize(formulation, cardinality=cardinality)
        chosen = optimum.plan
        if cardinality is None:
            has_other = bool(chosen) or any(
                self.affordable(frozenset({i})) for i in self.active
            )
        else:
            # If any other k-set is affordable, a single exchange is affordable.
            has_other = any(
                self.affordable(chosen - {i} | {j})
                for i in chosen
                for j in self.active
                if j not in chosen
            )
        if not has_other:
            return PlanningCertificate(optimum, None, inf, "unique-optimal", 0.0, inf)

        rows, objective = self._coupling(None, cardinality)
        # Hamming distance from the chosen plan must be at least one.
        rows.add({i: -1 if i in chosen else 1 for i in self.lines}, 1 - len(chosen))
        alternative, milp_lower, _, _ = self._solve_milp(
            rows, objective, 0.0, cardinality
        )
        lower = self.fixed_plan(alternative).lower
        gap = optimum.upper - lower
        tolerance = 1e-9 * (1 + abs(optimum.upper))
        if abs(gap) <= tolerance:
            classification = "tie"
        elif gap < 0:
            classification = "unique-optimal"
        else:
            classification = "reversible"
        return PlanningCertificate(
            optimum, alternative, lower, classification, max(0.0, gap), milp_lower
        )
