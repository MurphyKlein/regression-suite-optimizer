"""Plot benchmark CSV results; requires matplotlib."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median, mean, stdev
from math import sqrt


def plot_results(input_path, output_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with open(input_path, newline="") as f:
        rows = list(csv.DictReader(f))
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for scenario in ("tests", "functions", "singleton", "exact", "quality_tests", "quality_functions"):
        subset = [r for r in rows if r["scenario"] == scenario]
        if not subset:
            continue
        axis = "functions" if scenario in ("functions", "quality_functions") else "tests"
        for metric, ylabel, log in (
                ("median_seconds", "Selection runtime (seconds)", True),
                ("solution_cost", "Selected test execution cost", False),
                ("optimality_gap_percent", "Gap to exact optimum (%)", False)):
            values = defaultdict(list)
            for r in subset:
                if r[metric] != "":
                    values[r["algorithm"], int(r[axis])].append(float(r[metric]))
            if not values:
                continue
            fig, ax = plt.subplots(figsize=(8, 5))
            for name in sorted({k[0] for k in values}):
                xs = sorted(k[1] for k in values if k[0] == name)
                ax.plot(xs, [median(values[name, x]) for x in xs], marker="o", label=name)
            if log:
                ax.set_xscale("log")
                ax.set_yscale("log")
            ax.set_xlabel("Number of " + axis + (" (= functions)" if scenario == "singleton" else ""))
            ax.set_ylabel(ylabel)
            ax.set_title(scenario.capitalize() + " benchmark")
            ax.grid(True, alpha=.25)
            ax.legend()
            fig.tight_layout()
            fig.savefig(output / f"{scenario}_{metric}.png", dpi=160)
            plt.close(fig)
        # Keep the original median plots, and add mean gap with standard errors.
        gaps = defaultdict(list)
        for r in subset:
            if r["optimality_gap_percent"] != "":
                gaps[r["algorithm"], int(r[axis])].append(float(r["optimality_gap_percent"]))
        if gaps:
            fig, ax = plt.subplots(figsize=(8, 5))
            for name in sorted({k[0] for k in gaps}):
                xs = sorted(k[1] for k in gaps if k[0] == name)
                ys = [mean(gaps[name, x]) for x in xs]
                es = [stdev(gaps[name, x])/sqrt(len(gaps[name, x]))
                      if len(gaps[name, x]) > 1 else 0 for x in xs]
                ax.errorbar(xs, ys, yerr=es, marker="o", capsize=3, label=name)
            ax.set_xlabel("Number of " + axis)
            ax.set_ylabel("Mean optimality gap (%)")
            ax.set_title(scenario.replace("_", " ").capitalize() + " (±1 standard error)")
            ax.grid(True, alpha=.25)
            ax.legend()
            fig.tight_layout()
            fig.savefig(output / f"{scenario}_mean_gap.png", dpi=160)
            plt.close(fig)
    subset = [r for r in rows if r["scenario"] == "structure"]
    if subset:
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        for ax, metric, label in zip(axes, ("median_seconds", "savings_percent"),
                                    ("Selection time (s)", "Savings (%)")):
            for name in sorted({r["algorithm"] for r in subset}):
                for spread in sorted({float(r["cost_spread"]) for r in subset}):
                    data = [r for r in subset if r["algorithm"] == name
                            and float(r["cost_spread"]) == spread]
                    xs = sorted({float(r["density"]) for r in data})
                    ax.plot(xs, [median(float(r[metric]) for r in data
                                       if float(r["density"]) == x) for x in xs],
                            marker="o", label=f"{name}, spread={spread:g}")
            ax.set_xlabel("Coverage density")
            ax.set_ylabel(label)
            ax.grid(True, alpha=.25)
        axes[1].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(output / "structure.png", dpi=160)
        plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default="results/benchmark.csv")
    p.add_argument("--output", default="results/plots")
    a = p.parse_args()
    plot_results(a.input, a.output)
