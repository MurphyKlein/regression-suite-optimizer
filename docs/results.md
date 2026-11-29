# Empirical results

Snapshot: uploaded results on main at commit 9e26552c28a24c61a37034ed049776747bdf51e9. All figures below are calculated from the uploaded CSVs, not theoretical predictions or invented measurements. Runtime per size is the median of the recorded per-seed median runtimes. Sections 1–4 preserve the baseline measurements; the expanded results below are the primary evidence.

## 1. Singleton scaling

Source: [singleton.csv](../results/singleton.csv), [runtime graph](../results/plots/singleton/singleton_median_seconds.png).

T=F=N, each test covers one unique function. Three seeds at each size. All tests are necessary and all heuristics return the same optimal cost on this constructed profile.

| N | Greedy (s) | Absolute (s) | Ratio (s) |
|---:|---:|---:|---:|
| 250 | .005425 | .0001945 | .0001958 |
| 500 | .020494 | .0003600 | .0003619 |
| 1000 | .083119 | .0008636 | .0008332 |
| 2000 | .333094 | .0017223 | .0017003 |
| 4000 | 1.307807 | .0035022 | .0035803 |
| 8000 | 5.339754 | .0074364 | .0076149 |
| 16000 | 21.807725 | .0164865 | .0163030 |

Increasing N by 64 increases greedy runtime by approximately 4020x, close to 64^2 = 4096. Absolute runtime grows about 84.8x. At N=16000 greedy takes approximately 21.8 seconds versus about 16 milliseconds for either deletion variant. This agrees with quadratic greedy work (N rounds scanning N tests) and sorting-dominated O(N log N) deletion on singleton coverage. It does not imply that deletion is always this much faster on overlapping coverage.

## 2. Exact-search scaling

Source: [exact.csv](../results/exact.csv), [runtime graph](../results/plots/exact/exact_median_seconds.png). Three seeds per size, 15 instances overall. F is approximately T/2.

| T | Brute force (ms) | Branch and bound (ms) |
|---:|---:|---:|
| 6 | .0245 | .0398 |
| 10 | .8564 | .0714 |
| 14 | 15.7368 | .1316 |
| 16 | 70.9540 | .1330 |
| 18 | 701.5303 | .4048 |

At T=18 branch and bound is about 1733x faster based on the ratio of medians. Both exact methods report the same optimal cost across the 15 instances. At T=6 brute force is faster because branch and bound has extra setup overhead. Brute-force runtime depends on the number of relevant tests after preprocessing; not every input test necessarily covers a function. Branch and bound still has exponential worst-case complexity.

## 3. Quality compared with true optimum

Source: [exact.csv](../results/exact.csv), [optimality gap graph](../results/plots/exact/exact_optimality_gap_percent.png). Mean and maximum are calculated across all 15 instances per algorithm (not medians). Optimal matches use absolute gap tolerance 1e-8 percentage points.

| Algorithm | Mean gap (%) | Maximum gap (%) | Optimal matches |
|---|---:|---:|---:|
| Greedy | 4.53 | 23.78 | 8/15 |
| Absolute | 3.04 | 32.40 | 11/15 |
| Ratio | 1.69 | 21.61 | 11/15 |
| Brute force | 0 | 0 | 15/15 |
| Branch and bound | 0 | 0 | 15/15 |

Ratio removal had the smallest observed average gap among heuristics in this sample; absolute matched the optimum just as often but had a larger worst observed gap. Greedy has a proven harmonic approximation bound, which does not guarantee it will beat another heuristic on every instance. With only 15 instances, these rankings are not evidence of universal superiority. The existing graph shows median gaps per size, so some nonoptimal runs are hidden when most seeds have zero gap.

## 4. Independent size sweeps (quick)

Source: [benchmark.csv](../results/benchmark.csv), one seed only.

| Sweep | T | F | Greedy cost | Absolute cost | Ratio cost |
|---|---:|---:|---:|---:|---:|
| tests | 100 | 200 | 57.78 | 59.17 | 61.93 |
| tests | 300 | 200 | 34.88 | 40.81 | 34.41 |
| tests | 1000 | 200 | 24.77 | 29.79 | 30.96 |
| functions | 1000 | 100 | 32.95 | 37.44 | 33.66 |
| functions | 1000 | 300 | 55.48 | 61.44 | 56.01 |
| functions | 1000 | 1000 | 92.57 | 92.75 | 91.77 |

