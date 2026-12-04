# SLARA supplementary material

This archive accompanies *Security–Logistics Adaptive Robust Allocation: Equity-Aware Emergency Network Design with FEMA National Risk Index Data*.

## Inspect the evidence

- Start with `results/main_comparison.csv` for the six-model comparison. The allocation and county-service CSVs give the corresponding facility-to-county assignments and county-level outcomes.
- `data/raw/` contains the December 2025 FEMA National Risk Index snapshot for Florida and the service metadata. The exact query is in `code/download_data.py`. The snapshot covers 67 counties.
- `data/processed/` contains the derived planning inputs, geographic boundaries, distance matrix and provenance. Demand, cost and capacity fields used by the model are planning constructs.
- `results/training_scenarios.npz` contains the 36 enriched training scenarios. `results/test_scenarios.npz` contains 2,000 independent test scenarios. Both store demand, availability and hazard arrays. The solution archives, solver logs, run metadata and experiment CSVs document model outputs, settings and sensitivity analyses.
- `manuscript/generated/` contains the generated LaTeX tables and numerical macros. The current manuscript's Figure 1 is supplied as `artwork/figure_01_framework.jpg`. The original plotting script also writes an earlier design of this schematic. Use the supplied artwork for Figure 1 and the plotting script for the empirical figures.
  
## Reproduce the experiments

Run the commands below from the extracted archive directory, using a working copy. Experiment and reporting scripts write to the same locations as the archived outputs. The original environment used Python 3.12.12 and the HiGHS solver through SciPy. Package versions are in `requirements.txt`; run metadata are in `results/runtime_environment.json` and `results/experiment_metadata.json`.

```bash
python -m pip install -r requirements.txt
python code/test_separation.py
python code/prepare_data.py
python code/run_main_experiment.py
python code/run_additional_experiments.py
python code/make_figures.py
python code/make_tables.py
```

To regenerate just the empirical figures and tables, run the last two commands against the archived data and results. To verify the source file on a system with sha256sum, run `sha256sum -c SHA256SUMS.txt` from `data/raw/`. The archived snapshot supports offline analysis after dependencies are installed. The optional download script queries a live service and can overwrite the snapshot; use a separate copy for a fresh retrieval. Solver runtime and time-limited solutions can vary by machine.
