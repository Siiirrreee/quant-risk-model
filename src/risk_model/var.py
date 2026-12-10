"""Value at Risk and Expected Shortfall.

Convention: VaR and ES are reported as **positive losses** (a 1-day 99% VaR of 0.025 means
"on 99% of days the loss should not exceed 2.5%"). ``alpha`` is the confidence level.

Methods
-------
* Historical simulation - the empirical quantile of past returns. No distribution assumed.
* Parametric normal - mean and volatility only. Fast, but ignores fat tails.
* Student-t - fat tails through the degrees of freedom, fitted by maximum likelihood.
* Cornish-Fisher - adjusts the normal quantile for the sample's skewness and kurtosis.
* Monte Carlo - simulates correlated asset returns from a multivariate Student-t and
  revalues the portfolio.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def historical(r: np.ndarray | pd.Series, alpha: float = 0.99) -> tuple[float, float]:
    x = np.sort(np.asarray(r, dtype=float))
    x = x[~np.isnan(x)]
    var = -np.quantile(x, 1 - alpha)
    tail = x[x <= -var]
    es = -tail.mean() if len(tail) else var
    return float(var), float(es)


def normal(mu: float, sigma: float, alpha: float = 0.99) -> tuple[float, float]:
    z = stats.norm.ppf(1 - alpha)
    var = -(mu + sigma * z)
    es = -(mu - sigma * stats.norm.pdf(z) / (1 - alpha))
    return float(var), float(es)


def student_t(mu: float, sigma: float, nu: float, alpha: float = 0.99) -> tuple[float, float]:
    """VaR/ES for a Student-t scaled so that its standard deviation equals ``sigma``."""
    scale = sigma * np.sqrt((nu - 2) / nu)
    q = stats.t.ppf(1 - alpha, nu)
    var = -(mu + scale * q)
    es_std = stats.t.pdf(q, nu) / (1 - alpha) * (nu + q**2) / (nu - 1)
    es = -(mu - scale * es_std)
    return float(var), float(es)


def fit_t_dof(r: np.ndarray) -> float:
    nu, _, _ = stats.t.fit(np.asarray(r, dtype=float))
    return float(np.clip(nu, 2.5, 100))


def cornish_fisher(r: np.ndarray | pd.Series, alpha: float = 0.99) -> float:
    x = np.asarray(r, dtype=float)
    mu, sigma = x.mean(), x.std(ddof=1)
    s, k = stats.skew(x), stats.kurtosis(x)  # excess kurtosis
    z = stats.norm.ppf(1 - alpha)
    zcf = z + (z**2 - 1) * s / 6 + (z**3 - 3 * z) * k / 24 - (2 * z**3 - 5 * z) * s**2 / 36
    return float(-(mu + sigma * zcf))


def summary_table(r: pd.Series, alphas=(0.95, 0.99)) -> pd.DataFrame:
    """Full-sample 1-day VaR/ES by method."""
    x = r.dropna().to_numpy()
    mu, sigma = x.mean(), x.std(ddof=1)
    nu = fit_t_dof(x)
    rows = {}
    for a in alphas:
        h = historical(x, a)
        n = normal(mu, sigma, a)
        t = student_t(mu, sigma, nu, a)
        rows[f"{a:.0%}"] = {
            "Historical VaR": h[0], "Historical ES": h[1],
            "Normal VaR": n[0], "Normal ES": n[1],
            "Student-t VaR": t[0], "Student-t ES": t[1],
            "Cornish-Fisher VaR": cornish_fisher(x, a),
        }
    out = pd.DataFrame(rows).T
    out.attrs["t_dof"] = nu
    return out


# --------------------------------------------------------------------------- portfolio
def monte_carlo_portfolio(asset_rets: pd.DataFrame, weights: pd.Series, alpha: float = 0.99,
                          n_sims: int = 200_000, nu: float | None = None, horizon: int = 1,
                          seed: int = 42) -> dict:
    """Simulate correlated asset returns from a multivariate Student-t, revalue the portfolio.

    The covariance is the sample covariance; the common degrees of freedom are fitted to the
    portfolio's own returns unless given. Multi-day horizons compound simulated daily returns.
    """
    rng = np.random.default_rng(seed)
    w = weights.reindex(asset_rets.columns).fillna(0.0).to_numpy()
    mu = asset_rets.mean().to_numpy()
    cov = asset_rets.cov().to_numpy()
    if nu is None:
        nu = fit_t_dof(asset_rets.to_numpy() @ w)
    chol = np.linalg.cholesky(cov * (nu - 2) / nu)
    growth = np.ones(n_sims)
    for _ in range(horizon):
        z = rng.standard_normal((n_sims, len(w))) @ chol.T
        g = rng.chisquare(nu, size=(n_sims, 1)) / nu
        sims = mu + z / np.sqrt(g)
        growth *= 1 + sims @ w
    pnl = growth - 1
    var, es = historical(pnl, alpha)
    return {"VaR": var, "ES": es, "nu": nu, "pnl": pnl}


def component_var(asset_rets: pd.DataFrame, weights: pd.Series, alpha: float = 0.99) -> pd.DataFrame:
    """Euler decomposition of parametric VaR, plus each asset's share of historical ES.

    Component VaR_i = w_i * (Sigma w)_i / sigma_p * z. The components add up to total VaR,
    so the table answers "where is the risk coming from?" rather than "where is the money?".
    """
    w = weights.reindex(asset_rets.columns).fillna(0.0)
    cov = asset_rets.cov()
    sigma_p = float(np.sqrt(w @ cov @ w))
    z = -stats.norm.ppf(1 - alpha)
    marginal = (cov @ w) / sigma_p * z
    comp = w * marginal
    port = asset_rets @ w
    cutoff = np.quantile(port, 1 - alpha)
    tail = asset_rets[port <= cutoff]
    es_contrib = -(tail.mul(w, axis=1)).mean()
    out = pd.DataFrame({
        "Weight": w,
        "Volatility (ann.)": asset_rets.std() * np.sqrt(252),
        "Marginal VaR": marginal,
        "Component VaR": comp,
        "Share of VaR": comp / comp.sum(),
        "Share of ES": es_contrib / es_contrib.sum(),
    })
    return out.sort_values("Share of VaR", ascending=False)
