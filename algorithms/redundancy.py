"""Reverse deletion with either fixed priority; O(TF + T log T) expected."""
from collections import Counter
from models import prepare, result


def redundancy(tests, changed_functions, criterion='absolute'):
    if criterion not in ('absolute', 'ratio'):
        raise ValueError("criterion must be 'absolute' or 'ratio'")
    tests, _, impossible = prepare(tests, changed_functions)
    counts = Counter(f for t in tests for f in t.covers)
    ordered = sorted(tests, key=lambda t: t.cost if criterion == 'absolute'
                     else t.cost / len(t.covers), reverse=True)
    kept = []
    for t in ordered:
        if all(counts[f] >= 2 for f in t.covers):
            for f in t.covers:
                counts[f] -= 1
        else:
            kept.append(t)
    return result(kept, impossible)
