# Wind study design

The authors fixed the following rules before evaluating outage consequences, calibration or plan benefits for Groups A and B. This document describes the design retrospectively. Earlier RTS-24 and IEEE 118-bus cases informed the choice of thresholds. Their results are development evidence.

## Candidate lines and wind distributions

Both groups use the stressed IEEE 118-bus benchmark. The eligible pool excludes corridors in the earlier ten-line study. In-service 138 kV lines with positive reactance and rating and no transformer tap or phase shift qualify. For parallel circuits, retain the most highly loaded circuit after rounding intact utilization to 12 decimal places. Break ties by source row.

Group A takes the ten highest utilizations. Group B takes the ten remaining corridors with highest unweighted edge betweenness. Calculate shortest paths on the full intact undirected simple graph, including Group A. An earlier candidate list based on removing A from the graph was inspected for intact loadings only. The full-graph rule was chosen before examining outage outcomes.

Storm centers are uniform over buses. The main peak speeds run from 30 to 60 m/s in 5 m/s steps with equal weights. The two stress distributions reserve 5% or one third of their probability for 70 and 80 m/s, split equally. Each distribution uses spatial scales 0.5 and 1.0. Local bands end at 30, 45 and 60 m/s with a fourth band above 60 m/s. Each upper endpoint belongs to the lower band.

S1 shifts the fragility curve by 6 m/s. S2 scales wind speed to match each line's S1 outage reduction. S3 limits the response to design winds. S4 concentrates the response above 36 m/s. When attainable reduction falls short by more than 1e−12 on any line, record the line, target and maximum and omit that response for the unit. S4 was infeasible for 5, 2, 10 and 1 lines in the main distribution, ordered by A then B and increasing scale. It was feasible in all eight high-wind units. S3 was feasible in all twelve units.

## Comparisons fixed before evaluation

For each group, the main comparison crosses two scales with S1 and S2. Each setting has 45 two-line plans. The reference models use conditionally independent prevention (CI) or a shared uniform threshold (ST) with the same conditional line probabilities. Evaluate each model separately. The high-wind distributions and S3 and S4 remain separate stress comparisons.

1. **Estimation (H1).** Pool 180 plan records within each group and model. The relative reduction in mean absolute error must reach 30%, with absolute improvement above 1e−8 MW in at least three of four settings. If the pooled improvement is below 0.10 MW, report the percentage and MW change without claiming general engineering significance.
2. **Guarantees (H2).** In addition to criterion 1, require a relative error reduction of at least 30%, recovery of less than half the original guarantee gap, and a mean remaining gap greater than the band estimate's mean absolute error by more than 1e−7 MW. All three must hold for the pooled data and for at least three individual settings. Development work led to tightening this requirement from one to three settings. The error denominator must exceed 1e−8 MW and the mean original gap must exceed 1e−7 MW. An undefined ratio fails its criterion.
3. **Selected pair (H3).** Under CI, a single absolute bias above the larger of 1 MW and 5% of baseline expected shedding for the constant estimate's selected pair refutes the secondary prediction across eight settings.
4. **Target attainment (H4).** Compare plans costing at most 4, including the empty plan. Each line costs one plus its reactance divided by the median reactance of the eligible pool. Report counts and minimum costs for each model at 5% and 10% of baseline expected shedding, with a 1 MW floor. Count predicted successes lacking an SC-W guarantee and those that miss the target. Keep the two thresholds separate, even if they coincide. These comparisons are descriptive.

Ties within 1e−8 MW favor lower cost, then earlier candidate ranks. For S1 and S2 in the main distribution, check the pair ranked first and second and the cheapest triple against direct linear programs. A triple enters the budget statistics only if affordable. The [parameters](../data/results/wind/parameters.json) give the numerical settings.

## Interpretation

The two ratios use different denominators. The estimation ratio measures the decrease in absolute error relative to the constant estimate. The guarantee ratio measures how much the lower bound rises relative to the original gap to the reference benefit. Both groups and models met the first two criteria, with improvements of 0.055–0.097 MW. The deterministic groups share a single grid. Their results cannot establish generality across grids, a causal effect of topology, or the accuracy of either synthetic reference model in actual storms. The examples highlighted in Fig. 5 were chosen after evaluation.
