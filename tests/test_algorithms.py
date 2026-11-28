"""Deterministic unit tests and independent small-instance oracle."""
import itertools
import math
import random
import unittest
from main import ALGORITHMS
from models import TestCase
from experiments.generate_data import generate_instance
from experiments.benchmark import validate


def oracle(tests, changed):
    target = changed & set().union(*(t.covers for t in tests))
    best = math.inf
    for mask in range(1 << len(tests)):
        selected = [t for i, t in enumerate(tests) if mask & (1 << i)]
        if target <= set().union(*(t.covers for t in selected)):
            best = min(best, sum(t.cost for t in selected))
    return best


class OptimizerTests(unittest.TestCase):
    def check_all(self, tests, changed):
        optimal = oracle(tests, changed)
        before = list(tests)
        for name, fn in ALGORITHMS.items():
            with self.subTest(algorithm=name):
                answer = fn(tests, changed)
                validate(tests, changed, answer)
                self.assertGreaterEqual(answer.total_cost + 1e-9, optimal)
                if name in ("brute-force", "branch-and-bound"):
                    self.assertAlmostEqual(answer.total_cost, optimal)
                if name == "greedy":
                    n = len(changed - answer.uncovered_functions)
                    self.assertLessEqual(answer.total_cost, optimal * sum(
                        1/k for k in range(1, n+1)) + 1e-9)
        self.assertEqual(tests, before)

    def test_edge_cases(self):
        for tests, changed in [
                ([], set()), ([], {"a"}),
                ([TestCase("a", {"a"}, 2)], set()),
                ([TestCase("a", {"a", "unchanged"}, 0)], {"a", "missing"}),
                ([TestCase("a", {"a"}, 0), TestCase("b", {"a"}, 0)], {"a"}),
                ([TestCase("a", {"a"}, .1), TestCase("b", {"b"}, .2),
                  TestCase("c", {"a", "b"}, .3)], {"a", "b"})]:
            self.check_all(tests, changed)

    def test_greedy_counterexample(self):
        f = {str(i) for i in range(10)}
        tests = [TestCase("all", f, 20), TestCase("one", {"0"}, 1)]
        self.check_all(tests, f)
        self.assertEqual(ALGORITHMS["greedy"](tests, f).total_cost, 21)
        self.assertEqual(ALGORITHMS["brute-force"](tests, f).total_cost, 20)

    def test_removal_counterexamples(self):
        f = {str(i) for i in range(10)}
        tests = [TestCase("all", f, 100)] + [TestCase(i, {i}, 20) for i in sorted(f)]
        self.check_all(tests, f)
        self.assertEqual(ALGORITHMS["absolute"](tests, f).total_cost, 200)
        self.assertEqual(ALGORITHMS["ratio"](tests, f).total_cost, 100)
        tests = [TestCase("a", {"1", "2"}, 10), TestCase("b", {"2", "3"}, 8),
                 TestCase("c", {"1"}, 6)]
        self.check_all(tests, {"1", "2", "3"})
        self.assertEqual(ALGORITHMS["absolute"](tests, {"1", "2", "3"}).total_cost, 14)
        self.assertEqual(ALGORITHMS["ratio"](tests, {"1", "2", "3"}).total_cost, 18)

    def test_random_instances(self):
        rng = random.Random(5820)
        for seed in range(200):
            changed = {f"f{i}" for i in range(rng.randrange(1, 8))}
            tests = [TestCase(str(i), {f for f in sorted(changed) if rng.random() < .35},
                              rng.randrange(0, 30)/4)
                     for i in range(rng.randrange(0, 10))]
            with self.subTest(seed=seed):
                self.check_all(tests, changed)

    def test_generator(self):
        for profile in ("random", "singleton"):
            a, f = generate_instance(20, 10, .02, 42, 10, profile)
            self.assertEqual((a, f), generate_instance(20, 10, .02, 42, 10, profile))
            self.assertEqual(set().union(*(t.covers for t in a)), f)

    def test_validation(self):
        for cost in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                TestCase("bad", {"a"}, cost)
        for fn in ALGORITHMS.values():
            with self.assertRaises(ValueError):
                fn([TestCase("same", {"a"}, 1), TestCase("same", {"a"}, 2)], {"a"})


if __name__ == "__main__":
    unittest.main()
