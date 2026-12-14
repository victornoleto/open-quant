---
title: "Holding more Brazilian bonds when the real yield is high beat a fixed 40/60 and lost to a fixed 60/40; the yield forecast the bonds, and its slope on stocks in reais was negative"
slug: brazil/007-brazil-real-yield-tilt
date: 2026-12-13
status: published
language: en
origin_post: none
series: brazil
asset_class: [us-etf, brazilian-fixed-income]
topics: [fixed-income, real-rate, signal, contributions, currency]
related: [brazil/005-brazil-fixed-income-static, brazil/006-brazil-lifecycle-glide-path, brazil/000-brazilian-investor-brl, return-stacking/000-return-stacked-core]
---

# A real-yield rule for Brazilian fixed income: better than 40/60, worse than 60/40

A mix is written **equity/fixed income**: 40/60 holds 40% equity. Equity is 45 RSST / 55 GDE in reais (the levered
stocks + trend and stocks + gold mix of [brazil/006](../006-brazil-lifecycle-glide-path/REPORT.md)); fixed income is
IMA-B 5 (inflation-linked government bonds up to 5 years). **M1** is the 10th percentile of the average yearly income
of a retirement, **M2** the 10th percentile of its worst year, both after inflation.

**The rule:** fixed income is 20% of the portfolio when the 10-year market real yield is 3% or less, 60% when it is 7%
or more, linear in between. It acts only through the monthly contribution and a yearly sale of excess equity into
bonds, never the reverse.

**TL;DR**

- **It did not beat the fixed mixes; it landed between them.** R$ 1,000 a month (in 2005 money) from August 2005 for
  21 years ended at R$ 888 thousand of 2005 with the rule, R$ 743 thousand with 40/60 and R$ 1,006 thousand with
  60/40. It held 50.7% fixed income on average, against 58.9% and 39.2%.
- **Over ten-year windows** the rule ended ahead of 40/60 in 100% of 137 and ahead of 60/40 in 38% (the bar was 50%
  against each).
- **What it delivered was its average weight, not its timing** (added after the first run, no bar). Against a fixed
  mix holding the rule's own mean equity share, the 21-year account is a tie (0.9998) and the median ten-year window ends
  2.2% ahead.
- **In retirement the difference is small.** M1 per R$ 100 retired: 4.17 with the rule, 4.15 with 40/60, 4.06 with
  60/40. M2: 3.56, 3.56, 3.31.
- **The yield predicted the bonds, as hoped; on stocks in reais its slope was negative at 3, 5 and 10 years** (t -2.0,
  -2.0 and -3.9, on 2 to 7 independent windows). The bar "it predicts the bonds and not the stocks" was missed.
- **One sample, five regimes, about 21 years.** The market yield starts in July 2005. The excess over 40/60 passes 3
  of 5 gates and over 60/40 1 of 5. I would not run the rule.

## Why

[brazil/005](../005-brazil-fixed-income-static/REPORT.md) found that half Brazilian fixed income and half S&P 500 ended
ahead of the S&P in every ten-year window starting up to 2005 and in 17.6% of those starting later, and that the real
rate at the start explains half of the spread. If so, a rule that holds more bonds when the real rate is high should
beat a mix that does not move. This study registers **one** such rule before any run and tests it against 40/60 and
60/40 with the same assets, contributions, taxes and costs.

There is no post behind it (`origin_post: none`). The finding that motivated it was seen before the bars were written
(`meta.yaml` lists what was seen), and the bars are what that finding implies.

## Data & method

- **Signal.** The real yield of the 10-year NTN-B Principal (Tesouro Direto curve), the last value of month m-1 for
  the contribution of month m. Never the past inflation or the Selic. It starts on 2005-07-18, so the registered window
  is 2005-08 to 2026-11 (256 months), with no proxy month in any series.
- **Signal in the window.** From 2.61% (the signal of November 2019) to 9.80% (of July 2006), median 6.15%. Above 5% in 201 months of
  256; at or above 7% (target 60%) in 72, at or below 3% (target 20%) in 5. The mean target was 48.4% fixed income.
