---
title: "With a Brazilian real rate of 3.5% to 5%, a 30-year saver's bad futures paid 27% to 71% more with inflation-linked bonds in the glide path than with 100% equity; a cheap Brazil, or history replayed, says the opposite"
slug: brazil/006-brazil-lifecycle-glide-path
date: 2026-12-13
status: published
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
  2.8%. With 3% real, no bond premium and 7% real S&P returns ("cheap Brazil"), 100% equity pays 29.88 ± 0.65 against
  16.95 ± 0.06 for the 5% champion and 23.28 ± 0.32 for the 3.5% champion.
- **Replaying history, 100% equity wins.** With no adjustment of the means, the 5% champion pays 0.49 of what 100%
  equity pays, and the best constant allocation with fixed income (80% equity) 0.88, although the real rate of that
  history (7.3% a year) was higher than either premise. The advantage of bonds above comes from the forward premises,
  chiefly from cutting the equity returns of the past.
- **You pay for the floor in the middle.** At 5% the median income is 43.3 with the champion and 54.4 with 100%
  equity. The bonds buy the bad futures, not the typical one.
- **Do not read the champion as a ranking.** Chosen on 1996-2010 and measured on 2011-2026, none of the 50 best
  plans stays among the 50 best (rank correlation -0.35). And the excess over 100% equity passes 1 of 5 gates.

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
  XXI-A, checked 2026-12-13) and 0.5% on every real brought back. The 0.5% is the original study's assumption: the IOF
  on the way back is 0.38% (art. 15-B, XXV, same date), so it errs slightly against the foreign assets. No exchange
  spread (the cost stresses stand for it).
- **Grid.** 9 equity mixes (6 picked from 17 series and mixes, plus the S&P 500, the world and 45 RSST / 55 GDE),
  four Brazilian fixed income indices, three retirement fixed income choices, 0% to 100% equity while saving and
  retired, three glide lengths, four rules, two horizons: 74,550 distinct plans, 74,570 trials with the 20 of the
  screening. The registration counted 89,048 and 89,068: it kept apart rules that cannot act differently (validation
  found it). The gates use the registered, larger n.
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
| S&P 500 | 9.5% | 5.0% | 5.0% |
| RSST | 14.2% | 6.4% | 6.4% |
| GDE | 13.7% | 5.7% | 5.7% |

The other premises: half of each positive historical alpha removed, gold 1% real, the real exchange rate flat, a 1%
premium of IMA-B 5+ over the Selic. The history column is in reais. The premises of the S&P and gold are dollar
returns, which with a flat real exchange rate are also the real returns in reais.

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
| 5% real rate | 26.98 ± 0.10 | 28.99 ± 0.07 | 27.29 ± 0.24 | 24.08 ± 0.32 | 20.36 ± 0.40 | 16.99 ± 0.35 |
| 3.5% real rate | 16.99 ± 0.08 | 19.92 ± 0.07 | 20.51 ± 0.17 | 19.92 ± 0.26 | 18.60 ± 0.36 | 16.93 ± 0.34 |
| 3% real rate | 14.66 ± 0.06 | 17.64 ± 0.05 | 18.70 ± 0.15 | 18.74 ± 0.26 | 18.05 ± 0.35 | 16.91 ± 0.34 |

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
| 3.5% scenario | 23 | 40% to 60% | 40% to 50% | IMA-B 5+ | 45/55 (one plan with RSST alone) |

The 20th plan of the 5% scenario is 0.9% below the 1st (H9). Which fixed income index and which of the two equity
mixes are not settled; the equity share is.

The two maps below show, for each pair of equity shares, the plan that did best in the first pass (200 paths),
measured on the 10,000 report paths.

![5% scenario: best M1 by equity share](assets/fig02-grid-c5.png)

![3.5% scenario: best M1 by equity share](assets/fig03-grid-c35.png)

### If you do not know which rate to plan for

