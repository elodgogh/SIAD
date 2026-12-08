# Fixed synthetic protocol — v1.0.0

Primary: C = 4, 16, 64, 256; N = 4096, 32768; known permissible alphabet 0..C; epsilon = 1/(8C); delta = 1/20. Ten families in `closeout.FAMILIES`, two realizations each, two selector seeds per word. The exact numerical seeds are intentionally unchanged: generator seed = 171000 + C*100000 + N*7 + realization*100 + family index; selector seeds = 17100 and 17101. These are experimental parameters, not version identifiers.

At 25%: selective gate, fixed LRU/RR, Blocks32/4C, uniform compressed. At 100%: hybrid, original E, fixed LRU/RR. Primary gate disables block estimation; hybrid early cap min(8192,N/4,B). Known permissible alphabet, not actual distinct count, is available to selectors. Report distinct/nominal/charged reads, coverage, regret lower/upper, definite/possible violations. Analysis unit is word, not selector seed. RR outward integer scale 2^32. Fixed synthetic protocol informed by pilots, not an independent holdout.

## Manuscript mapping

- Computational evaluation, generator and outcome tables: `code/closeout.py`, `results/runs.csv`, `results/summary.json`.
- Mechanism/capacity breakdown: `results/by_family.json`, `results/by_capacity.json`.
- Component selection: `code/experiment.py`, `code/matched_experiment.py`, `code/multilevel.py`, `pilot/`. Eight fixed words at C=64, N=32768, seeds 17000–17004.
- Early RR certificates and mandatory hybrid: `code/accps.py`, `code/revised_E.py`; exact RR reference/schedule: `code/rr_minimal.py`, `code/optimized_schedule.py`, `code/E_confidence_fix.py`.
- Finite diagnostics and supplementary sampled-branch checks: `code/verify_closeout.py`, `code/verify_zero_levels.py`, corresponding JSON in `results/`.
- Three figures: `code/plot_article.py`.

The main paper and mathematical supplement carry the proof arguments, not this numerical code. No legacy real traces, internal manuscript drafts or development audits are needed for these computations.

Fixture identity is the explicit (C, N, family, realization) tuple. All 160 generated words are distinct within their capacity/length groups.