- **Money.** Equity in dollars from simulated series, net of 30% US withholding on dividends, converted at the PTAX.
  IMA-B 5 net of 0.20% a year. 1.1% on every real sent abroad (IOF), 0.5% on every real brought back, 15% on gains
  with average cost, no offset of losses on the Brazilian side.
- **Rebalancing,** the same for the rule and the mixes. Saving: the contribution goes to the side below target; at the
  end of each year of the account, equity above target is sold into bonds. Retired: 4% of the net wealth every January
  into an account at the CDI, and equity sold into bonds when it is more than 5 points above target.
- **Engine.** `oq_tools.retirement.brl_lifecycle`, which gained a monthly equity target per path for this study.
- **n = 8:** the registered rule, four variants, the two mixes and a proxy extension before 2005.

## Does the rule beat the fixed mix?

**The 21-year account** (2005-08 to 2026-07, R$ of August 2005; R$ 252 thousand contributed):

| | rule | 40/60 | 60/40 |
|---|---:|---:|---:|
| Real net wealth, R$ thousand | 888 | 743 | 1,006 |
| Real return a year | 10.74% | 9.32% | 11.72% |
| Mean fixed income weight | 50.7% | 58.9% | 39.2% |
| Income tax paid, R$ thousand (nominal) | 124 | 68 | 80 |
| Exchange costs, R$ thousand (nominal) | 7.0 | 4.3 | 5.3 |

When a higher yield lowers the equity target, the rule sells equity at the end of the year of the account, so it pays
more tax than either mix; that is already in its wealth. H1 (rule ahead of both) **fails**.

![Real wealth of the three accounts](assets/fig02-wealth.png)

**Accumulation windows**, one start a month:

| Window | Windows | Rule ahead of 40/60 | Median ratio | Rule ahead of 60/40 | Median ratio |
|---|---:|---:|---:|---:|---:|
| 5 years | 197 | 99.0% | 1.045 | 51.8% | 1.001 |
| 10 years | 137 | 100% | 1.156 | 38.0% | 0.986 |
| 15 years | 77 | 100% | 1.197 | 0% | 0.947 |

At ten years, the rule's wealth over 60/40 ranged from 0.959 (10th percentile) to 1.039 (90th). H2 **fails**. The
rule's advantage shrinks as the yield at the start rises (a straight line of the log wealth ratio on that yield: R²
0.42 against 40/60 and 0.38 against 60/40, both slopes negative): with a high yield the rule is at its cap, which is
the 40/60 mix. Only 5 ten-year windows start in 2005; in those the rule beat 40/60 every time and 60/40 never.

![Ten-year windows by the yield at the start](assets/fig04-windows.png)

**Timing or average weight?** (added after the first run: no bar, not a trial, and not in `meta.yaml`). The rule held
more equity than 40/60 and less than 60/40, so both comparisons above mix two things: how much equity it held and when.
The control is a fixed mix with the mean of the rule's equity target over the same months:

![The rule on the line of the fixed mixes](assets/fig08-matched-weight.png)

| Window | Windows | Rule ahead of its matched mix | Median ratio | 10th to 90th percentile |
|---|---:|---:|---:|---:|
| 5 years | 197 | 81.7% | 1.010 | 0.996 to 1.044 |
| 10 years | 137 | 83.2% | 1.022 | 0.996 to 1.057 |
| 15 years | 77 | 61.0% | 1.006 | 0.982 to 1.022 |
| 21 years | 1 | | 0.9998 | |

In the 21-year account the rule (mean equity target 51.7%) ended at R$ 888 thousand and the fixed mix at that share at
R$ 888 thousand: the rule sits on the line of the fixed mixes (743, 802, 865, 933 and 1,006 thousand at 40%, 45%, 50%,
55% and 60% equity). Over ten years the timing was worth about 2% of the final wealth in the median window and nothing
over 21. The matched mix uses the mean of months still to come, so it is a control, not a strategy one could have run.
What the rule delivered against 40/60 and 60/40 was its average weight.

