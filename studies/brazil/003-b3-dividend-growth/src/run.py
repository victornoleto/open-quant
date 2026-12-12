"""Study brazil/003: does picking B3 stocks by dividend growth beat the Ibovespa and DIVO11 (the post of 2023-05-06)?

`uv run python studies/brazil/003-b3-dividend-growth/src/run.py` writes results/ and assets/ and prints the verdicts. Windows, bars, costs, rules and the
family come from meta.yaml, written before the first run. Nothing here writes to the database; run it under the memory cap of .claude/rules/data.md (it
loads about four million bars).
"""

from __future__ import annotations

import json
import sys
import time
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402

import oq_data.store as store  # noqa: E402
from oq_tools.core import relative  # noqa: E402
from oq_tools.report import charts  # noqa: E402
from oq_tools.validation import power, trials  # noqa: E402
from oq_tools.validation.gates import REQUIRED, run_gates  # noqa: E402

META, STUDY, BARS = C.META, C.STUDY, C.BARS
RESULTS, ASSETS = STUDY / "results", STUDY / "assets"
SEED = META["seed"]
COST = META["costs"]["base_bps"] / 10_000
CFG = META["configs"]
TOP = CFG["top"]
COMMON = (pd.Timestamp(str(META["windows"]["common"]["start"])), pd.Timestamp(str(META["windows"]["common"]["end"])))
LONG = {"headline": pd.Timestamp(str(META["windows"]["headline_long"]["start"])), "lookback5": pd.Timestamp(str(META["windows"]["lookback5_long"]["start"]))}
HORIZONS = META["windows"]["rolling"]["horizons_years"]
VENDOR = META["datasets"]["series_dates"]["PETR3_check"]["provider"]   # the dividend data source, a private provider
POST_DATE = pd.Timestamp(str(META["origin_post"]["date"]))


