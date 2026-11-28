"""Benchmark selection time and quality on shared reproducible instances."""
import argparse
import csv
import math
import statistics
from pathlib import Path
from time import perf_counter
from main import ALGORITHMS
from experiments.generate_data import generate_instance

HEURISTICS = ("greedy", "absolute", "ratio")
EXACT = ("brute-force", "branch-and-bound")


def scenarios(preset):
    # Separate T/F sweeps plus a singleton stress case that forces F greedy rounds.
    if preset == "quick":
        sizes, exact = [100, 300, 1000], [6, 10, 14]
    elif preset == "large":
        sizes, exact = [250, 500, 1000, 2000, 4000, 8000, 16000], [6, 10, 14, 16, 18]
    else:
        raise ValueError("Unknown preset")
    for n in sizes:
        yield "tests", n, 200, .1, 10, "random", HEURISTICS
        yield "functions", 1000, n, .05, 10, "random", HEURISTICS
        yield "singleton", n, n, 0, 10, "singleton", HEURISTICS
    for density in (.02, .1, .5):
        for spread in (1, 10, 100):
            yield "structure", 500, 200, density, spread, "random", HEURISTICS
    for n in exact:
        yield "exact", n, max(3, n // 2), .3, 10, "random", HEURISTICS + EXACT


def validate(tests, changed, answer):
    by_name = {t.name: t for t in tests}
    chosen = [by_name[n] for n in answer.selected_tests]
    possible = changed & set().union(*(t.covers for t in tests))
    actual = changed & set().union(*(t.covers for t in chosen))
    if (actual != possible or answer.uncovered_functions != changed - possible
            or len(chosen) != len(set(answer.selected_tests))
            or not math.isclose(answer.total_cost, sum(t.cost for t in chosen),
                                rel_tol=1e-12, abs_tol=1e-12)):
        raise AssertionError("Invalid optimization result")


def run(preset, repeats, seeds, output, only=None):
    if repeats < 1 or seeds < 1:
        raise ValueError("Repeats and seeds must be positive")
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["scenario", "tests", "functions", "density", "cost_spread",
              "profile", "seed", "algorithm", "median_seconds", "min_seconds",
              "max_seconds", "solution_cost", "selected_count", "full_cost",
              "savings_percent", "optimal_cost", "optimality_gap_percent",
              "best_heuristic_cost", "gap_to_best_heuristic_percent"]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for group, t, f, density, spread, profile, names in scenarios(preset):
            if only and group != only:
                continue
            for seed in range(seeds):
                tests, changed = generate_instance(t, f, density, seed, spread, profile)
                full = sum(x.cost for x in tests)
                measured = {}
                # Rotate timing order to reduce systematic first-run effects.
                order = names[seed % len(names):] + names[:seed % len(names)]
                for name in order:
                    times = []
                    for _ in range(repeats):
                        start = perf_counter()
                        answer = ALGORITHMS[name](tests, changed)
                        times.append(perf_counter() - start)
                        validate(tests, changed, answer)
                    measured[name] = (answer, times)
                optimal = measured["brute-force"][0].total_cost if "brute-force" in measured else None
                if optimal is not None and not math.isclose(
                        measured["branch-and-bound"][0].total_cost, optimal, rel_tol=1e-12):
                    raise AssertionError("Exact algorithms disagree")
                best = min(measured[n][0].total_cost for n in HEURISTICS)
                for name in names:
                    answer, times = measured[name]
                    cost = answer.total_cost
                    writer.writerow(dict(scenario=group, tests=t, functions=f, density=density,
                        cost_spread=spread, profile=profile, seed=seed, algorithm=name,
                        median_seconds=statistics.median(times), min_seconds=min(times),
                        max_seconds=max(times), solution_cost=cost,
                        selected_count=len(answer.selected_tests), full_cost=full,
                        savings_percent=100*(1-cost/full), optimal_cost=optimal,
                        optimality_gap_percent=100*(cost/optimal-1) if optimal else "",
                        best_heuristic_cost=best,
                        gap_to_best_heuristic_percent=100*(cost/best-1)))
                handle.flush()
                print(f"{group}: T={t}, F={f}, seed={seed}", flush=True)
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preset", choices=["quick", "large"], default="quick")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--seeds", type=int, default=3)
    p.add_argument("--only", choices=["tests", "functions", "singleton", "structure", "exact"])
    p.add_argument("--output", default="results/benchmark.csv")
    a = p.parse_args()
    print("Saved", run(a.preset, a.repeats, a.seeds, a.output, a.only))


if __name__ == "__main__":
    main()