**Retirement,** R$ 100 retired at each start month, 4% a year:

| Window | Plan | M1 | M2 | Median income |
|---|---|---:|---:|---:|
| 10 years (137) | rule | 4.17 | 3.56 | 4.97 |
| | 40/60 | 4.15 | 3.56 | 4.74 |
| | 60/40 | 4.06 | 3.31 | 5.26 |
| 15 years (77) | rule | 4.82 | 3.49 | 5.84 |
| | 40/60 | 4.74 | 3.49 | 5.49 |
| | 60/40 | 4.85 | 3.25 | 6.41 |

H3 **holds** at ten years, by little. M2 against 40/60 is an exact tie, not a win: the windows that set it are ones
where the yield was high enough for the rule to be the 40/60 mix. At 15 years the rule's M1 is below 60/40's and its M2
is a hair below 40/60's (3.493 against 3.494).

## How many regimes are in the sample, and where did the difference come from?

A regime is at least 12 months with the yield on one side of 5% (the target on one side of 40% fixed income). There are
**five regimes**, so four switches; the yield crossed the line 10 times.

![The signal and the target](assets/fig01-signal.png)

| Regime | Side | Mean yield | Rule over 40/60, log points ×100 | Rule over 60/40 |
|---|---|---:|---:|---:|
| 2005-08 to 2012-03 | high | 7.19% | +1.3 | +1.3 |
| 2012-04 to 2013-06 | low | 4.05% | +0.5 | -0.7 |
| 2013-07 to 2018-12 | high | 5.97% | +3.3 | -3.3 |
| 2019-01 to 2021-10 | low | 3.69% | +16.4 | -2.6 |
| 2021-11 to 2026-07 | high | 6.48% | -3.6 | -7.1 |
| **total** | | | **+17.9** | **-12.5** |

Against 40/60 the gain is mostly one episode: 2019 to 2021, when the yield was low and the rule held far less than
60% in bonds. That regime is 65% of the sum of the absolute contributions. Against 60/40 the largest is the
last one, 47%. H4 asked for more than 50% against both and **fails** by that second figure.

![Contribution of each regime](assets/fig03-regimes.png)

## What does the signal predict?

Separate regressions of the annualised real return ahead on the yield before the start, Newey-West errors:

| Return ahead | 3 years: slope (t) | 5 years | 10 years |
|---|---:|---:|---:|
| IMA-B 5 | +1.66 (26.7) | +1.13 (8.0) | +0.64 (18.2) |
| Equity in reais | -3.94 (-1.99) | -2.21 (-2.02) | -1.83 (-3.9) |
| IMA-B 5 less equity (descriptive) | +5.60 (2.9) | +3.34 (2.8) | +2.47 (4.9) |
| IMA-B 5+ (descriptive) | +3.41 (9.0) | +2.62 (8.7) | +1.11 (17.0) |
| Windows without overlap | 7 | 4 | 2 |

The R² is 0.85, 0.74 and 0.67 for IMA-B 5 and 0.25, 0.27 and 0.36 for equity.

- **Bonds: predicted** (part (a) of H5 holds at all three horizons). Much of this is expected, since the yield is what
  inflation-linked bonds are priced to pay; the fit is not one to one (the 3-year slope is 1.66, and the signal is a
  10-year yield on an index of bonds up to 5 years).
- **Stocks: a negative slope** (part (b) fails). The bar was |t| under 2 in two horizons; only the 3-year one
  is, by 0.01, and the 5-year one misses by 0.02. H5 **fails**.
- **Do not trust the t values.** With 2 to 7 non-overlapping windows, a Newey-West error with up to 119 lags on 137
  observations is far too small. The signs are the finding, and twenty years cannot show that they repeat.

![t statistics by horizon](assets/fig05-forecasts.png)

## Monte Carlo