def plain(x):
    """JSON-safe copy: numpy scalars to python, NaN to null, dates to text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, frozenset)):
        return [plain(v) for v in x]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, pd.Timestamp):
        return x.date().isoformat()
    return x


def name_of(metric: str, lookback: int, consistency: bool) -> str:
    return f"{metric}_L{lookback}_{'paid' if consistency else 'all'}"


HEAD = name_of(**CFG["headline"])
H4 = name_of(**CFG["h4"])
CONFIGS = [(name_of(m, L, c), m, L, c) for m in CFG["metrics"] for L in CFG["lookbacks"] for c in CFG["consistency"]]


def cagr(curve: pd.Series) -> float:
    return float((curve.iloc[-1] / curve.iloc[0]) ** (365.25 / (curve.index[-1] - curve.index[0]).days) - 1)


def block(curve: pd.Series, rf: pd.Series) -> dict:
    r = curve.pct_change().dropna()
    ex = r - rf.reindex(r.index).fillna(0.0)
    return {"final": float(curve.iloc[-1] / curve.iloc[0]), "cagr": cagr(curve), "vol": float(r.std() * np.sqrt(252)),
            "sharpe": float(ex.mean() / ex.std() * np.sqrt(252)), "max_dd": float((curve / curve.cummax() - 1).min())}


# Added after the validation round, picked by hand (descriptive, not registered): the three holdings whose signal comes from amounts of the lot-of-1000 era.
HAND_PICKED = frozenset({(2013, "BBDC4"), (2013, "VIVT4"), (2014, "VIVT4")})


# ---------------------------------------------------------------- data
def load() -> dict:
    share = C.SHARE.pattern
    bars = store.sql("select i.symbol, b.d, b.o, b.c, b.v from bar_1d b join instrument i on i.id = b.instrument_id "
                     "where i.provider = 'b3' and regexp_full_match(i.symbol, ?) order by i.symbol, b.d", [share])
    bars["d"] = pd.to_datetime(bars["d"])
    calendar = pd.DatetimeIndex(pd.to_datetime(store.sql("select distinct b.d from bar_1d b join instrument i on i.id = b.instrument_id "
                                                         "where i.provider = 'b3' order by b.d")["d"]))
    ev = store.sql("select s.kind, s.name, p.d, p.v from series s join series_point p on p.series_id = s.id "
                   "where s.provider = 'b3' and s.kind in ('dividend', 'split') and regexp_full_match(s.name, ?) order by s.kind, s.name, p.d", [share])
    ev["d"] = pd.to_datetime(ev["d"])
    series = {kind: {n: pd.Series(g.v.to_numpy(float), pd.DatetimeIndex(g.d)) for n, g in ev[ev.kind == kind].groupby("name")} for kind in ("dividend", "split")}
    listed_2026 = set(bars.loc[bars.d.dt.year == 2026, "symbol"])
    return {"bars": {t: g.set_index("d")[["o", "c", "v"]] for t, g in bars.groupby("symbol")}, "calendar": calendar, "div": series["dividend"],
            "split": series["split"], "today": listed_2026, "bar_rows": len(bars),
            "bvsp": store.bars("^BVSP", "1d", provider="yfinance")["c"], "divo": store.bars("DIVO11", "1d", provider="b3")["c"],
            "bova": store.bars("BOVA11", "1d", provider="b3")["c"], "cdi": store.read("rate", "SGS12", provider="bcb") / 100.0}


def on_calendar(s: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    return s.reindex(s.index.union(calendar)).ffill().reindex(calendar)


def process(D: dict, *, inferred: bool = True, neutral: bool = False, drop_unmatched_large: bool = False, base: dict | None = None) -> dict:
    """Per ticker: clean bars, jumps, events, total return and dividends. The variants reuse the detection of `base`."""
    out = {}
    empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    for t, raw in D["bars"].items():
        splits = D["split"].get(t)
        if base is None:
            clean, jumps = C.detect_jumps(raw, splits)
        else:
            clean, jumps = base[t]["clean"], base[t]["jumps"]
        events = C.effective_events(clean.index, splits, jumps, inferred=inferred)
        if drop_unmatched_large:
            events = events.drop(unmatched_large(clean, splits, jumps), errors="ignore")
        zero = list(jumps.loc[jumps.kind == "residual", "date"]) if neutral else []
        div = D["div"].get(t)
        tr = C.total_return_index(clean["c"], events, div, zero=zero) if len(clean) else empty
        out[t] = {"clean": clean, "jumps": jumps, "events": events, "tr": tr, "open": clean["o"] / clean["c"] * tr,
                  "dps": None if div is None else partial(C.annual_dps, div, events)}
    return out


def unmatched_large(clean: pd.DataFrame, splits: pd.Series | None, jumps: pd.DataFrame) -> pd.DatetimeIndex:
    """Recorded events inside the ticker's bars whose factor would make a candidate jump, with no jump found near them."""
    if splits is None or len(clean) < 2:
        return pd.DatetimeIndex([])
    used = {d for events in jumps["events"] for d in events}
    s = splits[(splits.index >= C.FIRST_DAY) & (splits.index > clean.index[0]) & (splits.index <= clean.index[-1])]
    return pd.DatetimeIndex([d for d, f in s.items() if d not in used and (1.0 / f <= C.RULES["candidate"]["low"] or 1.0 / f >= C.RULES["candidate"]["high"])])


# ---------------------------------------------------------------- universe and selection
def universes(D: dict, P: dict) -> dict:
    """year -> the universe of that year (point in time and today's list), and the formation day."""
    stats = {}
    for t, p in P.items():
        c = p["clean"]
        value = c["c"] * c["v"]
        g = value.groupby(c.index.year)
        for year, days, med in zip(g.size().index, g.size().to_numpy(), g.median().to_numpy()):
            stats.setdefault(int(year), {})[t] = (int(days), float(med))
    issuers = {C.ticker_class(t)[0] for t in P if C.ticker_class(t)[1] != 11}
    cal = D["calendar"]
    out = {}
    for year in sorted(stats):
        days = cal[cal.year == year]
        frame = pd.DataFrame.from_dict(stats[year], orient="index", columns=["days", "liquidity"]).sort_index()
        kw = dict(sessions=len(days), issuers=issuers, size=META["universe"]["size"], min_share=META["universe"]["traded_share_min"])
        out[year] = {"day": days[-1], "names": C.eligible_universe(frame, **kw), "today": C.eligible_universe(frame, allowed=D["today"], **kw)}
    return out


def formations(P: dict, U: dict, start: pd.Timestamp, metric: str, lookback: int, consistency: bool, *, top: int = TOP, key: str = "names", drop: frozenset = frozenset()) -> dict:
    out = {}
    for year, u in U.items():
        day = u["day"]
        if not start <= day < COMMON[1] or year >= COMMON[1].year:
            continue
        signals = {t: C.signal(P[t]["dps"](upto=day), year, metric, lookback, consistency) for t in u[key] if P[t]["dps"] is not None and (year, t) not in drop}
        out[day] = C.select_top(signals, u[key], top)
    return out


