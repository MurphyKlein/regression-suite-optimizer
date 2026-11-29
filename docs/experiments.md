# Experimental methodology and graph guide

## Reproduce the experiments

From repository root (Python 3.10+):

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests -v

The optimizer and benchmark use the standard library; matplotlib is needed only for plotting. Existing CSV files can be plotted without rerunning benchmarks.

Commands corresponding to the currently uploaded experiment files:

    python3 -m experiments.benchmark --preset quick --repeats 1 --seeds 1 --output results/benchmark.csv
    python3 -m experiments.benchmark --preset large --only singleton --repeats 3 --seeds 3 --output results/singleton.csv
    python3 -m experiments.benchmark --preset large --only exact --repeats 3 --seeds 3 --output results/exact.csv

These commands overwrite the named CSVs. Use different output filenames to preserve prior measurements. Seed counts are visible in the uploaded CSVs; repeat counts above are the intended run configuration, not independently recorded metadata. Run the plot commands:

    python3 -m experiments.plot_results --input results/benchmark.csv --output results/plots/quick
    python3 -m experiments.plot_results --input results/singleton.csv --output results/plots/singleton
    python3 -m experiments.plot_results --input results/exact.csv --output results/plots/exact

## Data generation

[generate_data.py](../experiments/generate_data.py) creates synthetic TestCase objects. For random profiles each test independently covers each function with probability density. Any uncovered function is then assigned to a random test, ensuring coverability. Costs are independent uniform draws from [1, cost_spread]. The seed controls reproducibility. Singleton profile assigns one function per test, cycling over functions; when T=F, each function has exactly one test. The singleton profile is a deliberately sparse stress case, not representative of all regression suites.

## Experimental design

[benchmark.py](../experiments/benchmark.py) runs algorithms on the same generated instance for each configuration and seed. Random T and F sweeps hold one dimension fixed. The quick dataset uses sizes 100, 300, 1000; the large preset uses 250, 500, 1000, 2000, 4000, 8000, 16000.

| Scenario | Vary | Hold fixed | Algorithms |
|---|---|---|---|
| tests | T | F=200, density=.1, spread=10 | three heuristics |
| functions | F | T=1000, density=.05, spread=10 | three heuristics |
| singleton | T=F=N | one distinct function per test | three heuristics |
| exact | T=6,10,14 (quick); 6,10,14,16,18 (large) | F=max(3,floor(T/2)), density=.3, spread=10 | all five |
| structure | density=.02,.1,.5 and spread=1,10,100 | T=500, F=200 | three heuristics |

The uploaded benchmark.csv has 69 rows, one seed; singleton.csv has 63 rows, three seeds; exact.csv has 75 rows, three seeds. The full independent T and F sweeps are now uploaded under results/expanded/. Large exact search is intentionally avoided because it is exponential.

## What is measured

Timing uses perf_counter around each solver call (including preprocessing, excluding data generation and validation). Record min, median and max time across repeats. Algorithm order rotates with seed. After each call, validate coverage, uniqueness of selected tests, and cost. When brute force runs, compare branch and bound against it. The plots aggregate medians across seeds.

- Selection runtime: time the optimizer itself takes, in seconds.
- Solution cost: sum of execution costs of selected tests, not optimizer runtime.
- Savings: 100 * (1 - selected cost / full-suite cost).
- Optimality gap: 100 * (selected cost / exact optimum - 1). Only available where an exact optimum is computed; undefined when optimum is zero in the current CSV format.
- Gap to best heuristic: relative to the cheapest heuristic solution; NOT an optimality guarantee or a substitute for true optimality gap.

Feasibility means covering every coverable changed function; all algorithms are designed to satisfy this. Optimality measures how cheap a feasible solution is. The two concepts are not interchangeable.

## Plot directory guide

[Plotting code](../experiments/plot_results.py).

| Folder | Files | Interpretation |
|---|---|---|
| quick | tests_median_seconds.png, tests_solution_cost.png | vary T, fix F |
| quick | functions_median_seconds.png, functions_solution_cost.png | vary F, fix T |
| quick | singleton_median_seconds.png, singleton_solution_cost.png | vary T=F, small stress run |
| quick | exact_median_seconds.png, exact_solution_cost.png, exact_optimality_gap_percent.png | compare all algorithms on small instances |
| quick | structure.png | density/cost spread effects on runtime and savings |
| singleton | singleton_median_seconds.png, singleton_solution_cost.png | large T=F stress run |
| exact | exact_median_seconds.png, exact_solution_cost.png, exact_optimality_gap_percent.png | five algorithms, larger exact comparison |

All runtime plots use log-log axes; polynomial scaling t ~ N^p appears approximately linear with slope p. The exact runtime plot is also log-log, not semilog. For quality, lower cost or lower gap is better; raw cost across different instances is less informative than a paired gap. Legend absolute = descending absolute cost reverse deletion; ratio = descending cost per function reverse deletion; greedy = ascending cost per newly covered function addition.

