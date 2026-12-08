# Information-Efficient Cache Policy Selection: Query Complexity and Adaptive Certification

![Version](https://img.shields.io/badge/version-v1.0.0-blue) ![Status](https://img.shields.io/badge/status-anonymous%20submission-lightgrey)

**SIAD — code, results and reproducibility materials for an unpublished manuscript.** Anonymous submission snapshot `v1.0.0`. No article or software DOI is assigned here.

## What is this project?

The study considers choosing a cache replacement policy from a fixed request word under a hard positional-query budget, using additive normalized regret and expected random-replacement (RR) cost. The implemented selector compares least recently used (LRU) and RR for a known permissible alphabet of at most `C+1` labels. It combines two early RR certificates with a mandatory fallback; a separate selective gate can abstain.

## Key findings from the supplied fixed synthetic grid

- 160 capacity–word combinations, two selector seeds per word, 3,200 method/cap records.
- Mandatory hybrid: 320/320 decisions; 76 early (64 run, 12 prefix), 244 full reads; mean distinct acquisition 77.53% versus 100% for the original compact reference. No observed possible or definite tolerance violations.
- Selective gate at a 25% cap: 76/320 certified decisions (23.75%); no observed violations among decisions. Abstentions are not successes.
- Six of ten mechanisms always required full inspection; 110/320 hybrid runs had a positive lower bound on saved misses relative to fixed LRU.
- The manuscript also develops portfolio-, capacity- and alphabet-sensitive query bounds. The code tests finite instances; it is not a proof of these bounds.

## Repository contents

| Path | Purpose |
|---|---|
| `code/` | Selectors, exact cost oracle, generators, pilot and primary experiments, finite diagnostics, figures |
| `results/` | Frozen primary rows, summaries and numerical checks |
| `pilot/` | Two exploratory grids (640 and 800 rows) and matched summary |
| `tools/validate.py` | Scientific consistency, summary, pilot and replay checks |
| `docs/PROTOCOL.md` | Fixed grid, seeds, interpretation and mapping |
| `README_RUNNING.md` | Commands and environment |

## Quick start

From the repository root, with Python 3.10+ (tested with 3.13.5):

```sh
python tools/validate.py
python tools/smoke.py
```

No third-party packages are needed for numerical experiments or validation. For figures, install the pinned plotting dependencies with `python -m pip install -r requirements-lock.txt`. See [running instructions](README_RUNNING.md) for regeneration, including both exploratory grids.

## Research areas and search terms

Paper keywords: Algorithm selection, Query complexity, Cache replacement, Random replacement, Adaptive certification, Hard budget. Related terms: caching, LRU, random replacement, FIFO, positional queries, information complexity, regret, selective decision, abstention, adaptive sampling, synthetic benchmark.

## Scope and limitations

Synthetic fixed grid only; not a real-workload holdout or externally preregistered study. Distinct-query reduction is not a runtime or hardware speedup. Known alphabet bound, unit-size objects, expected RR cost and random positional access are required. The compact reference uses full inspection on the primary grid. Finite tests are falsification diagnostics, not independent mathematical certification. No new real-trace result is included. The archived matched pilot has 25 nominal-read counts that differ under the final code; distinct/charged counts and its summary agree. See [running instructions](README_RUNNING.md).

## Citation and access

Anonymous. *Information-Efficient Cache Policy Selection: Query Complexity and Adaptive Certification*. Unpublished manuscript; companion software v1.0.0. Citation exports: [CFF](CITATION.cff), [BibTeX](CITATION.bib), [RIS](CITATION.ris). See [data availability](DATA_AVAILABILITY.md) and [reuse policy](REUSE_POLICY.md). This is a review snapshot, not an accepted or published article release.
