# Algorithm design and analysis

## Problem and notation

Given T available tests, test i covers a set S_i of functions and costs c_i >= 0 (estimated execution time). The user supplies changed functions U. Define V = U intersect union_i S_i and report U minus V separately. Restrict every S_i to V and discard empty sets. Minimize sum of c_i over selected tests I subject to union_{i in I} S_i = V. Write F = |U| for complexity bounds and n = |V| for approximation bounds. Weighted set cover is NP-hard (unit costs recover ordinary set cover). Coverage is not a guarantee of detecting regressions. Feasibility and cost optimality are distinct.

All solvers accept a list of TestCase objects and a set of changed function names, and return OptimizationResult (selected test names, total cost, uncoverable functions). See [models.py](../models.py). TestCase freezes coverage and validates finite nonnegative costs; prepare rejects duplicate names and creates restricted copies. Result cost uses Python numeric addition; exact solvers compare rational representations of input costs. The algorithms do not mutate caller inputs. Tie choices follow input order where priorities tie; different optimal subsets may have the same cost.

## 1. Weighted greedy addition

Source: [greedy.py](../algorithms/greedy.py).

Pseudocode:

    remaining = V
    coverage[i] = copy of S_i
    selected = []
    while remaining is nonempty:
        i = argmin cost[i] / size(coverage[i]) among nonempty sets
        newly = copy of coverage[i]
        append i to selected
        remove newly from remaining
        for every coverage set:
            discard each function in newly
    return selected

Cost per newly covered function, not original coverage, is recomputed each round. This avoids rewarding already-covered functions. Maximizing coverage alone ignores cost; minimizing cost alone ignores how many new functions a test provides.

**Feasibility:** Every iteration covers at least one new function, so at most min(T,n) iterations occur. If a coverable function remains, some available test covers it and has a finite ratio. Thus the algorithm cannot stop prematurely. An already selected test has empty remaining coverage.

**Complexity:** Let k_j be the number newly covered in iteration j and L the number of iterations. Scanning for the minimum takes O(T); discarding k_j functions from every set takes expected O(T k_j) using hash sets. Because each function is newly covered only once, sum_j k_j = n. Total expected time is O(TL + Tn) = O(TF), including coverage preprocessing under the usual positive-size assumptions. Space is O(TF) for coverage copies (plus input/output bookkeeping). Hash operations and arithmetic are treated as constant time.

**Approximation proof:** Let C* be the cost of an optimal cover I*. At any fixed iteration, let R be the remaining functions and r = |R| > 0. Optimal tests jointly cover R, so sum_{i in I*} |S_i intersect R| >= r. Suppose every eligible test has c_i / |S_i intersect R| > C*/r. Summing over optimal tests intersecting R gives a cost strictly greater than (C*/r) times their total coverage count, which is at least C*. This contradicts their total cost being at most C*. Hence the greedy ratio is at most C*/r. If the chosen test covers k new functions, its cost is at most C* k/r. Since

    k/r <= 1/r + 1/(r-1) + ... + 1/(r-k+1),

summing over rounds gives C_greedy <= C* H_n, where H_n = sum_{j=1}^n 1/j. For n >= 1, monotonic decrease of 1/x gives sum_{j=2}^n 1/j <= integral_1^n dx/x = ln(n), so H_n <= 1 + ln(n). For n = 0 the empty solution is optimal. This proof uses exact comparisons; floating-point ratios in the implementation can incur roundoff.

**Counterexample:** Ten functions, one test covers all at cost 20, another covers only one at cost 1. Greedy selects the singleton first (ratio 1 versus 2), then the comprehensive test. Cost 21 versus optimum 20.

## 2. Reverse deletion (redundancy elimination)

Source: [redundancy.py](../algorithms/redundancy.py).

Two variants differ only in their fixed sorting key:
- absolute: descending c_i.
- ratio: descending c_i / |S_i|, using restricted coverage size.

Pseudocode:

    count[f] = number of available tests covering f
    sort tests by descending priority
    kept = []
    for test i in sorted order:
        if count[f] >= 2 for every f in S_i:
            decrement count[f] for every f in S_i
        else:
            append i to kept
    return kept

**Feasibility:** Initially every function in V is covered. Removing a test only when each of its functions has another covering test preserves this invariant. Counts never increase; a test that is necessary when checked remains necessary thereafter. Consequently one sorted pass suffices, and the final cover is inclusion-minimal (no selected test can be removed alone). This does not imply minimum cost.

