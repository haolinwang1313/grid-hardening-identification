"""Figure 2, with L = 100 MW and equally reactive parallel circuits."""

from math import isclose

from typhoon_cooutage_hardening.guarantee_criterion import portfolio_dual, single_line
from typhoon_cooutage_hardening.investment_planning import PlanningProblem, downward_closure

load = 100.
ratings = (load, load, load / 2)
law = {frozenset({0, 1, 2}): .34, frozenset({0}): .34, frozenset({0, 1}): .32}


def shedding(failed):
    # Equal sharing makes the lowest surviving rating binding.
    live = [limit for i, limit in enumerate(ratings) if i not in failed]
    return max(0., load - len(live) * min(live, default=0.))


def main():
    q = {state: shedding(state) for state in downward_closure(law)}
    v0 = sum(prob * q[state] for state, prob in law.items())
    problem = PlanningProblem(law, [.5, .5, 0], q, [1, 1, 1], 2)
    line = single_line(problem, 0)
    bounds = problem.fixed_plan(frozenset({0}))
    assert isclose(line.benefit, v0 - bounds.upper) and isclose(line.benefit, .08 * load)
    assert isclose(v0 - bounds.lower, .42 * load)
    print(f"One circuit, SC benefit [{line.benefit:.2f}, {v0 - bounds.lower:.2f}] MW")

    pair = frozenset({0, 1})
    guarantee = portfolio_dual(problem, pair)
    assert isclose(guarantee, v0 - problem.fixed_plan(pair).upper)
    print(f"Two circuits, SC guaranteed benefit {guarantee:.2f} MW")
    # In the all-failed state, fix both conditional prevention probabilities at 1/2.
    # Joint prevention can vary from zero to 1/2 without changing either marginal.
    for joint in (0., .5):
        gain = law[frozenset({0, 1, 2})] * load * (1 - joint)
        print(f"Joint probability {joint:.1f}, all-failed state contributes {gain:.2f} MW")


if __name__ == "__main__":
    main()
