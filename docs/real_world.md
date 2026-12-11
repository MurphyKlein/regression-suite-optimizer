# Real-world evaluation: NetworkX regression test selection

## Experimental setup

We evaluated the existing regression test suite optimizer on NetworkX 3.6.1, using the upstream `networkx/algorithms/shortest_paths/weighted.py` module and its official `test_weighted.py` tests. All 57 tests passed before optimization. The full scenario treats 13 Dijkstra-related functions as hypothetical change targets; the small scenario focuses on three multi-source Dijkstra functions and eight official tests. These target sets are controlled scenarios rather than historical code diffs.

Function-level coverage was collected during one passing, profiled pytest call-phase run. Costs were measured separately in five unprofiled runs, taking the median per-test call-phase wall time (seconds). This includes call-hook overhead but excludes setup, teardown and collection. We used the existing optimizer CLI, without replacing or modifying its algorithms. The experiments ran on Windows 11 with Python 3.13.2, NetworkX 3.6.1 and pytest 9.2.0.

## Full scenario: 57 tests, 13 target functions

| Algorithm | Selected tests | Cost (ms) | Test reduction vs full | Cost savings vs full | Cost savings vs relevant | Target coverage |
|---|---:|---:|---:|---:|---:|---:|
| Original suite | 57 | 25.0175 | 0% | 0% | — | 13/13 |
| Relevant-only baseline | 31 | 5.5393 | 45.61% | 77.86% | 0% | 13/13 |
| Greedy | 8 | 1.4883 | 85.96% | 94.05% | 73.13% | 13/13 |
| Reverse Absolute | 7 | 1.3268 | 87.72% | 94.70% | 76.05% | 13/13 |
| Reverse Ratio | 5 | 1.7945 | 91.23% | 92.83% | 67.60% | 13/13 |

Reverse Absolute produced the lowest measured aggregate cost among the three heuristics, whereas Reverse Ratio selected the fewest tests. All retained coverage of every specified target function. The relevant-only baseline excludes the 26 tests with no observed coverage of the target set; comparing against it isolates the additional savings from test-set optimization beyond simple filtering. The heuristics reduced cost by 67.60–76.05% against this stronger baseline. Exact algorithms were not run on the 57-test instance, so no full-instance optimality claim is made.

![Full test counts](../results/real_world_local/plots/full_selected_count.png)

![Full test costs](../results/real_world_local/plots/full_solution_cost.png)

## Small scenario: 8 tests, 3 target functions

| Algorithm | Selected tests | Cost (ms) | Cost savings | Optimality gap | Target coverage |
|---|---:|---:|---:|---:|---:|
| Original suite | 8 | 0.8929 | 0% | — | 3/3 |
| Greedy | 2 | 0.1737 | 80.55% | 24.96% | 3/3 |
| Reverse Absolute | 2 | 0.1737 | 80.55% | 24.96% | 3/3 |
| Reverse Ratio | 1 | 0.1390 | 84.43% | 0% | 3/3 |
| Brute Force | 1 | 0.1390 | 84.43% | 0% | 3/3 |
| Branch and Bound | 1 | 0.1390 | 84.43% | 0% | 3/3 |

Both exact methods returned the same minimum cost, independently verified by enumerating all subsets of the eight tests. Reverse Ratio also reached this optimum for the measured weights. Greedy and Reverse Absolute selected the same two tests, costing 24.96% more than the optimum. This is an instance-specific comparison, not a universal ranking.

![Small test costs](../results/real_world_local/plots/small_solution_cost.png)

## Controlled mutation experiment

To evaluate whether function coverage alone guarantees regression detection, we introduced one artificial defect in a temporary copy of `multi_source_dijkstra`. The original `return (dist, paths)` statement was replaced with `return (dist, {node: path[:-1] for node, path in paths.items()})`, truncating the last node of each returned path in the affected branch. Neither the installed NetworkX package nor the optimizer was modified. Selections were made using the unmodified program, and identical selected suites were reused across algorithms.

| Suite | Tests | Baseline failures | Mutated failures | Detected? |
|---|---:|---:|---:|---|
| Full module | 57 | 0 | 6 | Yes |
| Small suite | 8 | 0 | 2 | Yes |
| Greedy (small) | 2 | 0 | 0 | No |
| Reverse Absolute (small) | 2 | 0 | 0 | No |
| Reverse Ratio (small) | 1 | 0 | 1 | Yes |
| Brute Force (small) | 1 | 0 | 1 | Yes |
| Branch and Bound (small) | 1 | 0 | 1 | Yes |

The Greedy and Reverse Absolute selections consisted of `test_path_no_sources` and `test_path_length_no_sources`, which exercise error handling rather than the mutated normal-return branch. The remaining methods selected `test_simple_paths`, which detected the defect. Thus, complete coverage of the three specified functions did not guarantee detection of this particular regression. Cost optimality is not equivalent to fault-detection optimality; the result motivates richer coverage or fault-sensitive constraints in future work.

## Limitations

The reported costs are sums of per-test median call-phase times, not measured end-to-end pytest speedups or optimizer runtime. The data come from one machine and one set of measurements; short tests are sensitive to timing noise. Coverage records function entry, not branches, assertions, or all possible affected functions. The target sets are hypothetical, the experiment uses one upstream module and a single artificial mutation, and the algorithm-specific mutation results are for the small scenario only. No general claim about relative fault-detection effectiveness follows from this single mutation. The full module's 57-test suite is not the entire NetworkX project suite.

## Reproduction

From the root of the existing optimizer repository, using PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-real-world.txt
.\.venv\Scripts\python.exe -m pip install matplotlib
.\.venv\Scripts\python.exe experiments/real_world_networkx.py --output results/real_world_reproduction --repeats 5
.\.venv\Scripts\python.exe experiments/run_real_world_optimizer.py --data-dir results/real_world_reproduction
.\.venv\Scripts\python.exe experiments/real_world_mutation.py --data-dir results/real_world_reproduction
.\.venv\Scripts\python.exe -m experiments.plot_real_world --input results/real_world_reproduction
```

The plotting script validates coverage and solution costs, independently enumerates the small instance to verify its optimum, and generates the summary CSV files and PNGs under `plots/`. Costs in the CSVs and plots are in seconds; the tables above use milliseconds.

The separate reproduction directory preserves the recorded Windows run in `results/real_world_local`. Timings and selected subsets may vary. The original input JSON, timing metadata, CLI output, and mutation results are included alongside derived summary tables and figures.

Upstream source: https://github.com/networkx/networkx/tree/networkx-3.6.1
