"""Run the full risk pipeline: VaR/ES, GARCH, rolling VaR backtests, portfolio risk, stress tests, charts, README.

    python main.py              # use cached data in data/
    python main.py --synthetic  # offline smoke test on simulated GARCH returns
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from risk_model import backtest as B  # noqa: E402
from risk_model import data as D  # noqa: E402
from risk_model import garch as G  # noqa: E402
from risk_model import stress as S  # noqa: E402
from risk_model import var as V  # noqa: E402
from risk_model import visuals as P  # noqa: E402

RESULTS, VISUALS = ROOT / "results", ROOT / "visuals"


def pct(x, d=1):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{d}f}%"


def pval(x):
    return "<0.001" if x < 0.001 else f"{x:.3f}"


def md(df: pd.DataFrame, **kw) -> str:
    return df.to_markdown(**kw)


def main(synthetic: bool = False) -> dict:
    RESULTS.mkdir(exist_ok=True)
    VISUALS.mkdir(exist_ok=True)
    spy = D.synthetic_returns() if synthetic else D.spy_returns()

    # ---------------------------------------------------------------- full-sample VaR/ES
    summary = V.summary_table(spy)
    summary.to_csv(RESULTS / "var_es_full_sample.csv")
    prm = G.fit(spy)
    cond_vol = G.conditional_vol(spy, prm)

    # ---------------------------------------------------------------- rolling backtests
    evals, fcs = {}, {}
    for a in (0.99, 0.95):
        fc = B.rolling_forecasts(spy, a)
        fcs[a] = fc
        ev = B.evaluate(fc, a)
        evals[a] = ev
        ev.to_csv(RESULTS / f"backtest_{int(a * 100)}.csv")
        flat = fc.copy()
        flat.columns = [" ".join(c) for c in fc.columns]
        flat.to_csv(RESULTS / f"forecasts_{int(a * 100)}.csv")
    by_year = B.breaches_by_year(fcs[0.99])
    by_year.to_csv(RESULTS / "breaches_by_year_99.csv")

    out = {"garch": {**prm.__dict__, "persistence": prm.persistence, "long_run_vol": prm.long_run_vol,
                     "half_life_days": prm.half_life},
           "t_dof": summary.attrs["t_dof"],
           "excess_kurtosis": float(spy.kurt()), "skew": float(spy.skew()),
           "backtest_start": str(fcs[0.99].index[0].date()), "backtest_end": str(fcs[0.99].index[-1].date()),
           "backtest_days": len(fcs[0.99])}

    # ---------------------------------------------------------------- portfolio risk
    if not synthetic:
        assets = D.multi_asset_returns()
        w = pd.Series(1 / len(D.MULTI_ASSETS), index=D.MULTI_ASSETS)
        port = D.portfolio_returns(assets, w)
        cv = V.component_var(assets, w, 0.99)
        cv.to_csv(RESULTS / "component_var.csv")
        mc1 = V.monte_carlo_portfolio(assets, w, 0.99, horizon=1)
        mc10 = V.monte_carlo_portfolio(assets, w, 0.99, horizon=10, n_sims=100_000)
        port_hist = V.historical(port, 0.99)
        spy_value = (1 + spy).cumprod()
        hist = S.historical_table(spy_value)
        port_value = (1 + port).cumprod()
        hist_port = S.historical_table(port_value)
        hypo = S.hypothetical_table(w, D.ASSET_CLASS)
        hist.to_csv(RESULTS / "stress_historical_spy.csv")
        hist_port.to_csv(RESULTS / "stress_historical_portfolio.csv")
        hypo.to_csv(RESULTS / "stress_hypothetical.csv")
        spy_same = spy.loc[port.index[0]:port.index[-1]]
        out["portfolio"] = {
            "start": str(port.index[0].date()), "end": str(port.index[-1].date()),
            "hist_var99": port_hist[0], "hist_es99": port_hist[1],
            "mc_var99_1d": mc1["VaR"], "mc_es99_1d": mc1["ES"], "mc_var99_10d": mc10["VaR"], "mc_es99_10d": mc10["ES"],
            "mc_nu": mc1["nu"], "vol": float(port.std() * np.sqrt(252)),
            "spy_vol_same_period": float(spy_same.std() * np.sqrt(252)),
            "spy_var99_same_period": V.historical(spy_same, 0.99)[0],
        }

    # ---------------------------------------------------------------- charts
    P.var_backtest(fcs[0.99], VISUALS / "var_backtest.svg")
    P.breaches_by_year(by_year, 0.99, VISUALS / "breaches_by_year.svg")
    P.garch_vol(spy, cond_vol, VISUALS / "garch_volatility.svg")
    P.tail_distribution(spy, summary, VISUALS / "fat_tails.svg")
    if not synthetic:
        P.component_var(cv, VISUALS / "component_var.svg")
        P.stress_chart(hist, hypo, VISUALS / "stress_tests.svg")
        P.monte_carlo(mc10["pnl"], mc10["VaR"], mc10["ES"], 10, VISUALS / "monte_carlo_10d.svg")

    with open(RESULTS / "stats.json", "w") as f:
        json.dump(out, f, indent=2, default=float)
    if not synthetic:
        write_readme(spy, summary, prm, evals, by_year, cv, hist, hist_port, hypo, out)
    return out


def write_readme(spy, summary, prm, evals, by_year, cv, hist, hist_port, hypo, out):
    e99, e95 = evals[0.99], evals[0.95]
    po = out["portfolio"]

    s = summary.copy()
    s = s.map(lambda v: pct(v, 2))

    def bt_table(ev):
        t = ev[["Breaches", "Expected", "Breach rate", "Kupiec p", "Independence p", "Cond. coverage p",
                "Avg loss on breach", "Avg predicted ES", "Z2 (ES test)"]].copy()
        t["Breaches"] = t["Breaches"].astype(int)
        t["Expected"] = t["Expected"].map(lambda v: f"{v:.0f}")
        for c in ["Breach rate", "Avg loss on breach", "Avg predicted ES"]:
            t[c] = t[c].map(lambda v: pct(v, 2))
        for c in ["Kupiec p", "Independence p", "Cond. coverage p"]:
            t[c] = t[c].map(pval)
        t["Z2 (ES test)"] = t["Z2 (ES test)"].map(lambda v: f"{v:+.2f}")
        return t

    def passes(ev):
        return [m for m in ev.index if ev.loc[m, "Cond. coverage p"] > 0.05]

    cvt = cv[["Weight", "Volatility (ann.)", "Share of VaR", "Share of ES"]].map(lambda v: pct(v, 1))
    ht = hist.copy()
    for c in ["Return", "Max drawdown", "Worst day"]:
        ht[c] = ht[c].map(lambda v: pct(v, 1))
    ht["Days"] = ht["Days"].astype(int)
    hpt = hist_port.copy()
    for c in ["Return", "Max drawdown", "Worst day"]:
        hpt[c] = hpt[c].map(lambda v: pct(v, 1))
    hpt["Days"] = hpt["Days"].astype(int)
    hy = hypo.copy()
    hy["Portfolio P&L"] = hy["Portfolio P&L"].map(lambda v: pct(float(v), 1))
    hy["Its contribution"] = hy["Its contribution"].map(lambda v: pct(float(v), 1))

    worst_years = by_year.sort_values("Historical", ascending=False).head(3)
    top_risk = cv.index[0]
    tlt = cv.loc["TLT"]
    var99_hist = summary.loc["99%", "Historical VaR"]
    var99_norm = summary.loc["99%", "Normal VaR"]
    hist_cc_ind = e99.loc["Historical", "Independence p"]

    findings = [
        f"**Normal VaR underestimates tail risk.** Over {out['backtest_days']:,} out-of-sample days "
        f"({out['backtest_start'][:4]}–{out['backtest_end'][:4]}), the normal model's 99% VaR was breached "
        f"**{int(e99.loc['Normal', 'Breaches'])} times vs. {e99.loc['Normal', 'Expected']:.0f} expected** "
        f"({e99.loc['Normal', 'Breach rate'] / 0.01:.1f}× too often). SPY's daily returns have excess kurtosis of "
        f"{out['excess_kurtosis']:.1f} (a normal distribution has 0): the tails are far fatter than a bell curve.",
        f"**Historical VaR gets the long-run count roughly right but fails in crises.** Its breaches cluster "
        f"(independence p {pval(hist_cc_ind)}): {', '.join(f'{int(y)}: {int(v)}' for y, v in worst_years['Historical'].items())} "
        f"breaches in its three worst years. A 500-day window reacts too slowly when volatility jumps.",
        f"**Filtered historical simulation was the only model to pass every test at both levels** "
        f"(99%: {int(e99.loc['Filtered HS', 'Breaches'])} breaches vs. {e99.loc['Filtered HS', 'Expected']:.0f} expected, "
        f"conditional-coverage p {pval(e99.loc['Filtered HS', 'Cond. coverage p'])}; 95%: "
        f"{int(e95.loc['Filtered HS', 'Breaches'])} vs. {e95.loc['Filtered HS', 'Expected']:.0f}, p "
        f"{pval(e95.loc['Filtered HS', 'Cond. coverage p'])}). It combines GARCH's speed with the empirical shape of the tails. "
        f"Its ES backtest Z2 of {e99.loc['Filtered HS', 'Z2 (ES test)']:+.2f} is closest to zero: when it was breached, "
        f"its expected shortfall was about the right size.",
        f"**GARCH fixes clustering but not the tail.** GJR-GARCH-t breaches arrived independently "
        f"(p {pval(e99.loc['GJR-GARCH-t', 'Independence p'])}) but too often at 99% "
        f"({int(e99.loc['GJR-GARCH-t', 'Breaches'])} vs. {e99.loc['GJR-GARCH-t', 'Expected']:.0f}). "
        f"Volatility is persistent (persistence {prm.persistence:.3f}, half-life {prm.half_life:.0f} days) and "
        f"asymmetric: a negative shock adds {prm.alpha + prm.gamma:.3f} to next-day variance per unit of squared "
        f"return vs. {prm.alpha:.3f} for a positive one.",
        f"**Diversification shows up in risk, not just in return.** The equal-weight 10-asset portfolio "
        f"({po['start'][:4]}–{po['end'][:4]}) had a 99% one-day historical VaR of {pct(po['hist_var99'], 2)} vs. "
        f"{pct(po['spy_var99_same_period'], 2)} for SPY over the same period, and volatility of {pct(po['vol'])} vs. "
        f"{pct(po['spy_vol_same_period'])}. A multivariate-t Monte Carlo puts the 10-day 99% VaR at {pct(po['mc_var99_10d'])} "
        f"and ES at {pct(po['mc_es99_10d'])}.",
        f"**Capital share is not risk share.** {top_risk} carries {pct(cv.loc[top_risk, 'Share of VaR'])} of the portfolio's "
        f"99% VaR on a {pct(cv.loc[top_risk, 'Weight'])} weight, while TLT contributes {pct(tlt['Share of VaR'])} of VaR "
        f"(and {pct(tlt['Share of ES'])} of ES) on the same {pct(tlt['Weight'])} weight because it tends to rise when stocks fall.",
        f"**VaR is not a worst case.** {S.var_vs_stress(var99_hist, summary.loc['99%', 'Historical ES'], hist)} "
        f"Stress tests and VaR answer different questions and a risk report needs both.",
    ]

    block = f"""<!-- RESULTS:START -->