## Limitations

The singleton profile isolates worst-case behavior of this greedy implementation but contains no choice of solution. It cannot distinguish quality. Both reverse deletion variants have the same asymptotic complexity. Finite timing measurements do not prove worst-case complexity; CPU, Python version and system load affect them. The original exact experiment varies T and F together, whereas the expanded independent quality sweeps address that limitation on small inputs. Three seeds per baseline exact size are preliminary; the quick run has only one seed. The expanded quality sweeps use 30 seeds per setting and include mean gaps with standard errors. These still sample synthetic instances from a particular generator, not real production test suites. Some configurations overlap between expanded groups; do not treat every group as an independent sample for pooled inference. Median gaps can conceal outliers.

## Expanded experiments (new)

Run from the repository root with the virtual environment active:

    python3 -m experiments.run_expanded

This creates a separate results/expanded/ directory, preserving existing baseline files. Independent runtime sweeps use five seeds and three repeats by default. Quality and exact-search sweeps use 30 seeds and one timed run per seed; the larger seed count targets solution-quality variability rather than precise microbenchmark timing. Use --only tests, functions, quality_tests, quality_functions, exact, or structure to run one group. Use --no-plots to avoid requiring matplotlib during computation. Existing expanded CSVs are protected unless --overwrite is supplied; after an interrupted run, rerun only the affected group with --overwrite.

| Group | Vary | Fixed | Algorithms |
|---|---|---|---|
| tests | T=250,500,1000,2000,4000,8000,16000 | F=200, density=.1 | three heuristics |
| functions | F=same sizes | T=1000, density=.05 | three heuristics |
| quality_tests | T=6,8,10,12,14,16,18 | F=8, density=.3 | all five |
| quality_functions | F=3,5,8,12,16,24,32 | T=14, density=.3 | all five |
| exact | T=6,10,14,16,18 | F=max(3,floor(T/2)), density=.3 | all five |
| structure | density=.02,.1,.5; spread=1,10,100 | T=500,F=200 | three heuristics |

All size sweeps use cost spread 10. Exact quality sweeps use independent exhaustive enumeration as the reference and check branch and bound against it. The existing singleton stress experiment need not be rerun. Each CSV has a matching metadata JSON recording Python/platform, repeat and seed counts, and completion status. Coverage incidences and number of relevant tests are also recorded. Compare exact-search times with awareness that preprocessing can discard empty tests.

New mean-gap plots show mean per-instance percentage optimality gap and ±1 standard error across seeds (sample SD divided by sqrt(n)); these bars are not confidence intervals. Exact solutions have zero gap up to numerical precision. Existing median plots remain available. Focus on tests/functions runtime plots and quality_tests/quality_functions mean_gap plots for independent size effects. Exact comparisons remain small because enumeration is exponential.

For a lightweight smoke run without disturbing full results:

    python3 -m experiments.run_expanded --runtime-seeds 1 --quality-seeds 1 --runtime-repeats 1 --output results/expanded_smoke --only quality_functions

The default expanded suite can be computationally substantial. Run on the same machine and interpreter for comparable timings. All six expanded groups have been completed and uploaded. See [results.md](results.md#expanded-results) for the measured findings.

### Completed expanded runs and key graphs

All six metadata files report completed=true. The uploaded CSVs contain 3,870 algorithm-instance records: tests 105, functions 105, quality_tests 1,050, quality_functions 1,050, exact 750, structure 810. These rows summarize repeated timings where applicable; they are not a count of distinct algorithm calls. Benchmark environment: Python 3.13.7 on macOS arm64 (exact CPU model not recorded).

| Key plot (under results/expanded/plots/) | Interpretation |
|---|---|
| [tests/tests_median_seconds.png](../results/expanded/plots/tests/tests_median_seconds.png) | Runtime vs T, F=200 |
| [functions/functions_median_seconds.png](../results/expanded/plots/functions/functions_median_seconds.png) | Runtime vs F, T=1000 |
| [quality_tests/quality_tests_mean_gap.png](../results/expanded/plots/quality_tests/quality_tests_mean_gap.png) | True mean optimality gap vs T, F=8 |
| [quality_functions/quality_functions_mean_gap.png](../results/expanded/plots/quality_functions/quality_functions_mean_gap.png) | True mean optimality gap vs F, T=14 |
| [exact/exact_median_seconds.png](../results/expanded/plots/exact/exact_median_seconds.png) | Exact and heuristic runtime vs T, F approximately T/2 |
| [structure/structure.png](../results/expanded/plots/structure/structure.png) | Density and cost-spread effects |

Existing baseline and expanded CSVs need not be rerun to reproduce plots. To preserve uploaded data during a fresh experiment, use a new --output directory with run_expanded.
