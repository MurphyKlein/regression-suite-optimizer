"""Shared inputs, validation, and results for all optimizers."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class TestCase:
    name: str
    covers: frozenset[str]
    cost: float

    def __post_init__(self):
        object.__setattr__(self, 'covers', frozenset(self.covers))
        if not isfinite(self.cost) or self.cost < 0:
            raise ValueError('Test costs must be finite and nonnegative')

@dataclass
class OptimizationResult:
    selected_tests: list[str]
    total_cost: float
    uncovered_functions: set[str]


def prepare(tests, changed_functions):
    """Restrict coverage to changed functions; report impossible functions."""
    changed = set(changed_functions)
    tests = list(tests)
    if len({t.name for t in tests}) != len(tests):
        raise ValueError('Test names must be unique')
    relevant = [TestCase(t.name, t.covers & changed, t.cost) for t in tests]
    relevant = [t for t in relevant if t.covers]
    target = set().union(*(t.covers for t in relevant))
    return relevant, target, changed - target


def result(selected, impossible):
    return OptimizationResult([t.name for t in selected],
                              sum(t.cost for t in selected), set(impossible))
