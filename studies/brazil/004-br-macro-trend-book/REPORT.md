---
title: "A trend book on five Brazilian futures proxies returned 16.2% a year against 10.4% for the CDI over 2006-2026, fails three of the five gates, and none of carry, COPOM or skew passes them on top of it"
slug: brazil/004-br-macro-trend-book
date: 2026-12-12
status: published
language: en
series: brazil
asset_class: [br-futures-proxy, brazilian-fixed-income, br-equity, currency, gold, us-equity]
topics: [trend, carry, futures, brazil]
related: [brazil/000-brazilian-investor-brl]
---

# A trend book on five Brazilian futures proxies returned 16.2% a year against 10.4% for the CDI over 2006-2026, fails three of the five gates, and none of carry, COPOM or skew passes them on top of it

**TL;DR**

- **The trend book beat the CDI in the backtest (H2 holds).** EWMAC trend on rates, dollar, Ibovespa, gold in reais and S&P 500 in reais, the cash earning CDI: 16.15% a year against 10.38% for the CDI from 2006-01-02 to 2026-12-10, before tax, with 15.7% volatility, a maximum drawdown of -23.0% and a Sharpe over the CDI of 0.41. The Ibovespa made 7.93% with a drawdown of -60.0%.
- **It does not pass the gates (H3 fails).** Two of the five required gates pass (walk-forward with 7 of 8 windows positive, and the cost stress). The deflated Sharpe at the family's 148 trials gives p = 0.79, the PBO of the 16-cell grid is 0.87 and the lower bound of the Sharpe interval is -0.24. The gates have little power at this n (0.005 in the registered table), so failing is weak evidence that there is no edge; it is no evidence that there is one.
- **No layer entered (H4, H5, H6 fail).** Carry, the COPOM stance and skew each raised the CAGR (by 0.81, 0.12 and 0.61 points) and made the drawdown 6 to 7 points shallower, and each passed only the cost stress on its own increment. The final book is the trend book.
- **The recent record is bad.** The book ended below the CDI in 2021, 2022, 2023, 2025 and 2026; 2024, at +54.0%, is the exception. Over three-year holding periods it was ahead of the CDI in 81.8% of the entry dates (H7 holds), with about 7 independent periods.
- **The legacy result reproduces to 2022 and not after.** The legacy book (strategy 026) rebuilds year by year to within 0.1 points from 2004 to 2022; from 2023 the rebuilt book earns less, and the whole-period CAGR is 0.99 points below the legacy one, inside the registered 1.0 (H1 holds, barely).

## Why

There is no post. This study rebuilds a line of private research (a Carver-style macro book for Brazil, then three layers added one by one) that had ended with "7 of 7 gates" on its best version. B3 futures let the margin sit in government paper, so a long-short book earns the CDI on the capital and the trend profit or loss on top: `r[t] = CDI[t] + sum(position[t-1] x (r_leg[t] - CDI[t])) - costs`. In a country where the CDI averaged over 10% a year, that changes the question from "does trend make money" to "does it make more than doing nothing".

The hypotheses, bars, 29 own configurations and the 119 legacy ones were registered in `meta.yaml` before the run (commit a7a7d6f).

## Data & method

- **Legs** (proxies; there is no futures history in the store). Rates: the IMA-B total return index (BCB SGS 12466 to 2023-05-22, then ANBIMA). Dollar: PTAX compounded with the US 3-month bill (`^IRX`). Equity: Ibovespa. Gold: XAUUSD spot times PTAX to 2026-01-30, then GLD's daily returns. S&P 500: `^SP500TR` times PTAX. Floor and risk-free rate: CDI (SGS 12).
- **Trend.** EWMAC 16/64, 32/128 and 64/256, each scaled to a mean absolute forecast of 10 with an expanding scalar, capped at 20, averaged, times 1.2. Each leg is sized to a volatility target (`tau`, 0.16 in the headline) with weight 1/5 and an instrument diversification multiplier of 1.5, buffered at 10% and capped at a gross of 3.
- **Layers**, tested in this order, each on top of the last accepted book: carry (slope of the prefixed curve, 3 years minus 1, on rates; US rate minus CDI on the dollar; weight 0.30), COPOM (the change of the Selic target over 126 sessions, negated, on rates and dollar; weight 0.25), skew (minus the rolling skew over 60, 120 and 240 days, every leg; weight 0.25). A layer enters only if the daily difference between the book with it and the book without it, compounded, passes all five required gates.
- **Costs** per unit of turnover: rates 7 bps, dollar 2.5, Ibovespa 1.5, gold 20, S&P 8. Positions decided at a close are carried from the next session.
- **Windows.** Data from 2004-04-30; metrics, gates and hypotheses from 2006-01-02 to 2026-12-10, after the warm-up of the forecasts.
- Every number of the rebuilt books is in `results/summary.json` (tables in `results/*.csv`). The legacy figures are copied from its result files and the fund figures from the pages linked.

