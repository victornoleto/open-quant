---
title: "Picking B3 stocks by dividend growth returned 5.6% a year over 2014-2026 against 9.4% for the Ibovespa and 10.1% for DIVO11, and the ranking behind it cannot be rebuilt from the exchange's own data"
slug: brazil/003-b3-dividend-growth
date: 2026-12-12
status: published
language: en
origin_post:
  url: https://www.reddit.com/r/investimentos/comments/13a0yzd/as_10_maiores_com_maior_cagr_de_dividendos_nos/
  id: 13a0yzd
  date: 2023-05-06
series: brazil
asset_class: [br-equity]
topics: [dividends, stock-selection, survivorship, data-quality]
related: [brazil/002-us-vs-ewz]
---

# Picking B3 stocks by dividend growth returned 5.6% a year over 2014-2026 against 9.4% for the Ibovespa and 10.1% for DIVO11, and the ranking behind it cannot be rebuilt from the exchange's own data

**TL;DR**

- The post's formula (first-to-last-year growth of dividends per share) with a 10-year lookback, on the top 10 of the 100 most liquid B3 stocks of each year, returned **5.55% a year** from 2013-12-30 to 2026-12-10, against **9.44%** for the Ibovespa and **10.13%** for DIVO11. It passes 1 of the 5 required gates.
- Of the 12 registered variants, 2 beat the Ibovespa, both with a 5-year lookback (11.11% and 10.97%). Picking one of them now would be picking after the fact.
- The comments' fix (least-squares growth, a payment every year) helps: 7.14% against 5.55%, still under both benchmarks. In the 10-year endpoint and least-squares runs, the gain comes from the "paid every year" filter.
- The same rule on **today's list of tickers** returns 11.54% and would look like a win. The 5.98 points a year come from dropping every name that no longer trades, whether it failed, merged, converted or was renamed.
- The headline portfolio itself holds three picks whose growth is a unit artifact of the data; replacing them lowers it to 4.97%, so these three artifacts do not explain the loss to the index.
- The exchange's dividend and split data are not enough for the post's table: 4 of its 10 tickers reproduce within 2 points, and none of its 10 is in the rebuilt top 10, which is filled by artifacts of missing share events.

## Why

The post ranked B3 stocks by the compound annual growth of their yearly dividends per share and listed ten names (CLSC3 27.0% a year, FESA4 26.4%, CGAS5 26.1%, RAPT4 21.4%, PETR4 and PETR3 21.2%, GGBR3 19.9%, RAPT3 19.6%, BBAS3 19.2%, ITSA3 18.8%). It had no portfolio. The question a ranking like that invites is whether buying those names beats what the investor would hold otherwise. Two comments asked for corrections: fit a line through every year instead of using the first and last one, and check that the company did not stop paying in between.

## Data & method

Hypotheses, bars, the 12 configurations and the split rules were committed in `meta.yaml` before the first run.

- **Bars:** the B3 historical quotes, 1998 to 2026-12-10, raw, delisted tickers included (2,561 share and unit tickers).
- **Dividends and splits:** the B3 listed-companies API (491 tickers with dividends, 382 with splits). Amounts are gross; interest on equity is added to dividends.
- **Splits are completed from the tape.** A close at or below 0.60 times or at or above 1.70 times the one before is a candidate. It is a quote error if it reverses the next session; it takes a recorded event dated within 3 business days; else it becomes an inferred split when the implied multiplier is within 10% of a usual factor, the price level holds for 5 sessions and the traded shares move the same way; else it stays unexplained and is kept as a real price move.
- **Total return per share:** price change times the share multiplier, plus the cash of the ex date.
- **Universe, point in time:** on the last session of each year, the 100 most liquid issuers (median daily traded value) among tickers traded on at least 80% of the sessions.
- **Portfolio:** ten names, equal weight, bought at that close and held a year; 10 bps per side. A stock that stops trading is sold at the next formation at its last value.
- **Grid:** {endpoint formula, least-squares slope of log dividends} x lookback {5, 10, 15 years} x {no filter, paid every year}. The headline uses the post's formula: endpoint, 10 years, no filter.
- **Benchmarks:** the Ibovespa, a total return index by the B3 methodology (August 2020, section 2), DIVO11 (a fund that reinvests the dividends of the IDIV index) and the 100-stock universe at equal weight (price only for a name with no dividend series). As a data check, BOVA11 returned 8.51% a year against 8.62% for the index from 2008-12-30.