class Market:
    """Total-return closes and opens of the tickers ever needed, on the exchange calendar (closes forward filled)."""

    def __init__(self, D: dict, P: dict, names: list[str]):
        cal = D["calendar"][D["calendar"] <= COMMON[1]]
        self.closes = pd.DataFrame({t: on_calendar(P[t]["tr"], cal) for t in names}, index=cal)
        self.opens = pd.DataFrame({t: P[t]["open"].reindex(cal) for t in names}, index=cal)

    def run(self, forms: dict, *, cost: float = COST, exec: str = "close") -> pd.Series:
        return C.run_portfolio(C.target_weights(forms), self.closes, self.opens, cost=cost, exec=exec, end=COMMON[1])


def bench(s: pd.Series, D: dict, start: pd.Timestamp) -> pd.Series:
    cal = D["calendar"][(D["calendar"] >= start) & (D["calendar"] <= COMMON[1])]
    out = on_calendar(s, cal).dropna()
    return out / out.iloc[0]


# ---------------------------------------------------------------- blocks
def jump_stats(D: dict, P: dict, U: dict) -> tuple[dict, pd.DataFrame]:
    rows = []
    for t, p in P.items():
        for j in p["jumps"].itertuples():
            u = U.get(j.date.year)
            left = None
            if j.kind == "registered":
                left = bool(C.is_candidate(j.ratio * j.factor))
            rows.append({"ticker": t, "date": j.date, "year": j.date.year, "kind": j.kind, "ratio": j.ratio, "factor": j.factor,
                         "eligible": bool(u and t in u["names"]), "left_unexplained": left})
    j = pd.DataFrame(rows)
    out = {}
    for scope, frame in (("all_shares", j), ("eligible", j[j.eligible])):
        by = frame.kind.value_counts().to_dict()
        out[scope] = {"candidates": int(len(frame)), **{k: int(by.get(k, 0)) for k in ("registered", "inferred", "bad_print", "residual")},
                      "residual_share": float(by.get("residual", 0) / len(frame)), "registered_still_a_jump": int((frame.left_unexplained == True).sum())}  # noqa: E712
    large = {t: unmatched_large(p["clean"], D["split"].get(t), p["jumps"]) for t, p in P.items()}
    out["recorded_without_a_jump"] = {"all_shares": int(sum(len(v) for v in large.values())),
                                      "eligible": int(sum(1 for t, v in large.items() for d in v if d.year in U and t in U[d.year]["names"]))}
    return out, j


def kaggle_check(P: dict, jumps: pd.DataFrame) -> dict:
    """The inferred events from 2010 against the adjusted close of the kaggle set, over the same two dates."""
    k = jumps[(jumps.kind == "inferred") & (jumps.date >= pd.Timestamp("2010-01-01"))]
    res = store.sql("select i.symbol, b.d, b.adj_c from bar_1d b join instrument i on i.id = b.instrument_id "
                    "where i.provider = 'kaggle' and i.asset_class = 'br-equity' order by i.symbol, b.d")
    res["d"] = pd.to_datetime(res["d"])
    adj = {t: g.set_index("d")["adj_c"] for t, g in res.groupby("symbol")}
    out = {}
    for scope, frame in (("all_shares", k), ("eligible", k[k.eligible])):
        seen = confirmed = 0
        for r in frame.itertuples():
            a, idx = adj.get(r.ticker), P[r.ticker]["clean"].index
            prev = idx[idx.get_loc(r.date) - 1]
            if a is None or r.date not in a.index or prev not in a.index:
                continue
            seen += 1
            confirmed += not C.is_candidate(float(a.loc[r.date] / a.loc[prev]))
        out[scope] = {"inferred_from_2010": int(len(frame)), "with_both_dates": seen, "confirmed": int(confirmed), "share": float(confirmed / seen) if seen else None}
    return out