The block bootstrap of brazil/006 reshuffles months, which breaks the link between a yield and the returns that follow
it. A rule that reads the yield cannot be tested there, so it is not run on those scenarios. It is tested on the
historical paths above and on a small model that **imposes** the link:

- the yield follows an AR(1) fitted to the window (mean 6.08%, monthly persistence 0.970);
- the real IMA-B 5 return is the yield of the month before over 12, plus the historical residual (the constant is
  almost zero: the index paid on average what the yield said);
- the yield shock, the residual, equity in reais, CDI and IPCA are drawn together, in circular 12-month blocks;
- a placebo uses the same draws and the same mean bond return, without the yield in it.

The means of the history are **not** shifted here, so the levels are those of 2005-2026 and much higher than the
forward scenarios of brazil/006. Only the comparisons matter. 30 years saving, 30 retired, 10,000 lives, 5 seeds;
incomes in R$ thousand a year per R$ 1,000 saved each month:

| Model | Plan | M1 | M2 |
|---|---|---:|---:|
| with the link | rule | 109.3 ± 0.6 | 47.6 ± 0.2 |
| | 40/60 | 95.9 ± 0.4 | 45.3 ± 0.2 |
| | 60/40 | 138.9 ± 1.4 | 51.0 ± 0.3 |
| placebo | rule | 103.3 ± 1.0 | 45.9 ± 0.3 |
| | 40/60 | 93.6 ± 0.7 | 44.4 ± 0.2 |
| | 60/40 | 137.2 ± 1.2 | 50.5 ± 0.3 |

The link helps the rule: its M1 over the better mix (60/40) goes from 0.753 in the placebo to 0.786, a gap of 0.034
against a band of 0.020. H6 **holds**. It is still 21% below 60/40. In the history, the monthly real IMA-B 5 return
moves with the yield of the month before with slope 0.19 (t 3.7, R² 0.10), more than the 1/12 the model imposes. The
model shows what the link is worth if it holds; it does not test whether it holds.

![M1 with and without the link](assets/fig06-montecarlo.png)

## Robustness

**Variants, execution and costs.** None is chosen; the registered rule is the first line. "H1" is the rule's wealth
over the mix's in the accumulation account, "H2" the share of ten-year windows ahead.

| Variant | Mean fixed income target | H1 vs 40/60 | H1 vs 60/40 | H2 vs 40/60 | H2 vs 60/40 |
|---|---:|---:|---:|---:|---:|
| **registered: 3% to 7%** | 48.4% | 1.196 | 0.883 | 100% | 38.0% |
| limits 2% to 6% | 54.6% | 1.082 | 0.799 | 100% | 5.8% |
| limits 4% to 8% | 40.8% | 1.372 | 1.013 | 100% | 97.8% |
| steps of one point | 45.0% | 1.269 | 0.937 | 100% | 56.2% |
| signal one month later (D+1) | 48.4% | 1.215 | 0.897 | 100% | 38.0% |
| exchange costs 2× | 48.4% | 1.192 | 0.883 | 100% | 35.8% |
| exchange costs 3× | 48.4% | 1.189 | 0.883 | 100% | 34.3% |
| 5-year yield, from 2010-06 | 43.6% | 1.223 | 0.920 | 100% | 86.1% |
| registered, from 2010-06 | 45.4% | 1.208 | 0.908 | 100% | 64.6% |

Among the four rules on the full window, the less fixed income one holds on average, the more wealth it ends with, in a
sample where equity paid more than the bonds. The one variant that ends ahead of 60/40 (4% to 8%) has a mean
target of 40.8% fixed income, against the fixed 40% of that mix, and ends 1.3% ahead. Retirement M1 barely moves across the 3% to 7%, 2% to
6%, 4% to 8% and step rules (4.16 to 4.19).

![Wealth ratio by variant](assets/fig07-sensitivity.png)

