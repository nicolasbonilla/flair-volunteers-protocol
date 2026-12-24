"""How many healthy volunteers does a site need to check its own scanner and program? (written 2026-12-23, a calculation, not a result)

The study's rule for the healthy adults was that the upper limit of the exact two-sided 95% interval had to be below 12%.
For 0, 1, 2 ... volunteers placed in the pattern this gives the smallest group that still meets the rule; the smallest number that
settles the opposite answer (lower limit above 12%) at each group size; and the chance that a site passes, or shows the problem, for several
true percentages.
Usage: python volunteers.py [out.json]     Test: python volunteers.py --test
"""
import json, sys

from scipy import stats

MARGIN = .12


def limits(k, n, level=.95):
    a = (1 - level) / 2
    return (0. if k == 0 else float(stats.beta.ppf(a, k, n - k + 1))), (1. if k == n else float(stats.beta.ppf(1 - a, k + 1, n - k)))


def smallest_group(k):
    n = k + 1
    while limits(k, n)[1] >= MARGIN:
        n += 1
    return n


def allowed(n):
    """The most positives a group of n can have and still meet the rule (-1: none)."""
    k = -1
    while limits(k + 1, n)[1] < MARGIN:
        k += 1
    return k


def settles_against(n):
    """The fewest positives of n that put the lower limit above the margin (None: not reachable)."""
    return next((k for k in range(1, n + 1) if limits(k, n)[0] > MARGIN), None)


def chance_of_passing(n, p):
    return float(stats.binom.cdf(allowed(n), n, p)) if allowed(n) >= 0 else 0.


def chance_of_showing(n, p):
    """The chance that the lower limit is above the margin: that n volunteers show a problem that is there."""
    k = settles_against(n)
    return float(stats.binom.sf(k - 1, n, p)) if k else 0.


def group_that_shows(p, chance=.8):
    """The smallest group from which on every larger group (up to 400) shows the problem with at least this chance (the chance saw-tooths)."""
    n = 400
    while n > 1 and chance_of_showing(n - 1, p) >= chance:
        n -= 1
    return n


def main():
    return {"margin": MARGIN,
            "smallest_group_that_meets_the_rule": {k: smallest_group(k) for k in range(5)},
            "fewest_positives_that_settle_the_opposite": {n: settles_against(n) for n in (5, 10, 15, 20, 29, 30, 50)},
            "chance_of_passing": {n: {f"{100 * p:g}%": round(chance_of_passing(n, p), 3) for p in (.01, .02, .05, .12, .27, .578)} for n in (29, 43, 56, 80, 100, 150)},
            "chance_of_showing": {n: {f"{100 * p:g}%": round(chance_of_showing(n, p), 3) for p in (.12, .27, .487, .578, .89)} for n in (5, 10, 15, 20, 30, 50, 80)},
            "group_that_shows_the_problem_in_80_of_100_attempts": {f"{100 * p:g}%": group_that_shows(p) for p in (.27, .487, .578, .89)}}


def test():
    assert [round(x, 4) for x in limits(4, 82)] == [.0134, .1202]                      # the interval behind the margin (4 of 82)
    assert limits(0, 29)[1] < MARGIN <= limits(0, 28)[1]
    for n in range(1, 120):                                                            # by definition of the interval, never more than 2.5% pass at the margin
        assert chance_of_passing(n, MARGIN) <= .025 + 1e-12
        k = settles_against(n)
        if k: assert stats.binom.sf(k - 1, n, MARGIN) <= .025 + 1e-12 and (k == 1 or stats.binom.sf(k - 2, n, MARGIN) > .025)
        assert allowed(n) < (k or n + 1)
        assert chance_of_showing(n, MARGIN) <= .025 + 1e-12 and chance_of_showing(n, .27) <= chance_of_showing(n, .578) + 1e-12
    n = group_that_shows(.27)
    assert chance_of_showing(n, .27) >= .8 > chance_of_showing(n - 1, .27)
    print("ok")


if __name__ == "__main__":
    if "--test" in sys.argv: test()
    else:
        r = main(); print(json.dumps(r, indent=1))
        if len(sys.argv) > 1: open(sys.argv[1], "w", encoding="utf-8", newline="\n").write(json.dumps(r, indent=1))
