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

The uploaded benchmark.csv has 69 rows, one seed; singleton.csv has 63 rows, three seeds; exact.csv has 75 rows, three seeds. Full large independent T and F sweeps have not yet been uploaded. Large exact search is intentionally avoided because it is exponential.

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

## Limitations and planned extensions

The singleton profile isolates worst-case behavior of this greedy implementation but contains no choice of solution. It cannot distinguish quality. Both reverse deletion variants have the same asymptotic complexity. Finite timing measurements do not prove worst-case complexity; CPU, Python version and system load affect them. The exact experiment varies T and F together, so it cannot identify their independent effects on quality. Three seeds per exact size are preliminary; the quick run has only one seed. Median gaps can conceal outliers. Future work: independent T and F sweeps with known exact optima where feasible, more seeds (e.g. 30), mean gap and uncertainty/error bars, larger random runtime sweeps, record environment and run parameters. These experiments have not yet been implemented or run as of this documentation snapshot.
