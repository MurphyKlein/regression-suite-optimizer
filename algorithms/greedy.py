"""Weighted greedy set cover; expected O(TF) using hash sets."""
from models import prepare, result


def greedy(tests, changed_functions):
    tests, remaining, impossible = prepare(tests, changed_functions)
    coverage = [set(t.covers) for t in tests]
    selected = []
    while remaining:
        i = min((i for i, s in enumerate(coverage) if s),
                key=lambda i: (tests[i].cost / len(coverage[i]), i))
        newly = coverage[i].copy()
        selected.append(tests[i])
        remaining.difference_update(newly)
        for s in coverage:
            for f in newly:
                s.discard(f)
    return result(selected, impossible)
