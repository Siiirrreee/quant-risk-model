"""Rolling VaR/ES forecasts and the statistical tests regulators and risk teams use to judge them.

Every forecast for day t uses data up to day t-1 only. Five models are compared:

* Historical simulation - empirical quantile of the trailing ``window`` days.
* Normal - trailing mean and standard deviation.
* EWMA (RiskMetrics) - exponentially weighted volatility, lambda = 0.94, zero mean.
* GJR-GARCH-t - re-estimated every ``refit`` days on the trailing ``garch_window`` days,
  variance filtered daily, Student-t quantile.
* Filtered historical simulation (FHS) - GARCH volatility today times the empirical
  quantile of past standardized residuals: GARCH dynamics without assuming a distribution.

Tests
-----
* Kupiec POF - is the breach rate equal to 1 - alpha?
* Christoffersen independence - do breaches cluster (a breach today making one tomorrow
  more likely)? A good model's breaches arrive independently.
* Conditional coverage - both at once.
* Basel traffic light - the zone for the most recent 250 days at 99%.
* Acerbi-Szekely Z2 - an ES backtest. Zero is ideal; negative means the model
  underestimated the size of tail losses.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy import stats

from . import garch as G
from . import var as V

MODELS = ["Historical", "Normal", "EWMA", "GJR-GARCH-t", "Filtered HS"]


def rolling_forecasts(r: pd.Series, alpha: float = 0.99, window: int = 500, garch_window: int = 1000,
                      refit: int = 21, lam: float = 0.94) -> pd.DataFrame:
    """Return a frame of VaR and ES forecasts (positive losses) for each model, plus the realized return."""
    x = r.to_numpy(dtype=float)
    n = len(x)
    start = max(window, garch_window)
    idx = r.index[start:]
    out = {}

    # Historical and normal: trailing windows ending at t-1.
    win = sliding_window_view(x[:-1], window)[start - window:]          # rows align with t = start..n-1
    q = np.quantile(win, 1 - alpha, axis=1)
    hvar = -q
    hes = -np.array([row[row <= qq].mean() for row, qq in zip(win, q)])
    mu, sd = win.mean(axis=1), win.std(axis=1, ddof=1)
    z = stats.norm.ppf(1 - alpha)
    out["Historical"] = (hvar, hes)
    out["Normal"] = (-(mu + sd * z), -(mu - sd * stats.norm.pdf(z) / (1 - alpha)))

    # EWMA variance, seeded with the first window's variance.
    s2 = np.empty(n)
    s2[0] = np.var(x[:window])
    for t in range(1, n):
        s2[t] = lam * s2[t - 1] + (1 - lam) * x[t - 1] ** 2
    es_std = stats.norm.pdf(z) / (1 - alpha)
    ew = np.sqrt(s2[start:])
    out["EWMA"] = (-z * ew, es_std * ew)

    # GJR-GARCH-t and FHS: refit every `refit` days, filter daily.
    gvar, ges, fvar, fes = (np.empty(n - start) for _ in range(4))
    t = start
    while t < n:
        hist = x[t - garch_window:t]
        prm = G.fit(hist)
        block_end = min(t + refit, n)
        # variances for days t-garch_window .. block_end-1, each made one day earlier
        s2f = G.filter_variance(x[t - garch_window:block_end - 1], prm)
        resid = (hist - prm.mu) / np.sqrt(s2f[:garch_window])
        tail_q = np.quantile(resid, 1 - alpha)
        tail_es = resid[resid <= tail_q].mean()
        for d in range(t, block_end):
            sig = np.sqrt(s2f[d - (t - garch_window)])
            j = d - start
            gvar[j], ges[j] = V.student_t(prm.mu, sig, prm.nu, alpha)
            fvar[j], fes[j] = -(prm.mu + sig * tail_q), -(prm.mu + sig * tail_es)
        t = block_end
    out["GJR-GARCH-t"] = (gvar, ges)
    out["Filtered HS"] = (fvar, fes)

    cols = {}
    for m, (v, e) in out.items():
        cols[(m, "VaR")] = v
        cols[(m, "ES")] = e
    df = pd.DataFrame(cols, index=idx)
    df[("Realized", "Return")] = x[start:]
    return df


# --------------------------------------------------------------------------- tests
def kupiec(hits: np.ndarray, alpha: float) -> tuple[float, float]:
    n, k = len(hits), int(hits.sum())
    p = 1 - alpha
    ph = k / n
    if k in (0, n):
        lr = -2 * (n * np.log(1 - p)) if k == 0 else -2 * (n * np.log(p))
    else:
        lr = -2 * ((n - k) * np.log(1 - p) + k * np.log(p) - (n - k) * np.log(1 - ph) - k * np.log(ph))
    return float(lr), float(1 - stats.chi2.cdf(lr, 1))


def christoffersen(hits: np.ndarray) -> tuple[float, float]:
    h = hits.astype(int)
    a, b = h[:-1], h[1:]
    n00 = int(((a == 0) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum())
    n10 = int(((a == 1) & (b == 0)).sum()); n11 = int(((a == 1) & (b == 1)).sum())
    pi0 = n01 / max(n00 + n01, 1)
    pi1 = n11 / max(n10 + n11, 1)
    pi = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)

    def ll(k, n, p):
        return 0.0 if p in (0, 1) and (k == 0 or k == n) else k * np.log(p) + (n - k) * np.log(1 - p)

    lr = -2 * (ll(n01 + n11, n00 + n01 + n10 + n11, pi) - ll(n01, n00 + n01, pi0) - ll(n11, n10 + n11, pi1))
    lr = max(float(lr), 0.0)
    return lr, float(1 - stats.chi2.cdf(lr, 1))


def traffic_light(hits_last_250: np.ndarray) -> str:
    """Basel zones for 250 days at 99%: green 0-4 breaches, yellow 5-9, red 10+."""
    k = int(hits_last_250.sum())
    return "Green" if k <= 4 else ("Yellow" if k <= 9 else "Red")


def acerbi_z2(ret: np.ndarray, var: np.ndarray, es: np.ndarray, alpha: float) -> float:
    hits = ret < -var
    return float(np.sum(ret * hits / es) / (len(ret) * (1 - alpha)) + 1)


def evaluate(fc: pd.DataFrame, alpha: float) -> pd.DataFrame:
    ret = fc[("Realized", "Return")].to_numpy()
    rows = {}
    for m in MODELS:
        v = fc[(m, "VaR")].to_numpy()
        e = fc[(m, "ES")].to_numpy()
        hits = ret < -v
        lr_pof, p_pof = kupiec(hits, alpha)
        lr_ind, p_ind = christoffersen(hits)
        lr_cc = lr_pof + lr_ind
        tail = -ret[hits]
        rows[m] = {
            "Breaches": int(hits.sum()),
            "Expected": (1 - alpha) * len(ret),
            "Breach rate": hits.mean(),
            "Kupiec p": p_pof,
            "Independence p": p_ind,
            "Cond. coverage p": float(1 - stats.chi2.cdf(lr_cc, 2)),
            "Avg loss on breach": tail.mean() if len(tail) else np.nan,
            "Avg predicted ES": e[hits].mean() if hits.any() else np.nan,
            "Z2 (ES test)": acerbi_z2(ret, v, e, alpha),
            "Avg VaR": v.mean(),
            "Traffic light (last 250d)": traffic_light(hits[-250:]) if alpha >= 0.99 else "–",
        }
    return pd.DataFrame(rows).T


def breaches_by_year(fc: pd.DataFrame) -> pd.DataFrame:
    ret = fc[("Realized", "Return")]
    out = {m: (ret < -fc[(m, "VaR")]).groupby(ret.index.year).sum() for m in MODELS}
    df = pd.DataFrame(out)
    df["Trading days"] = ret.groupby(ret.index.year).size()
    return df