**Complexity:** Count initialization, eligibility checks and all decrements each visit at most O(TF) coverage incidences. Sorting costs O(T log T). Total expected time O(TF + T log T); space O(TF) including restricted copies, or O(T + F) auxiliary bookkeeping beyond those copies. More precisely, with M total restricted coverage incidences, the core pass costs O(M + T log T).

**Counterexamples (neither ordering dominates):**
1. Ten functions; comprehensive test costs 100; ten individual tests each cost 20. Absolute removes the comprehensive test and keeps all ten (200); ratio removes the ten singletons and keeps the comprehensive test (100).
2. Three functions: A covers {1,2}, costs 10; B covers {2,3}, costs 8; C covers {1}, costs 6. B is indispensable. Absolute removes A, leaving B+C (14); ratio removes C, leaving A+B (18).

Absolute removal can have a linear-in-n approximation ratio: generalize example 1 to n > 5 functions, with costs fixed. It returns 20n versus optimum 100. No logarithmic guarantee follows. We have not established a comparable approximation bound for ratio removal.

## 3. Brute-force exact search

Source: [exact_search.py](../algorithms/exact_search.py).

    best = all relevant tests
    for each of the 2^T possible subsets of relevant tests:
        calculate union of coverage and total cost
        if subset covers V and costs less than best:
            best = subset
    return best

Enumerating all subsets includes at least one optimum; selecting the cheapest feasible subset therefore returns an optimal cover. A subset may cost zero. The all-relevant-tests incumbent is always feasible after preprocessing. Worst-case expected time O(2^T TF) under unit-cost arithmetic; actual exponent uses the number of relevant tests, which may be smaller than T. Enumeration is streamed rather than storing every subset.

## 4. Branch and bound exact search

Source: [exact_search.py](../algorithms/exact_search.py).

Initial incumbent: cheapest of greedy, absolute removal, and ratio removal. Sort relevant tests by increasing cost per covered function as a search-order heuristic. Precompute suffix coverage A_i = union of S_j for j >= i, with A_T (zero-based past-end index) empty.

    push (index=0, remaining=V, cost=0, selected=empty)
    while stack is not empty:
        pop (i, R, cost, selected)
        if cost >= incumbent cost: continue
        if R is empty: update incumbent; continue
        if i is past end or R is not a subset of A_i: continue
        push exclude-i child
        if test i covers something in R:
            push include-i child with updated R, cost, selected
    return incumbent

The stack is depth-first and explores inclusion first. The incumbent is a feasible solution, not a restriction on the tree. Each pruning rule is safe:
- Nonnegative costs mean extending a branch cannot reduce its cumulative cost.
- Full coverage cannot be improved by adding nonnegative-cost tests.
- If suffix coverage cannot cover the remaining functions, no descendant can be feasible.
- Including a test with no new coverage cannot improve cost; the exclude branch suffices.

Therefore at least one optimum is retained or already held as incumbent. Equal-cost branches may be pruned because only one optimum is required. Suffix sets are built backwards once and depend only on depth, not path. Exact arithmetic for cost comparisons prevents rounding-related incorrect pruning.

Worst-case tree has O(2^T) nodes. Maintaining sets and selected tuples costs O(F+T) per node, giving O(2^T(F+T) + TF + T log T) time under expected hash and unit-cost arithmetic assumptions. Actual Fraction arithmetic has additional bit-complexity overhead. Suffix sets take O(TF) space and pending DFS states can take O(TF + T^2) space; the full tree is not stored. Pruning can yield enormous practical speedups, but worst-case time is still exponential.

## Verification

[Unit tests](../tests/test_algorithms.py) include independent exhaustive oracle checks, 200 randomized small instances, edge cases and the counterexamples above. Run from repository root with python3 -m unittest discover -s tests -v. See [experiments](experiments.md) and [measured results](results.md) for empirical comparisons. Proofs establish properties under their assumptions; empirical tests do not replace proofs.

### Verified test run

The permanent unit test suite was executed against source files retrieved from commit `2f3cb0926abbc4507448c5fb3715379202fc0bab`. The test file and all imported project Python files matched their GitHub blob hashes. Python 3.13.5 reported six test methods passed, zero errors and zero failures, in 0.145 seconds. The 200 randomized cases exercise all five solvers (1,000 solver calls in those cases alone); additional deterministic cases cover edge conditions, counterexamples, and validation. No algorithm or test changes were required. This run does not independently verify every possible input or all CLI/plotting paths.
