# Data sources and use

[Benchmarks](benchmarks) contains three typed PGLib-OPF v23.07 networks. The [RTS-24 notice](benchmarks/PGLIB_RTS24_NOTICE.md) describes the base and stressed cases. The [IEEE 118-bus notice](benchmarks/PGLIB_IEEE118_NOTICE.md) describes the stressed case. Both notices document the conversion from MATPOWER.

The [results](results) are derived summary data: the wind-study inputs and pooled results, the dependence calculations behind Fig. 4 and the best-plan sets of the ten-line study. Plan-level records and outage-consequence tables will be added after the manuscript is accepted.

[SHA256SUMS](SHA256SUMS) covers files in `benchmarks/` and `results/` as distributed here, including the two benchmark notices. Paths start at the repository root. The [catalog](catalog.yaml) gives the numerical files' sizes, hashes, sources and licenses. See the [data dictionary](data_dictionary.md).

Numerical data are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Please credit the [contributors and original sources](ATTRIBUTION.md).