def vendor_check(P: dict) -> dict:
    """Identity ii: PETR3's total return here against the adjusted close of the dividend data source."""
    theirs = store.bars("PETR3", "1d", provider=VENDOR)["adj_c"].dropna()
    pair = pd.concat({"ours": P["PETR3"]["tr"], "theirs": theirs}, axis=1, join="inner").dropna()
    d = (pair.ours.pct_change() - pair.theirs.pct_change()).abs().dropna()
    far = d[d > 0.05]
    # What the dividends add on each side: the growth rate over the price alone, restated by the same share events.
    price = C.total_return_index(P["PETR3"]["clean"]["c"], P["PETR3"]["events"]).reindex(pair.index)
    applied = {"cagr_price_only": cagr(price), "dividends_add_ours": cagr(pair.ours) - cagr(price), "dividends_add_theirs": cagr(pair.theirs) - cagr(price)}
    return applied | {"start": pair.index[0], "end": pair.index[-1], "sessions": int(len(pair)), "cagr_ours": cagr(pair.ours), "cagr_theirs": cagr(pair.theirs),
            "cagr_gap": cagr(pair.ours) - cagr(pair.theirs), "days_over_5pct": int(len(far)), "worst_days": {str(k.date()): float(v) for k, v in far.sort_values(ascending=False).head(5).items()}}


def coverage(D: dict, U: dict) -> list:
    """Of each year's universe, how many names have a dividend series, listed today against delisted."""
    rows = []
    for year, u in U.items():
        live = [t for t in u["names"] if t in D["today"]]
        dead = [t for t in u["names"] if t not in D["today"]]
        rows.append({"year": year, "universe": len(u["names"]), "with_dividends": sum(t in D["div"] for t in u["names"]),
                     "listed_today": len(live), "listed_today_with_dividends": sum(t in D["div"] for t in live),
                     "delisted": len(dead), "delisted_with_dividends": sum(t in D["div"] for t in dead)})
    return rows


def rankings(D: dict, P: dict) -> tuple[dict, dict]:
    dps = {}
    for t, p in P.items():
        if p["dps"] is None:
            continue
        basis = float(np.prod(p["events"][p["events"].index > POST_DATE].to_numpy()))
        dps[t] = p["dps"]() * basis                      # the share basis of the post's date; growth rates do not depend on it
    post = META["post_parity"]["top10"]
    out = C.parity(dps, post)
    w = META["post_parity"]["wege3"]
    a, b = dps["WEGE3"].get(w["first"], 0.0), dps["WEGE3"].get(w["last"], 0.0)
    for t, row in out["tickers"].items():
        row["events"] = {str(d.date()): float(f) for d, f in P[t]["events"].items() if d.year >= row["first"]}
    for row in out["rebuilt_top"]:           # data check added with the run: dividends older than the ticker's bars cannot be restated by the jump rule
        row["first_bar_year"] = int(P[row["ticker"]]["clean"].index[0].year)
        row["inferred_events"] = int((P[row["ticker"]]["jumps"]["kind"] == "inferred").sum())
        row["residual_jumps"] = int((P[row["ticker"]]["jumps"]["kind"] == "residual").sum())
    out["rebuilt_top_with_tape_gap"] = int(sum(r["first_bar_year"] > r["first"] or r["residual_jumps"] > 0 for r in out["rebuilt_top"]))
    out["wege3"] = {"post": w["cagr"], "rebuilt": float((b / a) ** (1 / (w["last"] - w["first"])) - 1) if a > 0 and b > 0 else None}
    out["shorter"] = {str(n): [{k: r[k] for k in ("ticker", "first", "cagr")} for r in C.rank_growth(dps, n)[:10]] for n in (15, 10, 5)}
    return out, dps


def holdings_table(P: dict, U: dict, forms: dict) -> list:
    rows = []
    for day, names in forms.items():
        for i, t in enumerate(names):
            rows.append({"formation": day, "rank": i + 1, "ticker": t, "signal": C.signal(P[t]["dps"](upto=day), day.year, CFG["headline"]["metric"],
                                                                                           CFG["headline"]["lookback"], CFG["headline"]["consistency"])})
    return rows


def held_residuals(P: dict, forms: dict, index: pd.Series) -> list:
    """Unexplained and inferred jumps that fell on a name while the headline held it."""
    days = sorted(forms)
    out = []
    for a, b in zip(days, days[1:] + [COMMON[1]]):
        for t in forms[a]:
            j = P[t]["jumps"]
            for r in j[(j.date > a) & (j.date <= b) & j.kind.isin(["residual", "inferred"])].itertuples():
                out.append({"ticker": t, "date": r.date, "kind": r.kind, "ratio": r.ratio, "factor": r.factor, "ibov_same_day": float(index.pct_change().loc[r.date])})
    return out


