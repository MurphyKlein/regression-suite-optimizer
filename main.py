"""Command-line interface for the regression suite optimizer."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path
from models import TestCase
from algorithms import greedy, redundancy, brute_force, branch_and_bound

ALGORITHMS = {
    "greedy": greedy,
    "absolute": lambda t, f: redundancy(t, f, "absolute"),
    "ratio": lambda t, f: redundancy(t, f, "ratio"),
    "brute-force": brute_force,
    "branch-and-bound": branch_and_bound,
}


def load_instance(path):
    data = json.loads(Path(path).read_text())
    return [TestCase(t["name"], t["covers"], t["cost"]) for t in data["tests"]], set(data["changed_functions"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON problem instance")
    parser.add_argument("--algorithm", choices=[*ALGORITHMS, "all"], default="greedy")
    parser.add_argument("--allow-expensive", action="store_true",
                        help="Allow exact search on more than 22 tests")
    args = parser.parse_args()
    try:
        tests, changed = load_instance(args.input)
        names = list(ALGORITHMS) if args.algorithm == "all" else [args.algorithm]
        if len(tests) > 22 and not args.allow_expensive and any(
                n in ("brute-force", "branch-and-bound") for n in names):
            parser.error("Exact search can be exponential; use --allow-expensive to proceed")
        output = {}
        for name in names:
            record = asdict(ALGORITHMS[name](tests, changed))
            record["uncovered_functions"] = sorted(record["uncovered_functions"])
            output[name] = record
        print(json.dumps(output, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
