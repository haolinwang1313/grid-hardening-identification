# Data dictionary

Expected load shedding, benefit, estimation error and regret are in MW. Benefit equals baseline expected shedding minus expected shedding after hardening. A lower bound on benefit therefore uses the upper bound on shedding. A negative benefit indicates increased shedding.

A ten-bit mask identifies a set of lines. The first ranked line has weight 512 and the tenth weight 1. For example, mask 34 selects ranks 5 and 9. In a plan, a set bit denotes a hardened line. The earlier ten-line study and the two new groups each use their own line order.

## Wind study

All paths below are relative to [results/wind](results/wind).

| File | Contents |
|---|---|
| `parameters.json` | Network path, eligibility and ranking rules, wind speeds in m/s, weather weights, response parameters, budget, decision thresholds and numerical tolerances. |
| `candidates.json` | Excluded historical bus pairs, pool sizes, median reactance, and groups A and B in rank order. Each line has an asset ID, bus pair, source row, reactance in per unit, rating, intact flow and utilization. B also includes edge betweenness. |
| `summary.json` | Pooled statistics by group and reference model, evaluation criteria and target comparisons. The criteria H1–H4 follow the [study design](../docs/study_design.md). |

In `summary.json`, `physical` and `shared` denote the reference models with conditionally independent prevention (CI) and a shared threshold (ST). `R_est` is the relative decrease in mean absolute error and `R_cert` the fraction of the original guarantee gap recovered. `tau1` and `tau2` use the 5% and 10% targets. A null minimum cost means no plan attained the specified threshold.

## Earlier ten-line study and dependence

The operating points are `api` (stressed RTS-24), `base` (base RTS-24) and `ieee118_api` (stressed IEEE 118-bus). The stored system codes E3 and E4C designate RTS-24 and IEEE 118-bus. BCS denotes block common shock, FLM finite latent mixture and LFS listed finite support; the manuscript calls these models CS, WM and LSM. The earlier label BA refers to SC.

- [Ten-line tables](results/ten_line) use nine operating-point and outage-law combinations, each with 45 pairs. `minimax_sets.json` lists the plans minimizing each upper shedding endpoint. `minimax.csv` gives set sizes and Jaccard similarity, the intersection size divided by the union size.
- [Dependence tables](results/dependence) mix the named law with independent failures at fixed marginals. `weight` is the share of the named law. `c10.csv` gives 15 stressed RTS-24 records. `p` is failure probability, `rho` the reduction, `v0` baseline shedding, `benefit` the signed lower-tail guarantee and `lp` the worst-case shedding. In `lfs_margins.csv`, `intercept` plus `slope` times the LFS weight gives zero-loss mass minus required prevention mass.