**Before 2005** (descriptive, "proxy (backward-looking)": the signal is the Selic of the past 12 months over the IPCA
of the same months, until the market yield exists). In the 115 ten-year windows starting from 1996-01 to 2005-07 the
rule ended ahead of 40/60 in 44% (median ratio 0.999) and of 60/40 in 93% (median 1.059). The proxy was at or above 7%
in 93% of the months before August 2005, so in the proxy stretch the rule was almost always the 40/60 mix (the windows
run on into the market-yield years, where the yield was at or above 7% in 28% of the months). 93 months of IMA-B 5 and 48 of RSST are proxies
there.

**Gates** on the monthly excess of the rule over each mix, 21-year account, family n = 8:

| Gate | Over 40/60 (+1.13% a year) | Over 60/40 (-0.70% a year) |
|---|---|---|
| PBO below 0.5 (6 configurations) | pass (0.00) | pass (0.00) |
| Deflated Sharpe, p below 0.05 | fail (0.19) | fail (1.00) |
| Walk-forward, 6 of 8 windows positive | pass (6) | fail (2) |
| Bootstrap lower bound above zero | fail | fail |
| Sharpe positive at 2× and 3× costs | pass | fail |
| Passed | **3 of 5** | **1 of 5** |

H7 (at most 4 of 5) **holds**. The PBO is the same in both columns because it ranks the six configurations, not the
rule's excess over one mix; its pass says nothing specific about the rule. The 5-year-yield variant has a shorter window and stays out of the PBO matrix. The
registered power of the gates for this design is 0.0.

**Verdicts:** H1 fails, H2 fails, H3 holds, H4 fails, H5 fails, H6 holds, H7 holds.

## What changed vs the original study

The "original" is the finding of brazil/005 that motivated the rule.

| | brazil/005 | this study | why they differ |
|---|---|---|---|
| Question | 50% IMA-B 5 and 50% S&P against 100% S&P | a moving 20-60% against fixed 40/60 and 60/40, levered equity mix | a rule must be compared with holding still |
| Real rate used | Selic less IPCA of the past 12 months | 10-year market yield, known before the decision | the market yield looks forward and can be acted on |
| Sample | from 1996, with the 1996-2005 high-rate years | from 2005-08 | no market yield before; starts up to 2005 are only 5 windows here |
| Start up to 2005 / from 2006 | mix ahead in 100% / 17.6% of ten-year windows | rule ahead of 40/60 in 100% / 100%, of 60/40 in 0% / 39.4% | different pair of portfolios |
| What the rate explains | R² 0.51 of the ten-year difference, mix less S&P | R² 0.47 of the ten-year difference, IMA-B 5 less equity | close; here the signal is one that was available |
| What follows | the rate explains the difference | acting on it did not beat the mix with more equity | the rule's average bond share mattered more here than its timing |

The last line was a reading in the first version. The matched-weight control above, added after the first run, backs
it: against a fixed mix with its own mean equity share the rule ties over 21 years.

## Conclusion / what I'd run

**I would not run the rule.** It adds a signal, more taxable sales and a choice of limits, and what it delivered sits
between two portfolios that need none of that. The part of the idea that holds is the narrow one: the real yield says
a lot about what the bonds will pay. It is not evidence that moving the equity share with it adds return.

I would keep a fixed mix, chosen by how much equity one can hold through a fall, with new money to what is below
target, and the plan of [brazil/006](../006-brazil-lifecycle-glide-path/REPORT.md) for the life cycle. This study does
not say 60/40 is the right mix: it ended ahead because equity beat the bonds in this sample.

### Fund due diligence

Carried over from brazil/006, read on 2026-12-13.

