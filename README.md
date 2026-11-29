# Regression suite optimizer

Group project for CS 5820. Select a minimum-cost subset of regression tests covering all coverable changed functions (weighted set cover). Uncoverable functions are reported separately. Coverage is not a guarantee of finding every regression.

## Project documentation

Start here for a self-contained handoff:

- [Algorithm design, pseudocode and proofs](docs/algorithms.md)
- [Experimental methodology and graph guide](docs/experiments.md)
- [Measured results and interpretation](docs/results.md)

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
