---
title: "With a Brazilian real rate of 3.5% to 5%, a 30-year saver's bad futures paid 27% to 71% more with inflation-linked bonds in the glide path than with 100% equity; a cheap Brazil, or history replayed, says the opposite"
slug: brazil/006-brazil-lifecycle-glide-path
date: 2026-12-13
status: draft
language: en
origin_post: none
series: brazil
asset_class: [us-etf, brazilian-fixed-income]
topics: [life-cycle, fixed-income, monte-carlo, withdrawal, currency]
related: [brazil/000-brazilian-investor-brl, brazil/005-brazil-fixed-income-static, return-stacking/000-return-stacked-core]
---

# Brazilian fixed income in the glide path: it pays while the real rate is high

All incomes below are **R$ thousand a year in today's money, per R$ 1,000 saved each month** (indexed by the IPCA).
**M1** is the 10th percentile, over 10,000 simulated lives, of the average yearly income of a 30-year retirement:
what a bad future pays. **M2** is the 10th percentile of the worst single year. Every M1 is the mean of 5 seeds;
± is its standard deviation across them.

**TL;DR**

- **It depends on the real rate you assume.** Save 30 years, then withdraw 4% of the wealth a year for 30. With a
  5% real rate the best plan with fixed income pays 28.99 ± 0.07 in M1 against 16.99 ± 0.35 for the same equity mix
  at 100% (1.71 times). With 3.5% it pays 21.48 ± 0.32 against 16.93 ± 0.34 (1.27 times).
- **The turning point is low, but real.** The 5% champion (20% equity) loses to 100% equity below a real rate of
  2.8%. With 3% real, no bond premium and 7% real S&P returns ("cheap Brazil"), 100% equity pays 29.88 against 16.95
  for the 5% champion and 23.28 for the 3.5% champion.
- **Replaying history, 100% equity wins by far.** With no adjustment of the means, the 5% champion pays 0.49 of what
  100% equity pays, although Brazilian real rates were higher than today's. The advantage of bonds above comes from
  the forward premises, chiefly from cutting the equity returns of the past.
- **You pay for the floor in the middle.** At 5% the median income is 43.3 with the champion and 54.4 with 100%
  equity. The bonds buy the bad futures, not the typical one.
- **Do not read the champion as a ranking.** Chosen on 1996-2010 and measured on 2011-2026, none of the 50 best
  plans stays among the 50 best (rank correlation -0.36). And the excess over 100% equity passes 1 of 5 gates.

## Why

A private life-cycle study (the "original study") concluded that a Brazilian with a monthly contribution should
hold about 60% inflation-linked bonds and 40% of a levered equity mix, all life. A review of it found 9 high and
medium problems. This study rebuilds it on the market store and the repository's engine, with those problems fixed,
and answers: **does Brazilian fixed income in the glide path give a better retirement income in the bad futures than
100% global equity, and under which real rate?**

There is no post behind it (`origin_post: none`). The original results were seen before the bars were written, so
the 14 hypotheses are **confirmations**, not independent tests. All 14 passed; read that as "the rebuild did not
overturn the original's direction under its premises", not as 14 pieces of evidence. `meta.yaml` lists every number
seen.

## Data & method

- **The life.** R$ 1,000 a month, indexed by the IPCA, for 20 or 30 years; then 30 years withdrawing 4% of the
  current net wealth each January into an account at the CDI. Equity share can change over the last 0, 5 or 10 years
  of saving (the glide path). Four retirement rebalance rules.
- **Money.** Dollar assets in reais at the PTAX, net of 30% US withholding on dividends; index sources net of real
  fund fees. Two tax compartments at 15%: foreign assets offset their own losses (Law 14,754/2023), Brazilian ETFs
  offset nothing. 1.1% on every real sent abroad (the IOF for an investment remittance, Decree 6,306/2007, art. 15-B,
  XXI-A, checked 2026-12-13) and 0.5% on every real brought back. No exchange spread (the cost stresses stand for it).
