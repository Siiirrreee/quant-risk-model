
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
