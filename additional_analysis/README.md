# Additional experimental analyses

This directory extends the original RTSO experiments without changing the production optimizer, original benchmark harness, original CSVs, or original figures. It includes runtime and optimality-gap distributions, a full-factorial branch-and-bound ablation, and a separate coverage-density sweep.

## Reproduce the figures

From the repository root, use Python 3.10+ with Matplotlib (the analysis has no other third-party dependencies):

```bash
python3 -m pip install matplotlib
python3 additional_analysis/scripts/analyze.py
```

The script reads the original `results/expanded/` benchmark CSVs and the two recorded ablation CSVs in `data/raw/`, validates the factorial data, recomputes the summaries, and regenerates the SVG figures. Use `--plot-only` to render the saved summaries, or `--format png --plot-dir additional_analysis/plots_png` to export presentation-ready PNG files. The committed runtime and gap summary snapshots are rounded to six decimal places; regenerating them from the original measurements may retain additional digits.

## Directory layout

- `scripts/pruning_ablation.py`: size-sweep experiment; the original instrumented search logic is retained, with a safer output-path option.
- `scripts/density_ablation.py`: density-sweep experiment using the same search, with CLI options.
- `scripts/analyze.py`: descriptive statistics, data validation, exact Shapley attribution, and plotting.
- `data/raw/`: the original recorded ablation measurements, including each seed and mask.
- `data/summaries/`: descriptive statistics, per-mask node/time distributions, and Shapley values both per instance and aggregated.
- `plots/`: static SVG plots, suitable for GitHub and presentations.

## 1. Runtime distributions

Sources: `results/expanded/tests.csv` and `results/expanded/functions.csv`. The original experiment recorded five independent generated instances per setting, with three timed executions per instance. Since exactly three repetitions were recorded, their minimum, median, and maximum reconstruct all three timings (not their chronological order). The pooled descriptive statistics therefore contain 15 observations per algorithm/configuration, clustered within five seeds. The original plotted median was the median of the five seed-level medians; the new plots show the median of all 15 recorded observations.

- Test sweep: F = 200, input coverage probability p = 10%.
- Function sweep: T = 1,000, p = 5%.
- `runtime_summary.csv` reports mean, sample SD, sample variance (ms²), minimum, quartiles, 90th percentile, maximum, and coefficient of variation (100 × SD / mean).
- Shading represents either the interquartile range (Q1–Q3) or one sample standard deviation, not a confidence interval. The pooled variation combines input difficulty and run-to-run timing noise; the repetitions are not 15 independent problem instances.

Figures: [median and IQR](plots/runtime_iqr.svg), [mean ± SD](plots/runtime_mean_sd.svg), [coefficient of variation](plots/runtime_cv.svg).

## 2. True optimality-gap distributions

Sources: `results/expanded/quality_tests.csv` and `results/expanded/quality_functions.csv`. Each configuration contains 30 independent generated instances, with costs compared against the exact optimum. The gap is `100 × (heuristic_cost / optimal_cost − 1)`. It measures extra execution cost, not lost function coverage. The test sweep holds F = 8, the function sweep holds T = 14, and both use p = 30%.

`optimality_gap_summary.csv` reports sample SD, sample variance (percentage points squared), quartiles, 90th percentile, maximum observed gap, mean gap, and exact-optimum frequency. Quantiles use linear interpolation (type 7); a gap whose absolute magnitude is less than 1e-9 percentage points is treated as numerical zero. Lower mean-minus-SD shading is clipped at zero. The observed maximum is not a theoretical worst-case bound, and 30 instances provide only limited information about extreme tails.

Figures: [median and IQR](plots/optimality_gap_iqr.svg), [mean ± SD](plots/optimality_gap_mean_sd.svg), [90th percentile](plots/optimality_gap_p90.svg), [observed maximum](plots/optimality_gap_max.svg), [exact-optimum frequency](plots/optimality_gap_optimal.svg).

For example, with T = 18, F = 8, greedy had mean gap 6.67%, sample SD 9.16 percentage points, and 90th-percentile gap 17.80%. The corresponding means were 13.92% and 12.10% for absolute and ratio deletion. Neither heuristic universally dominates across all configurations.

## 3. Full-factorial branch-and-bound ablation

Each generated instance is evaluated with all 16 subsets of the following mechanisms. The algorithm uses the same heuristic incumbent, ordering, test costs, and coverage sets in all variants; variant execution order is shuffled reproducibly by seed.

| Bit | Mechanism | Effect |
|---:|---|---|
| 1 | Cost pruning | Skip a subtree when current cost is at least the incumbent cost. |
| 2 | Coverage pruning | Skip a subtree when the remaining tests cannot cover the remaining functions. |
| 4 | Completed solution | Stop exploring descendants once all functions are covered. |
| 8 | Redundant inclusion | Skip only the inclusion branch if the current test adds no coverage. |

