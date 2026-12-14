"""Deterministic DC load-shedding OPF with independent acceptance checks."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, pi
from typing import TYPE_CHECKING, Any, Iterable, Sequence

import numpy as np
from scipy.optimize import linprog

if TYPE_CHECKING:
    from .power_data import PowerCase


class DCOPFError(RuntimeError):
    """Base class for DCOPF solver and acceptance failures."""


class DCOPFSolverLimitError(DCOPFError):
    """The HiGHS solve stopped at an iteration or time limit."""


class DCOPFInfeasibleError(DCOPFError):
    """The assembled DCOPF was reported infeasible."""


class DCOPFUnboundedError(DCOPFError):
    """The assembled DCOPF was reported unbounded."""


class DCOPFNumericalError(DCOPFError):
    """The solver or the independent checker rejected the result."""


@dataclass(frozen=True)
class DCOPFTolerances:
    """Frozen solver and post-solve numerical tolerances in p.u."""

    primal_feasibility: float = 1e-9
    dual_feasibility: float = 1e-9
    acceptance: float = 1e-8
    objective_consistency: float = 1e-10

    def __post_init__(self) -> None:
        values = (
            self.primal_feasibility,
            self.dual_feasibility,
            self.acceptance,
            self.objective_consistency,
        )
        if any(not isfinite(value) or value <= 0.0 for value in values):
            raise ValueError("DCOPF tolerances must be finite and strictly positive")


@dataclass(frozen=True)
class DCOPFResidualSummary:
    """Maximum independently recomputed violation by constraint family."""

    nodal_balance: float
    flow_equation: float
    reference_angle: float
    variable_bounds: float
    thermal_limits: float
    angle_limits: float
    objective_consistency: float

    @property
    def maximum_constraint_violation(self) -> float:
        return max(
            self.nodal_balance,
            self.flow_equation,
            self.reference_angle,
            self.variable_bounds,
            self.thermal_limits,
            self.angle_limits,
        )


@dataclass(frozen=True)
class DCOPFResult:
    """Stable scientific result; optimizer vectors and logs are intentionally omitted."""

    load_shed_mw: float
    solver_status: int
    active_generator_count: int
    active_branch_count: int
    component_count: int
    reference_bus_ids: tuple[int, ...]
    outaged_asset_ids: tuple[str, ...]
    residuals: DCOPFResidualSummary


@dataclass(frozen=True)
class _Layout:
    theta: slice
    generation: slice
    shed: slice
    flow: slice
    size: int


@dataclass(frozen=True)
class _Problem:
    case: Any
    buses: tuple[Any, ...]
    generators: tuple[Any, ...]
    branches: tuple[Any, ...]
    bus_index: dict[int, int]
    layout: _Layout
    references: tuple[int, ...]
    c: np.ndarray
    a_eq: np.ndarray
    b_eq: np.ndarray
    a_ub: np.ndarray | None
    b_ub: np.ndarray | None
    bounds: tuple[tuple[float | None, float | None], ...]


def _degrees(value: float) -> float:
    return value * pi / 180.0


def _has_angle_limits(branch: Any) -> bool:
    return not (branch.angle_min_deg == 0.0 and branch.angle_max_deg == 0.0)


def _max_abs(values: np.ndarray) -> float:
    return float(np.max(np.abs(values))) if values.size else 0.0


def _max_positive(values: Sequence[float]) -> float:
    return max((float(value) for value in values), default=0.0)


def _status_error(status: int, message: str) -> DCOPFError:
    detail = f"DCOPF solver status {status}"
    if message:
        detail = f"{detail}: {message}"
    if status == 1:
        return DCOPFSolverLimitError(detail)
    if status == 2:
        return DCOPFInfeasibleError(detail)
    if status == 3:
        return DCOPFUnboundedError(detail)
    return DCOPFNumericalError(detail)


def _connected_components(
    bus_ids: tuple[int, ...], branches: tuple[Any, ...]
) -> tuple[tuple[int, ...], ...]:
    neighbors = {bus_id: set() for bus_id in bus_ids}
    for branch in branches:
        neighbors[branch.from_bus].add(branch.to_bus)
        neighbors[branch.to_bus].add(branch.from_bus)
    components: list[tuple[int, ...]] = []
    unseen = set(bus_ids)
    while unseen:
        start = min(unseen)
        stack = [start]
        component: list[int] = []
        unseen.remove(start)
        while stack:
            bus_id = stack.pop()
            component.append(bus_id)
            for neighbor in sorted(neighbors[bus_id], reverse=True):
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        components.append(tuple(sorted(component)))
    return tuple(components)


def _validate_case(case: PowerCase) -> None:
    if not isfinite(case.base_mva) or case.base_mva <= 0.0:
        raise ValueError("base_mva must be finite and strictly positive")
    if not case.buses:
        raise ValueError("power case must contain at least one active bus")
    bus_ids = [bus.bus_id for bus in case.buses]
    if len(set(bus_ids)) != len(bus_ids):
        raise ValueError("power case contains duplicate bus IDs")
    known_buses = set(bus_ids)
    for bus in case.buses:
        if bus.bus_type == 4:
            raise ValueError(f"type-4 bus {bus.bus_id} must be excluded at import")
        if not isfinite(bus.pd_mw) or bus.pd_mw < 0.0:
            raise ValueError(f"bus {bus.bus_id} has invalid nonnegative pd_mw")
        if not isfinite(bus.gs_mw) or bus.gs_mw != 0.0:
            raise ValueError(f"bus {bus.bus_id} must have gs_mw equal to zero")
    generator_ids: set[str] = set()
    for generator in case.generators:
        if generator.generator_id in generator_ids:
            raise ValueError(f"duplicate generator ID {generator.generator_id!r}")
        generator_ids.add(generator.generator_id)
        if generator.status not in {0, 1}:
            raise ValueError(
                f"generator {generator.generator_id!r} status must be 0 or 1"
            )
        if generator.bus_id not in known_buses:
            raise ValueError(
                f"generator {generator.generator_id!r} references unknown bus "
                f"{generator.bus_id}"
            )
        if not all(
            isfinite(value) for value in (generator.pmin_mw, generator.pmax_mw)
        ):
            raise ValueError(
                f"generator {generator.generator_id!r} has nonfinite limits"
            )
        if generator.pmax_mw < 0.0:
            raise ValueError(
                f"generator {generator.generator_id!r} has negative pmax_mw"
            )
    branch_ids: set[str] = set()
    for branch in case.branches:
        if branch.asset_id in branch_ids:
            raise ValueError(f"duplicate branch asset ID {branch.asset_id!r}")
        branch_ids.add(branch.asset_id)
        if branch.status not in {0, 1}:
            raise ValueError(f"branch {branch.asset_id!r} status must be 0 or 1")
        if branch.from_bus not in known_buses or branch.to_bus not in known_buses:
            raise ValueError(f"branch {branch.asset_id!r} references an unknown bus")
        values = (
            branch.reactance_pu,
            branch.tap_ratio,
            branch.shift_deg,
            branch.rate_a_mva,
            branch.angle_min_deg,
            branch.angle_max_deg,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError(f"branch {branch.asset_id!r} has nonfinite DC data")
        if branch.reactance_pu == 0.0:
            raise ValueError(f"branch {branch.asset_id!r} has zero reactance")
        if branch.tap_ratio < 0.0:
            raise ValueError(f"branch {branch.asset_id!r} has negative tap ratio")
        if branch.rate_a_mva < 0.0:
            raise ValueError(f"branch {branch.asset_id!r} has negative rate_a_mva")
        if branch.angle_min_deg > branch.angle_max_deg:
            raise ValueError(f"branch {branch.asset_id!r} has inverted angle limits")


def _assemble_problem(
    case: PowerCase, outaged_asset_ids: tuple[str, ...]
) -> _Problem:
    _validate_case(case)
    known_branch_ids = {branch.asset_id for branch in case.branches}
    unknown = sorted(set(outaged_asset_ids) - known_branch_ids)
    if unknown:
        raise ValueError(f"unknown outaged branch asset IDs: {unknown!r}")

    buses = tuple(case.buses)
    generators = tuple(gen for gen in case.generators if gen.status > 0)
    outage_set = set(outaged_asset_ids)
    branches = tuple(
        branch
        for branch in case.branches
        if branch.status > 0 and branch.asset_id not in outage_set
    )
    bus_ids = tuple(bus.bus_id for bus in buses)
    bus_index = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    components = _connected_components(bus_ids, branches)
    bus_by_id = {bus.bus_id: bus for bus in buses}
    references = tuple(
        min(
            (bus_id for bus_id in component if bus_by_id[bus_id].bus_type == 3),
            default=min(component),
        )
        for component in components
    )

    n_bus = len(buses)
    n_gen = len(generators)
    n_branch = len(branches)
    theta = slice(0, n_bus)
    generation = slice(theta.stop, theta.stop + n_gen)
    shed = slice(generation.stop, generation.stop + n_bus)
    flow = slice(shed.stop, shed.stop + n_branch)
    layout = _Layout(theta, generation, shed, flow, flow.stop)

    c = np.zeros(layout.size, dtype=float)
    c[shed] = 1.0
    bounds: list[tuple[float | None, float | None]] = [
        (None, None) for _ in range(n_bus)
    ]
    reference_set = set(references)
    for bus_index_value, bus in enumerate(buses):
        if bus.bus_id in reference_set:
            bounds[theta.start + bus_index_value] = (0.0, 0.0)
    bounds.extend((0.0, gen.pmax_mw / case.base_mva) for gen in generators)
    bounds.extend((0.0, bus.pd_mw / case.base_mva) for bus in buses)
    for branch in branches:
        limit = (
            branch.rate_a_mva / case.base_mva
            if branch.rate_a_mva > 0.0
            else None
        )
        bounds.append((-limit, limit) if limit is not None else (None, None))

    balance = np.zeros((n_bus, layout.size), dtype=float)
    balance_rhs = np.array(
        [bus.pd_mw / case.base_mva for bus in buses], dtype=float
    )
    balance[:, shed] = np.eye(n_bus)
    for gen_index, generator in enumerate(generators):
        balance[bus_index[generator.bus_id], generation.start + gen_index] += 1.0
    for branch_index, branch in enumerate(branches):
        flow_index = flow.start + branch_index
        balance[bus_index[branch.from_bus], flow_index] -= 1.0
        balance[bus_index[branch.to_bus], flow_index] += 1.0

    flow_equations = np.zeros((n_branch, layout.size), dtype=float)
    flow_rhs = np.zeros(n_branch, dtype=float)
    for branch_index, branch in enumerate(branches):
        effective_tap = branch.tap_ratio if branch.tap_ratio != 0.0 else 1.0
        susceptance = 1.0 / (branch.reactance_pu * effective_tap)
        flow_equations[branch_index, flow.start + branch_index] = 1.0
        flow_equations[
            branch_index, theta.start + bus_index[branch.from_bus]
        ] = -susceptance
        flow_equations[
            branch_index, theta.start + bus_index[branch.to_bus]
        ] = susceptance
        flow_rhs[branch_index] = -susceptance * _degrees(branch.shift_deg)

    a_eq = np.vstack((balance, flow_equations))
    b_eq = np.concatenate((balance_rhs, flow_rhs))

    angle_rows: list[np.ndarray] = []
    angle_rhs: list[float] = []
    for branch in branches:
        if not _has_angle_limits(branch):
            continue
        from_index = theta.start + bus_index[branch.from_bus]
        to_index = theta.start + bus_index[branch.to_bus]
        if branch.angle_max_deg < 360.0:
            row = np.zeros(layout.size, dtype=float)
            row[from_index] = 1.0
            row[to_index] = -1.0
            angle_rows.append(row)
            angle_rhs.append(_degrees(branch.angle_max_deg))
        if branch.angle_min_deg > -360.0:
            row = np.zeros(layout.size, dtype=float)
            row[from_index] = -1.0
            row[to_index] = 1.0
            angle_rows.append(row)
            angle_rhs.append(-_degrees(branch.angle_min_deg))
    a_ub = np.array(angle_rows, dtype=float) if angle_rows else None
    b_ub = np.array(angle_rhs, dtype=float) if angle_rows else None
    return _Problem(
        case=case,
        buses=buses,
        generators=generators,
        branches=branches,
        bus_index=bus_index,
        layout=layout,
        references=references,
        c=c,
        a_eq=a_eq,
        b_eq=b_eq,
        a_ub=a_ub,
        b_ub=b_ub,
        bounds=tuple(bounds),
    )


def _independent_check(
    problem: _Problem,
    solution: np.ndarray,
    solver_fun: float,
    tolerances: DCOPFTolerances,
) -> DCOPFResidualSummary:
    if solution.shape != (problem.layout.size,) or not np.all(np.isfinite(solution)):
        raise DCOPFNumericalError("DCOPF solution has invalid shape or nonfinite values")
    if not isfinite(solver_fun):
        raise DCOPFNumericalError("DCOPF objective is nonfinite")

    n_bus = len(problem.buses)
    balance_residual = problem.a_eq[:n_bus] @ solution - problem.b_eq[:n_bus]
    flow_residual = problem.a_eq[n_bus:] @ solution - problem.b_eq[n_bus:]
    reference_residual = np.array(
        [
            solution[
                problem.layout.theta.start + problem.bus_index[reference_bus_id]
            ]
            for reference_bus_id in problem.references
        ],
        dtype=float,
    )

    bound_violations: list[float] = []
    for value, (lower, upper) in zip(solution, problem.bounds, strict=True):
        if lower is not None:
            bound_violations.append(max(lower - value, 0.0))
        if upper is not None:
            bound_violations.append(max(value - upper, 0.0))

    thermal_violations: list[float] = []
    angle_violations: list[float] = []
    for branch_index, branch in enumerate(problem.branches):
        branch_flow = solution[problem.layout.flow.start + branch_index]
        if branch.rate_a_mva > 0.0:
            thermal_violations.append(
                max(
                    abs(branch_flow) - branch.rate_a_mva / problem.case.base_mva,
                    0.0,
                )
            )
        difference = (
            solution[
                problem.layout.theta.start
                + problem.bus_index[branch.from_bus]
            ]
            - solution[
                problem.layout.theta.start + problem.bus_index[branch.to_bus]
            ]
        )
        if _has_angle_limits(branch) and branch.angle_max_deg < 360.0:
            angle_violations.append(
                max(difference - _degrees(branch.angle_max_deg), 0.0)
            )
        if _has_angle_limits(branch) and branch.angle_min_deg > -360.0:
            angle_violations.append(
                max(_degrees(branch.angle_min_deg) - difference, 0.0)
            )

    objective_consistency = abs(solver_fun - float(problem.c @ solution))
    summary = DCOPFResidualSummary(
        nodal_balance=_max_abs(balance_residual),
        flow_equation=_max_abs(flow_residual),
        reference_angle=_max_abs(reference_residual),
        variable_bounds=_max_positive(bound_violations),
        thermal_limits=_max_positive(thermal_violations),
        angle_limits=_max_positive(angle_violations),
        objective_consistency=objective_consistency,
    )
    if summary.maximum_constraint_violation > tolerances.acceptance:
        raise DCOPFNumericalError(
            "DCOPF independent residual check failed: "
            f"maximum violation {summary.maximum_constraint_violation:.17g} p.u."
        )
    if summary.objective_consistency > tolerances.objective_consistency:
        raise DCOPFNumericalError(
            "DCOPF objective consistency check failed: "
            f"error {summary.objective_consistency:.17g} p.u."
        )
    return summary


def evaluate_dcopf(
    case: PowerCase,
    outaged_asset_ids: Iterable[str] = (),
    tolerances: DCOPFTolerances = DCOPFTolerances(),
) -> DCOPFResult:
    """Return minimum total load shedding for one branch-outage state.

    Hardening does not enter this evaluator: G3 uses the policy-invariant
    special case ``Q(y, x) = Q(x)``. All internal power quantities are p.u.;
    only ``load_shed_mw`` is converted back to MW.
    """

    outage_sequence = tuple(outaged_asset_ids)
    if len(set(outage_sequence)) != len(outage_sequence):
        raise ValueError("outaged_asset_ids must not contain duplicates")
    if any(not isinstance(asset_id, str) or not asset_id for asset_id in outage_sequence):
        raise ValueError("outaged_asset_ids must contain nonempty strings")
    canonical_outages = tuple(sorted(outage_sequence))
    problem = _assemble_problem(case, canonical_outages)
    result = linprog(
        problem.c,
        A_ub=problem.a_ub,
        b_ub=problem.b_ub,
        A_eq=problem.a_eq,
        b_eq=problem.b_eq,
        bounds=problem.bounds,
        method="highs-ds",
        options={
            "presolve": True,
            "primal_feasibility_tolerance": tolerances.primal_feasibility,
            "dual_feasibility_tolerance": tolerances.dual_feasibility,
            "simplex_dual_edge_weight_strategy": "steepest-devex",
            "disp": False,
        },
    )
    try:
        status = int(getattr(result, "status", 4))
    except (TypeError, ValueError, OverflowError) as error:
        raise DCOPFNumericalError("DCOPF solver returned a malformed status") from error
    success = bool(getattr(result, "success", False))
    message = str(getattr(result, "message", ""))
    if status != 0:
        raise _status_error(status, message)
    if not success:
        raise DCOPFNumericalError(
            "DCOPF solver returned status 0 without a successful result"
        )
    raw_solution = getattr(result, "x", None)
    raw_fun = getattr(result, "fun", None)
    try:
        solution = np.asarray(raw_solution, dtype=float)
        solver_fun = float(raw_fun)
    except (TypeError, ValueError, OverflowError) as error:
        raise DCOPFNumericalError("DCOPF solver returned malformed numerics") from error
    residuals = _independent_check(problem, solution, solver_fun, tolerances)
    objective_pu = float(problem.c @ solution)
    objective_mw = objective_pu * case.base_mva
    if objective_mw < 0.0 and abs(objective_mw) <= tolerances.acceptance * case.base_mva:
        objective_mw = 0.0
    return DCOPFResult(
        load_shed_mw=objective_mw,
        solver_status=status,
        active_generator_count=len(problem.generators),
        active_branch_count=len(problem.branches),
        component_count=len(problem.references),
        reference_bus_ids=problem.references,
        outaged_asset_ids=canonical_outages,
        residuals=residuals,
    )
