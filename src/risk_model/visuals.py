"""Charts. One consistent, quiet style across the project."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, ORANGE, RED, GREEN, PURPLE = "#2563eb", "#ea580c", "#dc2626", "#16a34a", "#7c3aed"
MODEL_COLORS = {"Historical": ORANGE, "Normal": MUTED, "EWMA": PURPLE, "GJR-GARCH-t": GREEN, "Filtered HS": BLUE}

plt.rcParams.update({
    "figure.dpi": 130, "savefig.dpi": 60, "svg.fonttype": "none", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 12, "legend.frameon": False,
})
PCT = mtick.PercentFormatter(1.0, decimals=0)


def _save(fig, path: Path):
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    _compact_svg(path)
    plt.close(fig)


def _compact_svg(path: Path):
    """Round coordinates to 0.1px and drop metadata so the SVGs stay small in git."""
    import re
    s = path.read_text()
    s = re.sub(r"(\d+\.\d)\d+", r"\1", s)
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    path.write_text(re.sub(r"\n\s+", "\n", s))


def var_backtest(fc: pd.DataFrame, path: Path, models=("Historical", "Filtered HS"), zoom=("2019-10-01", "2020-12-31")):
    ret = fc[("Realized", "Return")]
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.5), gridspec_kw={"height_ratios": [1.3, 1]})
    for ax, sl in ((axes[0], slice(None)), (axes[1], slice(*zoom))):
        r = ret.loc[sl]
        ax.bar(r.index, r, width=1.0, color="#cbd5e1", label="SPY daily return", rasterized=True)
        for m in models:
            v = fc[(m, "VaR")].loc[sl]
            ax.plot(v.index, -v, color=MODEL_COLORS[m], lw=1.1, label=f"−99% VaR: {m}", rasterized=True)
            hit = r < -v
            ax.scatter(r.index[hit], r[hit], s=10 if sl == slice(None) else 22, color=MODEL_COLORS[m], zorder=3)
        ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    axes[0].set_title("99% one-day VaR vs. what happened: SPY, 2003–2026 (dots are breaches)")
    axes[1].set_title("Zoom: COVID, 2019-10 to 2020-12")
    axes[0].legend(loc="lower left", ncol=3)
    _save(fig, path)


def breaches_by_year(by_year: pd.DataFrame, alpha: float, path: Path, models=("Historical", "Normal", "Filtered HS")):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    by_year = by_year[by_year["Trading days"] >= 100]
    years = by_year.index.astype(int)
    ax.set_ylim(0, by_year[list(models)].to_numpy().max() * 1.2)
    w = 0.27
    for i, m in enumerate(models):
        ax.bar(years + (i - 1) * w, by_year[m], width=w, color=MODEL_COLORS[m], label=m)
    ax.plot(years, by_year["Trading days"] * (1 - alpha), color=INK, ls="--", lw=1, label="Expected")
    ax.set_title(f"99% VaR breaches per year: a well-calibrated model stays near the dashed line")
    ax.set_ylabel("Breaches")
    ax.legend(ncol=4, loc="upper left")
    _save(fig, path)


def garch_vol(r: pd.Series, cond_vol: pd.Series, path: Path):
    realized = r.rolling(21).std() * np.sqrt(252)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(realized.index, realized, color="#cbd5e1", lw=1, label="21-day realized volatility", rasterized=True)
    ax.plot(cond_vol.index, cond_vol * np.sqrt(252), color=BLUE, lw=1.1, label="GJR-GARCH conditional volatility", rasterized=True)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_title("SPY volatility clusters, spikes in crises and decays back: what GARCH captures")
    ax.legend(loc="upper right")
    _save(fig, path)


def tail_distribution(r: pd.Series, summary: pd.DataFrame, path: Path):
    x = r.dropna().to_numpy()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axes[0]
    ax.hist(x, bins=200, density=True, color="#cbd5e1", rasterized=True)
    g = np.linspace(x.min(), x.max(), 600)
    ax.plot(g, stats.norm.pdf(g, x.mean(), x.std()), color=ORANGE, lw=1.2, label="Normal with same mean/vol")
    ax.set_xlim(-0.06, 0.06)
    ax.xaxis.set_major_formatter(PCT)
    ax.set_title("SPY daily returns vs. a normal curve")
    ax.legend()
    ax = axes[1]
    qq = stats.probplot((x - x.mean()) / x.std(), dist="norm")
    ax.scatter(qq[0][0], qq[0][1], s=4, color=BLUE, rasterized=True)
    ax.plot([-5, 5], [-5, 5], color=ORANGE, lw=1)
    ax.set_xlim(-5, 5)
    ax.set_ylim(-14, 14)
    ax.set_title("Q-Q plot: the tails are far fatter than normal")
    ax.set_xlabel("Normal quantiles")
    ax.set_ylabel("Standardized SPY returns")
    _save(fig, path)


def component_var(cv: pd.DataFrame, path: Path):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    i = np.arange(len(cv))
    ax.bar(i - 0.2, cv["Weight"], width=0.4, color="#cbd5e1", label="Share of capital")
    ax.bar(i + 0.2, cv["Share of VaR"], width=0.4, color=BLUE, label="Share of 99% VaR")
    ax.set_xticks(i, cv.index)
    ax.yaxis.set_major_formatter(PCT)
    ax.axhline(0, color=INK, lw=0.6)
    ax.set_title("Equal-weight 10-asset portfolio: where the money is vs. where the risk is")
    ax.legend()
    _save(fig, path)


def stress_chart(hist: pd.DataFrame, hypo: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    h = hist["Max drawdown"].sort_values()
    axes[0].barh([s.split(" (")[0] for s in h.index], h, color=RED)
    axes[0].set_title("Historical replays: SPY max drawdown")
    axes[0].xaxis.set_major_formatter(PCT)
    p = hypo["Portfolio P&L"].astype(float).sort_values()
    axes[1].barh(p.index, p, color=ORANGE)
    axes[1].set_title("Hypothetical shocks: 10-asset portfolio P&L")
    axes[1].xaxis.set_major_formatter(PCT)
    _save(fig, path)


def monte_carlo(pnl: np.ndarray, var: float, es: float, horizon: int, path: Path):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.hist(pnl, bins=250, color="#cbd5e1", density=True, rasterized=True)
    ax.axvline(-var, color=ORANGE, lw=1.4, label=f"99% VaR {var:.1%}")
    ax.axvline(-es, color=RED, lw=1.4, label=f"99% ES {es:.1%}")
    ax.xaxis.set_major_formatter(PCT)
    ax.set_xlim(np.quantile(pnl, 0.0005), np.quantile(pnl, 0.9995))
    ax.set_title(f"Monte Carlo: {len(pnl):,} simulated {horizon}-day outcomes for the 10-asset portfolio (multivariate t)")
    ax.legend()
    _save(fig, path)
