# Preliminary empirical results

Snapshot: uploaded results on main at commit 9e26552c28a24c61a37034ed049776747bdf51e9. All figures below are calculated from the uploaded CSVs, not theoretical predictions or invented measurements. Runtime per size is the median of the recorded per-seed median runtimes. These are preliminary results, not a final course report.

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

## 5. Takeaways and next steps

- The singleton run illustrates the expected runtime separation particularly clearly.
- Branch and bound gives major speedups on these small random instances without sacrificing exactness.
- There is an empirical runtime/quality tradeoff, and heuristic rankings depend on the instance.
- The project still needs independent quality sweeps, more random seeds, uncertainty reporting, and final report/presentation. See [experiments.md](experiments.md). Hardware, Python version and raw per-repeat timing logs were not available in the uploaded data; record these for future runs.

## Expanded experiment status

The independent runtime and exact-quality sweeps, additional seeds, metadata and mean-gap plots have now been implemented (see [experiments.md](experiments.md#expanded-experiments-new)). Expanded measurements have not yet been run or uploaded; the tables above remain the baseline.
