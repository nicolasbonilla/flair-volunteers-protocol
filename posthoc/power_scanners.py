"""What 20 people on four scanners can show (posthoc/SCANNER_PLAN.md, section Size). Simulation only; no image is used.

Each person has a level of their own (normal on the logit scale, SD 1.5 or 3) and each scanner a shift that gives it the stated proportion.
Prints the share of 1,500 simulated studies with P < .05 in the exchange test of scanners.py, and how many of the 20 people changed.
"""
import numpy as np
from scipy.optimize import brentq

from scanners import exact_interval

rng = np.random.default_rng(20261223)
points, weights = np.polynomial.hermite_e.hermegauss(40)
weights = weights / weights.sum()
NULL = {}


def shift(proportion, sd):
    return brentq(lambda a: (weights / (1 + np.exp(-(a + sd * points)))).sum() - proportion, -30, 30)


def p_value(x, exchanges=4000):
    """The exchange test; its distribution depends only on how many maps with the pattern each person has, so it is kept."""
    totals = tuple(sorted(int(t) for t in x.sum(1) if 0 < t < x.shape[1]))
    if not totals:
        return 1.0
    if totals not in NULL:
        columns = np.zeros((exchanges, x.shape[1]), int)
        for t in totals:
            columns += np.argsort(rng.random(columns.shape), 1) < t
        NULL[totals] = (columns ** 2).sum(1)
    informative = x[(x.sum(1) > 0) & (x.sum(1) < x.shape[1])]
    return (1 + (NULL[totals] >= (informative.sum(0) ** 2).sum()).sum()) / (1 + exchanges)


if __name__ == "__main__":
    print("proportion on each scanner | SD between people | P < .05 | people whose decision changed, of 20")
    for proportions in ((.3, .3, .3, .3), (.27, .27, .49, .49), (.05, .05, .5, .5), (.3, .3, .6, .6), (.27, .27, .89, .89)):
        for sd in (1.5, 3.0):
            a, found, changed = np.array([shift(p, sd) for p in proportions]), [], []
            for _ in range(1500):
                x = (rng.random((20, 4)) < 1 / (1 + np.exp(-(a + sd * rng.normal(size=(20, 1)))))).astype(int)
                found.append(p_value(x) < .05)
                changed.append(((x.sum(1) > 0) & (x.sum(1) < 4)).sum())
            print(proportions, "|", sd, "|", f"{100 * np.mean(found):.0f}%", "|", round(np.mean(changed), 1))
    print("10 of 20:", [round(100 * v, 1) for v in exact_interval(10, 20)])
