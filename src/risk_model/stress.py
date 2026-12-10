"""Stress tests: historical replays and hypothetical shocks.

Historical scenarios replay what actually happened between two dates. Hypothetical scenarios
apply instantaneous shocks by asset class, the way a risk committee asks "what if?".
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HISTORICAL = {
    "Dot-com bust (2000-03 to 2002-10)": ("2000-03-24", "2002-10-09"),
    "Global financial crisis (2007-10 to 2009-03)": ("2007-10-09", "2009-03-09"),
    "Flash crash / US downgrade (2011-07 to 2011-10)": ("2011-07-22", "2011-10-03"),
    "Q4 2018 selloff (2018-09 to 2018-12)": ("2018-09-20", "2018-12-24"),
    "COVID crash (2020-02 to 2020-03)": ("2020-02-19", "2020-03-23"),
    "2022 rate shock (2022-01 to 2022-10)": ("2022-01-03", "2022-10-12"),
}

HYPOTHETICAL = {
    "Equities -20%": {"US equity": -0.20, "Treasuries": 0.03, "Gold": 0.02, "Real estate": -0.15},
    "Equities -35%, flight to safety": {"US equity": -0.35, "Treasuries": 0.10, "Gold": 0.08, "Real estate": -0.30},
    "Rates +200 bp": {"US equity": -0.08, "Treasuries": -0.30, "Gold": -0.05, "Real estate": -0.15},
    "Stagflation (stocks and bonds fall)": {"US equity": -0.18, "Treasuries": -0.15, "Gold": 0.10, "Real estate": -0.20},
    "Tech-led selloff": {"US equity": -0.12, "Treasuries": 0.04, "Gold": 0.02, "Real estate": -0.05},
}
# Tech-heavy names fall harder in the tech scenario.
TECH_OVERRIDE = {"Tech-led selloff": {"AAPL": -0.30, "MSFT": -0.30, "QQQ": -0.25}}


def replay(prices: pd.Series | pd.DataFrame, start: str, end: str) -> dict:
    """Peak-to-trough path stats for a price series (or a portfolio value series) between dates."""
    p = prices.loc[start:end]
    if len(p) < 2:
        return {"Return": np.nan, "Max drawdown": np.nan, "Worst day": np.nan, "Days": 0}
    r = p.pct_change().dropna()
    dd = (p / p.cummax() - 1).min()
    return {"Return": float(p.iloc[-1] / p.iloc[0] - 1), "Max drawdown": float(dd),
            "Worst day": float(r.min()), "Days": int(len(r))}


def historical_table(value: pd.Series) -> pd.DataFrame:
    rows = {}
    for name, (s, e) in HISTORICAL.items():
        if value.index[0] <= pd.Timestamp(s) and value.index[-1] >= pd.Timestamp(e):
            rows[name] = replay(value, s, e)
    return pd.DataFrame(rows).T


def hypothetical_table(weights: pd.Series, asset_class: dict[str, str]) -> pd.DataFrame:
    rows = {}
    for name, shocks in HYPOTHETICAL.items():
        per_asset = pd.Series({a: shocks[asset_class[a]] for a in weights.index})
        per_asset.update(pd.Series(TECH_OVERRIDE.get(name, {})).reindex(per_asset.index).dropna())
        contrib = weights * per_asset
        worst = contrib.idxmin()
        rows[name] = {"Portfolio P&L": float(contrib.sum()), "Largest contributor": worst,
                      "Its contribution": float(contrib[worst])}
    return pd.DataFrame(rows).T


def var_vs_stress(var_99: float, es_99: float, stress: pd.DataFrame) -> str:
    worst_day = stress["Worst day"].min()
    return (f"The worst single day across the historical scenarios was {worst_day:.1%}, "
            f"{abs(worst_day) / var_99:.1f}× the full-sample 99% VaR ({var_99:.1%}) and "
            f"{abs(worst_day) / es_99:.1f}× the 99% ES ({es_99:.1%}).")