_SPY daily adjusted closes {spy.index[0].date()} to {spy.index[-1].date()}; 10-asset portfolio {po['start']} to {po['end']},
equal weight, rebalanced quarterly. Rolling backtest: every forecast uses only data available the day before.
Full detail in [results/](results/)._

**Full-sample one-day VaR and Expected Shortfall for SPY (losses)**

{md(s)}

_Historical 99% VaR is {var99_hist / var99_norm:.2f}× the normal estimate. Student-t fitted to unconditional returns with {out['t_dof']:.1f} degrees of freedom.
Cornish-Fisher overshoots at 99% ({pct(summary.loc['99%', 'Cornish-Fisher VaR'], 2)}): the expansion is only reliable for moderate skew and kurtosis,
and SPY's excess kurtosis is {out['excess_kurtosis']:.1f}._

**Rolling 99% VaR backtest, {out['backtest_start']} to {out['backtest_end']} ({out['backtest_days']:,} days)**

{md(bt_table(e99))}

**Rolling 95% VaR backtest**

{md(bt_table(e95))}

_Kupiec: is the breach rate right? Independence: do breaches cluster? Conditional coverage: both. p > 0.05 passes.
Z2 (Acerbi–Szekely ES test): 0 is ideal, negative means tail losses were larger than the model's ES.
Models passing conditional coverage at 99%: {', '.join(passes(e99)) or 'none'}; at 95%: {', '.join(passes(e95)) or 'none'}._