| Fund | Role | Fee | Net assets | Index and notes | Source |
|---|---|---:|---|---|---|
| RSST (Return Stacked US Stocks & Managed Futures) | equity | 0.99% | US$ 522 million (2026-12-10) | About US$ 1 of US large caps plus US$ 1 of managed futures; since 2023-09; no closure notice on the issuer page | [issuer](https://www.returnstackedetfs.com/rsst/) |
| GDE (WisdomTree Efficient Gold Plus Equity) | equity | 0.20% | US$ 358 million (undated, page checked 2026-12-12) | US large caps plus gold futures; since 2022-03; no closure notice on the page | [StockAnalysis](https://stockanalysis.com/etf/gde/) |
| B5P211 (It Now IMA-B5 P2, Itau) | fixed income | 0.20% | R$ 4.9 billion (undated) | ANBIMA IMA-B 5 P2, a close relative of the IMA-B 5 used here; no closure notice | [ETFs Brasil](https://www.etfsbrasil.com.br/etfs/b5p211) |

The issuer pages of GDE and B5P211 refused automated reading; their figures and the absence of notices come from
aggregators. RSST and GDE are young funds; what is tested here is a simulation of their recipe.

## Caveats

- **The market real yield starts on 2005-07-18, less than six months before 2006, where brazil/005 saw the turn, and
  the sample is 21 years with five regimes.** It never saw the high-rate years before 2005 as a market price; only a backward-looking proxy exists
  there, and it is outside every verdict. A rule that switches sides at the right moment in such a sample can look good
  or bad by luck.
- **Overlapping windows.** 137 ten-year windows are about two independent decades. The ten-year t values and R² are not
  to be read as precision.
- **The matched-weight control was added after the first run.** It has no bar, is not in the registration and was run
  once, as described; the matched mix knows the mean of the window in advance.
- **Simulated equity.** RSST and GDE are simulations for most of the window; RSST's managed futures may not repeat.
- **One fixed income series** (IMA-B 5) in the portfolio; IMA-B 5+ only in the regressions. The index is not the ETF:
  tracking, bid-ask and whether 15% is the ETF's tax rate (it depends on the portfolio's average term) are not modelled
  or checked.
- **The Monte Carlo imposes its link** and replays the historical means. It links the yield to the bond only: equity is
  drawn without it, so the negative slope of equity in reais found above is not in the model.
- **The proxy signal looks ahead by some days:** the IPCA of month m-1 is published around the 10th of month m. It
  touches only the descriptive extension before 2005.
- **The 5-year yield has no quote from 2019-05-14 to 2019-08-16.** For that variant only, the last quote is carried
  over (end of May, June and July 2019). This was not in the registration.
- **Exchange spread** is outside the base case (the 2× and 3× costs stand for it), as are US estate tax and changes of
  tax law.
- **Monthly data.** The one-month delay is the only execution stress a monthly engine allows.
- **Bars written after the motivating finding was seen.**
- **No due diligence for the S&P 500, the trend series (KMLM, DBMF) or cash** used to extend the history: they are
  historical series here, not recommendations.

## Reproduce

```bash
uv run python studies/brazil/007-brazil-real-yield-tilt/src/run.py            # about a minute, 1 GB of memory
uv run python studies/brazil/007-brazil-real-yield-tilt/src/run.py --tables   # results/tables.md, no run
uv run pytest studies/brazil/007-brazil-real-yield-tilt/tests
```

The run reads the Tesouro Direto real curve (`tesouro`), ANBIMA's indices (`anbima`), PTAX, CDI, Selic, IPCA and the
IMA-B family (`bcb`) and the simulated US series of the reference site (`reference`) from the market store, and writes
nothing to the database. The matched-weight block is `summary.json` → `matched_weight`. Every number above is in `results/`, except the figures quoted from brazil/005 and the fund
table from brazil/006.

## References

- [brazil/005](../005-brazil-fixed-income-static/REPORT.md), [brazil/006](../006-brazil-lifecycle-glide-path/REPORT.md),
  brazil/000-brazilian-investor-brl, return-stacking/000-return-stacked-core.
- The private life-cycle study's review (read only), 2026-12, section on recalculation.
- [Decree 6,306/2007, compiled](https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306compilado.htm);
  Law 14,754/2023; ANBIMA IMA index family; Tesouro Direto historical prices and rates; Central Bank of Brazil, SGS
  series 1, 11, 12, 433, 12467, 12468.
- Newey, W. and West, K. (1987), heteroskedasticity and autocorrelation consistent covariance matrix.