## The trend book

![R$ 1 in the trend book, the CDI and the Ibovespa](assets/fig01-equity.png)

| | CAGR | minus CDI | volatility | Sharpe over CDI | max drawdown | CAGR after tax |
|---|---:|---:|---:|---:|---:|---:|
| Trend book (all speeds, tau 0.16) | 16.15% | +5.78 | 15.7% | 0.41 | -23.0% | 13.79% |
| DI1 proxy (rates leg replaced) | 14.85% | +4.47 | 14.4% | 0.35 | -18.0% | 12.65% |
| CDI | 10.38% | 0 | 0.2% | 0 | 0.0% | 8.82% |
| Ibovespa | 7.93% | -2.44 | 25.9% | 0.04 | -60.0% | 6.82% |

"After tax" is 15% on each positive calendar year with losses carried forward, applied to the CDI and the Ibovespa too.

The book held on average 1.76 times its capital in notional and turned it over 15 times a year, at a cost of 1.12 points a year.

![Drawdowns](assets/fig02-drawdown.png)

All 16 cells of the grid beat the CDI, from +3.05 points (fast speed, tau 0.08) to +5.78 (the headline), with Sharpe ratios between 0.37 and 0.42. A higher volatility target bought return and drawdown together: at tau 0.12 the drawdown is -13.3% and the excess +4.81 points.

![CAGR over CDI by speed and volatility target](assets/fig06-grid.png)

By leg, mean per year before cost: S&P 500 in reais +3.58 points, dollar +2.09, rates +1.52, gold +1.21, Ibovespa -0.95. Gold paid the most cost (0.51 points a year). The rates leg was long on average (mean position 0.55 of capital).

![Contribution of each leg](assets/fig04-contributions.png)

**The DI1 proxy (H8 holds).** The rates leg of the headline is the IMA-B: real rates plus inflation, long duration. Replacing it with a constant-maturity two-year prefixed zero-coupon (the nearest thing to a DI1 future in the store), with no layer, still beats the CDI by 4.47 points. That proxy has long quote gaps in 2007 to 2009 (the longest 72 sessions), during which the leg is closed.

## The layers, one at a time

| Layer (candidate) | CAGR with it | increment, CAGR | change in max drawdown | change in Sharpe | Sharpe of the increment alone | required gates passed |
|---|---:|---:|---:|---:|---:|---:|
| Carry (both legs) | 16.96% | +0.81 | 7.0 shallower | +0.064 | 0.21 | 1 of 5 |
| COPOM (126 sessions) | 16.27% | +0.12 | 6.2 shallower | +0.018 | -0.00 | 1 of 5 |
| Skew (60/120/240) | 16.76% | +0.61 | 6.8 shallower | +0.079 | 0.06 | 1 of 5 |

Since carry did not enter, COPOM was measured over the trend book, and so was skew. The one gate they pass, the cost stress, says little here: each layer trades less than the book it is added to, so higher costs favour its increment.

![What each layer adds](assets/fig03-layers.png)

The increments are small and uneven: the carry difference was positive in 3 of the 8 walk-forward windows, COPOM's in 4 and skew's in 3. Carry's cumulative gain comes mostly from 2022 on. The shallower drawdowns are real in this sample and are not what the entry rule judges: it asks whether the difference is, on its own, a return distinguishable from noise after 148 trials.

The variants that were not candidates tell the same story (`results/layers.csv`): rates-only and dollar-only carry, COPOM over 63 and 252 sessions, skew over 60, 120 or 240 days alone.

## Telltale

Over every three-year holding period (4,502 entry dates, about 7 independent ones) the book ended above the CDI in 81.8% (H7, bar 75%): median ratio 1.19, 10th percentile 0.89, worst 0.60. Against the Ibovespa, 78.3%, with no bar.

![Three years in the book against three years at CDI](assets/fig05-telltale.png)

| Year | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Book | 27.3% | 41.1% | -1.0% | -13.0% | 3.0% | 54.0% | 5.5% | -3.7% |
| CDI | 6.0% | 2.8% | 4.4% | 12.4% | 13.0% | 10.9% | 14.3% | 13.2% |

2026 runs to December 10. Over the 21 calendar years the book was ahead in 13.

## Robustness

