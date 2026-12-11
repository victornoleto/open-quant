---
title: "From Brazil, the S&P 500 in reais returns 19.6% a year through IVVB11, 19.7% through VOO on the Inter global account, 19.9% through VOO on Interactive Brokers and 20.2% through the Irish CSPX; the post's IVVB11 win was VOO's missing dividends, the 30% withholding costs R$ 6,671 against R$ 1,427 for spread and IOF, and the edge of the cheap paths passes only 2 of 5 gates"
slug: brazil/001-ivvb11-vs-voo
date: 2026-12-11
status: draft
language: en
origin_post:
  url: https://www.reddit.com/r/investimentos/comments/12btl2z/nos_%C3%BAltimos_7_anos_ivvb11_superou_voo/
  id: 12btl2z
  date: 2023-04-04
series: brazil
asset_class: [us-etf, ucits-etf, brazilian-etf]
topics: [currency, tax, iof, dividend-withholding, access-path]
related: [brazil/000-brazilian-investor-brl]
---

# From Brazil, the S&P 500 in reais returns 19.6% a year through IVVB11, 19.7% through VOO on the Inter global account, 19.9% through VOO on Interactive Brokers and 20.2% through the Irish CSPX; the post's IVVB11 win was VOO's missing dividends, the 30% withholding costs R$ 6,671 against R$ 1,427 for spread and IOF, and the edge of the cheap paths passes only 2 of 5 gates

**TL;DR**

