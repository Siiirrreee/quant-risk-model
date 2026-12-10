"""GJR-GARCH(1,1) volatility with Student-t innovations.

    sigma2_t = omega + (alpha + gamma * 1[eps_{t-1} < 0]) * eps_{t-1}^2 + beta * sigma2_{t-1}

The gamma term lets bad news raise volatility more than good news of the same size
(the leverage effect). Parameters are estimated with the ``arch`` package on returns in
percent, then the variance recursion is run in plain NumPy so that a rolling backtest can
re-estimate monthly and filter daily without refitting every day.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class GarchParams:
    mu: float      # daily mean, decimal
    omega: float   # decimal^2
    alpha: float
    gamma: float
    beta: float
    nu: float      # Student-t degrees of freedom

    @property
    def persistence(self) -> float:
        return self.alpha + 0.5 * self.gamma + self.beta

    @property
    def long_run_vol(self) -> float:
        p = self.persistence
        return float(np.sqrt(self.omega / (1 - p) * 252)) if p < 1 else float("nan")

    @property
    def half_life(self) -> float:
        p = self.persistence
        return float(np.log(0.5) / np.log(p)) if 0 < p < 1 else float("nan")


def fit(r: pd.Series | np.ndarray) -> GarchParams:
    from arch import arch_model

    x = np.asarray(r, dtype=float) * 100
    am = arch_model(x, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t", rescale=False)
    res = am.fit(disp="off", show_warning=False)
    p = res.params
    return GarchParams(
        mu=float(p["mu"]) / 100, omega=float(p["omega"]) / 1e4, alpha=float(p["alpha[1]"]),
        gamma=float(p["gamma[1]"]), beta=float(p["beta[1]"]), nu=float(p["nu"]),
    )


def filter_variance(r: np.ndarray, prm: GarchParams, s2_0: float | None = None) -> np.ndarray:
    """One-step-ahead conditional variances: element t is the forecast for day t made at t-1.

    The output has len(r) + 1 entries; the last is the forecast for the day after the sample.
    """
    r = np.asarray(r, dtype=float)
    eps = r - prm.mu
    s2 = np.empty(len(r) + 1)
    s2[0] = s2_0 if s2_0 is not None else np.var(r)
    for t in range(len(r)):
        lev = prm.gamma if eps[t] < 0 else 0.0
        s2[t + 1] = prm.omega + (prm.alpha + lev) * eps[t] ** 2 + prm.beta * s2[t]
    return s2


def conditional_vol(r: pd.Series, prm: GarchParams) -> pd.Series:
    """In-sample one-day-ahead volatility (daily, decimal) aligned to the day it applies to."""
    s2 = filter_variance(r.to_numpy(), prm)[:-1]
    return pd.Series(np.sqrt(s2), index=r.index, name="GARCH vol")


def forecast_term(prm: GarchParams, s2_next: float, horizon: int = 21) -> np.ndarray:
    """Expected daily variance h days ahead (mean-reverting to the long-run level)."""
    p = prm.persistence
    lr = prm.omega / (1 - p)
    h = np.arange(horizon)
    return lr + (s2_next - lr) * p**h
