# PGLib RTS-24 Data Notice

The two JSON files beside this notice are modified-data derivatives of the IEEE
Reliability Test System 1979 cases distributed by the IEEE PES Power Grid
Library for Optimal Power Flow (PGLib-OPF), release v23.07, commit
`dc6be4b2f85ca0e776952ec22cbd4c22396ea5a3`.

Original system reference:

> IEEE Reliability Test System Task Force of the Applications of Probability
> Methods Subcommittee, “IEEE Reliability Test System,” IEEE Transactions on
> Power Apparatus and Systems, vol. 98, no. 6, pp. 2047–2054, 1979.
> <https://doi.org/10.1109/TPAS.1979.319398>

The MATPOWER case-file data was provided by Bruce Wollenberg. PGLib-OPF and its
technical report should also be cited:

- <https://github.com/power-grid-lib/pglib-opf/tree/v23.07>
- S. Babaeinejadsarookolaee et al., “The Power Grid Library for Benchmarking
  AC Optimal Power Flow Algorithms,” <https://arxiv.org/abs/1908.02788>.

The data is licensed under the Creative Commons Attribution 4.0 International
license (CC BY 4.0): <https://creativecommons.org/licenses/by/4.0/>. PGLib-OPF's
software license is separately MIT and is not the license applied to these data.

Modification notice: the commit-pinned MATPOWER v2 numeric matrices were
converted to typed, deterministic JSON. `baseMVA` and the original numeric
bus/generator/branch rows are preserved; one-based source rows, stable generator
and branch IDs, explicit provenance, and type-4 exclusion reporting were added.
The `areas` and `gencost` matrices were parsed and structurally checked but
omitted. AC-only fields ignored by the lossless DC evaluator remain present for
provenance. No numeric value used by the DC optimal power flow model
was changed. The original article PDF is not redistributed here.
