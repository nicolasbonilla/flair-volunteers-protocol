"""Post hoc (written 2026-12-23, after the results were known): what proportion of healthy adults should a new site expect?

The eight groups of healthy adults of the study (eTable 13; PAN is left out: it did not exclude neurologic disease) are taken as a sample of
sites. Binomial-normal random-effects model on the logit scale, maximum likelihood; 95% prediction interval for a new site with t on
k - 2 degrees of freedom (Higgins et al., J R Stat Soc A 2009;172:137-159). A DerSimonian-Laird fit is given as a check.
Usage: python site_prediction.py [out.json]     Test: python site_prediction.py --test
"""
import json, sys

import numpy as np
from scipy import optimize, stats
from scipy.special import expit, gammaln, log_expit, logit

GROUPS = ("Leipzig <50", "NIMH <50", "GRAND <50", "Bonn", "ds004712", "ds004332", "ds004958", "Cornell controls")
N = (74, 73, 25, 76, 9, 9, 7, 7)
MET = {"FLAMeS": (20, 65, 2, 37, 0, 1, 1, 3), "LST-AI": (19, 48, 4, 34, 4, 1, 1, 4), "MindGlide": (25, 70, 16, 28, 8, 5, 4, 2),
       "WMH-SynthSeg": (72, 44, 9, 74, 8, 9, 7, 4), "SAMSEG": (10, 18, 0, 8, 4, 0, 1, 2)}
Z = np.linspace(-8, 8, 1601)
LOG_WEIGHT = stats.norm.logpdf(Z) + np.log(Z[1] - Z[0])


def percent(x):
    return round(100 * float(expit(x)), 1)


def interval(mu, tau, se, k):
    half = stats.t.ppf(.975, k - 2) * np.hypot(tau, se)
    return [percent(mu - half), percent(mu + half)]


def fit(met, n):
    """Maximum likelihood; the integral over the sites' own logits is a sum over a fine grid."""
    met, n = np.asarray(met, float)[:, None], np.asarray(n, float)[:, None]
    constant = gammaln(n + 1) - gammaln(met + 1) - gammaln(n - met + 1)

    def minus_log_likelihood(q):
        eta = q[0] + np.exp(q[1]) * Z
        return -np.logaddexp.reduce(constant + met * log_expit(eta) + (n - met) * log_expit(-eta) + LOG_WEIGHT, axis=1).sum()

    q = min((optimize.minimize(minus_log_likelihood, start, method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-9})
             for start in ([-1.5, -1.0], [0.0, 0.5])), key=lambda r: r.fun).x
    h, e = 1e-2, np.eye(2)
    f = minus_log_likelihood
    curvature = np.array([[(f(q + h * (e[i] + e[j])) - f(q + h * (e[i] - e[j])) - f(q - h * (e[i] - e[j])) + f(q - h * (e[i] + e[j]))) / (4 * h * h)
                           for j in range(2)] for i in range(2)])
    mu, tau, se = float(q[0]), float(np.exp(q[1])), float(np.sqrt(np.linalg.inv(curvature)[0, 0]))
    return {"sites": len(n), "typical_site_pct": percent(mu), "ci95": [percent(mu - 1.96 * se), percent(mu + 1.96 * se)], "tau_logit": round(tau, 2),
            "prediction95_new_site": interval(mu, tau, se, len(n))}


def check(met, n):
    """DerSimonian-Laird on logits with 0.5 added to each cell."""
    met, n = np.asarray(met, float) + .5, np.asarray(n, float) + 1
    y, v = logit(met / n), 1 / met + 1 / (n - met)
    w = 1 / v
    q = (w * (y - (w * y).sum() / w.sum()) ** 2).sum()
    tau2 = max(0.0, (q - len(n) + 1) / (w.sum() - (w ** 2).sum() / w.sum()))
    w = 1 / (v + tau2)
    mu, se = float((w * y).sum() / w.sum()), float(np.sqrt(1 / w.sum()))
    return {"typical_site_pct": percent(mu), "tau_logit": round(float(np.sqrt(tau2)), 2), "prediction95_new_site": interval(mu, float(np.sqrt(tau2)), se, len(n))}


def test():
    rng = np.random.default_rng(1)
    inside = 0
    for _ in range(60):                                                 # 12 simulated sites of 60 people; does the interval hold the 13th?
        own = rng.normal(-1, 1, 13)
        met = rng.binomial(60, expit(own))
        low, high = fit(met[:12], [60] * 12)["prediction95_new_site"]
        inside += low <= 100 * expit(own[12]) <= high
    same = fit([30, 29, 31, 30, 30, 28], [100] * 6)
    print("new site inside its interval:", inside, "of 60; equal sites:", same)
    assert inside >= 52 and same["tau_logit"] < 0.05 and 22 < same["prediction95_new_site"][0] < same["prediction95_new_site"][1] < 39


if __name__ == "__main__":
    if "--test" in sys.argv:
        test()
    else:
        result = {t: {**fit(m, N), "check": check(m, N)} for t, m in MET.items()}
        drop = lambda *names: [i for i, g in enumerate(GROUPS) if g not in names]
        for label, keep in (("without GRAND", drop("GRAND <50")), ("without GRAND and ds004712", drop("GRAND <50", "ds004712"))):
            result[f"FLAMeS, {label}"] = fit([MET["FLAMeS"][i] for i in keep], [N[i] for i in keep])
        text = json.dumps({"groups": dict(zip(GROUPS, N)), "met": MET, "result": result}, indent=1)
        print(text[text.index('"result"'):]) if len(sys.argv) < 2 else open(sys.argv[1], "w", encoding="utf-8").write(text)