Greedy is cheapest on four of these six particular instances; ratio is cheapest on the other two. There is no exact optimum for these rows, so do not describe differences as true optimality gaps. At T=1000,F=1000 the respective selection runtimes were approximately 30.46, 9.84, and 9.83 ms. More seeds are needed before generalizing. The generated instances at different sizes are not necessarily nested.

## Expanded results

Source snapshot: uploaded CSVs at commit 2f3cb0926abbc4507448c5fb3715379202fc0bab. All six metadata files indicate completed runs. There are 3,870 algorithm-instance records across the six CSVs, with five seeds and three timing repeats for runtime sweeps, and 30 seeds and one execution for quality/structure/exact sweeps. Recorded environment: Python 3.13.7, macOS 26.6.2 arm64; precise CPU model and raw individual repeat timings are unavailable. Values below are rounded from CSV data; timing summaries use the median of per-seed medians. These are measured results, not theoretical predictions.

### 5. Independent runtime sweeps

Sources: [tests.csv](../results/expanded/tests.csv), [functions.csv](../results/expanded/functions.csv). See [test-count runtime](../results/expanded/plots/tests/tests_median_seconds.png) and [function-count runtime](../results/expanded/plots/functions/functions_median_seconds.png).

Hold F=200 fixed; vary T (milliseconds):

| T | Greedy | Absolute | Ratio |
|---:|---:|---:|---:|
| 250 | 1.855 | 1.005 | 0.903 |
| 500 | 3.746 | 2.008 | 1.958 |
| 1000 | 7.718 | 4.464 | 4.522 |
| 2000 | 15.746 | 9.032 | 9.055 |
| 4000 | 31.421 | 19.001 | 18.900 |
| 8000 | 61.078 | 39.038 | 40.643 |
| 16000 | 131.395 | 89.142 | 88.549 |

A 64x increase in T yields approximately 71x, 89x and 98x runtime growth, respectively. This is consistent with O(T) greedy and O(T log T) deletion bounds for fixed F, though finite measurements cannot distinguish close growth rates definitively. Deletion is faster across this measured range.

Hold T=1000 fixed; vary F (milliseconds):

| F | Greedy | Absolute | Ratio |
|---:|---:|---:|---:|
| 250 | 9.727 | 3.065 | 3.029 |
| 500 | 16.772 | 5.557 | 5.566 |
| 1000 | 29.962 | 9.992 | 9.954 |
| 2000 | 57.181 | 20.203 | 20.244 |
| 4000 | 109.097 | 38.281 | 37.979 |
| 8000 | 223.851 | 81.670 | 81.571 |
| 16000 | 464.952 | 158.893 | 157.964 |

Growth is approximately linear in F; deletion is about 2.9x faster at F=16000. The baseline singleton stress case additionally demonstrates quadratic greedy scaling when T=F and all tests are indispensable. This stress case is not representative of overlapping test coverage.

### 6. Independent solution-quality sweeps

Sources: [quality_tests.csv](../results/expanded/quality_tests.csv), [quality_functions.csv](../results/expanded/quality_functions.csv). Each size uses 30 seeds; each sweep contains 210 instances. Gap = 100*(selected cost / exact optimum - 1). The following entries are mean gaps in percent, not absolute costs. Both exact algorithms have zero gap in every row.

Fixed F=8; [mean gap vs T](../results/expanded/plots/quality_tests/quality_tests_mean_gap.png):

| T | Greedy | Absolute | Ratio |
|---:|---:|---:|---:|
| 6 | 6.97 | 0.30 | 0.88 |
| 8 | 5.75 | 4.44 | 2.64 |
| 10 | 9.63 | 2.25 | 1.22 |
| 12 | 7.05 | 1.89 | 3.55 |
| 14 | 8.39 | 5.61 | 4.89 |
| 16 | 8.19 | 7.00 | 6.52 |
| 18 | 6.67 | 13.92 | 12.10 |

Fixed T=14; [mean gap vs F](../results/expanded/plots/quality_functions/quality_functions_mean_gap.png):

| F | Greedy | Absolute | Ratio |
|---:|---:|---:|---:|
| 3 | 6.17 | 3.46 | 4.08 |
| 5 | 8.68 | 3.99 | 8.47 |
| 8 | 8.39 | 5.61 | 4.89 |
| 12 | 6.63 | 5.23 | 4.25 |
| 16 | 8.99 | 6.52 | 9.64 |
| 24 | 11.32 | 8.99 | 8.34 |
| 32 | 14.45 | 6.57 | 7.68 |

