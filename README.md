# Quantitative Risk Model

A Python risk engine that measures how much a portfolio can lose: **Value at Risk and Expected Shortfall** by five methods, **GJR-GARCH volatility**, a **23-year rolling backtest** that grades each model with the tests risk teams and regulators use, **component VaR** to see where risk really comes from, and **historical and hypothetical stress tests**.

> **Question:** If a risk model says "on 99% of days you won't lose more than X," how often is it actually wrong, and does it fail exactly when it matters most?

This is Project 5 of my quant portfolio, after [Project 1: Options Pricing Model](https://github.com/Siiirrreee/options-pricing-model), [Project 2: Monte Carlo Simulation](https://github.com/Siiirrreee/monte-carlo-financial-simulation), [Project 3: Portfolio Optimization Engine](https://github.com/Siiirrreee/portfolio-optimization-engine) and [Project 4: Algorithmic Trading Strategy](https://github.com/Siiirrreee/algorithmic-trading-strategy).

![VaR backtest](visuals/var_backtest.svg)

## What it does

| Step | Detail |
|---|---|
| Data | Daily dividend-adjusted closes: SPY from 1999 (covers 2000–02, 2008, 2020, 2022) and the 10-asset universe from Project 3 (AAPL, MSFT, JPM, XOM, JNJ, SPY, QQQ, TLT, GLD, VNQ) from 2018. Downloaded to `data/` on first run from the Project 3 and 4 repos, so all projects share identical data |
| VaR / ES methods | Historical simulation · parametric normal · Student-t · Cornish-Fisher · EWMA (RiskMetrics) · GJR-GARCH-t · filtered historical simulation · multivariate-t Monte Carlo |
| Volatility model | GJR-GARCH(1,1) with Student-t innovations: volatility clustering, mean reversion and the leverage effect (bad news raises volatility more than good news) |
| Backtest | Rolling one-day 95% and 99% forecasts from 2002, each made with data up to the previous close only. GARCH re-estimated monthly on a trailing 1,000 days |
| Model tests | Kupiec proportion-of-failures · Christoffersen independence · conditional coverage · Basel traffic light · Acerbi–Szekely Z2 for Expected Shortfall |
| Portfolio risk | Euler component VaR (risk contribution by asset), ES contributions, 1- and 10-day Monte Carlo VaR/ES |
| Stress tests | Replays of the dot-com bust, 2008, 2011, Q4 2018, COVID and the 2022 rate shock; hypothetical shocks (equity crash, +200 bp rates, stagflation, tech selloff) |
| Output | CSV tables, `stats.json`, a written summary and seven charts |

## Results

<!-- RESULTS:START -->
_SPY daily adjusted closes 1999-01-05 to 2026-12-04; 10-asset portfolio 2018-01-03 to 2026-11-17,
equal weight, rebalanced quarterly. Rolling backtest: every forecast uses only data available the day before.
Full detail in [results/](results/)._

**Full-sample one-day VaR and Expected Shortfall for SPY (losses)**

|     | Historical VaR   | Historical ES   | Normal VaR   | Normal ES   | Student-t VaR   | Student-t ES   | Cornish-Fisher VaR   |
|:----|:-----------------|:----------------|:-------------|:------------|:----------------|:---------------|:---------------------|
| 95% | 1.87%            | 2.88%           | 1.95%        | 2.46%       | 1.52%           | 2.61%          | 1.65%                |
| 99% | 3.32%            | 4.81%           | 2.78%        | 3.19%       | 3.07%           | 4.93%          | 6.05%                |

_Historical 99% VaR is 1.20× the normal estimate. Student-t fitted to unconditional returns with 2.8 degrees of freedom.
Cornish-Fisher overshoots at 99% (6.05%): the expansion is only reliable for moderate skew and kurtosis,
and SPY's excess kurtosis is 11.7._

**Rolling 99% VaR backtest, 2002-12-27 to 2026-12-04 (6,023 days)**

|             |   Breaches |   Expected | Breach rate   | Kupiec p   | Independence p   | Cond. coverage p   | Avg loss on breach   | Avg predicted ES   |   Z2 (ES test) |
|:------------|-----------:|-----------:|:--------------|:-----------|:-----------------|:-------------------|:---------------------|:-------------------|---------------:|
| Historical  |         92 |         60 | 1.53%         | <0.001     | <0.001           | <0.001             | 3.84%                | 3.64%              |          -0.65 |
| Normal      |        150 |         60 | 2.49%         | <0.001     | <0.001           | <0.001             | 3.28%                | 2.48%              |          -2.27 |
| EWMA        |        133 |         60 | 2.21%         | <0.001     | 0.038            | <0.001             | 2.67%                | 2.28%              |          -1.67 |
| GJR-GARCH-t |         90 |         60 | 1.49%         | <0.001     | 0.592            | 0.001              | 2.64%                | 2.60%              |          -0.59 |
| Filtered HS |         73 |         60 | 1.21%         | 0.109      | 0.903            | 0.276              | 2.69%                | 2.81%              |          -0.21 |

**Rolling 95% VaR backtest**

|             |   Breaches |   Expected | Breach rate   | Kupiec p   | Independence p   | Cond. coverage p   | Avg loss on breach   | Avg predicted ES   |   Z2 (ES test) |
|:------------|-----------:|-----------:|:--------------|:-----------|:-----------------|:-------------------|:---------------------|:-------------------|---------------:|
| Historical  |        303 |        301 | 5.03%         | 0.913      | <0.001           | <0.001             | 2.63%                | 2.45%              |          -0.1  |
| Normal      |        313 |        301 | 5.20%         | 0.486      | <0.001           | <0.001             | 2.55%                | 1.96%              |          -0.35 |
| EWMA        |        355 |        301 | 5.89%         | 0.002      | 0.254            | 0.004              | 2.17%                | 1.91%              |          -0.38 |
| GJR-GARCH-t |        386 |        301 | 6.41%         | <0.001     | 0.945            | <0.001             | 2.07%                | 2.06%              |          -0.34 |
| Filtered HS |        296 |        301 | 4.91%         | 0.760      | 0.674            | 0.874              | 2.16%                | 2.20%              |          -0    |

_Kupiec: is the breach rate right? Independence: do breaches cluster? Conditional coverage: both. p > 0.05 passes.
Z2 (Acerbi–Szekely ES test): 0 is ideal, negative means tail losses were larger than the model's ES.
Models passing conditional coverage at 99%: Filtered HS; at 95%: Filtered HS._

**GJR-GARCH(1,1)-t estimated on the full SPY sample**

| ω (daily var) | α | γ (leverage) | β | Persistence | Half-life | Long-run vol | t dof |
|---|---|---|---|---|---|---|---|
| 1.84e-06 | 0.000 | 0.214 | 0.879 | 0.986 | 49 days | 18.2% | 7.0 |

**Where the 10-asset portfolio's risk comes from (99%)**

|      | Weight   | Volatility (ann.)   | Share of VaR   | Share of ES   |
|:-----|:---------|:--------------------|:---------------|:--------------|
| AAPL | 10.0%    | 30.4%               | 15.6%          | 14.3%         |
| MSFT | 10.0%    | 29.1%               | 14.6%          | 13.1%         |
| QQQ  | 10.0%    | 23.9%               | 13.5%          | 12.9%         |
| JPM  | 10.0%    | 28.5%               | 13.4%          | 13.9%         |
| SPY  | 10.0%    | 19.0%               | 11.9%          | 12.2%         |
| XOM  | 10.0%    | 30.0%               | 11.1%          | 13.3%         |
| VNQ  | 10.0%    | 21.6%               | 10.9%          | 12.6%         |
| JNJ  | 10.0%    | 19.8%               | 6.7%           | 7.2%          |
| GLD  | 10.0%    | 17.2%               | 2.7%           | 1.6%          |
| TLT  | 10.0%    | 15.3%               | -0.4%          | -1.0%         |

**Historical stress replays: SPY**

|                                                 | Return   | Max drawdown   | Worst day   |   Days |
|:------------------------------------------------|:---------|:---------------|:------------|-------:|
| Dot-com bust (2000-03 to 2002-10)               | -47.5%   | -47.5%         | -5.7%       |    637 |
| Global financial crisis (2007-10 to 2009-03)    | -55.2%   | -55.2%         | -9.8%       |    355 |
| Flash crash / US downgrade (2011-07 to 2011-10) | -17.9%   | -17.9%         | -6.5%       |     50 |
| Q4 2018 selloff (2018-09 to 2018-12)            | -19.3%   | -19.3%         | -3.2%       |     65 |
| COVID crash (2020-02 to 2020-03)                | -33.7%   | -33.7%         | -10.9%      |     23 |
| 2022 rate shock (2022-01 to 2022-10)            | -24.5%   | -24.5%         | -4.3%       |    195 |

**Historical stress replays: 10-asset portfolio**

|                                      | Return   | Max drawdown   | Worst day   |   Days |
|:-------------------------------------|:---------|:---------------|:------------|-------:|
| Q4 2018 selloff (2018-09 to 2018-12) | -14.9%   | -14.9%         | -2.5%       |     65 |
| COVID crash (2020-02 to 2020-03)     | -26.1%   | -26.1%         | -8.7%       |     23 |
| 2022 rate shock (2022-01 to 2022-10) | -18.1%   | -18.6%         | -3.6%       |    195 |

**Hypothetical shocks: 10-asset portfolio**

|                                     | Portfolio P&L   | Largest contributor   | Its contribution   |
|:------------------------------------|:----------------|:----------------------|:-------------------|
| Equities -20%                       | -15.0%          | AAPL                  | -2.0%              |
| Equities -35%, flight to safety     | -25.7%          | AAPL                  | -3.5%              |
| Rates +200 bp                       | -10.6%          | TLT                   | -3.0%              |
| Stagflation (stocks and bonds fall) | -15.1%          | VNQ                   | -2.0%              |
| Tech-led selloff                    | -13.2%          | AAPL                  | -3.0%              |

**Key findings**

- **Normal VaR underestimates tail risk.** Over 6,023 out-of-sample days (2002–2026), the normal model's 99% VaR was breached **150 times vs. 60 expected** (2.5× too often). SPY's daily returns have excess kurtosis of 11.7 (a normal distribution has 0): the tails are far fatter than a bell curve.
- **Historical VaR gets the long-run count roughly right but fails in crises.** Its breaches cluster (independence p <0.001): 2008: 20, 2007: 12, 2020: 11 breaches in its three worst years. A 500-day window reacts too slowly when volatility jumps.
- **Filtered historical simulation was the only model to pass every test at both levels** (99%: 73 breaches vs. 60 expected, conditional-coverage p 0.276; 95%: 296 vs. 301, p 0.874). It combines GARCH's speed with the empirical shape of the tails. Its ES backtest Z2 of -0.21 is closest to zero: when it was breached, its expected shortfall was about the right size.
- **GARCH fixes clustering but not the tail.** GJR-GARCH-t breaches arrived independently (p 0.592) but too often at 99% (90 vs. 60). Volatility is persistent (persistence 0.986, half-life 49 days) and asymmetric: a negative shock adds 0.214 to next-day variance per unit of squared return vs. 0.000 for a positive one.
- **Diversification shows up in risk, not just in return.** The equal-weight 10-asset portfolio (2018–2026) had a 99% one-day historical VaR of 2.51% vs. 3.37% for SPY over the same period, and volatility of 14.9% vs. 19.0%. A multivariate-t Monte Carlo puts the 10-day 99% VaR at 6.7% and ES at 9.4%.
- **Capital share is not risk share.** AAPL carries 15.6% of the portfolio's 99% VaR on a 10.0% weight, while TLT contributes -0.4% of VaR (and -1.0% of ES) on the same 10.0% weight because it tends to rise when stocks fall.
- **VaR is not a worst case.** The worst single day across the historical scenarios was -10.9%, 3.3× the full-sample 99% VaR (3.3%) and 2.3× the 99% ES (4.8%). Stress tests and VaR answer different questions and a risk report needs both.
<!-- RESULTS:END -->

![VaR breaches by year](visuals/breaches_by_year.svg)

![GARCH volatility](visuals/garch_volatility.svg)

| Fat tails | Monte Carlo, 10-day horizon |
|---|---|
| ![Fat tails](visuals/fat_tails.svg) | ![Monte Carlo](visuals/monte_carlo_10d.svg) |

![Component VaR](visuals/component_var.svg)

![Stress tests](visuals/stress_tests.svg)

## How it works

**VaR and ES.** For confidence level $\alpha$, VaR is the loss exceeded on only $1-\alpha$ of days, and Expected Shortfall is the average loss on those days: $\text{ES}_\alpha = \mathbb{E}[L \mid L \ge \text{VaR}_\alpha]$. ES answers the question VaR leaves open: *when* the bad day comes, how bad is it?

**GJR-GARCH(1,1).** Tomorrow's variance depends on today's shock and today's variance,

$$\sigma^2_{t+1} = \omega + (\alpha + \gamma\,\mathbb{1}[\varepsilon_t<0])\,\varepsilon_t^2 + \beta\,\sigma^2_t,$$

so volatility clusters and then decays toward its long-run level at rate $\alpha + \gamma/2 + \beta$ per day. With $\gamma > 0$ a fall raises volatility more than a rise of the same size.

**Filtered historical simulation.** Divide each past return by its GARCH volatility to get standardized shocks, take their empirical quantile, and scale it by today's GARCH volatility. The model reacts to volatility like GARCH but takes the shape of the tail from the data rather than from a formula.

**Backtesting.** A breach is a day when the loss exceeded VaR. If the model is right, breaches occur on $1-\alpha$ of days (*Kupiec*) and independently of one another (*Christoffersen*): a model that is right on average but whose breaches arrive in bunches will fail precisely in a crisis. The *Acerbi–Szekely Z2* statistic checks Expected Shortfall the same way.

**Component VaR.** Under the parametric model, VaR splits exactly into contributions $w_i\,(\Sigma w)_i / \sigma_p \cdot z_\alpha$ that add up to the total, showing which positions drive the risk.

## Project structure

```
quant-risk-model/
├── main.py                  # runs everything, writes results/, visuals/ and this README's results
├── src/risk_model/
│   ├── data.py              # load cached prices, returns, drifting-weight portfolio returns
│   ├── var.py               # historical, normal, Student-t, Cornish-Fisher, Monte Carlo, component VaR
│   ├── garch.py             # GJR-GARCH-t fit (arch) and NumPy variance filter
│   ├── backtest.py          # rolling forecasts, Kupiec, Christoffersen, traffic light, Z2
│   ├── stress.py            # historical replays and hypothetical shocks
│   └── visuals.py           # charts
├── tests/                   # pytest: closed-form checks and test-statistic sanity checks
├── data/                    # daily prices, downloaded on first run (shared with Projects 3 and 4)
├── results/                 # CSV tables, stats.json, summary.md
└── visuals/                 # charts
```

## Run it

```bash
pip install -r requirements.txt
python main.py               # full pipeline, about 30 seconds
python main.py --synthetic   # offline smoke test on simulated GARCH returns
pytest                       # tests
```

A GitHub Actions workflow runs the tests and the full pipeline on every code change and commits the refreshed charts and results, so every number here is reproducible.

## Limitations

- **One-day horizon.** The backtest grades one-day VaR. Multi-day risk is estimated by Monte Carlo but not backtested, since overlapping multi-day windows make breaches dependent by construction.
- **Equal-weight portfolio.** Component VaR and stress tests use an equal-weight portfolio for clarity, not the optimized weights from Project 3.
- **Hypothetical shocks are judgment.** The asset-class moves in each scenario are assumptions, not estimates, and correlations change in a crisis.
- **Normal-based component VaR.** The Euler decomposition is exact for the parametric model only; the ES shares are a historical cross-check.
- **No liquidity or intraday risk.** Prices are daily closes, so gaps, liquidity costs and intraday moves are outside the model.

## What I'd add next

- A copula-based Monte Carlo so that dependence can strengthen in the tails
- Multi-day VaR scaling tests and a 10-day Basel-style backtest
- Backtesting the portfolio's VaR with rolling weights, and comparing to the optimized portfolios from Project 3

_Not investment advice. Past risk does not guarantee future risk._
