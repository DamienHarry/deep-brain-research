"""Check all shapes of two DOI sets up to 12 keys using binomial coefficients."""
from itertools import product
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research import loss_counts


def grouped(only_a, only_b, common, minimum):
    """Count by numbers drawn from three pools, without listing subsets."""
    sizes = (only_a, only_b, common)
    result = [[0] * 4 for _ in range(sum(sizes) + 1)]
    for a, b, c in product(*(range(n + 1) for n in sizes)):
        lost = a + b + c
        ways = comb(only_a, a) * comb(only_b, b) * comb(common, c)
        below_a = only_a - a + common - c < minimum
        below_b = only_b - b + common - c < minimum
        result[lost][int(below_a) + 2 * int(below_b)] += ways
    return result


def check(limit=12):
    cases = subsets = 0
    if not 0 <= limit <= 12:
        raise ValueError("Use a limit from 0 through 12")
    for n in range(limit + 1):
        keys = list(range(n))
        for only_a in range(n + 1):
            for only_b in range(n - only_a + 1):
                common = n - only_a - only_b
                left, right = set(keys[:n - only_b]), set(keys[only_a:])
                for minimum in range(1, 13):
                    rows, first = loss_counts(left, right, keys, minimum)
                    expected = grouped(only_a, only_b, common, minimum)
                    assert len(rows) == n + 1
                    for i, row in enumerate(rows):
                        assert row["removed"] == i and row["choices"] == comb(n, i)
                        actual = [row[k] for k in ("neither_below", "only_deepseek_below",
                                                    "only_kimi_below", "both_below")]
                        assert actual == expected[i], (n, only_a, only_b, minimum, i)
                    # Remove enough from each side, sharing at most the common pool.
                    a = max(0, len(left) - minimum + 1)
                    b = max(0, len(right) - minimum + 1)
                    best = max(a, b, a + b - common)
                    assert len(first) == expected[best][3]
                    assert len(set(map(frozenset, first))) == len(first)
                    for choice in first:
                        assert len(choice) == best
                        assert max(len(left - choice), len(right - choice)) < minimum
                    cases += 1
                    subsets += sum(row["choices"] for row in rows)
    return cases, subsets


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without optimization so the assertions are enabled.")
    total, selections = check()
    print(f"{total:,} shapes and thresholds agreed across {selections:,} removal choices.")
