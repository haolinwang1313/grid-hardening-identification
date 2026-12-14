# PGLib IEEE 118 Data Notice

The JSON file beside this notice is a modified-data derivative of
`api/pglib_opf_case118_ieee__api.m`, distributed by the IEEE PES Power Grid
Library for Optimal Power Flow (PGLib-OPF), release v23.07, commit
`dc6be4b2f85ca0e776952ec22cbd4c22396ea5a3`. The source identifies the
Active Power Increase benchmark group.

PGLib-OPF and its technical report should be cited:

- <https://github.com/power-grid-lib/pglib-opf/tree/v23.07>
- S. Babaeinejadsarookolaee et al., “The Power Grid Library for Benchmarking
  AC Optimal Power Flow Algorithms,” <https://arxiv.org/abs/1908.02788>.

The data is licensed under the Creative Commons Attribution 4.0 International
license (CC BY 4.0): <https://creativecommons.org/licenses/by/4.0/>. PGLib-OPF's
software license is separately MIT and is not the license applied to these data.

Modification notice: the exact 57,242-byte MATPOWER v2 source with SHA-256
`8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef`
was converted to typed, deterministic JSON. `baseMVA` and the original numeric
bus/generator/branch rows are preserved; one-based source rows, stable generator
and branch IDs, explicit provenance, and type-4 exclusion reporting were added.
The `gencost` matrix was parsed and structurally checked but omitted. The source
contains no `areas` matrix. AC-only fields ignored by the lossless DC evaluator
remain present for provenance. No numeric value used by the direct DCOPF was
changed. The original MATPOWER source is not redistributed here.
