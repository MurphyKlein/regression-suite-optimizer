"""Generate reproducible test coverage instances without external dependencies."""
import argparse
import json
import random
from pathlib import Path
from models import TestCase


def generate_instance(n_tests, n_functions, density=0.1, seed=0,
                      cost_spread=10.0, profile="random"):
    """Random coverage with guaranteed coverability, or a sparse stress case.

    Density is the probability of a test covering a function before repair.
    Costs are independently uniform on [1, cost_spread].
    Singleton profile requires n_tests >= n_functions; every test covers one
    function and every function has at least one test.
    """
    if n_tests < 1 or n_functions < 1 or not 0 <= density <= 1 or cost_spread < 1:
        raise ValueError("Positive sizes, density in [0,1], cost spread >= 1 required")
    if profile not in ("random", "singleton"):
        raise ValueError("Unknown profile")
    rng = random.Random(seed)
    functions = [f"f{i}" for i in range(n_functions)]
    if profile == "singleton":
        if n_tests < n_functions:
            raise ValueError("Singleton profile requires T >= F")
        coverage = [{functions[i % n_functions]} for i in range(n_tests)]
    else:
        coverage = [{f for f in functions if rng.random() < density}
                    for _ in range(n_tests)]
        missing = set(functions) - set().union(*coverage)
        for f in sorted(missing):
            coverage[rng.randrange(n_tests)].add(f)
    tests = [TestCase(f"test_{i}", s, rng.uniform(1, cost_spread))
             for i, s in enumerate(coverage)]
    return tests, set(functions)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tests", type=int, default=100)
    p.add_argument("--functions", type=int, default=50)
    p.add_argument("--density", type=float, default=0.1)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--cost-spread", type=float, default=10)
    p.add_argument("--profile", choices=["random", "singleton"], default="random")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    tests, changed = generate_instance(a.tests, a.functions, a.density,
                                       a.seed, a.cost_spread, a.profile)
    path = Path(a.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"changed_functions": sorted(changed),
        "tests": [{"name": t.name, "covers": sorted(t.covers), "cost": t.cost}
                  for t in tests]}, indent=2) + "\n")


if __name__ == "__main__":
    main()