## Parity with the post

![The post's ten tickers](assets/fig03-parity.png)

| ticker | first year | post | rebuilt | first-year DPS | 2022 DPS |
|---|---|---|---|---|---|
| CLSC3 | 2000 | 27.0% | 32.7% | 0.009 | 4.67 |
| FESA4 | 1999 | 26.4% | 28.2% | 0.018 | 5.44 |
| CGAS5 | 2002 | 26.1% | 26.3% | 0.14 | 15.40 |
| RAPT4 | 1999 | 21.4% | 22.7% | 0.008 | 0.86 |
| PETR4 | 2000 | 21.2% | 26.1% | 0.10 | 16.77 |
| PETR3 | 2000 | 21.2% | 26.1% | 0.10 | 16.77 |
| GGBR3 | 2001 | 19.9% | 4.8% | 1.36 | 3.63 |
| RAPT3 | 2001 | 19.6% | 18.7% | 0.023 | 0.86 |
| BBAS3 | 1999 | 19.2% | 16.2% | 0.13 | 4.17 |
| ITSA3 | 1999 | 18.8% | 9.0% | 0.085 | 0.61 |

Dividends per share (DPS) are on the share basis of the post's date. The post's comment on WEGE3 (15.7% from 2005 to 2022) rebuilds at 14.3%.

- **GGBR3** has the same 2022 total as the post (3.63) and a first year 17 times larger (1.36 against 0.08). The series records only a reverse split (2003) and a bonus issued after the post (2024), which points to share events that the post's source restates for and this series does not have.
- **PETR3 and PETR4** differ in the last year: 16.77 per share paid in 2022 here, 6.90 in the post. The cause was not established.
- **The rebuilt top 10 is not usable.** BEES3, EGIE3, EMAE3, LEVE3, EQPA3, TASA3, CRPG3, CRPG6, TASA4 and LUXM3 show growth of 48% to 76% a year. All ten start from less than R$ 0.001 per share, and each either has bars that begin after its first dividend (EGIE3's ticker starts in 2016, its dividends in 2002) or has unexplained jumps on the tape. A reverse split that is neither recorded nor visible in the bars leaves the old amounts a thousand times too small. The post's 5 and 10 year lists (RADL3 41.9%, JBSS3 39.0%, ...) do not reappear either: none of their names is in the first ten of the rebuilt lists of the same lengths.

H1 fails: 4 of 10 tickers within 2 points (bar: 7) and 0 of the post's names in the rebuilt top 10 (bar: 5).

## The portfolio against the Ibovespa and DIVO11

![Equity curves](assets/fig01-equity.png)

| 2013-12-30 to 2026-12-10 | CAGR | volatility | max drawdown | R$ 1 became |
|---|---|---|---|---|
| Dividend growth, the post's formula, 10 years | 5.55% | 23.7% | -50.3% | 2.01 |
| Least squares, paid every year | 7.14% | 24.0% | -50.9% | 2.44 |
| Universe, equal weight (see below) | 7.96% | 23.9% | -47.1% | 2.70 |
| Ibovespa | 9.44% | 23.6% | -46.8% | 3.21 |
| DIVO11 | 10.13% | 22.6% | -56.4% | 3.49 |

The equal-weight row understates the universe: 39 of its 100 names in 2013 (11 in 2025) have no dividend series and count with their price alone. Restricted to the names that have one, it returns 9.06% a year (added after the validation round).

The headline changes 5.4 of its 10 names a year. It beat the Ibovespa in 6 of the 13 calendar years (2026 to 10 December). After its first year it was never ahead of the index on a cumulative basis, and it ends at 0.63 of the index's wealth.

![Relative equity](assets/fig02-relative-equity.png)

Share of holding periods (entering on each session) in which the headline ends ahead:

| | 1 year | 3 years | 5 years |
|---|---|---|---|
| over the Ibovespa | 37.3% | 33.0% | 37.6% |
| over DIVO11 | 33.3% | 12.6% | 0.5% |

The windows overlap: the 5-year ones amount to 2.5 independent periods.

![The 12 selections](assets/fig04-grid.png)

| lookback | endpoint | endpoint, paid every year | least squares | least squares, paid every year |
|---|---|---|---|---|
| 5 years | 11.11% | 10.97% | 4.83% | 4.72% |
| 10 years | 5.55% | 7.58% | 4.81% | 7.14% |
| 15 years | 8.81% | 7.27% | 6.28% | 7.67% |

Verdicts: **H2** fails (-3.89 points a year against the Ibovespa), **H3** fails (-4.57 against DIVO11), **H4** passes (+1.58 over the headline), **H5** fails (37.6% of five-year windows, bar 50%).

On H4, the least-squares formula alone lowers the 10-year result (4.81% against 5.55%); the filter alone raises it (7.58%). The pattern does not hold at every lookback: at 5 years the least-squares runs are far below the endpoint ones.

## Today's list against the universe of the time

![Universe of the time against today's list](assets/fig06-survivorship.png)

The same rule restricted to tickers that still have a bar in 2026 returns **11.54%** a year, 2.10 points above the Ibovespa, against 5.55% on the universe of each year. **H6** passes (+5.98 points, bar +1.0).

The gap is not a count of failures. The names the headline held that have no bar in 2026 are PCAR4 (last bar 2020-02-28), VIVT4 (2020-11-20), VALE5 (2017-11-24), CESP6 (2022-03-25), BRFS3 (2025-09-22) and CPLE6 (2025-11-07); this study does not classify why each stopped, and renames and class conversions are counted with the rest.

The point-in-time figure is not free of survivorship bias itself. The dividend series come from the companies the exchange lists today: in the 2013 universe, 47 of the 52 names still trading have a series, against 14 of the 48 that are gone ("gone" includes renamed tickers). A stock without a series cannot be picked. How much that changes the result, and in which direction, was not measured. Coverage of the 100-stock universe rises from 31 names in 1999 to 61 in 2013 and 89 in 2025 (`results/universe.csv`).

## The split residual

![Jumps by year and class](assets/fig05-jumps.png)

| candidates | all share tickers | stocks of the universe of the year |
|---|---|---|
| total | 4,547 | 296 |
| recorded event | 373 | 85 |
| inferred split | 504 | 100 |
| quote error | 537 | 27 |
| unexplained | 3,133 (68.9%) | 84 (28.4%) |

- **Inferred splits matter.** With recorded events only, the headline returns 3.53% instead of 5.55%, and 9 of the 13 formations change.
- **Against another source.** Of the 279 inferred events since 2010 (all share tickers), 22 have both dates in the kaggle Brazilian equity set, and its adjusted close shows no jump on 16 (73%). On the stocks of the universe it is 9 of 9 (of 37 inferred).
- **The residual is large by the registered definition, and H7 fails.** Setting every unexplained jump to zero moves the headline from 5.55% to 7.05% (+1.50 points, bar 0.5), and 28.4% of the universe's candidates are unexplained (bar 10%).
- **What is behind that 1.50.** The headline held two unexplained jumps in 13 years, both on 2026-10-26: MGLU3 (-58%) and CYRE3 (-45%), on a day the Ibovespa fell 13.9%. They read as market moves and not as missing splits, so zeroing them removes a real loss. The class "unexplained" mixes crashes with missing events, and this rule cannot separate them.
- **Recorded events can be wrong too.** 9 recorded events have a factor the tape does not show, and 33 recorded factors leave the jump unexplained (BEES3 on 2012-08-20: a factor of 1,000 on a price that fell 11 times). None of the 12 configurations held one of these. The longer window from 2008 held one (ITUB4, 2011-11-01, a 0.01 factor with no jump): it returns 7.88% with it and 8.76% without, against 8.62% for the Ibovespa.

## Unit artifacts inside the headline

The first portfolio is not clean. At the end of 2013 the first pick is BBDC4, with a growth signal of 155% a year (R$ 0.00007 per share in 2003 to R$ 0.80 in 2013), and the second is VIVT4, with 88%; VIVT4 is picked again in 2014 with 82%. First-year amounts that small are old-era values that no share event in the data restates. Replacing those three picks with the next names of the ranking gives **4.97% a year** instead of 5.55% (chosen by hand after the validation round, so descriptive only).

## The dividend data source as a check

One ticker of the dividend data source is in the store (PETR3, 1998-03-16 to 2026-06-12). This study's total return grows 18.14% a year and the source's adjusted close 15.65%: a 2.48 point gap against a tolerance of 0.5, so **the check fails**. On the price alone, restated by the same share events, PETR3 grows 10.60%: dividends add 7.54 points here and 5.06 there. Daily returns differ by more than 5% on 13 days; on the largest (2022-08-12, a 17% gap) the exchange series has a dividend of R$ 6.73 and the source's adjusted close does not adjust that day. Which of the two is right over the whole history was not established.

## Robustness

| headline, variant | CAGR | gap to the Ibovespa | max drawdown |
|---|---|---|---|
| base | 5.55% | -3.89 | -50.3% |
| costs 2x | 5.44% | -4.00 | -50.5% |
| costs 3x | 5.33% | -4.11 | -50.6% |
| trade at the next open | 5.60% | -3.84 | -50.3% |
| top 20 | 8.47% | -0.97 | -40.8% |
| recorded splits only | 3.53% | -5.91 | -52.8% |
| unexplained jumps set to zero | 7.05% | -2.39 | -50.3% |
| contradicted recorded events dropped | 6.13% | -3.31 | -49.0% |
| three artifact picks replaced | 4.97% | -4.47 | -50.2% |
| today's list | 11.54% | +2.10 | -45.6% |
| from 2008-12-30 | 7.88% | -0.74 | -56.6% |
| 5-year lookback from 2003-12-30 | 13.30% | +4.15 | -56.4% |

The last two use their own windows. "Contradicted recorded events dropped" and "three artifact picks replaced" were added after the first run and are descriptive. H4 keeps its sign under costs 2x and 3x (+1.61, +1.65) and at the next open (+1.58).

**Gates** on the daily excess over the Ibovespa: the probability of backtest overfitting passes (0.32, over the 12 configurations). The deflated Sharpe ratio fails (p 0.997 at the family's n of 12), walk-forward fails (3 of 8 windows positive), the bootstrap fails (lower bound of the Sharpe -1.06) and cost stress fails (the excess Sharpe is already -0.31 at base cost). The monitoring numbers are -2.2% over 12 months and +10.1% over 3. **H8** passes (1 of 5, bar at most 4). The registered power of the gates is 0.004, so a failure was the expected outcome and says little on its own; the negative excess says more.

## What changed vs the original post

| item | post (2023-05-06) | this study | why |
|---|---|---|---|
| Lookback | every name with at least 20 years from its first payment | 10 years before each formation (5 and 15 in the grid) | a portfolio needs one rule for every year |
| Deliverable | a ranking table | a portfolio formed every year, against two benchmarks | the ranking is only useful if holding it works |
| Data | the post's own app, source not stated | B3 quotes, dividends and splits | reproducible; the post's source cannot be queried from this repository |
| Share events | not described | recorded events plus a jump rule | the exchange series is incomplete |
| Universe | stocks in the app's database | the 100 most liquid of each year, delisted included | survivorship |
| Growth formula | first and last year | that, and least squares, with and without a payment every year | two comments |
| CGAS5, FESA4, RAPT4, RAPT3 | 26.1%, 26.4%, 21.4%, 19.6% | 26.3%, 28.2%, 22.7%, 18.7% | within 2 points |
| CLSC3, PETR3, PETR4, GGBR3, BBAS3, ITSA3 | 27.0%, 21.2%, 21.2%, 19.9%, 19.2%, 18.8% | 32.7%, 26.1%, 26.1%, 4.8%, 16.2%, 9.0% | off by 3 to 15 points; for GGBR3 likely missing share events, for PETR not established |
| Extraordinary dividends | raised in a comment (Petrobras) | not filtered | no registered rule for it |

## Conclusion / what I'd run

I would not run this selection. It lost to the Ibovespa by 3.89 points a year and to DIVO11 by 4.57, with a similar volatility, and the same rule looks good only when it is restricted to tickers that still trade today. For Brazilian equity, an index fund is the alternative the numbers support over this rule. DIVO11 returned more than the Ibovespa in this window with a deeper drawdown; that difference was not tested.

| fund | fee | size | index | dividends | source |
|---|---|---|---|---|---|
| BOVA11 (BlackRock iShares, since 2008-11-28) | 0.10% a year | R$ 16.5 billion (2026-12-10) | Ibovespa | reinvested | BlackRock Brazil product page, data of 2026-12-10, read 2026-12-12 |
| DIVO11 (Itau It Now, since 2012-01-31) | 0.50% a year, total maximum | R$ 1.28 billion, average of 3 years | IDIV | reinvested | fund fact sheet of 2026-11-30, read 2026-12-12 |

Closure risk: none is visible at these sizes.

## Caveats

- **The split residual is large** (H7). The next step is better corporate-action data from the dividend data source, after reading its terms of use.
- **Missing share events bias the signal.** Bonus issues too small to be candidates, and reverse splits older than a ticker's bars, cannot be inferred. They distort the dividend growth of the affected names and therefore which stocks are picked.
- **Dividend coverage is survivor-biased** (see Today's list against the universe of the time). No dividend series for RIAA, BIGF, MULT, NEOE, ORVR, SMRT and CGOS; no split series for PSSA, ARTR, CESP and FLCL. A renamed ticker stops as if delisted and its old history has no dividends.
- **Delisting return is zero**: the last value is carried to the next formation. A company that went to nothing after its last bar is flattered, and a share that stopped trading sits still until then (PCAR4, held from the 2019 formation, is flat from 2020-02-28 to the end of that year).
- **Unit artifacts reach the portfolios** (see above); only the three largest of the headline were replaced, so smaller ones may remain.
- **The registered list of missing series is partly wrong** (`meta.yaml`): PSSA3 does have dividends (it lacks splits) and CGOS has neither.
- **Taxes are not modelled**: the 15% withholding on interest on equity and the tax on sales would lower the selection's result.
- **The vendor check is one ticker**, and it fails.
- **The jump rule reads bars after the event** (up to 19 sessions) to confirm a split. It is data cleaning, not part of the signal, but a formation inside that stretch uses it.
- **Ex dates** are the last day with the right plus one business day; exchange holidays are ignored.
- **The single stocks named here are history, not recommendations.** No due diligence was done on any of them.
- **One country, one 13-year window.** The longer windows start in thinner data: the 1999 universe has a dividend series for 31 of 100 names.

## Reproduce

```bash
systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0 --working-directory="$PWD" -E PATH="$PATH" \
  uv run python studies/brazil/003-b3-dividend-growth/src/run.py   # under a minute; writes results/ and assets/
uv run pytest studies/brazil/003-b3-dividend-growth/tests
```

The run reads the bars, dividends and splits of the `b3` provider, the Ibovespa (`yfinance`), the CDI (`bcb` SGS 12), the `kaggle` Brazilian equity set and one series of the private dividend data source; without that last one the check of PETR3 does not run. It is deterministic (seed 0) and writes nothing to the database.

## References

- Post #217, r/investimentos, 2023-05-06: [the ten B3 stocks with the highest dividend growth over 20 years](https://www.reddit.com/r/investimentos/comments/13a0yzd/as_10_maiores_com_maior_cagr_de_dividendos_nos/), with its six images and its comments.
- [B3, Ibovespa methodology, August 2020](https://www.b3.com.br/data/files/9C/15/76/F6/3F6947102255C247AC094EA8/IBOV-Metodologia-pt-br__Novo_.pdf).
- [BOVA11 product page](https://www.blackrock.com/br/products/251816/ishares-ibovespa-fundo-de-ndice-fund); [DIVO11 fact sheet](https://assetfront.arquivosparceiros.cloud.itau.com.br/FND/ITAUCARD49295_It_Now_IDIV.pdf).
- The repository's `oq_tools.core.sim`, `oq_tools.core.relative` and `oq_tools.validation`; results in `results/` (holdings of every formation in `holdings.csv`).