**GJR-GARCH(1,1)-t estimated on the full SPY sample**

| ω (daily var) | α | γ (leverage) | β | Persistence | Half-life | Long-run vol | t dof |
|---|---|---|---|---|---|---|---|
| {prm.omega:.2e} | {prm.alpha:.3f} | {prm.gamma:.3f} | {prm.beta:.3f} | {prm.persistence:.3f} | {prm.half_life:.0f} days | {pct(prm.long_run_vol)} | {prm.nu:.1f} |

**Where the 10-asset portfolio's risk comes from (99%)**

{md(cvt)}

**Historical stress replays: SPY**

{md(ht)}

**Historical stress replays: 10-asset portfolio**

{md(hpt)}

**Hypothetical shocks: 10-asset portfolio**

{md(hy)}

**Key findings**

""" + "\n".join(f"- {f}" for f in findings) + "\n<!-- RESULTS:END -->"

    readme = ROOT / "README.md"
    text = readme.read_text()
    text = re.sub(r"<!-- RESULTS:START -->.*<!-- RESULTS:END -->", lambda _: block, text, flags=re.S)
    readme.write_text(text)
    (RESULTS / "summary.md").write_text(block.replace("<!-- RESULTS:START -->", "").replace("<!-- RESULTS:END -->", ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    main(**vars(ap.parse_args()))