| Variant of the trend book | CAGR | minus CDI | Sharpe | max drawdown |
|---|---:|---:|---:|---:|
| Base | 16.15% | +5.78 | 0.41 | -23.0% |
| Costs 2x | 14.86% | +4.48 | 0.33 | -25.2% |
| Costs 3x | 13.58% | +3.20 | 0.26 | -27.4% |
| One more session of delay | 16.37% | +5.99 | 0.41 | -21.0% |
| From 2009 | 15.76% | +5.83 | 0.41 | -23.0% |
| Without the gold leg (four legs at weight 1/4) | 16.68% | +6.31 | 0.43 | -18.7% |

**Gates on the excess over the CDI** (family n = 148):

| Gate | Result | Passes |
|---|---|---|
| PBO (16 cells) | 0.87 | no |
| Deflated Sharpe | p = 0.79 | no |
| Walk-forward | 7 of 8 windows positive (the negative one is 2021-09 to 2024-04) | yes |
| Bootstrap, 99.9% interval of the Sharpe | -0.24 to 1.13 | no |
| Cost stress | Sharpe 0.33 at 2x, 0.26 at 3x | yes |

The two monitoring checks fail: the excess over the CDI lost 15.0% in the last 12 months and 0.4% in the last 3.

The PBO of the layers is computed on 3 or 4 variants, fewer than the 4 the estimator needs to be stable for carry and COPOM; no verdict depends on it, since each layer also fails the deflated Sharpe, the bootstrap and the walk-forward.

## Hypotheses

| | Claim | Value | Verdict |
|---|---|---|---|
| H1 | Parity with strategy 026 within 1.0 point of CAGR and 2.0 of drawdown | -0.99 and 0.00 points | holds |
| H2 | Trend book at least 2.0 points a year over the CDI | +5.78 | holds |
| H3 | Its excess passes the five gates | 2 of 5 | fails |
| H4 | Carry enters | 1 of 5 | fails |
| H5 | COPOM enters | 1 of 5 | fails |
| H6 | Skew enters | 1 of 5 | fails |
| H7 | Ahead of the CDI in at least 75% of three-year periods | 81.8% | holds |
| H8 | DI1 proxy at least 2.0 points over the CDI | +4.47 | holds |

## What changed vs the legacy

**The parity cell** (all speeds, tau 0.12, 2004-04-30 to 2025-12-31): 15.65% here against 16.64% in strategy 026, with the same maximum drawdown, -13.30%. Every calendar year from 2004 to 2022 matches within 0.1 points. The difference is in 2023 (5.1% against 7.7%), 2024 (44.8% against 50.4%) and 2025 (7.6% against 20.4%). In May 2023 the BCB stopped publishing the IMA-B, and the legacy continued the rates leg with the IMAB11 ETF while this study uses ANBIMA's index. That is the likely cause; it was not established. A check added after seeing the gap (not registered) continues the leg with IMAB11 as the store has it today: that series does not move on 99.7% of the sessions and jumps 33.3% on 2025-10-24, and the book built on it makes 14.80% with a drawdown of -41.4%. The legacy's own series for those years could not be reconstructed.

**The layers**, over the legacy's span (2009-2025, tau 0.16), stacked regardless of the gates so that the columns compare:

| Book | legacy Sharpe | rebuilt Sharpe | legacy max drawdown | rebuilt max drawdown | legacy CAGR | rebuilt CAGR |
|---|---:|---:|---:|---:|---:|---:|
| Trend | 0.567 | 0.486 | -20.7% | -23.0% | 18.77% | 16.96% |
| + carry | 0.641 | 0.561 | -15.8% | -15.8% | 19.57% | 17.79% |
| + COPOM | 0.670 | 0.586 | -13.8% | -14.1% | 19.77% | 18.02% |
| + skew | 0.713 | 0.627 | -12.2% | -12.9% | 19.00% | 17.63% |

The order of the improvements and their size in Sharpe are close to the legacy's. The verdict is not, and these are the differences that bear on it:

