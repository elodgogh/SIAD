# Running the SIAD v1.0.0 review package

Run commands from the repository root. Python 3.10+ is the source requirement; Python 3.13.5 is the packaging validation runtime. Original interpreter/platform were not recorded. Numerical code uses the standard library only. Python assertions must remain enabled (do not use `-O`).

```sh
python tools/validate.py
python tools/smoke.py
python code/closeout.py --workers 4
python tools/validate.py --replay
python code/verify_closeout.py
python code/verify_zero_levels.py
python tools/validate.py --diagnostics
python code/experiment.py
python code/matched_experiment.py
python tools/validate.py --pilots
```

The frozen inputs and outputs remain untouched. Regeneration writes into `generated/` (ignored by Git). The primary run uses 4 workers by default; `--workers 1` is available. Pilot scripts use the original settings. Run each once; time depends on CPU and interpreter. Wall-clock timing is excluded from replay comparisons, not a performance result.

Figures (optional):

```sh
python -m venv .venv
# Activate the environment using the command appropriate to your shell.
python -m pip install -r requirements-lock.txt
python code/plot_article.py
```

The figure script reads the frozen results and writes `generated/figures/{model,horizon,primary_results}.pdf`. PDF metadata, fonts and rendering may vary; scientific values are checked separately. The lock records the plotting environment used for packaging tests, not the undocumented original environment.

## Reproduction levels

1. `tools/smoke.py`: one fixed primary word, expected rows and small exact RR checks.
2. `tools/validate.py`: Structural checks, full shipped result aggregates and pilot counts without expensive regeneration.
3. Run primary, both pilots and finite diagnostics as above. Compare regenerated numerical fields and diagnostic counts, excluding timing and the documented pilot accounting difference below. No external data or network needed for the numerical path. Plotting is optional.

## Exploratory pilot replay note

The supplied archived `pilot/matched_runs.csv` has 25 nominal-read counts that differ from a rerun with the final selector (five seeds each for uniform, hot_bank, bank_switch, D_base and D_marker; HYBRID, full cap, FULL mode). Archived nominal counts range from 41,088 to 41,728; the final code yields 35,840. The distinct and charged counts remain 32,768, and every other non-timing field and the complete matched summary agree. The original pilot records are retained, and `--pilots` accepts only this specific accounting discrepancy. The primary evaluation has no such discrepancy. This difference is disclosed rather than silently rewriting archived evidence.
