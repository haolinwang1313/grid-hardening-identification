# Transmission Resilience Planning Under Correlated Outages: Assessing Load-Shedding Reductions From Line Hardening

## Abstract

Reductions in individual line outage probabilities need not determine the expected load-shedding reduction under correlated outages. However, fragility assessments may not reveal which outages hardening prevents together, leaving benefits uncertain. This paper therefore proposes a method that preserves the pre-hardening joint outage distribution and lets hardening only prevent outages of the same event. First, we compute sharp linear-programming bounds on each plan's expected DC load-shedding reduction, with or without probability reductions by wind-speed interval (wind-speed information). Second, we show that line effects depend on the outage state and interact. Without wind-speed information, if preventing a failure never increases load shedding, a line guarantees a positive benefit if and only if its probability reduction exceeds the probability of its failures whose prevention saves no load. Third, we compare guarantees, estimates, and target costs against two assumed benchmark models. Case studies show that wind-speed information lowers the mean absolute estimation error by 0.055–0.097 MW (46.9%–63.7%), yet 86.4%–89.5% of the gap between benchmark and guaranteed benefits remains. Guaranteeing a 10% target costs more than meeting it under either benchmark model in two of eight main settings (none at 5%), and wind-speed information lowers neither guaranteed cost. The method helps planners separate better estimates from stronger guarantees and price guaranteed targets.

## Quick start

Run these commands from the repository root with Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked --group dev
uv run --locked python examples/guarantee.py
uv run --locked --group dev pytest -q
```

The example gives a guaranteed benefit of 8 MW and a maximum benefit of 42 MW for one circuit in a 100 MW corridor.

## Methods and examples

The [Python package](src/typhoon_cooutage_hardening) contains the core methods of the paper:

| Module | Contents |
|---|---|
| [investment_planning.py](src/typhoon_cooutage_hardening/investment_planning.py) | State-consistent (SC) linear programs that bound the expected load-shedding reduction of a hardening plan. |
| [guarantee_criterion.py](src/typhoon_cooutage_hardening/guarantee_criterion.py) | Single-line and multi-line conditions for a positive guaranteed benefit. |
| [dcopf.py](src/typhoon_cooutage_hardening/dcopf.py), [power_data.py](src/typhoon_cooutage_hardening/power_data.py) | Minimum load shedding after DC optimal redispatch and the typed PGLib-OPF networks. |

The [guarantee example](examples/guarantee.py) checks both criteria and varies joint prevention as in Fig. 2.

## Numerical results

| Data | Paper results |
|---|---|
| [Wind](data/results/wind) | Tables I and II and Appendices B and C. `parameters.json` and `candidates.json` define the cases, and `summary.json` gives the pooled results. |
| [Dependence](data/results/dependence) | Fig. 4 and Appendix C. `c10.csv` gives the mixture points and `lfs_margins.csv` the crossover coefficients. |
| [Ten lines](data/results/ten_line) | Appendix C. `minimax.csv` and `minimax_sets.json` compare the sets of best guaranteed plans. |

See the [data dictionary](data/data_dictionary.md) for units and identifiers and the [study design](docs/study_design.md) for the evaluation criteria.

## Supplementary material

[Supplementary Information (PDF, seven pages)](Supplementary_Information.pdf) contains proofs in Appendix A, the test systems and solution method in Appendix B, and additional results and evaluation criteria in Appendix C. References to the manuscript use its printed section, equation and figure numbers.

## Code and data availability

This repository shares the core methods, an example and summary results. The complete study code, the outage-consequence tables and the plan-level records will be released here after the manuscript is accepted.

## Citation

Haolin Wang, Zhi Wu, Wei Gu, Pengxiang Liu, Qirun Sun, and Shuai Yao. “Transmission Resilience Planning Under Correlated Outages: Assessing Load-Shedding Reductions From Line Hardening.” Manuscript, 2026.

## License

The code is available under the [MIT License](LICENSE). The numerical data are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please retain the [data attribution](data/ATTRIBUTION.md) and the [RTS-24](data/benchmarks/PGLIB_RTS24_NOTICE.md) and [IEEE 118-bus](data/benchmarks/PGLIB_IEEE118_NOTICE.md) benchmark notices.