- **Grid.** 9 equity mixes (6 picked from 17 series and mixes, plus the S&P 500, the world and 45 RSST / 55 GDE),
  four Brazilian fixed income indices, three retirement fixed income choices, 0% to 100% equity while saving and
  retired, three glide lengths, four rules, two horizons: 89,048 distinct plans. The honest n is 89,068 with the
  screening.
- **Selection in two stages.** 200 paths for every plan, then 10,000 paths for the 300 best of each scenario and
  horizon. The seeds that select are not the seeds that report.
- **Paths.** Circular block bootstrap (12-month blocks) of 371 months, 1996-01 to 2026-11, with the means shifted to
  the premises and volatility, correlation and tails kept.

The two central scenarios differ only in the Brazilian real rate. What the premises imply, real, a year:

| Series | history 1996-2026 | 5% scenario | 3.5% scenario |
|---|---:|---:|---:|
| Selic | 7.3% | 5.0% | 3.5% |
| IMA-B 5 (up to 5 years) | 8.7% | 5.6% | 4.1% |
| IMA-B 5+ (above 5 years) | 9.5% | 6.1% | 4.5% |
| S&P 500 in dollars | 9.5% | 5.0% | 5.0% |
| RSST | 14.2% | 6.4% | 6.4% |
| GDE | 13.7% | 5.7% | 5.7% |

The other premises: half of each positive historical alpha removed, gold 1% real, the real exchange rate flat, a 1%
premium of IMA-B 5+ over the Selic. History is in reais; the premises of the S&P and gold are dollar returns.

**Proxy months**, of 371:

| Series | Months | Stand-in |
|---|---:|---|
| IMA-B 5, IMA-B, IMA-B 5+ | 93, to 2003-09 | CDI to 2001-12, then IMA-C |
| Selic (IMA-S) | 72, to 2001-12 | compounded daily Selic |
| Managed futures (DBMF) | 49, to 2000-01 | KMLM |
| RSST | 48, to 1999-12 | S&P + KMLM - cash |

RSST and GDE are simulated series of the reference site; RSST is about three years old as a fund. The stand-in for
RSST before 2000 has, on 2000-2026, a tracking error of 13.2% a year against that series (correlation 0.75, -0.5
points a year).

**Parity with the original (H1).** In legacy mode the rebuild lands within 0.6% of all 35 cells of the original
review's central table, with the same peak in every row.

## The two central scenarios

![Retirement income of the bad futures by equity share](assets/fig01-equity-line.png)

30+30, the 5% champion's equity mix (45 RSST / 55 GDE), fixed income and rule, constant share all life:

| Scenario, M1 | 0% equity | 20% | 40% | 60% | 80% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| 5% real rate | 26.98 | 28.99 | 27.29 | 24.08 | 20.36 | 16.99 |
| 3.5% real rate | 16.99 | 19.92 | 20.51 | 19.92 | 18.60 | 16.93 |
| 3% real rate | 14.66 | 17.64 | 18.70 | 18.74 | 18.05 | 16.91 |

The champions, one per scenario and horizon:

| Plan | Equity: saving → retired | Fixed income | Rule |
|---|---|---|---|
| 5% champion, 30+30 | 20% | IMA-B 5 | R4 (band, sells equity only) |
| 3.5% champion, 30+30 | 60% → 50% over the last 10 years | IMA-B 5+ | R4 |
| 5% champion, 20+30 | 20% | IMA-B 5 | R4 |
| 3.5% champion, 20+30 | 60% → 50% over the last 10 years | IMA-B 5+ | R4 |

The equity of all four is 45 RSST / 55 GDE, a levered mix (22.3% volatility in history).

| 30+30 | 5% champion | 3.5% champion | 100% 45/55 | 100% S&P 500 | 100% world |
|---|---:|---:|---:|---:|---:|
| M1, 5% scenario | 28.99 ± 0.07 | 26.80 ± 0.34 | 16.99 ± 0.35 | 10.73 ± 0.19 | 6.30 ± 0.09 |
| M1, 3.5% scenario | 19.92 ± 0.07 | 21.48 ± 0.32 | 16.93 ± 0.34 | 10.69 ± 0.19 | 6.28 ± 0.09 |
| M2, 5% scenario | 22.13 | 17.39 | 8.29 | 4.65 | 2.35 |
| M2, 3.5% scenario | 15.79 | 14.34 | 8.26 | 4.62 | 2.34 |
| Median income, 5% scenario | 43.3 | 55.1 | 54.4 | 35.7 | 17.3 |
| Wealth at retirement, p10, R$ thousand | 637 | 561 | 406 | 313 | 246 |
| Wealth at retirement, median, R$ thousand | 852 | 968 | 930 | 743 | 507 |