Mask 0 disables all four mechanisms; mask 15 enables them all. The unpruned binary tree contains `2^(relevant_tests+1) - 1` visited nodes. Coverage preprocessing still discards tests covering no functions in every variant. Counter values are order-dependent: e.g., a node pruned by cost is not also counted as a coverage prune. This is why attribution uses a factorial design rather than the raw prune counters alone.

The size sweep uses T = 6, 10, 14, 16, 18; F = max(3, floor(T/2)); p = 30%; seeds 0–29; 2,400 recorded search executions. It varies both T and F, not T alone. The density sweep fixes T = 18 and F = 9, with p = 5%, 10%, 20%, 30%, 50%, 70%, 90%, 100%; seeds 0–29; 3,840 recorded search executions. Both generate independent Bernoulli test–function coverage before feasibility repair and independently uniform test costs on [1,10]. The p = 30%, T = 18, F = 9 node counts are shared across the sweeps because the generator uses the same seeds; do not treat those instances as independent replications.

All 16 variants agree on the optimal cost per instance, including mask 0 (exhaustive search). The analyzer verifies these agreements and the unpruned node counts. The experimental implementation is a separate instrumented reproduction of the repository's search and heuristic logic, with exact scaled-integer costs representing the binary floating-point inputs. This preserves exact cost comparisons, but changes arithmetic and instrumentation overhead. Recorded wall-clock times measure the search loop only, excluding generation, initial heuristics, and other setup. They are not directly comparable to the original end-to-end benchmark timings.

### Shapley attribution

Let N(S) be the number of visited nodes with pruning subset S enabled. For a technique i, its marginal node reduction is `N(S) - N(S ∪ {i})`. The Shapley value averages this reduction across all 24 possible orders in which the four mechanisms can be added. Equivalently, for each subset S not containing i, weight the marginal by `1 / (4 × binomial(3, |S|))`. Every insertion position gets equal weight, not every subset. The four raw values telescope to `N(empty) - N(all)`.

For every instance, divide the individual Shapley values by that instance's total node savings, then average the resulting percentages over the 30 seeds. The plotted SD measures variability across instances (not the SE or a confidence interval); attribution shading is clipped to [0,100]. If an instance has zero savings, normalized shares are undefined and omitted from percentage summaries; the committed data contain no such cases.

Leave-one-out compares the fully enabled algorithm with masks 14, 13, 11, and 7. It answers a different question than Shapley: the marginal benefit with the other three techniques already enabled. Neither metric is a direct attribution of wall-clock speedup.

At T = 18, F = 9, p = 30%, median node counts were 524,287 (mask 0), 464 (mask 15), 2,167 without cost pruning, 1,061.5 without coverage pruning, 464 without completed-solution stopping, and 588 without redundant-inclusion skipping. Mean normalized Shapley contributions were 35.15% cost, 8.21% coverage, 22.62% completed solution, and 34.02% redundant inclusion. The density sweep shows coverage pruning dominating sparse instances (77.93% at p = 5%), but becoming almost irrelevant in dense instances. At 100% input density, the other three techniques have roughly equal Shapley shares. These are empirical results for the tested generator and sizes, not general scaling guarantees.

Size-sweep figures: [Shapley mean and SD](plots/ablation_size_shapley.svg), [stacked attribution](plots/ablation_size_shapley_stacked.svg), [leave-one-out](plots/ablation_size_leave_one_out.svg), [node counts](plots/ablation_size_nodes.svg), [instrumented search time](plots/ablation_size_search_time.svg).

Density-sweep figures: [Shapley mean and SD](plots/ablation_density_shapley.svg), [stacked attribution](plots/ablation_density_shapley_stacked.svg), [leave-one-out](plots/ablation_density_leave_one_out.svg), [node counts](plots/ablation_density_nodes.svg), [instrumented search time](plots/ablation_density_search_time.svg).

## Run the ablation experiments again

These commands generate new measurements in `data/reproduced/` without overwriting the original raw data:

```bash
python3 additional_analysis/scripts/pruning_ablation.py
python3 additional_analysis/scripts/density_ablation.py
python3 additional_analysis/scripts/analyze.py \
  --raw-dir additional_analysis/data/reproduced \
  --summary-dir additional_analysis/data/reproduced/summaries \
  --plot-dir additional_analysis/data/reproduced/plots
```

Node counts and cost comparisons are reproducible for the same generator and seeds; timings will vary across runs and machines. The full factorial experiments include exhaustive-search variants and can be slow. For a quick smoke test, use `--sizes 6 --seeds 2` with the size runner, or `--tests 6 --functions 3 --densities .3 .7 --seeds 2` with the density runner and a separate `--output` path.

### Recorded-data integrity

The raw CSV files are unchanged copies of the previously recorded measurements (not new benchmark runs). SHA-256:

- `pruning_ablation_results.csv` — `534f76860e92ab53a29ed99423cd1052201b10fb73528fa6befd507e93ca5474`
- `density_ablation.csv` — `562576048db171b4224d25ba99324ced6632b1758174bf9d557dbbf14625f281`
