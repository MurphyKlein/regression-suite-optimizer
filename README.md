# Regression suite optimizer

Group project for CS 5820. Select a minimum-cost subset of regression tests covering all coverable changed functions (weighted set cover). Uncoverable functions are reported separately. Coverage is not a guarantee of finding every regression.

## Project documentation

Start here for a self-contained handoff:

- [Algorithm design, pseudocode and proofs](docs/algorithms.md)
- [Experimental methodology and graph guide](docs/experiments.md)
- [Measured results and interpretation](docs/results.md)
- [Real-world NetworkX evaluation and reproduction instructions](docs/real_world.md)

## Setup and usage

Python 3.10+; no external dependencies for optimization, generation, benchmarking, or unit tests. Optional plotting: create and activate a virtual environment (`python3 -m venv .venv` then `source .venv/bin/activate`) before running `python3 -m pip install -r requirements.txt`.

Run from repository root:

```bash
python3 main.py --input data/example.json --algorithm all
python3 -m unittest discover -s tests -v
python3 -m experiments.generate_data --tests 100 --functions 50 --seed 42 --output results/instance.json
python3 main.py --input results/instance.json --algorithm greedy
```

Input is JSON with a changed_functions array and tests array; each test has a unique name, covers array, and finite nonnegative cost. All algorithms return selected_tests, total_cost, and uncovered_functions. Use --algorithm greedy, absolute, ratio, brute-force, branch-and-bound, or all. Exact methods require --allow-expensive above 22 input tests; even smaller instances may be expensive.

## Algorithms and analysis

Let T be the number of tests and F the number of changed functions (use the coverable subset for approximation bounds). Expected hash operations and unit-cost arithmetic are assumed.

| Algorithm | Time upper bound | Guarantee |
|---|---|---|
| Greedy addition | O(TF) | H_F <= 1 + ln(F) approximation for F >= 1 |
| Reverse deletion by absolute cost | O(TF + T log T) | Feasible, inclusion-minimal |
| Reverse deletion by cost per function | O(TF + T log T) | Feasible, inclusion-minimal |
| Brute force | O(2^T TF) | Optimal |
| Branch and bound | O(2^T (T+F) + TF + T log T) | Optimal |

Greedy chooses minimum cost per new function and removes those functions from every coverage set. Every iteration covers something new; total removals across iterations are O(TF). At r uncovered functions, some optimal test has cost per new function <= OPT/r, since optimal tests jointly cover all r. Charging each newly covered function at this rate and bounding batches by successive harmonic terms proves the approximation bound.

Reverse deletion maintains a count for each function. A test can be removed iff all its counts are at least two. Counts never increase, so a test once necessary remains necessary; sort once and scan once. The two orders do not universally dominate one another.

Brute force evaluates all subsets. Branch and bound starts with the cheapest feasible heuristic solution, uses a fixed test order, and prunes nodes whose cumulative cost reaches the incumbent or whose suffix coverage cannot cover the remaining functions. Once coverage is complete, adding nonnegative-cost tests cannot improve it. Exact costs use rational representations of input numbers internally; reported totals use Python numeric addition. Worst-case exponential behavior remains. Branch and bound uses explicit DFS and stores suffix sets and path snapshots; working memory is polynomial, O(TF + T^2), rather than storing the full tree.

## Experiments

```bash
# Quick smoke benchmark
python3 -m experiments.benchmark --preset quick --repeats 1 --seeds 1
# Full benchmark: potentially substantial runtime
python3 -m experiments.benchmark --preset large --repeats 3 --seeds 3 --output results/large.csv
# Isolate the intentionally difficult polynomial scaling experiment
python3 -m experiments.benchmark --preset large --only singleton --repeats 3 --seeds 3 --output results/singleton.csv
# Isolate exact-search scaling on tractable sizes
python3 -m experiments.benchmark --preset large --only exact --output results/exact.csv
python3 -m experiments.plot_results --input results/large.csv --output results/plots
```

The large preset sweeps 250 to 16,000 tests or functions, separately varying T with F fixed and F with T fixed. A singleton stress profile has T=F and requires one distinct selection per function; it exposes the greedy algorithm's quadratic scaling in this regime versus sorting-based reverse deletion. Random coverage experiments separately vary density and cost spread. Exact search is restricted to 6–18 tests in the large preset. Never run exhaustive search on the large polynomial instances.