With 20 years of saving the 5% champion pays 14.37 ± 0.07 against 8.91 ± 0.13 for 100% equity (1.61 times), and the
3.5% champion, in its scenario, 11.17 ± 0.10 against 8.88 ± 0.13 (1.26 times).

![Real income by year of retirement](assets/fig07-income.png)

![Real net wealth](assets/fig08-wealth.png)

### A region, not a winner

The plans within two seed deviations of each champion:

| 30+30 region | Plans | Equity saving | Equity retired | Fixed income | Equity mix |
|---|---:|---|---|---|---|
| 5% scenario | 7 | 20% | 20% to 30% | IMA-B 5, IMA-B, IMA-B 5+ | 45/55 or Nasdaq 100 |
| 3.5% scenario | 22 | 40% to 60% | 40% to 50% | IMA-B 5+ | 45/55 |

The 20th plan of the 5% scenario is 0.9% below the 1st (H9). Which fixed income index and which of the two equity
mixes are not settled; the equity share is.

![5% scenario: best M1 by equity share](assets/fig02-grid-c5.png)

![3.5% scenario: best M1 by equity share](assets/fig03-grid-c35.png)

### If you do not know which rate to plan for

Each champion loses about 7% in the other's scenario: the 3.5% plan pays 26.80 instead of 28.99 at 5%, and the 5%
plan pays 19.92 instead of 21.48 at 3.5%.

## When fixed income stops paying

![Where fixed income stops paying](assets/fig04-turning-point.png)

M1 over that of the same equity at 100%, the other premises as in the 5% scenario:

| Real rate | 2% | 2.5% | 3% | 3.5% | 4% | 5% | 6% | 7% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Best of 0% to 80% equity | 1.01 | 1.04 | 1.11 | 1.21 | 1.33 | 1.71 | 2.21 | 3.04 |
| 5% champion (20% equity) | 0.83 | 0.93 | 1.04 | 1.18 | 1.33 | 1.71 | 2.21 | 2.88 |

The registered measure (the best allocation, H4) stays above 1 down to 2%, by a hair and at 80% equity. A plan
fixed today at 20% equity crosses 1 at 2.8% (this row was added after the first run, no bar). Today's Brazilian real
rates are far above that; 60 years of them is the assumption.

