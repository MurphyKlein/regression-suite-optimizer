"""Exact weighted set cover by enumeration and branch and bound."""
from itertools import combinations
from fractions import Fraction
from models import prepare, result
from algorithms.greedy import greedy
from algorithms.redundancy import redundancy


def brute_force(tests, changed_functions):
    tests, target, impossible = prepare(tests, changed_functions)
    costs = {t.name: Fraction(t.cost) for t in tests}
    best, best_cost = list(tests), sum(costs.values())
    for k in range(len(tests) + 1):
        for subset in combinations(tests, k):
            covered = set().union(*(t.covers for t in subset))
            cost = sum(costs[t.name] for t in subset)
            if covered >= target and cost < best_cost:
                best, best_cost = list(subset), cost
    return result(best, impossible)


def branch_and_bound(tests, changed_functions):
    tests, target, impossible = prepare(tests, changed_functions)
    # Exact arithmetic prevents rounding from invalidating a pruning decision.
    costs = {t.name: Fraction(t.cost) for t in tests}
    by_name = {t.name: t for t in tests}
    candidates = [greedy(tests, target), redundancy(tests, target, 'absolute'),
                  redundancy(tests, target, 'ratio')]
    initial = min(candidates, key=lambda r: sum(costs[n] for n in r.selected_tests))
    best = [by_name[n] for n in initial.selected_tests]
    best_cost = sum(costs[t.name] for t in best)
    # Fixed order makes the suffix coverage independent of the search path.
    tests.sort(key=lambda t: t.cost / len(t.covers))
    n = len(tests)
    suffix = [set() for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] | tests[i].covers
    # Explicit stack avoids Python's recursion depth limit.
    stack = [(0, target, 0, ())]
    while stack:
        i, remaining, cost, selected = stack.pop()
        if cost >= best_cost:
            continue
        if not remaining:
            best, best_cost = list(selected), cost
            continue
        if i == n or not remaining <= suffix[i]:
            continue
        t = tests[i]
        stack.append((i + 1, remaining, cost, selected))
        if remaining & t.covers:
            stack.append((i + 1, remaining - t.covers,
                          cost + costs[t.name], selected + (t,)))
    return result(best, impossible)