Each instance is shared across algorithms. Generation and validation are outside timed intervals; input preparation and algorithm execution are included. Timings use perf_counter and the median of repeats; seeds control independent instances. CSV rows include time, selected cost, count, savings relative to all tests, true optimality gap when exact enumeration runs, and gap to the best heuristic otherwise. The latter is NOT an optimality gap. Plots aggregate seed medians; inspect log-log runtime slopes, but finite measurements do not prove asymptotic complexity. Both reverse-deletion variants share the same theoretical complexity; solution quality is likely a more informative comparison between them.

Baseline and expanded findings are summarized in [docs/results.md](docs/results.md), including measured scaling, optimality gaps, and limitations. All six expanded experiment groups are complete. The uploaded metadata records the benchmark Python version, platform, seeds, and repeat counts.

## Layout

- models.py: shared data classes and coverage preprocessing
- algorithms/: greedy, reverse deletion, brute force, branch and bound
- main.py: JSON CLI
- experiments/: generation, timing, and plotting
- tests/: unit tests, counterexamples, and independent exhaustive oracle
- data/: sample input
- docs/: detailed algorithms, experiments, and measured findings
- results/: uploaded baseline and expanded CSVs, plots, and expanded-run metadata; new generated outputs are ignored by default

## Correctness verification

The permanent suite passed all six test methods (including 200 randomized instances evaluated with all five algorithms) on Python 3.13.5. The tested source files were verified against GitHub blob hashes at commit `2f3cb0926abbc4507448c5fb3715379202fc0bab`. Run `python3 -m unittest discover -s tests -v` to reproduce. Passing tests are empirical verification, not a substitute for the mathematical correctness proofs.

## Expanded experiments

Run `python3 -m experiments.run_expanded` to generate independent large runtime sweeps and 30-seed exact-quality sweeps in `results/expanded/`, with separate plots and run metadata. Existing baseline outputs are preserved. See [expanded experiment instructions](docs/experiments.md#expanded-experiments-new) for details and individual run options.

## Real-world evaluation

The existing optimizer was also evaluated on NetworkX 3.6.1 using its official weighted shortest-path tests. All 57 tests passed before optimization. The full scenario uses 57 tests and 13 hypothetical changed functions; the small scenario uses 8 tests and 3 hypothetical changed functions. Function coverage is collected from a profiled pytest call-phase run. Test costs are the median call-phase wall times from five separate unprofiled runs. The original optimizer CLI is used for all selections; no algorithm implementations are replaced.

| Algorithm | Full selected tests | Full cost savings | Small selected tests | Small optimality gap |
|---|---:|---:|---:|---:|
| Greedy addition | 8 | 94.05% | 2 | 24.96% |
| Reverse deletion by absolute cost | 7 | 94.70% | 2 | 24.96% |
| Reverse deletion by cost per function | 5 | 92.83% | 1 | 0% |
| Brute force | — | — | 1 | 0% |
| Branch and bound | — | — | 1 | 0% |

All selections covered every specified target function. The full-scenario heuristics also reduced aggregate test cost by 67.60–76.05% relative to the 31 relevant tests, rather than only relative to the entire 57-test module. Exact methods were restricted to the small scenario. These savings refer to the sum of measured per-test costs, not end-to-end pytest runtime.

A controlled mutation in a temporary copy of `multi_source_dijkstra` caused six failures in the full module and two in the small suite. For the small-scenario selections, Reverse Ratio and both exact methods detected the defect, while Greedy and Reverse Absolute did not. This illustrates that complete function coverage does not guarantee regression detection. The result is specific to one mutation and the measured test costs; it does not establish a general ranking of fault-detection effectiveness.

Reproduce from the repository root using Python 3.13.2 (the recorded run used this version on Windows with pytest 9.2.0). In a virtual environment as described under Setup and usage, run:

```bash
python -m pip install -r requirements-real-world.txt
python experiments/real_world_networkx.py --output results/real_world_reproduction --repeats 5
python experiments/run_real_world_optimizer.py --data-dir results/real_world_reproduction
python experiments/real_world_mutation.py --data-dir results/real_world_reproduction
python -m experiments.plot_real_world --input results/real_world_reproduction
```

On Windows, activate the environment with `.\.venv\Scripts\Activate.ps1`, or use `.\.venv\Scripts\python.exe` in place of `python`. On systems where the interpreter is named `python3`, use that command when it refers to the intended environment.

The recorded results, metadata, optimizer outputs, summary CSVs and plots are stored in `results/real_world_local/`. The separate reproduction directory preserves these results; new timings and selected subsets may vary. The mutation script does not modify the installed NetworkX package. See [real-world experiment methodology, results and limitations](docs/real_world.md) for details.