Each champion loses about 7% in the other's scenario: the 3.5% plan pays 26.80 ± 0.34 instead of 28.99 ± 0.07 at 5%,
and the 5% plan pays 19.92 ± 0.07 instead of 21.48 ± 0.32 at 3.5%.

## When fixed income stops paying

![Where fixed income stops paying](assets/fig04-turning-point.png)

M1 over that of the same equity at 100%, the other premises as in the 5% scenario:

| Real rate | 2% | 2.5% | 3% | 3.5% | 4% | 5% | 6% | 7% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Best of 0% to 80% equity | 1.01 ± 0.00 | 1.04 ± 0.01 | 1.11 ± 0.01 | 1.21 ± 0.02 | 1.33 ± 0.02 | 1.71 ± 0.03 | 2.21 ± 0.04 | 3.04 ± 0.06 |
| 5% champion (20% equity) | 0.83 ± 0.01 | 0.93 ± 0.02 | 1.04 ± 0.02 | 1.18 ± 0.02 | 1.33 ± 0.02 | 1.71 ± 0.03 | 2.21 ± 0.04 | 2.88 ± 0.06 |

The ± is the standard deviation of the ratio across seeds. The registered measure (the best allocation, H4) stays
above 1 down to 2%, by a hair and at 80% equity; at a 3% rate with no bond premium it is 1.03 (H4's second bar: at
most 1.05). A plan fixed today at 20% equity crosses 1 at 2.8% (this row was added after the first run, no bar). The
history's real Selic (7.3% a year) was above all this; a real rate held for 60 years is the assumption.

