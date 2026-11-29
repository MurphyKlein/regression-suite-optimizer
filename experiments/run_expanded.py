"""Run the expanded experiments without overwriting baseline results."""
import argparse
from pathlib import Path
from experiments.benchmark import run
from experiments.plot_results import plot_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-seeds", type=int, default=5)
    parser.add_argument("--quality-seeds", type=int, default=30)
    parser.add_argument("--runtime-repeats", type=int, default=3)
    parser.add_argument("--quality-repeats", type=int, default=1)
    parser.add_argument("--output", default="results/expanded")
    parser.add_argument("--only", choices=["tests", "functions", "quality_tests",
                                          "quality_functions", "exact", "structure"])
    parser.add_argument("--no-plots", action="store_true")
    parser.add_argument("--overwrite", action="store_true",
                        help="Replace previously generated expanded CSVs")
    args = parser.parse_args()
    root = Path(args.output)
    groups = ("tests", "functions", "quality_tests", "quality_functions", "exact", "structure")
    for group in groups:
        if args.only and group != args.only:
            continue
        quality = group in ("quality_tests", "quality_functions", "exact", "structure")
        seeds = args.quality_seeds if quality else args.runtime_seeds
        repeats = args.quality_repeats if quality else args.runtime_repeats
        path = root / (group + ".csv")
        if path.exists() and not args.overwrite:
            parser.error(f"{path} already exists; use --overwrite or choose another --output")
        run("expanded", repeats, seeds, path, group)
        if not args.no_plots:
            plot_results(path, root / "plots" / group)


if __name__ == "__main__":
    main()