def suspect_events(D: dict, P: dict) -> dict:
    """Ticker -> dates of the recorded events the tape contradicts (a factor with no jump, or a jump it leaves unexplained)."""
    out = {}
    for t, p in P.items():
        j = p["jumps"]
        left = [r.date for r in j[j.kind == "registered"].itertuples() if C.is_candidate(r.ratio * r.factor)]
        days = sorted(set(left) | set(unmatched_large(p["clean"], D["split"].get(t), j)))
        if days:
            out[t] = days
    return out


def held_suspects(bad: dict, portfolios: dict) -> dict:
    """Portfolio -> the suspect events that fell on a name while it was held."""
    out = {}
    for name, forms in portfolios.items():
        days = sorted(forms)
        out[name] = [f"{t} {d.date()}" for a, b in zip(days, days[1:] + [COMMON[1]]) for t in forms[a] for d in bad.get(t, []) if a < d <= b]
    return out


# ---------------------------------------------------------------- the run
def build_summary() -> tuple[dict, dict]:
    t0 = time.time()
    tick = lambda m: print(f"[{time.time() - t0:6.0f}s] {m}", flush=True)  # noqa: E731
    D = load()
    tick(f"loaded {D['bar_rows']} share bars")
    P = process(D)
    U = universes(D, P)
    tick("jumps, total returns, universes")
    par, _ = rankings(D, P)
    tick("parity")

    forms = {n: formations(P, U, COMMON[0], m, L, c) for n, m, L, c in CONFIGS}
    head_p = CFG["headline"]
    forms_long = {"headline": formations(P, U, LONG["headline"], **head_p), "lookback5": formations(P, U, LONG["lookback5"], head_p["metric"], 5, head_p["consistency"])}
    forms_top20 = formations(P, U, COMMON[0], top=20, **head_p)
    forms_today = formations(P, U, COMMON[0], key="today", **head_p)
    forms_ew = {u["day"]: u["names"] for u in U.values() if COMMON[0] <= u["day"] < COMMON[1] and u["day"].year < COMMON[1].year}
    needed = sorted({t for group in [*forms.values(), *forms_long.values(), forms_top20, forms_today, forms_ew] for names in group.values() for t in names} | {"PETR3"})
    M = Market(D, P, needed)
    tick(f"formations; {len(needed)} tickers in the panel")

    curves = {n: M.run(f) for n, f in forms.items()}
    b = {"IBOV": bench(D["bvsp"], D, COMMON[0]), "DIVO11": bench(D["divo"], D, COMMON[0]), "UNIVERSE_EW": M.run(forms_ew)}
    if curves[HEAD].index[0] != COMMON[0] or curves[HEAD].index[-1] != COMMON[1]:
        raise ValueError(f"the headline runs {curves[HEAD].index[0].date()} to {curves[HEAD].index[-1].date()}, not the registered window")
    rf = D["cdi"].reindex(curves[HEAD].index).fillna(0.0)
    grid = {n: {"metric": m, "lookback": L, "consistency": c, **block(curves[n], rf),
                "gap_ibov": cagr(curves[n]) - cagr(b["IBOV"]), "names_per_formation": float(np.mean([len(v) for v in forms[n].values()]))} for n, m, L, c in CONFIGS}
    benches = {k: block(v, rf) for k, v in b.items()}
    head = curves[HEAD]
    rel = {k: {"summary": relative.relative_summary(relative.relative_equity(head, b[k])),
               "telltale": {str(h): relative.telltale(relative.windows(head, b[k], h), h) for h in HORIZONS}} for k in ("IBOV", "DIVO11")}
    annual = pd.DataFrame({"headline": head, **b}).resample("YE").last()
    annual = (annual / annual.shift(1).fillna(1.0) - 1).iloc[1:]
    changes = [len(set(forms[HEAD][y]) - set(forms[HEAD][x])) for x, y in zip(sorted(forms[HEAD]), sorted(forms[HEAD])[1:])]
    tick("the 12 configurations and the benchmarks")

    def gap_row(curve: pd.Series, start: pd.Timestamp = COMMON[0]) -> dict:
        ib, dv = bench(D["bvsp"], D, start), D["divo"]
        return {"start": curve.index[0], "cagr": cagr(curve), "max_dd": float((curve / curve.cummax() - 1).min()), "cagr_ibov": cagr(ib),
                "gap_ibov": cagr(curve) - cagr(ib), "gap_divo": cagr(curve) - cagr(bench(dv, D, start)) if start >= dv.index[0] else None}

    rob = {"base": gap_row(head)}
    for mult in META["costs"]["stress"]:
        rob[f"cost_{mult}x"] = gap_row(M.run(forms[HEAD], cost=COST * mult))
    rob["d_plus_1"] = gap_row(M.run(forms[HEAD], exec="next_open"))
    rob["top_20"] = gap_row(M.run(forms_top20))
    today = M.run(forms_today)
    rob["today_list"] = gap_row(today)
    for k, f in forms_long.items():
        curve = M.run(f)
        rob[f"long_{k}"] = gap_row(curve, min(f))
    for k, kw in (("recorded_only", {"inferred": False}), ("residual_neutralised", {"neutral": True}), ("unmatched_large_ignored", {"drop_unmatched_large": True})):
        Pv = process(D, base=P, **kw)
        fv = formations(Pv, U, COMMON[0], **head_p)
        Mv = Market(D, Pv, sorted({t for v in fv.values() for t in v}))
        rob[k] = gap_row(Mv.run(fv)) | {"formations_changed": int(sum(set(fv[d]) != set(forms[HEAD][d]) for d in fv))}
        f4 = formations(Pv, U, COMMON[0], **CFG["h4"])
        rob[k]["cagr_h4"] = cagr(Market(D, Pv, sorted({t for v in f4.values() for t in v})).run(f4))
        if k == "unmatched_large_ignored":   # the one suspect event a portfolio holds is in the longer window
            fl = formations(Pv, U, LONG["headline"], **head_p)
            rob[f"long_headline_{k}"] = gap_row(Market(D, Pv, sorted({t for v in fl.values() for t in v})).run(fl), min(fl))
        tick(f"variant {k}")
    fh = formations(P, U, COMMON[0], drop=HAND_PICKED, **head_p)
    rob["hand_picked_artifacts_replaced"] = gap_row(Market(D, P, sorted({t for v in fh.values() for t in v})).run(fh))
    with_series = {day: [t for t in names if t in D["div"]] for day, names in forms_ew.items()}
    rob["universe_ew_with_series"] = gap_row(M.run(with_series))
    artifacts = [{"formation": day, "ticker": t, "signal": C.signal(P[t]["dps"](upto=day), day.year, head_p["metric"], head_p["lookback"], head_p["consistency"]),
                  "first_dps": float(P[t]["dps"](upto=day).get(day.year - head_p["lookback"], 0.0)), "last_dps": float(P[t]["dps"](upto=day).get(day.year, 0.0))}
                 for day, names in forms[HEAD].items() for t in names if (day.year, t) in HAND_PICKED]
    gone = {t: {"last_bar": P[t]["clean"].index[-1], "formations": [d.year for d, v in forms[HEAD].items() if t in v]}
            for t in sorted({t for v in forms[HEAD].values() for t in v} - D["today"])}
    d1 = {n: cagr(M.run(forms[n], exec="next_open")) for n in (HEAD, H4)}
    stress_h4 = {"base": cagr(curves[H4]) - cagr(head), "d_plus_1": d1[H4] - d1[HEAD],
                 **{f"cost_{m}x": cagr(M.run(forms[H4], cost=COST * m)) - cagr(M.run(forms[HEAD], cost=COST * m)) for m in META["costs"]["stress"]}}

    ibov = b["IBOV"]

    def excess(mult: float = 1.0) -> pd.Series:
        h = M.run(forms[HEAD], cost=COST * mult)
        return (1.0 + (h.pct_change() - ibov.pct_change()).fillna(0.0)).cumprod()

    cfg = {k: v for k, v in META["validation"].items() if isinstance(v, dict)}
    mat = np.column_stack([c.pct_change().fillna(0.0).to_numpy() for c in curves.values()])
    g = run_gates(excess(), config=cfg, rerun=excess, pbo_returns=mat, seed=SEED)
    gates = {"passed_required": int(sum(g["passes"].get(x, False) for x in REQUIRED)), "passes": g["passes"], "detail": g["gates"], "overall_pass": g["overall_pass"]}
    tick("gates")

    jstats, jumps = jump_stats(D, P, U)
    held_bad = held_suspects(suspect_events(D, P), {**forms, "long_headline": forms_long["headline"], "long_lookback5": forms_long["lookback5"], "top_20": forms_top20,
                                                    "today_list": forms_today, "universe_ew": forms_ew})
    kag = kaggle_check(P, jumps)
    vend = vendor_check(P)
    one = C.run_portfolio(C.target_weights({d: ["PETR3"] for d in forms[HEAD]}), M.closes, M.opens, end=COMMON[1])
    tr = M.closes["PETR3"].loc[COMMON[0]:COMMON[1]]
    ident = {"i_one_stock": {"gap": float((one / (tr / tr.iloc[0]) - 1).abs().max())}, "ii_vendor_petr3": vend, "tolerance": META["identities"]["tolerance"]}
    bova = D["bova"]
    a = D["calendar"][D["calendar"].year == 2008][-1]
    bova_check = {"start": a, "end": COMMON[1], "cagr_bova": cagr(bench(bova, D, a)), "cagr_ibov": cagr(bench(D["bvsp"], D, a))}
    bova_check["gap"] = bova_check["cagr_bova"] - bova_check["cagr_ibov"]
    fund_jumps = {s: int(len(C.detect_jumps(store.bars(s, "1d", provider="b3")[["c", "v"]])[1])) for s in ("DIVO11", "BOVA11")}
    tick("jumps, checks and identities")

    parts = {"within": par["within"], "in_top": par["in_top"], "gap_ibov": cagr(head) - cagr(ibov), "gap_divo": cagr(head) - cagr(b["DIVO11"]),
             "gap_h4": cagr(curves[H4]) - cagr(head), "p_gt1": rel["IBOV"]["telltale"][str(BARS["h5"]["horizon_years"])]["p_gt1"],
             "gap_today": cagr(today) - cagr(head), "gap_neutral": rob["residual_neutralised"]["cagr"] - cagr(head),
             "residual_share": jstats["eligible"]["residual_share"], "passed_required": gates["passed_required"]}
    V = C.verdicts(parts)
    rows = META["validation"]["dsr"]["ledger_rows"]
    fam = trials.family_n(META["family"], rows=rows)
    years = (COMMON[1] - COMMON[0]).days / 365.25
    s = {"slug": META["slug"], "n_trials": META["n_trials"], "family": META["family"], "seed": SEED, "bars": META["bars"], "headline": HEAD, "h4_config": H4,
         "window": {"start": COMMON[0], "end": COMMON[1], "years": years, "sessions": int(len(head))},
         "family_n": {"family_snapshot": fam, "program_snapshot": trials.totals(rows=rows)["program"], "this_study": META["n_trials"]},
         "power": power.p_pass(years=years, sharpe=META["power"]["expected_sharpe"], trials=fam),
         "data": {"share_tickers": len(D["bars"]), "share_bars": D["bar_rows"], "dividend_tickers": len(D["div"]), "split_tickers": len(D["split"]),
                  "dividend_tickers_listed_today": sum(t in D["today"] for t in D["div"]), "panel_tickers": len(needed)},
         "parity": par, "grid": grid, "benchmarks": benches, "relative": rel, "annual": {str(d.year): {k: float(v) for k, v in r.items()} for d, r in annual.iterrows()},
         "turnover": {"names_changed_per_year": float(np.mean(changes)), "formations": len(forms[HEAD])},
         "holdings": holdings_table(P, U, forms[HEAD]), "held_jumps": held_residuals(P, forms[HEAD], on_calendar(D["bvsp"], D["calendar"])), "jumps": jstats, "kaggle_check": kag,
         "coverage": coverage(D, U), "robustness": rob, "h4_under_stress": stress_h4, "gates": gates, "identities": ident, "bova_check": bova_check,
         "fund_jumps": fund_jumps, "suspect_events_held": held_bad, "hand_picked_artifacts": artifacts, "headline_names_without_a_2026_bar": gone, "parts": parts, "verdicts": {h: v["pass"] for h, v in V.items()}, "hypotheses": V}
    series = {"curves": curves, "bench": b, "today": today, "jumps": jumps}
    return plain(s), series