![What moves the champion's M1](assets/fig05-sensitivity.png)

Ratio of each champion to 100% of its equity mix, one premise moved at a time (low / high):

| Premise | 5% champion | 3.5% champion |
|---|---:|---:|
| base | 1.71 ± 0.03 | 1.27 ± 0.01 |
| real S&P return 3% / 7% | 2.59 ± 0.04 / 1.08 ± 0.02 | 1.61 ± 0.01 / 0.97 ± 0.01 |
| real dollar -1.5% / +1.5% a year | 2.42 ± 0.04 / 1.17 ± 0.02 | 1.55 ± 0.01 / 1.02 ± 0.01 |
| positive alpha removed 0% / 100% | 1.18 ± 0.02 / 2.31 ± 0.04 | 1.01 ± 0.01 / 1.51 ± 0.01 |
| bond premium 0% / 2% | 1.45 ± 0.03 / 2.01 ± 0.04 | 1.10 ± 0.01 / 1.47 ± 0.01 |
| gold 0% / 2% real | 1.91 ± 0.03 / 1.51 ± 0.03 | 1.35 ± 0.01 / 1.18 ± 0.01 |

The 3.5% champion's edge is thin: a 7% real S&P erases it, and a stronger dollar or keeping the historical alphas
leaves it at 1.02 or 1.01.

Stresses, M1:

| Scenario | 5% champion | 3.5% champion | 100% equity |
|---|---:|---:|---:|
| Cheap Brazil (3% rate, no premium, S&P 7%) | 16.95 ± 0.06 | 23.28 ± 0.32 | 29.88 ± 0.65 |
| Alphas die, Brazil expensive (7% rate) | 45.30 ± 0.08 | 29.44 ± 0.34 | 11.62 ± 0.20 |
| Weak dollar and weak stocks (S&P 3%) | 23.70 ± 0.05 | 15.83 ± 0.15 | 6.68 ± 0.10 |
| History replayed, 1996-2026 | 108.80 ± 0.44 | 183.75 ± 3.61 | 221.18 ± 5.37 |
| History replayed, 2003-10 on (no proxy bonds) | 59.56 ± 0.44 | 108.28 ± 0.86 | 164.29 ± 2.07 |

In cheap Brazil the best constant allocation (80% equity, 27.43 ± 0.53) is still 8% below 100% equity (H5).

## History in sequence

![Ten-year accumulations](assets/fig06-windows.png)

One account per start month, the 5% champion's saving years against 100% of its equity mix:

| Length | Windows | Champion ends ahead | Median wealth, champion / 100% | R² on the start conditions |
|---|---:|---:|---:|---:|
| 10 years | 252 | 36% | 0.72 | 0.75 |
| 15 years | 192 | 24% | 0.70 | 0.59 |
| 20 years | 132 | 0% | 0.46 | 0.55 |

Starting from 2003-10, with real bond data only (a cut that was not registered), it never ends ahead (159, 99 and 39
windows). The R² is of a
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
| Champion | 100% IMA-B 5+ (0% equity) | 100% 45 RSST / 55 GDE |
| 50 best plans | 0% equity saving, 10% retired (median), all IMA-B 5+ | 80% saving, 100% retired (median) |
| First half's champion over 100% of its equity | 16.5 times | 0.02 times |

Rank correlation over 37,275 plans: -0.35. None of the first half's 50 best is among the second's (H8). The
annual alpha of every series against the S&P, ex-US, gold, managed futures and Treasuries (from its
recipe or a regression), in each half:

| Series | 1996-2010 | 2011-2026 | Series | 1996-2010 | 2011-2026 |
|---|---:|---:|---|---:|---:|
| RSST | +0.1% | -3.0% | NTSD | -1.1% | +8.0% |
| GDE | +0.3% | +0.0% | NTSI | -0.3% | +0.9% |
| VBR | +4.2% | -1.6% | NTSX | +0.0% | -0.1% |
| MTUM | +3.5% | -0.0% | RSSB | -0.3% | -1.0% |
| QQQ | +2.8% | +1.9% | SPMO | +1.5% | +1.1% |
| VT | +0.5% | -0.4% | USMV | +0.5% | +0.8% |
| VTV | +0.6% | +1.0% | | | |

The S&P, ex-US, gold and managed-futures series are the factors themselves. The first half also holds most of the
proxy months. History alone cannot choose the plan; the choice rests on the premises.

## Robustness

**Rules** (5% champion, M1): R1 yearly both ways 28.52 ± 0.07, R2 yearly equity to bonds 28.90 ± 0.07, R3 band both
ways 28.84 ± 0.09, R4 band equity to bonds 28.99 ± 0.07. R2 pays a higher average income than R1 on 73.6% of paths
(H12). Selling equity only is better than rebalancing both ways, by little.

**Fixed real withdrawal** (4% of the wealth at retirement, then indexed to inflation), 5% scenario:

| Plan, 30+30 | M1 | Paths ruined within 30 years |
|---|---:|---:|
| 5% champion | 24.41 ± 0.09 | 0.002% |
| 3.5% champion | 21.43 ± 0.11 | 1.3% |
| 100% 45 RSST / 55 GDE | 14.75 ± 0.18 | 12.4% |
| 100% S&P 500 | 10.75 ± 0.11 | 22.9% |

**Withdrawal rate** 3% to 5%: the 5% champion's M1 goes from 25.35 ± 0.06 to 31.27 ± 0.09.

**Costs.** Both exchange costs at 2× and 3×, 5% scenario: champion 28.78 ± 0.06 and 28.58 ± 0.07, 100% equity
16.72 ± 0.34 and 16.44 ± 0.34.

**Block length** 6 and 24 months, 5% scenario: champion 29.60 ± 0.20 and 28.07 ± 0.19, 100% equity 16.60 ± 0.27 and
16.67 ± 0.17.

**Without the CDI proxy.** Using history from 2002-01 to set paths and means: 31.18 ± 0.07 against 18.17 ± 0.17 (1.72
times); from 2003-10, real data only: 31.52 ± 0.19 against 16.71 ± 0.22 (1.89 times). The proxy years do not create
the result.

**One-day delay.** It does not apply: the engine is monthly and trades at the close of the month in which it decides.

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

What was done about the original review's 9 high and medium problems, and three more the task added:

1. **One central real rate, and the premise dominates** → two, 5% and 3.5%, and the headline states which.
2. **"Out of sample" with the same means imposed on both halves** → no shift. The rank correlation goes from 0.70 to
   -0.35.
3. **Out of sample run with an older version of the model** → the whole selection reruns inside each half with the
   current rules.
4. **Winners picked and reported with few paths** → two stages; only 10,000-path numbers are reported.
5. **Proxy bonds in the whole window** → reported with and without (from 2002-01 and from 2003-10).
6. **Duplicate plans** → 74,550 distinct plans, one per behaviour.
7. **One block length** → 6, 12 and 24 months, circular; 30 years still cannot test long blocks.
8. **A fragile rule for cutting alpha** → not redesigned: one function now applies it to every asset, with its patch
   for exposure above 1 and tests.
9. **A percentage withdrawal can never be ruined** → a fixed real withdrawal beside it, with ruin rates.
10. **Added: fixed income against 100% equity only in the central case** → in every scenario, with the review's table
    as a parity bar.
11. **Added: a grid that could not choose little equity** → 0% and 20% are in it.
12. **Added: selection and report on the same seeds, a ranking read off noise** → separate seeds, a deviation on the
    reported M1, a region instead of a ranking.

| 30+30, central, 5% real rate | original | rebuilt |
|---|---:|---:|
| Best plan: equity, fixed income | 40%, IMA-B 5+ | 20%, IMA-B 5 |
| Best plan: M1 / M2 | 28.81 / 19.08 | 28.99 ± 0.07 / 22.13 |
| Best plan: median income / p10 wealth (R$ thousand) | 55.8 / 609 | 43.3 / 637 |
| 100% equity: M1 / M2 | 18.20 / 8.81 | 16.99 ± 0.35 / 8.29 |
| 100% equity: median income / p10 wealth | 59.7 / 427 | 54.4 / 406 |
| 20+30: best against 100% equity, M1 | 14.67 / 9.42 | 14.37 ± 0.07 / 8.91 ± 0.13 |
| Accumulation windows won, 10 / 15 / 20 years | 38% / 30% / 32% | 36% / 24% / 0% |

The rows about the best plan compare different plans (the 20+30 and accumulation rows too, in their best-plan
figure); those about 100% equity, the same plan. From the original's own plan (45/55, IMA-B 5+, rule R4), one change
at a time, 5% scenario:

| M1 by constant equity share | 0% | 20% | 40% | 60% | 100% |
|---|---:|---:|---:|---:|---:|
| legacy mode | 22.34 | 27.43 | 28.86 | 26.83 | 18.26 |
| + circular blocks | 23.12 | 27.54 | 28.04 | 25.66 | 16.35 |
| + CDI leftover kept | 23.12 | 27.54 | 28.04 | 25.66 | 16.88 |
| + no offset of Brazilian losses | 23.12 | 27.54 | 28.04 | 25.66 | 16.88 |
| + report seeds (5 instead of 1) | 23.10 ± 0.17 | 27.55 ± 0.27 | 28.43 ± 0.30 | 25.79 ± 0.40 | 16.99 ± 0.35 |

The first four rows use a single seed, the original's.

- **Circular blocks matter most.** The original's blocks did not wrap around, so the first and last months of the
  history were drawn less often. Wrapping lowers 100% equity from 18.26 to 16.35.
- **The offset of losses changes nothing** at the 10th percentile.
- **The original's plan is still good** (28.43 ± 0.30); with IMA-B 5 and 20% equity the grid finds 28.99 ± 0.07.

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
± 0.32 against 16.95 ± 0.06) and in replayed history (183.75 ± 3.61 against 108.80 ± 0.44). It does worse if the alphas die and rates stay high.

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
- **No due diligence for QQQ, the S&P 500, the world fund (VT), VBR, MTUM or any other series** outside the table
  above: they are historical series here, not recommendations.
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