Aggregate summaries within each sweep (optimal matches use tolerance 1e-8 percentage points):

| Sweep | Algorithm | Mean gap (%) | Maximum gap (%) | Optimal matches |
|---|---|---:|---:|---:|
| Vary T | Greedy | 7.52 | 45.80 | 116/210 |
| Vary T | Absolute | 5.06 | 77.20 | 156/210 |
| Vary T | Ratio | 4.54 | 79.22 | 149/210 |
| Vary F | Greedy | 9.23 | 53.71 | 90/210 |
| Vary F | Absolute | 5.77 | 50.75 | 128/210 |
| Vary F | Ratio | 6.76 | 90.46 | 115/210 |

Both exact solvers agree for all 210 instances in each sweep. Ratio has the lowest mean gap in the T sweep, absolute in the F sweep. Greedy is best at T=18 in the fixed-F sweep, while its gap tends to increase at larger F in the fixed-T sweep. These are observations, not universal monotonicity claims or consequences of the harmonic bound. High maximum gaps show that a low mean does not guarantee a good solution on every instance. Plots show ±1 standard error of the mean across seeds, not confidence intervals. Overlapping configurations (e.g. T=14,F=8) reuse the same seeds and must not be counted as independent evidence in pooled inference.

### 7. Expanded exact search

Source: [exact.csv](../results/expanded/exact.csv), [runtime plot](../results/expanded/plots/exact/exact_median_seconds.png). F=max(3,floor(T/2)); 150 instances, 30 per size.

| T | Brute force (ms) | Branch and bound (ms) |
|---:|---:|---:|
| 6 | 0.0401 | 0.0395 |
| 10 | 1.6155 | 0.0820 |
| 14 | 34.5259 | 0.1798 |
| 16 | 155.7723 | 0.2524 |
| 18 | 1464.3385 | 0.4057 |

At T=18 the ratio of median runtimes is approximately 3,609x in favor of branch and bound. Both solvers agree on optimum cost for all 150 instances. Including the two independent quality sweeps, the exact solvers agree in all 570 instance records (not necessarily 570 unique instances). This supports practical pruning effectiveness but does not change the exponential worst-case bound. The expanded exact group has mean heuristic gaps of 8.28% (greedy), 4.76% (absolute) and 5.12% (ratio).

### 8. Coverage structure

Source: [structure.csv](../results/expanded/structure.csv), [structure plot](../results/expanded/plots/structure/structure.png). T=500, F=200, three densities and three cost spreads, 30 seeds each (270 instances). The true optimum is not computed here. Mean gap to the best heuristic on the same instance is 2.02% for greedy, 21.76% for absolute, and 11.37% for ratio. These are NOT true optimality gaps. In the equal-cost cases, absolute deletion has no coverage-size preference, and greedy has lower mean cost than either deletion variant at each tested density. This helps explain why rankings differ from the small exact experiments, but it is not a proof of superiority on real workloads.

## Conclusions and limitations

- The measured scaling agrees with the theoretical analysis, particularly the singleton stress test and independent T/F sweeps. Finite timing measurements cannot prove asymptotic bounds.
- Branch and bound retains exactness while improving practical runtime substantially on these inputs; worst-case complexity remains exponential.
- Neither deletion ordering universally dominates the other. The heuristic with the lowest mean gap depends on the tested regime.
- Greedy's harmonic guarantee is a worst-case bound, not a prediction of the average gap. It remains competitive on larger random instances.
- All experiments use synthetic coverage and estimated costs. Coverage is not actual regression detection, and selected cost is distinct from optimizer runtime. No exact optimum is available on the large random instances; relative heuristic comparisons must be labeled accordingly.
- Results reflect the recorded environment and seeds. No claims of statistical significance or universal ranking are made. Uploaded CSVs were analyzed directly; the full benchmarks were not independently rerun during documentation review.

## Correctness verification

The permanent suite was executed separately using Python 3.13.5, with test and imported source files hash-verified against the repository snapshot above. All six test methods passed (0.145 seconds, zero failures/errors), including 200 randomized small instances with independent enumeration, edge cases, counterexamples and input validation. See [algorithm verification](algorithms.md#verified-test-run). No algorithm or test changes were required.
