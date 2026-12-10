"""Market data: load cached daily prices and turn them into returns.

Two datasets, both dividend- and split-adjusted daily closes:

* ``spy_sectors.csv`` - SPY from 1999. Long enough to include the dot-com bust, 2008,
  COVID and 2022, so it is used for the VaR backtest across crises.
* ``multi_asset.csv`` - the 10-asset universe from Project 3 (stocks, ETFs, bonds, gold,
  REITs) from 2018. Used for portfolio risk: component VaR and stress tests.

The files are the same price caches used by Projects 3 and 4, so every project in the
portfolio works on identical data.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
TRADING_DAYS = 252

RAW = "https://raw.githubusercontent.com/Siiirrreee"
SOURCES = {
    "spy_sectors.csv": f"{RAW}/algorithmic-trading-strategy/main/data/prices.csv",
    "tbill.csv": f"{RAW}/algorithmic-trading-strategy/main/data/tbill.csv",
    "multi_asset.csv": f"{RAW}/portfolio-optimization-engine/main/data/prices.csv",
}


def ensure_data(filename: str) -> Path:
    """Return the local CSV path, downloading it from the source repo on first use.

    The price files are cached from Projects 3 and 4 so this repo stays small and the
    data matches those projects exactly.
    """
    path = DATA_DIR / filename
    if not path.exists():
        import urllib.request
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {filename} ...")
        urllib.request.urlretrieve(SOURCES[filename], path)
    return path


MULTI_ASSETS = ["AAPL", "MSFT", "JPM", "XOM", "JNJ", "SPY", "QQQ", "TLT", "GLD", "VNQ"]
ASSET_CLASS = {
    "AAPL": "US equity", "MSFT": "US equity", "JPM": "US equity", "XOM": "US equity",
    "JNJ": "US equity", "SPY": "US equity", "QQQ": "US equity",
    "TLT": "Treasuries", "GLD": "Gold", "VNQ": "Real estate",
}


def load_prices(name: str) -> pd.DataFrame:
    df = pd.read_csv(ensure_data(f"{name}.csv"), index_col=0, parse_dates=True).sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df.astype(float)


def log_returns(prices: pd.Series | pd.DataFrame):
    return np.log(prices).diff().dropna(how="all")


def simple_returns(prices: pd.Series | pd.DataFrame):
    return prices.pct_change(fill_method=None).dropna(how="all")


def spy_returns() -> pd.Series:
    """Daily simple returns of SPY, 1999 onward."""
    return simple_returns(load_prices("spy_sectors")["SPY"]).dropna().rename("SPY")


def multi_asset_returns() -> pd.DataFrame:
    return simple_returns(load_prices("multi_asset")[MULTI_ASSETS]).dropna()


def portfolio_returns(asset_rets: pd.DataFrame, weights: pd.Series, rebalance: str = "QE") -> pd.Series:
    """Daily returns of a portfolio rebalanced to ``weights`` at each period end.

    Between rebalances the weights drift with prices, which is how a real portfolio behaves.
    """
    w_target = weights.reindex(asset_rets.columns).fillna(0.0).to_numpy()
    periods = asset_rets.index.to_period(rebalance[0]) if rebalance else None
    w = w_target.copy()
    out = np.empty(len(asset_rets))
    prev = None
    for i, (dt, r) in enumerate(zip(asset_rets.index, asset_rets.to_numpy())):
        if periods is not None and prev is not None and periods[i] != prev:
            w = w_target.copy()
        prev = periods[i] if periods is not None else None
        out[i] = float(w @ r)
        w = w * (1 + r)
        w = w / w.sum()
    return pd.Series(out, index=asset_rets.index, name="Portfolio")


def synthetic_returns(n: int = 3000, seed: int = 7) -> pd.Series:
    """GARCH-like simulated returns with volatility clustering (offline smoke tests)."""
    rng = np.random.default_rng(seed)
    omega, alpha, beta = 2e-6, 0.09, 0.89
    s2 = omega / (1 - alpha - beta)
    out = np.empty(n)
    for i in range(n):
        z = rng.standard_t(5) / np.sqrt(5 / 3)
        out[i] = np.sqrt(s2) * z + 0.0003
        s2 = omega + alpha * (out[i] - 0.0003) ** 2 + beta * s2
    idx = pd.bdate_range("2010-01-01", periods=n)
    return pd.Series(out, index=idx, name="SYN")