![What moves the champion's M1](assets/fig05-sensitivity.png)

Ratio of each champion to 100% of its equity mix, one premise moved at a time (low / high):

| Premise | 5% champion | 3.5% champion |
|---|---:|---:|
| base | 1.71 | 1.27 |
| real S&P return 3% / 7% | 2.59 / 1.08 | 1.61 / 0.97 |
| real dollar -1.5% / +1.5% a year | 2.42 / 1.17 | 1.55 / 1.02 |
| positive alpha removed 0% / 100% | 1.18 / 2.31 | 1.02 / 1.51 |
| bond premium 0% / 2% | 1.45 / 2.01 | 1.10 / 1.47 |
| gold 0% / 2% real | 1.91 / 1.51 | 1.35 / 1.18 |

The 3.5% champion's edge is thin: a 7% real S&P erases it, and keeping the historical alphas or a stronger dollar
leaves it at 1.02.

Stresses, M1:

| Scenario | 5% champion | 3.5% champion | 100% equity |
|---|---:|---:|---:|
| Cheap Brazil (3% rate, no premium, S&P 7%) | 16.95 | 23.28 | 29.88 |
| Alphas die, Brazil expensive (7% rate) | 45.30 | 29.44 | 11.62 |
| Weak dollar and weak stocks (S&P 3%) | 23.70 | 15.83 | 6.68 |
| History replayed, 1996-2026 | 108.8 | 183.8 | 221.2 |
| History replayed, 2003-10 on (no proxy bonds) | 59.6 | 108.3 | 164.3 |

In cheap Brazil the best constant allocation (80% equity, 27.4) is still 8% below 100% equity (H5).

## History in sequence

![Ten-year accumulations](assets/fig06-windows.png)

One account per start month, the 5% champion's saving years against 100% of its equity mix:

| Length | Windows | Champion ends ahead | Median wealth, champion / 100% | R² on the start conditions |
|---|---:|---:|---:|---:|
| 10 years | 252 | 36% | 0.72 | 0.75 |
| 15 years | 192 | 24% | 0.70 | 0.59 |
| 20 years | 132 | 0% | 0.46 | 0.55 |

Starting from 2003-10, with real bond data only, it never ends ahead (159, 99 and 39 windows). The R² is of a
regression of the log difference on the real Selic, the real exchange rate and the CAPE at the start: the higher the
real Selic, the better for the bonds. The windows overlap and hold about three independent decades.

Retirement is where the bonds help in history. With R$ 100 retired at each start month, the champion's 10th
percentile of average income is 4.19, 4.53 and 4.97 over 10, 15 and 20 years against 3.25, 3.49 and 4.10 for 100%
equity, and its worst year 3.53 against 2.20 or less.

## Out of sample

![First half's best plans in the second half](assets/fig09-out-of-sample.png)

The whole selection (screening included) repeated inside each half on its own history, with no shift of the means
(30+30):

| | 1996-2010 | 2011-2026 |
|---|---|---|
| Champion | 100% IMA-B 5+ (0% equity, mix RSST), R1 | 100% 45 RSST / 55 GDE |
| 50 best plans | 0% equity saving, 10% retired (median), all IMA-B 5+ | 80% saving, 100% retired (median) |
| First half's champion over 100% of its equity | 16.5 times | 0.02 times |

Rank correlation over 44,524 plans: -0.36. None of the first half's 50 best is among the second's (H8). The alphas
that favour a mix faded: RSST from +0.1% to -3.0% a year, VBR from +4.2% to -1.6%, MTUM from +3.5% to 0.0%. The
first half also holds most of the proxy months. History alone cannot choose the plan; the choice rests on the
premises.

## Robustness

**Rules** (5% champion, M1): R1 yearly both ways 28.52, R2 yearly equity to bonds 28.90, R3 band both ways 28.84, R4
band equity to bonds 28.99. R2 pays a higher average income than R1 on 73.6% of paths (H12). Selling equity only is
better than rebalancing both ways, by little.

**Fixed real withdrawal** (4% of the wealth at retirement, then indexed to inflation), share of paths ruined within
30 years, 5% scenario: 5% champion 0.002%, 3.5% champion 3.0%, 100% 45/55 12.4%, 100% S&P 22.9%.

**Withdrawal rate** 3% to 5%: the 5% champion's M1 goes from 25.35 to 31.27.

**Costs.** Both exchange costs at 2× and 3×, 5% scenario: champion 28.79 and 28.58, 100% equity 16.72 and 16.44.

**Block length** 6 and 24 months, 5% scenario: champion 29.60 and 28.07, 100% equity 16.60 and 16.67.

**Without the CDI proxy.** Using history from 2002-01 to set paths and means: 31.18 against 18.17 (1.72 times); from
2003-10, real data only: 31.52 against 16.71 (1.89 times). The proxy years do not create the result.

**Gates** on the monthly excess of the champion's retirement allocation over 100% of its equity mix, 1996-2026
(family n = 89,068). The excess lost 7.3% a year.

| Gate | Result |
|---|---|
| PBO below 0.5 (157 constant allocations) | pass (0.00) |
| Deflated Sharpe, p below 0.05 | fail (p = 1.00) |
| Walk-forward, 6 of 8 windows positive | fail (3 of 8) |
| Bootstrap lower bound above zero | fail |
| Sharpe positive at 2× and 3× costs | fail |
| Last 12 and 3 months (monitoring) | pass, pass |

It passes 1 of the 5 required (H13). The gates ask whether the plan *adds* return to 100% equity; it gives return up.
The registered power of the gates for this design is 0.0.

## What changed vs the original study

The original's 9 high and medium problems, plus two more, and what was done:

1. **One central real rate** → two, 5% and 3.5%, and the headline states which.
2. **Fixed income against 100% equity only in the central case** → in every scenario, with the review's table as a
   parity bar.
3. **The grid could not choose little equity** → 0% and 20% are in it.
4. **Duplicate plans inflated the count** → 89,048 distinct of 108,864.
5. **Winners picked and reported with few paths** → two stages; only 10,000-path numbers are reported.
6. **"Out of sample" with the same means imposed on both halves** → no shift. The rank correlation goes from 0.70 to
   -0.36.
7. **Proxy bonds in the whole window** → the real-data window beside it.
8. **No fixed real withdrawal** → added, with ruin rates.
9. **One block length** → 6, 12 and 24 months, circular.
10. **Selection and report on the same seeds; a ranking read off noise** → separate seeds, a deviation on every M1,
    a region instead of a ranking.
11. **CDI standing for the inflation indices in 1996-2001** → reported with and without.

Also fixed: the engine dropped the CDI account's interest in plans with no bond target, which cost a 100% equity
retirement about 3% of its income.

| 30+30, central, 5% real rate | original | rebuilt |
|---|---:|---:|
| Best plan: equity, fixed income | 40%, IMA-B 5+ | 20%, IMA-B 5 |
| Best plan: M1 / M2 | 28.81 / 19.08 | 28.99 / 22.13 |
| Best plan: median income / p10 wealth (R$ thousand) | 55.8 / 609 | 43.3 / 637 |
| 100% equity: M1 / M2 | 18.20 / 8.81 | 16.99 / 8.30 |
| 100% equity: median income / p10 wealth | 59.7 / 427 | 54.4 / 406 |
| 20+30: best against 100% equity, M1 | 14.67 / 9.42 | 14.37 / 8.91 |
| Accumulation windows won, 10 / 15 / 20 years | 38% / 30% / 32% | 36% / 24% / 0% |

The second to fifth rows compare different plans. From the original's own plan (45/55, IMA-B 5+, rule R4), one
change at a time, 5% scenario:

| M1 by constant equity share | 0% | 20% | 40% | 60% | 100% |
|---|---:|---:|---:|---:|---:|
| legacy mode | 22.34 | 27.43 | 28.86 | 26.83 | 18.26 |
| + circular blocks | 23.12 | 27.54 | 28.04 | 25.66 | 16.35 |
| + CDI leftover kept | 23.12 | 27.54 | 28.04 | 25.66 | 16.88 |
| + no offset of Brazilian losses | 23.12 | 27.54 | 28.04 | 25.66 | 16.88 |
| + report seeds (5 instead of 1) | 23.10 | 27.55 | 28.43 | 25.79 | 16.99 |

- **Circular blocks matter most.** The original's blocks did not wrap around, so the first and last months of the
  history were drawn less often. Wrapping lowers 100% equity from 18.26 to 16.35.
- **The offset of losses changes nothing** at the 10th percentile.
- **The original's plan is still good** (28.43); with IMA-B 5 and 20% equity the grid finds 28.99.

## Conclusion / what I'd run

**Yes, hold Brazilian fixed income in the glide path while you can buy a real rate of 3.5% or more, and treat it as
insurance that depends on that rate.** It raised the income of the bad futures and cut the chance of ruin in the
premises above. It did not raise the typical income, it did not beat 100% equity in replayed history, and in a cheap
Brazil it cost a lot.

Of the two champions I would run the **3.5% plan**, as a compromise, not as a tested rule:

- **Saving:** 60% equity (45 RSST / 55 GDE, so 27% RSST and 33% GDE), 40% IMA-B 5+, rebalanced yearly, new money
  to what is below target.
- **Last 10 years of saving:** move to 50% equity.
- **Retired:** withdraw 4% of the current wealth each January; when a band of 5 points is broken, sell equity only.

It gives up about 7% of M1 if the rate stays at 5%, and it does much better than the 5% plan in cheap Brazil (23.28
against 16.95) and in replayed history (183.8 against 108.8). It does worse if the alphas die and rates stay high.

### Fund due diligence

| Fund | Role | Fee | Net assets | Index and notes | Source |
|---|---|---:|---|---|---|
| RSST (Return Stacked US Stocks & Managed Futures) | equity | 0.99% | US$ 522 million (2026-12-10) | About US$ 1 of US large caps plus US$ 1 of managed futures; since 2023-09; no closure notice on the issuer page | [issuer](https://www.returnstackedetfs.com/rsst/), read 2026-12-13 |
| GDE (WisdomTree Efficient Gold Plus Equity) | equity | 0.20% | US$ 358 million (undated, page checked 2026-12-12) | US large caps plus gold futures; since 2022-03; no closure notice on the page | [StockAnalysis](https://stockanalysis.com/etf/gde/), read 2026-12-13 |
| IB5M11 (It Now IMA-B5+, Itau) | fixed income of the plan I'd run | 0.22% | R$ 934 million (undated, price of 2026-12-11) | ANBIMA IMA-B 5+; net outflow of R$ 51 million in 30 days; no closure notice | [ETFs Brasil](https://www.etfsbrasil.com.br/etfs/ib5m11), read 2026-12-13 |
| B5P211 (It Now IMA-B5 P2, Itau) | fixed income of the 5% champion | 0.20% | R$ 4.9 billion (undated) | ANBIMA IMA-B 5 P2, a close relative of the IMA-B 5 used here; no closure notice | [ETFs Brasil](https://www.etfsbrasil.com.br/etfs/b5p211), read 2026-12-13 |

The issuer pages of GDE, IB5M11 and B5P211 refused automated reading; their figures and the absence of notices come
from aggregators. RSST and GDE are young funds; what is tested here is a simulation of their recipe.

## Caveats

- **30 years of data for 60-year lives.** The bootstrap reshuffles 371 months in blocks. It cannot show a long
  secular regime or long mean reversion, at any block length.
- **The result is the premises.** The forward scenarios cut the past's equity returns (S&P 9.5% to 5% real) more
  than some will accept, and the replayed history says the opposite.
- **One high-rate country.** A 60-year real rate of 5% or 3.5% has no precedent to lean on; sovereign stress that
  raises the rate and hurts the bonds together is only in the history that was drawn.
- **Simulated equity.** RSST and GDE, about 90% of their history simulated; RSST's managed futures may not repeat.
- **Proxy bonds** in 93 of 371 months.
- **US estate tax** on US-listed ETFs held by a non-resident (above US$ 60,000) is not modelled, nor the exchange
  spread, bid-ask, tracking error or a change of tax law.
- **The fixed real withdrawal** applies 4% to each path's own wealth, not one common amount.
- **Monthly data,** trades at the month's close. A one-day delay does not apply to a monthly engine.
- **Bars written after the original results were seen.**

## Reproduce

```bash
uv run python studies/brazil/006-brazil-lifecycle-glide-path/src/run.py            # about 30 minutes on 22 processes, 9 GB of memory
uv run python studies/brazil/006-brazil-lifecycle-glide-path/src/run.py --tables   # results/tables.md, no run
uv run pytest studies/brazil/006-brazil-lifecycle-glide-path/tests
```

The run reads ANBIMA's indices (`anbima`), PTAX, CDI, Selic, IPCA and the IMA-B family (`bcb`), the CAPE
(`shiller`) and the simulated US series (`reference`) from the market store, and writes nothing to the database.
Finished batches are cached under `~/.cache/open-quant` (`OQ_STUDY_CACHE`), so an interrupted run resumes. Every
number above is in `results/`.

## References

- The original study and its review (private, read only), 2026-12.
- [Decree 6,306/2007, compiled](https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306compilado.htm);
  Law 14,754/2023; ANBIMA IMA index family; Central Bank of Brazil, SGS series 1, 11, 12, 433, 12466, 12467, 12468.
- brazil/000-brazilian-investor-brl, brazil/005-brazil-fixed-income-static, return-stacking/000-return-stacked-core;
  `oq_tools.retirement.brl_lifecycle`, `brl_scenarios`, `oq_tools.validation`.