- **The post, resolved (H1 holds).** The post's arithmetic reproduces (VOO R$ 30,250, IVVB11 R$ 30,809 from R$ 10,000 on 2016-05-13). On the store's closes and the PTAX, VOO's price alone ends at R$ 28,966 (+189.7%) against IVVB11's R$ 30,922 (+209.2%): the post's sign. IVVB11 accumulates its dividends and VOO's price does not, so the comparison was unfair: with VOO's gross dividends reinvested it ends at R$ 32,869 (+228.7%), 19.5 points of cumulative return above IVVB11. The post used a dollar of 3.36 on the first day, the PTAX was 3.5041 (the dollar rose 44.9% over the window; the post printed +51.1%, its two rates give +51.5%).
- **Four paths, after every cost and tax, 2014-04-29 to 2026-11-06, R$ 10,000 once.** IRR 19.56% for IVVB11 (R$ 93,675), 19.67% for VOO on the Inter global account (R$ 94,794), 19.91% for VOO on Interactive Brokers (R$ 97,146) and 20.15% for the Irish CSPX on Interactive Brokers (R$ 99,635). All three foreign paths end ahead of the B3 fund: +0.11, +0.35 and +0.59 points a year. The Irish fund wins (H2 holds: +0.59 points; above IVVB11 in all 91 monthly entry dates). VOO on the cheap channel does not tie (H3 fails: +0.35 points against a bar of 0.25) and the dear channel does not lose (H4 fails: +0.11 points, not below zero).
- **The withholding weighs more than the exchange (H5 holds).** In IBKR_VOO the 30% American withholding on VOO's dividends costs R$ 6,671 of the final value; the exchange spread (in and out) costs R$ 629 and the IOF (in and out) R$ 798, R$ 1,427 together. The B3 fund pays the same 30% inside IVV (R$ 7,562 on a synthetic IVV) and its fee and tracking (R$ 3,414 against IVV with 70% of the dividends, where the 0.23% fee alone is about R$ 3,200): the real toll of IVVB11 is hidden in its price. On the Inter channel the spread alone costs R$ 3,129.
- **A monthly contribution narrows every gap and sinks the dear one (H6 holds).** With R$ 10,000 and R$ 1,000 a month (R$ 161,000 paid in): IRR 17.82% (IVVB11), 17.73% (Inter, gap -0.09 points against +0.11 with one lump sum), 18.05% (IBKR_VOO, +0.24 against +0.35) and 18.30% (CSPX, +0.49).
- **The edge is a small friction under a large tracking noise (H7 holds).** On the daily excess of IBKR_CSPX over IVVB11 two of the five required gates pass (the PBO, 0.22, and the cost stress); the deflated Sharpe fails (p = 0.923 at the family's n of 8), the bootstrap's 99.9% interval for the Sharpe includes zero, and the walk-forward fails on the registered curve (0 of 8 windows; 6 of 8 on the ratio of the two curves, a descriptive reading: the daily difference between the two funds in reais has a standard deviation of 1.07%, which drags the registered curve down).

## Why

The post (r/investimentos, 2023-04-04, #252) asked whether IVVB11 had beaten VOO over seven years. Its arithmetic was R$ 10,000 on 2016-05-13 in each, IVVB11 finishing at R$ 30,809 (+207.6%) against R$ 30,250 (+202.4%) for VOO, with the expense ratio taken out of each and no exchange spread. The comments said what was missing: VOO's dividends (IVVB11 accumulates its own; VOO's price return leaves them out), the 30% American withholding a non-resident pays, and the Irish accumulating fund CSPX (15%) as the better route. The post states no spread: the comparison had no spread, no IOF, no commission, no tax in Brazil and no withholding.

This study rebuilds it for a Brazilian resident who wants the S&P 500 in reais and compares four paths: the B3 fund IVVB11 (reais, no exchange); VOO through an American broker reached by the dear channel (the Inter global account); VOO through Interactive Brokers reached by a cheap channel; and the Irish accumulating fund CSPX in London, through the same cheap channel. Each pays what it really pays. The question has five parts (A to E in `meta.yaml`): the post's own numbers and what the dividends and the PTAX change; the four paths over the longest window the funds share; where the money goes; the entry dates; and a monthly contribution. The bars are registered in `meta.yaml` (commit 6334a4d) before any path was simulated; the only market data read before were the dates and counts of the series and the raw prices of the post's two days, so H1(a) (VOO's price alone below IVVB11's, the post's sign) was nearly settled by what the post prints. It is born of brazil/000, which fixed the conventions of an account in reais: the PTAX of the day, the 15% tax on the gain in reais and a contribution on the first business day of each month.

## Data & method

- **Four funds, raw prices.** IVVB11 (`b3`, 2014-04-29 to 2026-12-10, in reais; it accumulates, so its price is its total return), VOO (`tiingo`, to 2026-11-06, raw opens and closes plus the `div` column: 50 ex-dates inside the main window), CSPX.L (`yfinance`, London, in dollars; it accumulates) and the PTAX sell rate (`bcb` SGS 1). IVV (`tiingo`) is a reference only. The main window is IVVB11's first session to VOO's last, 2014-04-29 to 2026-11-06 (3,104 IVVB11 sessions, 3,152 VOO, 3,165 CSPX, 3,146 PTAX dates; no missing open or close and no PTAX hole over 5 days). Tiingo's VOO carries a spurious split of 0.5 on 2013-10-24, before every window; the run never reads the `split` column.
- **One simulator per path, no tax engine of its own.** Each path is one `oq_tools.core.sim.simulate` of the fund held in full: bought at the open of the session after the entry date (`next_open`), no sale before the end. The foreign paths run in dollars with `fx = PTAX`, `tax_rate = 0.15` and `carry_loss = True` (Law 14,754: average cost and result in reais at the PTAX of each order, so a flat dollar price with a rising dollar pays tax); IVVB11 runs in reais with the same 15% (the rate of a variable-income ETF at the B3, no R$ 20 thousand exemption). The simulator was extended for this study with `contributions` (a monthly deposit, commit 04aee8a, 100% covered). Dividends of VOO are credited net of the 30% withholding on the ex-date and reinvested at the next open (the simulator's `dividends`, `dividend_tax` and `schedule`); CSPX and IVVB11 accumulate.
- **The exchange is arithmetic around the simulator.** The reais go in at `to_usd(brl, ptax, spread, iof)` = reais / PTAX x (1 - spread) x (1 - IOF of the day); they come back at `to_brl(usd, ptax, spread, iof)`; the tax of Law 14,754 is paid in reais, outside the exchange (`brl_value`). Spread: 1.5% on the Inter global account (regular client; the legacy's value), 0.3% on the cheap channel (the legacy's value, not verified). IOF by date: 0.38% until 2025-05-22, 1.10% from 2025-05-23 (Decree 12,499/2025); 0.38% on the way back. Commissions: none on the Inter global account, IBKR's tiered US schedule for VOO (USD 0.0035 a share, minimum USD 0.35), 0.05% of the order for a London order. B3: 0.032% of the order (emoluments and settlement), no brokerage, no custody fee. The sources and the dates are in `meta.yaml` (`costs.dd`) and in the due diligence below.
- **Eight trials (`n_trials`)**: four paths x two ways to enter (R$ 10,000 once; R$ 10,000 and R$ 1,000 on the first business day of each of the 151 months after the entry month, R$ 161,000 paid in). They open the family `brazil-access-path` (n = 8). Not trials: the post's window, the 91 monthly entry dates, today's IOF over the whole window, the custody fee, whole shares, costs 2x and 3x, one more session of delay, the dearer cheap channel, the London minimum commission, the decomposition (one run per component) and the IVV reference.
- **Metrics.** The IRR is the investor's in reais (`xirr` on R$ 10,000 on the entry date, each contribution on its date and the value after every cost and the tax on the last day); the gap is a path's IRR less IVVB11's. The curve in reais (the PTAX calendar, 3,146 days) starts at the reais paid in, follows the equity times the PTAX and ends at the value after the exit costs and the tax, so the entry exchange and IOF are the first day's return and the exit costs the last. The gates read the daily excess `cumprod(1 + r_path - r_IVVB11)` of each foreign path, one lump sum; their `rerun(mult)` multiplies spread, IOF, commission and the B3 cost by `mult`; the PBO takes the eight trials' daily returns.
- **Identities, all inside the registered tolerances** (`results/summary.json`, `identities`): (i) IVVB11 with no cost and no tax, `exec=close`, is R$ 10,000 x close(end) / close(entry) (relative gap 1.1e-16; tolerance 1e-9); (ii) IBKR_VOO with spread, IOF, commission, withholding and tax all zero equals VOO's adjusted close ratio times the PTAX ratio (1.7e-13; tolerance 1e-3); (iii) the monthly run with one contribution on the first session equals the lump-sum run (0; tolerance 1e-12).
- Every number below is in `results/summary.json` (tables in `results/tables.md`). The run takes about 15 seconds and is deterministic.

## The post, redone

![The post's R$ 10,000, redone](assets/fig01-post-parity.png)

R$ 10,000 on 2016-05-13 to 2023-04-04, closes, no cost and no tax:

| | VOO final (R$) | IVVB11 final (R$) | VOO return | IVVB11 return |
|---|---|---|---|---|
| Printed in the post | 30,250 | 30,809 | 202.44% | 207.61% |
| Its shares x price x dollar, redone | 30,250 | 30,809 | 202.50% | 208.09% |
| Store closes and PTAX, price only | 28,966 | 30,922 | 189.66% | 209.22% |
| Store, VOO with its gross dividends reinvested | 32,869 | 30,922 | 228.69% | 209.22% |

The post's numbers reproduce from its own shares, prices and dollar (30,250 and 30,809). On the store's closes the sign holds: VOO's price in reais ends below IVVB11's. The difference to the post is the dollar: the post used 3.36 on 2016-05-13 and 5.09 on 2023-04-04 (printed as +51.1%; its two rates give +51.5%), the PTAX sell rate was 3.5041 and 5.0762 (+44.9%): VOO's R$ 30,250 becomes R$ 28,966 on the PTAX, with the closes' cents included. The post's 15.81620247 shares imply a first-day dollar of 3.367 (not the 3.36 it prints), and the bridge from R$ 30,250 to R$ 28,966 only closes with that figure: at 3.36 VOO's price would end near R$ 28,900 on the PTAX. The two funds' closes differ by cents from the post's (VOO 187.76 to 375.43 against 375.76; IVVB11 74.31 to 229.78 against 74.52 to 229.59). Adding what the post left out, VOO's dividends reinvested at their gross value, turns the sign: R$ 32,869 against R$ 30,922, 19.5 points of cumulative return (the bar was 5.0). IVVB11 does not need the addition because it accumulates.

Net of every cost and tax, the four paths over the post's own window (R$ 10,000): IVVB11 R$ 27,809 (IRR 16.00%), IBKR_CSPX R$ 28,417 (16.36%), IBKR_VOO R$ 28,206 (16.24%), INTER_VOO R$ 27,522 (15.83%). The window sits mostly before 2024, when a sale abroad of up to R$ 35 thousand a month was exempt from the Brazilian tax: with no tax on the foreign paths (the same runs' result before the tax) they would end at R$ 31,718, R$ 31,153 and R$ 30,438, against R$ 27,809 for IVVB11, which pays 15%. That line is descriptive; the registered paths use Law 14,754 throughout.

## The four paths

![R$ 1 in the S&P 500 through four paths](assets/fig02-paths-brl.png)

Main window, 2014-04-29 to 2026-11-06, after the single tax, one lump sum of R$ 10,000 (the exchange columns are the cost in reais of the way in and the way out):

| Path | Final (R$) | IRR | Gap to B3 (points) | Max DD | Tax (R$) | Exchange in / out (R$) | Commissions (US$) | Dividends withheld (US$) |
|---|---|---|---|---|---|---|---|---|
| B3_IVVB11 | 93,675 | 19.56% | +0.00 | -30.71% | 14,766 | — | 0 | 0 |
| INTER_VOO | 94,794 | 19.67% | +0.11 | -30.78% | 14,247 | 187 / 2,083 | 0 | 574 |
| IBKR_VOO | 97,146 | 19.91% | +0.35 | -30.79% | 14,396 | 68 / 762 | 14 | 581 |
| IBKR_CSPX | 99,635 | 20.15% | +0.59 | -30.95% | 15,957 | 68 / 790 | 0 | 0 |

All three foreign paths end ahead of IVVB11, and the order is the one the costs predict: CSPX (15% withholding inside the fund, 0.07% fee) over VOO on the cheap channel (30% withholding, 0.03% fee, a USD 0.35 commission) over VOO on the dear channel (1.2 points more spread in and out) over IVVB11 (0.23% fee, the same 30% inside IVV). The drawdowns are the same to within 0.3 points: the four paths hold the same index and the same dollar. The B3 fund has no exchange cost; the tax follows the gain, so CSPX pays the most (R$ 15,957) because it earns the most.

- **H2 holds.** The gap of IBKR_CSPX is +0.59 points (bar 0.15) and it ends above IVVB11 in all 91 monthly entry dates (bar 70%).
- **H3 fails.** IBKR_VOO is +0.35 points above IVVB11, outside the registered band of 0.25. The legacy had +0.10 on a 2004 window.
- **H4 fails.** INTER_VOO is +0.11 points above IVVB11, not below; the legacy had -0.02. The dear channel still costs 0.23 points against IBKR_VOO, which is the order the hypothesis expected (it is below IBKR_VOO's gap), but it does not lose to the B3 fund over this window.

## Where the money goes

![Where the money goes](assets/fig03-cost-decomposition.png)

One lump sum, each component taken out in a new run, the cost being the final value without it less the final value with it (reais, after the tax):

| Component | IBKR_VOO | INTER_VOO | IBKR_CSPX |
|---|---|---|---|
| Exchange spread (in and out) | 629 | 3,129 | 649 |
| IOF (in and out) | 798 | 779 | 823 |
| Commission and order cost | 147 | 0 | 98 |
| Dividend withholding (30% on VOO) | 6,671 | 6,551 | 0 |
| Tax (15% on the gain in reais) | 14,396 | 14,247 | 15,957 |

**H5 holds**: the withholding costs R$ 6,671 against R$ 1,427 for the spread and the IOF of IBKR_VOO (the legacy: R$ 155,761 against R$ 26,929, over a longer window and ten times the amount). The tax is the biggest line and the one the access paths share: 15% of the gain in reais abroad and at the B3. Inside the funds (R$ 10,000 on 2014-04-29, no cost, in reais at the PTAX): IVV with all its dividends reinvested would be R$ 120,367, with 85% of them R$ 116,525 and with 70% R$ 112,804; IVVB11's own price ends at R$ 109,390, R$ 3,414 under the 70% line (its 0.23% fee and its tracking), and CSPX's price in reais ends at R$ 117,194, R$ 668 above the 85% line. So IVV's 30% withholding costs R$ 7,562 over the window and CSPX's 15% R$ 3,841: the access path that avoids the 30% is the one that saves most. CSPX ending above the 85% line is a residue this study does not explain (securities lending, the closes at different times, the real withholding on a fund's holdings).

## Entry dates

![The gap to the B3 fund by entry date](assets/fig04-entry-dates.png)

One lump sum of R$ 10,000 on the first business day of each month from 2014-05 to 2021-11 (91 dates, at least five years to the end of the window), held to 2026-11-06:

| Path | Share of dates above IVVB11 | Median gap (points) | Min gap | Max gap |
|---|---|---|---|---|
| INTER_VOO | 26% | -0.12 | -0.73 | +0.27 |
| IBKR_VOO | 88% | +0.23 | -0.27 | +0.62 |
| IBKR_CSPX | 100% | +0.43 | +0.03 | +0.84 |

The Irish fund is never behind: its smallest gap over the 91 dates is +0.03 points (each date's gap carries the end-date noise described in the Caveats, 0.1 to 0.2 points). VOO on the cheap channel is ahead in 88% of the dates, and the dear channel in only 26%, with a median of -0.12 points: the main window's +0.11 sits above the median of the entry dates. In the relative-equity reading, with the curves in reais, IBKR_CSPX over IVVB11 ends at 1.0636, above 1 on 98% of the days, with a minimum of 0.9534 on 2020-03-13, and its 5-year windows end above 1 in 99% of cases.

## A monthly contribution

![The toll repeats](assets/fig05-dca.png)

R$ 10,000 and R$ 1,000 on the first business day of each month (151 contributions, R$ 161,000 paid in):

| Path | Final (R$) | IRR | Gap to B3 (points) | Gap with one lump sum |
|---|---|---|---|---|
| B3_IVVB11 | 578,467 | 17.82% | +0.00 | — |
| INTER_VOO | 574,753 | 17.73% | -0.09 | +0.11 |
| IBKR_VOO | 588,887 | 18.05% | +0.24 | +0.35 |
| IBKR_CSPX | 600,081 | 18.30% | +0.49 | +0.59 |

**H6 holds.** The CSPX gap stays above zero (+0.49) and the gaps of the two VOO paths are lower than with one lump sum (INTER_VOO from +0.11 to -0.09, IBKR_VOO from +0.35 to +0.24): every contribution pays the exchange again, and the dear channel pays 1.5% each time (R$ 3,145 in and R$ 12,321 out, against R$ 1,222 and R$ 4,511 on the cheap channel (IBKR_VOO; R$ 4,638 for CSPX)). The dear channel now loses to the B3 fund. The plan (R$ 12,000 a year) is far inside the US$ 12 thousand yearly cap of Inter's global account (a 2023 source).

## Robustness

The gap of each path to IVVB11 under the same condition (points of IRR a year; the base gap is in the last column of `results/tables.md`; B3 is stressed alike where the condition applies to it):

| Condition | INTER_VOO | IBKR_VOO | IBKR_CSPX |
|---|---|---|---|
| Base | +0.11 | +0.35 | +0.59 |
| Costs 2x | -0.27 | +0.21 | +0.45 |
| Costs 3x | -0.67 | +0.08 | +0.30 |
| One more session of delay (t+2) | +0.04 | +0.28 | +0.51 |
| Today's IOF (1.10% in, 0.38% out) over the whole window | +0.04 | +0.28 | +0.52 |
| Whole shares (one lump sum) | -0.18 | +0.20 | +0.50 |
| Whole shares, R$ 1,000 a month | -0.12 | +0.21 | +0.43 |
| B3 custody fee of 0.10% a year on IVVB11 | +0.23 | +0.47 | +0.71 |
| Dearer cheap channel (spread 0.8%) | — | +0.24 | +0.49 |
| London order with USD 3 a order on top of the 0.05% | — | — | +0.58 |
| London order with USD 3 a order on top of the 0.05%, R$ 1,000 a month | — | — | +0.37 |

The order of the three foreign paths survives every stress (CSPX above IBKR_VOO above INTER_VOO); the gap to IVVB11 does not for the dear channel, which is the fragile one: it turns negative at 2x costs and with whole shares, and its sign at the base is within the noise of the assumptions. The IBKR_VOO edge falls to +0.08 at 3x costs. The Irish fund stays at +0.30 or above in every row. The assumption that matters most for the cheap paths is the cheap channel's spread, which no source here verifies: at 0.8% (Wise's quoted cost) IBKR_VOO is +0.24 and CSPX +0.49.

**Gates** (the daily excess of each foreign path over IVVB11, one lump sum, n = 8): 

| Gate | INTER_VOO | IBKR_VOO | IBKR_CSPX |
|---|---|---|---|
| PBO (8 trials) | pass | pass | pass (0.22) |
| Deflated Sharpe (family n = 8) | fail | fail | fail (p = 0.923) |
| Walk-forward (8 windows) | fail (1 positive) | fail (2) | fail (0) |
| Bootstrap (99.9% interval of the Sharpe) | fail | fail | fail (-0.18 to +0.21) |
| Cost stress (2x and 3x) | fail | pass | pass |
| Required passed (of 5) | 1 | 2 | 2 |

**H7 holds** (2 of 5 for IBKR_CSPX, bar: fewer than 5). The registered power of the gates for this family is 0.001 (the table's cell: 10 years, Sharpe 0.0), so the gates could not have confirmed an edge this size. The excess curve the gates read is `cumprod(1 + r_path - r_IVVB11)`; the daily difference of two funds quoted at different closes and converted at the PTAX of about 13h has a standard deviation of 0.94% to 1.07% a day, and compounding it drifts the registered curve down by about half its variance a day (-0.0058% a day for IBKR_CSPX), which more than eats its mean (+0.0007% a day). That is why the walk-forward reads 0 of 8 positive windows for IBKR_CSPX on the registered curve while the ratio of the two curves in reais has 6 of 8 positive windows (7 for IBKR_VOO, 6 for INTER_VOO); the second reading is descriptive and changes no verdict; it was added after the first run (commit 4ee7db3, after 7e65a13) when the registered walk-forward looked inconsistent with the ratio of the curves.

## Hypotheses

| | Bar (registered) | Measured | Verdict |
|---|---|---|---|
| H1 | VOO price below IVVB11's on the post's window; VOO with dividends at least 5.0 points above | VOO R$ 28,966 against R$ 30,922; with dividends +19.5 points | holds |
| H2 | CSPX gap at least +0.15 points and above IVVB11 in at least 70% of entry dates | +0.59; 100% | holds |
| H3 | absolute gap of IBKR_VOO at most 0.25 points | +0.35 | **fails** |
| H4 | gap of INTER_VOO below zero and below IBKR_VOO's | +0.11 (IBKR_VOO +0.35) | **fails** |
| H5 | the withholding costs more than spread plus IOF in IBKR_VOO | R$ 6,671 against R$ 1,427 | holds |
| H6 | DCA: CSPX gap at least 0; both VOO gaps below their lump-sum gaps | +0.49; -0.09 and +0.24 against +0.11 and +0.35 | holds |
| H7 | IBKR_CSPX passes fewer than 5 of 5 required gates | 2 | holds |

## What changed vs the original post

The post links two price charts that were not recovered (the extracted post has no images); its numbers are the text's.

| | The post | Redone here | Why |
|---|---|---|---|
| Window | 2016-05-13 to 2023-04-04 | the same (table above) and 2014-04-29 to 2026-11-06 | the post's window is kept as parity; the main window is IVVB11's whole life |
| Dollar | 3.36 to 5.09 (printed +51.1%; the rates give +51.5%) | PTAX sell 3.5041 to 5.0762 (+44.9%) | the store's official rate; not adjusted to the post |
| Prices | VOO 187.76 to 375.76; IVVB11 74.52 to 229.59 | VOO 187.76 to 375.43; IVVB11 74.31 to 229.78 | the store's closes; differences of cents |
| Dividends | VOO's left out | reinvested at the ex-date, net of 30% (and gross in the parity line) | IVVB11 and CSPX accumulate; VOO pays |
| Expense ratio | taken out as R$ 6.07 and R$ 47.86 | inside the real prices | the funds' prices already carry their fees |
| Exchange spread, IOF, commissions | none (no spread) | spread by channel, IOF by date, commissions by broker | the real toll of each path |
| Dividend withholding | not counted | 30% on VOO, 15% inside CSPX, 30% inside IVVB11's IVV | the commenters' point |
| Tax in Brazil | none | 15% on the gain in reais (Law 14,754 abroad; ETF at the B3) | the post counted none |
| CSPX | suggested in the comments | a fourth path | the commenters' fix |
| Result | IVVB11 wins by 5.2 points of cumulative return (R$ 559) | on the post's window the four IRRs run from 15.83% to 16.36% (IVVB11 16.00%); on the main window the foreign paths win by +0.11 to +0.59 points | VOO's dividends, plus the lower expense ratio of VOO and CSPX |

Against the legacy report (`quantlab studies/br/investir_exterior`: R$ 100 thousand in 2004, synthetic curves of SPY x BRL=X, to 2026-06):

| | Legacy | Redone (real funds, 2014-2026, R$ 10,000) |
|---|---|---|
| IRR, IVVB11 / Inter VOO / IBKR VOO / IBKR CSPX | 11.17% / 11.15% / 11.27% / 11.51% | 19.56% / 19.67% / 19.91% / 20.15% |
| Gap to IVVB11 | -0.02 / +0.10 / +0.34 | +0.11 / +0.35 / +0.59 |
| DCA IRR | 17.52% / 17.41% / 17.59% / 17.84% | 17.82% / 17.73% / 18.05% / 18.30% |
| Retention against spread and IOF (IBKR_VOO) | R$ 155,761 against R$ 26,929 | R$ 6,671 against R$ 1,427 |

The order of the four paths is the same except that the dear channel's gap changes sign. The gaps are larger here (by 0.1 to 0.3 points) and the dear channel is ahead of IVVB11 on the lump sum. Causes this study did not separate: the legacy IVVB11 is a synthetic curve (SPY less an expense ratio), the real one carries its own tracking and the real closes of the B3; the window; the IOF by date instead of 1.1% throughout (the robustness row for today's IOF over the whole window takes 0.07 points from the gaps, so it explains little of the difference); and the legacy's world-index and 2004 history, left out here.

## Conclusion / what I'd run

For one lump sum of R$ 10,000 or one monthly plan, IVVB11 is not a mistake and is the only path with no remittance, no foreign broker and no US estate-tax exposure: it gives up 0.11 to 0.59 points of IRR a year to the foreign paths with one lump sum (with monthly contributions the range is -0.09 to +0.49: the Inter path loses to it), and its price hides a 30% withholding and a 0.23% fee that the other paths either avoid (CSPX's 15%) or pay in the open (VOO's 30%). If the investor will use Interactive Brokers anyway, hold CSPX, not VOO: it is ahead of IVVB11 in every one of the 91 entry dates (+0.03 to +0.84 points a year), and ahead of VOO by about 0.2 points a year (the gap between two paths is as noisy as each one's). The Inter global account's VOO is a tie with IVVB11 on one lump sum (+0.11, median -0.12 across entry dates) and loses with monthly contributions (-0.09): it is the path to avoid.

What I would not claim: that the cheap paths' edge is established. It is a deterministic friction of a few tenths of a point a year under a tracking noise of 1% a day between two funds quoted at different closes; the gates on the daily excess pass 2 of 5 and the registered power could not confirm it. The edge depends on the cheap channel's spread (0.3%, not verified) and on a London commission that this study models as 0.05% of the order with no minimum. Two separate stress runs: at a 0.8% spread the CSPX gap is +0.49 (one lump sum); with USD 3 a London order on top of the 0.05% (the run adds the flat USD 3 to the percentage cost, so it is stricter than a minimum) it is +0.37 with monthly contributions (+0.58 with one lump sum). A cheap channel at the dear channel's 1.5% was run only for VOO (INTER_VOO: +0.11 with one lump sum, -0.09 with monthly contributions); it was not run for CSPX. What would change the answer: a cheap channel that costs as much as the dear one, an IOF that rises again, or a tax rule that treats the B3 ETF better than the foreign one.

## Fund due diligence (Rule 6)

Read on 2026-12-11. The IBKR, Safra and B3 pages answered 403 to the fetcher, so what this study says about them (IBKR's commissions and the 0.5% cap of its tiered schedule, the Safra IOF rates, the B3 custody threshold of R$ 26,471.77 and the B3 tariffs) comes from search-result snippets, not from the pages, and is marked in the text as read from snippets.

| Fund | Role | Expense ratio | Net assets | Source | Risks and notes |
|---|---|---|---|---|---|
| IVVB11 | the B3 path | 0.23% a year | about R$ 7.2 billion (ETFs Brasil panel; Bloomberg Linea market cap R$ 7.17 billion on 2026-07-14) | [ETFs Brasil, IVVB11](https://www.etfsbrasil.com.br/etfs/ivvb11); [B3 Bora Investir](https://borainvestir.b3.com.br/cotacoes/etfs/ivvb11/), read 2026-12-11 | invests at least 95% in IVV shares; BlackRock Brasil manages, BNP Paribas administers (CNPJ 19.909.560/0001-91); SPXI11 (Itau, 0.21%) is the other fund of the kind; no notice of closure; the 30% withholding on IVV's dividends is inside its price |
| VOO | the American path | 0.03% | US$ 1,032 billion of ETF share class on 2026-09-30 | [Vanguard fact sheet](https://fund-docs.vanguard.com/F0968.pdf), read 2026-12-11 | S&P 500, US-domiciled: dividends pay a 30% withholding for a Brazilian resident and the fund counts toward US estate tax for a non-resident (not modelled); no notice of closure |
| CSPX | the Irish path | 0.07% (TER) | US$ 151.6 billion on 2026-11-23 | [iShares UK page](https://www.ishares.com/uk/individual/en/products/253743/ishares-core-s-p-500-ucits-etf-acc-fund); [justETF](https://www.justetf.com/en/etf-profile.html?isin=IE00B5BMR087), read 2026-12-11 | Irish domicile (ISIN IE00B5BMR087), accumulating, physical replication, traded in USD on the London Stock Exchange; 15% withholding on the American dividends inside the fund; whether IBKR sells UCITS ETFs to a Brazilian resident without a KID block was not checked; no notice of closure |

## Caveats

- **Spreads of today in the past.** The exchange spread of each channel is a value of 2026 (Inter 1.5%, the cheap channel 0.3% from the legacy) applied to 2014-2026; no history of the spread exists. The cheap channel's 0.3% is the one number no source here confirms: IBKR does not take reais as a deposit, so the reais go through a transfer service, and a secondary source quotes Wise at about 0.8% (a robustness row).
- **IOF by date, not by day of the decree.** 0.38% until 2025-05-22 and 1.10% from 2025-05-23; between 2025-05-23 and 2025-06-11 the decrees changed twice (12,466, 12,467, then 12,499) and the STF suspended and restored parts of it. One contribution (2025-06-02) falls in the window and uses 1.10%. The IOF rates come from secondary sources and search snippets of the Planalto pages.
- **The pre-2024 exemption.** Before 2024 a sale abroad of up to R$ 35 thousand a month was exempt; the study applies Law 14,754 throughout (the investor of today) and shows the post window's line with no tax as a description.
- **The cost basis excludes the exchange cost.** The simulator's cost basis in reais is the dollar cost times the PTAX of the order day; the spread and the IOF paid to get the dollars are not in it, which taxes the foreign paths on a larger gain than they would if those costs were deductible (a legal reading this study does not take a position on, and for which it found no source): if they were, the tax would be lower by 15% of the costs, R$ 1.0 of every R$ 1,000 invested on the cheap channel and R$ 2.8 on the Inter channel (15% of the 0.7% and 1.9% those paths pay in spread and IOF on the way in).
- **No Brazilian tax on the dividends beyond the withholding.** The 30% withholding exceeds the 15% of Law 14,754 and is credited under the reciprocity; before 2024 the carne-leao rate of up to 27.5% was also below 30%. The B3 fund's tax is paid on the sale; a monthly payment (DARF) on a partial sale is not modelled since there is none before the end.
- **Commission and fee approximations (read from snippets).** IBKR's pages answered 403: the US commission is the module's tiered preset (the page lists a cap of 0.5%, the preset 1%; exchange and clearing pass-through fees left out), the London commission is 0.05% of the order from a 2019 page (the current UK page quotes a flat GBP 3 for small orders: a robustness row), and the B3 cost is the legacy's 0.032%. The B3 custody fee (a percentage of the position above R$ 26,471.77 since 2025-08-01, from a snippet of the B3 tariff table) is zero in the base and 0.10% a year in a robustness row.
- **Asynchronous closes.** IVVB11 closes at about 17h (Brasilia), the American funds at 18h, the London fund at about 12h30 and the PTAX is the average of four windows at about 13h. The daily difference between two paths holding the same index has a standard deviation of 0.94% to 1.07%; that noise is why the gates fail and why the registered excess curve drifts down. The start is not synchronous either, and neither is the end: the final value compares the B3's close with a foreign close times the PTAX of about 13h, and every one of the 91 entry dates ends on the same day. A descriptive check (`end_dates` in the summary) ends the one-lump-sum window on each of the last 13 PTAX dates (2026-10-20 to 2026-11-06): the gap to IVVB11 ranges from +0.08 to +0.29 points for INTER_VOO, +0.32 to +0.53 for IBKR_VOO and +0.51 to +0.71 for IBKR_CSPX, so each point estimate carries about 0.1 to 0.2 points of end-date noise. The verdicts of H2, H3 and H4 do not change across those dates (IBKR_VOO's smallest gap is +0.32 against H3's bar of 0.25; INTER_VOO's stays above zero, which H4 asked to be below it).
- **Not modelled.** The American estate tax on a non-resident's US-domiciled holdings (VOO; CSPX and IVVB11 are different cases: qualitative), the CBE declaration above US$ 1 million, the foreign broker's other fees, the Inter global account's yearly remittance cap, the IRPFM of Law 15,270/2025, Wise and Remessa Online, SPXI11 and the world-index funds (WRLD11, ACWI11, VWRA11).
- **Fractional shares in the base.** The base buys fractions of the fund (the legacy's and the post's convention); IVVB11 trades in whole shares; whether IBKR sells fractions of VOO and of the London fund was not checked, and the whole-share rows put all four in whole shares.
- **Power.** The registered power of the gates for this family is 0.001, so H7, which predicts a failure, was close to guaranteed.
- **No due diligence** was done on IVV (reference line of the retention and the fee), SPXI11, WRLD11, ACWI11 and VWRA11 (named only as left out), and none of them is held or recommended.

## Reproduce

```bash
uv run python studies/brazil/001-ivvb11-vs-voo/src/run.py   # about 15 seconds under systemd-run --user --quiet --wait --collect --pipe -p MemoryMax=10G -p MemorySwapMax=0; writes results/ and assets/
uv run python studies/brazil/001-ivvb11-vs-voo/src/run.py --tables   # results/tables.md from results/summary.json, with no run
uv run pytest studies/brazil/001-ivvb11-vs-voo/tests
```

The run reads IVVB11 (`b3`), VOO and IVV (`tiingo`), CSPX.L (`yfinance`) and the PTAX (`bcb` SGS 1) from the store; it is deterministic (seed 0) and writes nothing to the database.

## References

- Post #252, r/investimentos, 2023-04-04: [Nos ultimos 7 anos IVVB11 superou VOO (?)](https://www.reddit.com/r/investimentos/comments/12btl2z/nos_%C3%BAltimos_7_anos_ivvb11_superou_voo/).
- Study brazil/000-brazilian-investor-brl (the conventions of an account in reais); the repository's `oq_tools.core.sim` (`fx`, `commission`, `dividends`, `contributions`) and `oq_tools.validation`.
- Law 14,754/2023 ([Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/Lei/L14754.htm)); Decree 12,499/2025 ([Planalto](https://planalto.gov.br/ccivil_03/_ato2023-2026/2025/decreto/d12499.htm)) and Decree 12,467/2025 ([Planalto](https://planalto.gov.br/ccivil_03/_ato2023-2026/2025/Decreto/D12467.htm)), IOF on exchange; Decree 6,306/2007 (the IOF regulation); MP 1,303/2025 ([Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/Mpv/mpv1303.htm)), which lapsed in October 2025 ([B3 Bora Investir](https://borainvestir.b3.com.br/web-stories/veja-como-fica-a-tributacao-dos-investimentos/)).
- IOF by channel and the Inter global account: [Seu Dinheiro (2023)](https://www.seudinheiro.com/2023/financas-pessoais/conta-em-dolar-do-inter-vale-a-pena-global-account-lanca-cartao-fisico-julw/); [Money Times](https://www.moneytimes.com.br/tendencia-e-de-que-os-bancos-aumentem-a-internacionalizacao-dos-clientes-diz-executivo-do-inter/); [Safra](https://oespecialista.safra.com.br/iof-no-cambio-remessas-exterior-2026/); [Santander](https://www.santander.com.br/blog/mudancas-iof/).
- Interactive Brokers: [commissions, stocks](https://investors.interactivebrokers.com/en/pricing/commissions-stocks.php); [funding with reais](https://www.interactivebrokers.com/support/faq/content/fund-brazilian-reais-brl-1454644518).
- B3: [tariffs of ETFs](https://b3.com.br/pt_br/produtos-e-servicos/tarifas/servicos-da-central-depositaria/tarifas-de-etf/); [custody tariffs](https://b3.com.br/pt_br/produtos-e-servicos/tarifas/servicos-da-central-depositaria/tarifas-de-servicos-de-custodia/).
- The legacy `quantlab studies/br/investir_exterior` (private, read-only), for the numbers in "What changed".

<!-- validation: Opus validator, 2 rounds. Round 1 (keep-draft): 6 material text errors and 8 cosmetic ones, all fixed in 91fc540. Round 2 (keep-draft): reproduction byte for byte, tests, numbers, pre-registration and the model all confirmed; 2 material text errors (the TL;DR said a monthly contribution widens the gaps when it narrows them; the Caveat called the start and the end synchronous, which they are not: a check of 13 end dates shows each gap carries 0.1 to 0.2 points of end-date noise) and 6 cosmetic ones, all fixed in the commit that adds this comment, together with `end_dates` in the run. The cap of two rounds is spent, so the fixes of round 2 were not re-read by the validator: the report stays draft until someone confirms them. Nothing in results/ changed except the new `end_dates` block and two robustness labels; no verdict, bar or registered number moved. -->