- **The entry rule.** Besides gates on the level of the composed book (after tax against the CDI, its drawdown), the legacy asked what a layer added, as a point gain (the composed book's Sharpe at least 0.02 or 0.05 above the base, each overlay still adding beside the other, CAGR at matched volatility), next to the deflated Sharpe and a cost stress of the composed book. It ran permutation tests of the timing of each tilt too: the carry tilt did not pass (p = 0.35 in itau-005, 0.48 on top of COPOM in itau-006), nor the COPOM tilt on top of carry (0.38) or the skew tilt (0.67), while the timing of the COPOM overlay's own bets on the meeting dates did (p = 0.005, itau-002). The test was a gate in itau-002 and itau-005 and not in the last two. Here a layer must pass the five gates on its increment.
- **The count of trials.** The legacy's largest count was 66. Here it is 148: 29 own configurations and 119 legacy ones, including the rejected ablations (dual momentum, a euro leg, two learned gross governors, a second rates leg).
- **COPOM.** The legacy scored the minutes with language models. Here the stance is the change in the Selic target, a deterministic proxy; it says nothing about the text.
- **Order.** The legacy's last version blended skew before carry and COPOM; here it is carry, COPOM, skew.
- **Data.** ANBIMA's IMA-B after May 2023, data to December 2026.
- **The walk-forward figure** the legacy headlined (14.62% after tax against 9.74% for the CDI, 2009-2025, with a uniform 5 bps) selected a cell each year; it was not rebuilt, because this study fixes the cell in advance.

## Conclusion / what I'd run

I would not run it with money. The book beat the CDI by 5.8 points a year over 21 years, survived triple costs and a day of delay, and fails the deflated Sharpe, the PBO and the bootstrap; it has been behind the CDI in five of the last six calendar years. The layers make the drawdown shallower in the sample, and none of them earns a place by the registered rule. Cash at the CDI remains the reference for a Brazilian investor; if the book is followed at all, on paper, the version to follow is the plain trend book at a lower volatility target, with the parameters frozen.

## Fund due diligence

No fund is recommended. These are the B3 ETFs a long-only side of the book would hold; the short side needs futures. Read on 2026-12-12.

| ETF | Index | Fee a year | Net assets | Sources |
|---|---|---|---|---|
| IMAB11 (It Now, Itau) | IMA-B (ANBIMA) | 0.25% (0.22% on one aggregator) | R$ 4.4 billion (2026-12-12) | [cesta funds](https://www.cestafunds.com.br/etfs/imab11), [ETFs Brasil](https://www.etfsbrasil.com.br/etfs/imab11); the issuer's page returned 403, its 0.25% comes from a search result |
| GOLD11 (Trend, XP) | LBMA gold price, through iShares Gold Trust | 0.55% including the underlying fund (0.30% at the ETF level) | R$ 1.7 billion (2026-12-12); other sites show different figures of other dates | [cesta funds](https://www.cestafunds.com.br/etfs/gold11), [InfoMoney](https://www.infomoney.com.br/cotacoes/b3/etf/etf-gold11/); the issuer's page returned 403 |
| IVVB11 (iShares, BlackRock) | S&P 500 in reais | 0.23% | R$ 8.52 billion (2026-12-10) | [BlackRock](https://www.blackrock.com/br/products/251902/ishares-sp-500-fi-em-cotas-de-fundo-de-ndice-fund) |

None of the pages read mentioned a closure or liquidation. The specifications of the DI1, WDO and WIN futures were not verified: the B3 pages returned an error.

## Caveats

- **Proxies, not futures.** No roll, no basis, no intraday margin, no integer contracts. The per-leg costs and their 2x and 3x stresses stand in for them.
- **The rates leg is not DI1.** The IMA-B carries inflation and a long duration, and its short side would need DI futures. The DI1 proxy was tested only as H8, without layers: the headline keeps the IMA-B because it is the leg the legacy tested.
- **Carry on rates is zero before 2011**, when the 3-year prefixed series starts.
- **COPOM is the Selic target, not the minutes.**
- **Gaps.** A leg without a quote for more than 5 sessions is closed: the DI1 proxy in 2007-2009, gold for 17 sessions from 2025-09-22. The DI1 proxy takes its first position in 2006-08-08, after the start of the evaluation window, when its forecast warm-up ends. The IMA-B has a 5-session hole in August 2010, inside the limit.
- **Timing.** PTAX is set around midday, the B3 and US closes later; the S&P 500 close of a session is not known when B3 closes. The one-more-session run is the check.
- **Gold after 2026-01-30** is GLD, which carries its expense ratio.
- **Tax** is an annual approximation; futures gains are taxed monthly in Brazil, and Tesouro Selic follows a regressive table.
- **After the run.** The IMAB11 check and the year-by-year comparison with the legacy curve were added after the parity gap was seen; they describe it and change no verdict.
- Legacy ablations are counted in n and not rebuilt. The 119 counts distinct configurations; the legacy's own counter also added re-runs of the same arms (for itau-002 it counted 23 where this ledger counts 14). A larger n would not change a verdict: every deflated Sharpe already fails.

## Reproduce

```sh
uv run python studies/brazil/004-br-macro-trend-book/src/run.py
uv run pytest studies/brazil/004-br-macro-trend-book/tests -q
```

Needs the market store with the `bcb`, `anbima`, `tesouro`, `yfinance` and `kaggle` series listed in `meta.yaml`.

## References

- Robert Carver, *Systematic Trading* (2015) and *Advanced Futures Trading Strategies* (2023).
- Marcos Lopez de Prado, *Advances in Financial Machine Learning* (2018): deflated Sharpe ratio and PBO.
