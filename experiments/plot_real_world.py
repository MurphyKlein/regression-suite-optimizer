"""Summarize and plot recorded NetworkX results; requires matplotlib."""
import argparse
import csv
import json
from itertools import combinations
from math import isclose
from pathlib import Path


ALGORITHMS = ("greedy", "absolute", "ratio", "brute-force", "branch-and-bound")
FIELDS = ("scenario", "tests", "functions", "profile", "algorithm",
          "solution_cost", "selected_count", "full_cost", "savings_percent",
          "optimal_cost", "optimality_gap_percent", "coverage_incidences",
          "relevant_tests", "relevant_cost", "savings_vs_relevant_percent",
          "test_reduction_percent", "covered_functions", "coverage_percent")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def savings(cost, baseline):
    return 100 * (1 - cost / baseline) if baseline else ""


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def summarize(input_dir):
    rows = []
    for scenario in ("full", "small"):
        data = load_json(input_dir / f"networkx_{scenario}.json")
        targets = set(data["changed_functions"])
        tests = {t["name"]: t for t in data["tests"]}
        relevant = [n for n, t in tests.items() if targets.intersection(t["covers"])]

        def cost(names):
            return sum(tests[n]["cost"] for n in names)

        def covered(names):
            return targets.intersection({f for n in names for f in tests[n]["covers"]})

        full_cost = cost(tests)
        relevant_cost = cost(relevant)
        if covered(tests) != targets:
            raise ValueError(f"{scenario}: not all target functions are coverable")
        algorithms = ALGORITHMS if scenario == "small" else ALGORITHMS[:3]
        solutions = {}
        for name in algorithms:
            result = load_json(input_dir / f"optimizer_{scenario}_{name}.txt")[name]
            selected = result["selected_tests"]
            if (len(selected) != len(set(selected)) or covered(selected) != targets
                    or result["uncovered_functions"]
                    or not isclose(cost(selected), result["total_cost"], abs_tol=1e-12)):
                raise ValueError(f"Invalid solution: {scenario}/{name}")
            solutions[name] = selected

        optimum = None
        if scenario == "small":
            # Independent check on this small instance only, not an extra optimizer.
            if len(tests) > 22:
                raise ValueError("Small instance exceeds independent enumeration limit")
            optimum = min(cost(group) for k in range(len(tests) + 1)
                          for group in combinations(tests, k) if covered(group) == targets)
            for name in ("brute-force", "branch-and-bound"):
                if not isclose(cost(solutions[name]), optimum, abs_tol=1e-12):
                    raise ValueError(f"Exact solution mismatch: {name}")

        groups = {"original": list(tests)}
        if scenario == "full":
            groups["relevant-only"] = relevant
        groups.update(solutions)
        for name, selected in groups.items():
            solution_cost = cost(selected)
            rows.append(dict(
                scenario=scenario, tests=len(tests), functions=len(targets),
                profile="networkx", algorithm=name,
                solution_cost=solution_cost, selected_count=len(selected),
                full_cost=full_cost, savings_percent=savings(solution_cost, full_cost),
                optimal_cost=optimum if optimum is not None else "",
                optimality_gap_percent=(100 * (solution_cost / optimum - 1)
                                        if optimum and name in algorithms else ""),
                coverage_incidences=sum(len(targets.intersection(t["covers"]))
                                        for t in tests.values()),
                relevant_tests=len(relevant), relevant_cost=relevant_cost,
                savings_vs_relevant_percent=(savings(solution_cost, relevant_cost)
                                             if name != "original" else ""),
                test_reduction_percent=savings(len(selected), len(tests)),
                covered_functions=len(covered(selected)),
                coverage_percent=100 * len(covered(selected)) / len(targets)))
    write_csv(input_dir / "optimization_summary.csv", rows, FIELDS)
    mutation = load_json(input_dir / "networkx_mutation_results.json")
    mutations = []
    for name, result in mutation["suites"].items():
        before, after = result["baseline"], result["mutated"]
        mutations.append(dict(scenario="full" if name == "full_module" else "small",
                              algorithm=name, modified_function=mutation["modified_function"],
                              baseline_executed=before["executed"],
                              baseline_passed=before["passed"], baseline_failed=before["failed"],
                              mutated_executed=after["executed"], mutated_passed=after["passed"],
                              mutated_failed=after["failed"],
                              detected_mutation=result["detected_mutation"]))
    write_csv(input_dir / "mutation_summary.csv", mutations, tuple(mutations[0]))
    return rows


def plot_results(rows, output_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    # Match plot_results.py: default color cycle, sorted algorithm names,
    # 8 x 5 inch figures, light grid, tight layout and 160 dpi.
    order = sorted(ALGORITHMS) + ["original", "relevant-only"]
    for scenario, metric, ylabel in (
            ("full", "selected_count", "Number of selected tests"),
            ("full", "solution_cost", "Selected test execution cost (seconds)"),
            ("small", "solution_cost", "Selected test execution cost (seconds)")):
        subset = [r for r in rows if r["scenario"] == scenario]
        fig, ax = plt.subplots(figsize=(8, 5))
        # One observation per algorithm: bars rather than a parameter-sweep line.
        for name in order:
            for r in subset:
                if r["algorithm"] == name:
                    ax.bar(name, r[metric], color=f"C{order.index(name)}")
        ax.set_xlabel("Algorithm / baseline")
        ax.set_ylabel(ylabel)
        ax.set_title(f"NetworkX {scenario} benchmark")
        ax.grid(True, axis="y", alpha=.25)
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelrotation=20)
        if metric == "solution_cost":
            ax.ticklabel_format(axis="y", style="sci", scilimits=(-3, 3))
        fig.tight_layout()
        fig.savefig(output / f"{scenario}_{metric}.png", dpi=160)
        plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default="results/real_world_local")
    p.add_argument("--output", default=None, help="Plot directory (default: INPUT/plots)")
    a = p.parse_args()
    root = Path(a.input)
    output = Path(a.output) if a.output else root / "plots"
    rows = summarize(root)
    plot_results(rows, output)
    print(f"Wrote {len(rows)} optimization rows and mutation summary to {root}")
    print(f"Wrote plots to {output}")


if __name__ == "__main__":
    main()