def write_results(s: dict, ser: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(s, indent=1, sort_keys=True) + "\n")
    out = lambda rows, name: pd.DataFrame(rows).to_csv(RESULTS / name, index=False, float_format="%.6f")  # noqa: E731
    out([{"ticker": t, **v} for t, v in s["parity"]["tickers"].items()], "parity.csv")
    out([{"config": n, **v} for n, v in s["grid"].items()] + [{"config": n, **v} for n, v in s["benchmarks"].items()], "grid.csv")
    counts = ser["jumps"].groupby(["year", "kind", "eligible"]).size().rename("count").reset_index()
    counts.to_csv(RESULTS / "jumps.csv", index=False)
    out(s["coverage"], "universe.csv")
    out([{"variant": k, **v} for k, v in s["robustness"].items()], "robustness.csv")
    out(s["holdings"], "holdings.csv")


def figures(s: dict, ser: dict) -> None:
    ASSETS.mkdir(exist_ok=True)
    sv = lambda fig, name: charts.save(fig, ASSETS / name)  # noqa: E731
    cur, b = ser["curves"], ser["bench"]
    span = f"{s['window']['start']} to {s['window']['end']}"
    f1 = pd.DataFrame({"Post's formula, 10 years": cur[HEAD], "Least squares, paid every year": cur[H4], "Universe, equal weight": b["UNIVERSE_EW"],
                       "DIVO11": b["DIVO11"], "Ibovespa": b["IBOV"]})
    sv(charts.line(f1, title="R$ 1 in the dividend-growth portfolios and the benchmarks", subtitle=f"{span}, ten names, rebalanced yearly, log scale",
                   y_title="R$", log=True, benchmark="Ibovespa", dashes=True), "fig01-equity.png")
    f2 = pd.DataFrame({"over the Ibovespa": relative.relative_equity(cur[HEAD], b["IBOV"]), "over DIVO11": relative.relative_equity(cur[HEAD], b["DIVO11"])})
    f2["benchmark alone"] = 1.0
    sv(charts.line(f2, title="Relative equity of the headline portfolio", subtitle=f"{span}; above 1 the selection is ahead", benchmark="benchmark alone",
                   dashes=True), "fig02-relative-equity.png")
    t = s["parity"]["tickers"]
    f3 = pd.DataFrame({"post": {k: v["post"] for k, v in t.items()}, "rebuilt": {k: v["rebuilt"] for k, v in t.items()}})
    fig = charts.bar(f3.sort_values("post", ascending=False), title="Growth of dividends per share: the post against the exchange's data",
                     subtitle="The post's ten tickers, its own first year to 2022", orientation="h", value_format="{:.1%}")
    sv(fig.update_xaxes(tickformat=".0%"), "fig03-parity.png")

    def label(v: dict) -> str:
        return f"{'endpoint' if v['metric'] == 'endpoint' else 'least squares'}, {v['lookback']}y" + (", paid every year" if v["consistency"] else "")

    names = {"IBOV": "BENCHMARK: Ibovespa", "DIVO11": "BENCHMARK: DIVO11", "UNIVERSE_EW": "BENCHMARK: universe, equal weight"}
    f4 = pd.DataFrame({"CAGR": {**{label(v) + (" (HEADLINE)" if n == HEAD else ""): v["cagr"] for n, v in s["grid"].items()},
                                **{names[n]: v["cagr"] for n, v in s["benchmarks"].items()}}})
    fig = charts.bar(f4.sort_values("CAGR", ascending=False), title="The 12 selections and the benchmarks", subtitle=f"Compound annual growth rate, {span}",
                     orientation="h", value_format="{:.1%}")
    sv(fig.update_xaxes(tickformat=".0%"), "fig04-grid.png")
    j = ser["jumps"]
    f5 = j.pivot_table(index="year", columns="kind", values="ticker", aggfunc="count").fillna(0).reindex(columns=["registered", "inferred", "bad_print", "residual"]).fillna(0)
    f5.columns = ["recorded event", "inferred split", "quote error", "unexplained"]
    sv(charts.line(f5, title="Price jumps of the tape by year and class", subtitle="All share tickers; daily closes at or below x0.60 or at or above x1.70",
                   y_title="jumps", dashes=True), "fig05-jumps.png")
    f6 = pd.DataFrame({"universe of the time": cur[HEAD], "today's list": ser["today"]})
    sv(charts.line(f6, title="Survivorship: the same rule on the two universes", subtitle=f"{span}, log scale", y_title="R$", log=True, dashes=True),
       "fig06-survivorship.png")


def main() -> None:
    s, ser = build_summary()
    write_results(s, ser)
    figures(s, ser)
    print(json.dumps(s["verdicts"]))
    print(json.dumps(s["parts"]))


if __name__ == "__main__":
    main()
