"""B3 (the Brazilian exchange). Keyless. Two public sources:

* COTAHIST annual files (`bar_1d`): official daily quotes of the cash equity market (market type 010: stocks, units,
  ETFs, FIIs, BDRs), in BRL **per share** (the files quote some 1990s stocks per lot of 1000; the quote factor
  column divides that out), **not** adjusted for corporate actions; `v` is the number of shares traded.
* The listed-companies API behind the B3 website (`series/dividend`, `series/split`, one series per ticker such as
  `BBAS3`, cash events since 1995 and stock events as far back as the exchange records them):
  - `dividend`: gross cash per share (dividends + interest on equity + "rendimento" paid the same day are summed), as
    paid on the ex date, **not** adjusted for later splits.
  - `split`: share-count multiplier on the ex date: `1 + factor/100` for a split or a bonus issue, `factor` for a
    reverse split. Several events on one ex date multiply. The pre-1998 rows list several alternative factors for one
    day; trust events from 1998 on, the first year of the COTAHIST archive.
  Ex date = the last "with" day the API reports + 1 business day. Shortcut: the business-day offset ignores B3
  holidays, so an ex date can land one day early; upgrade: take the next date with a bar for the ticker.
  Only tickers that have bars in the store are written (a ticker is `issuer code + class number`: ON 3, PN 4, PNA 5,
  PNB 6, PNC 7, PND 8, unit 11); only companies listed today are covered, so the history is survivorship-biased.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import time
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "b3"
URL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{year}.ZIP"
LISTED = "https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/"
COLSPECS = [(0, 2), (2, 10), (12, 24), (24, 27), (56, 69), (69, 82), (82, 95), (108, 121), (152, 170), (210, 217)]
NAMES = ["record_type", "date", "symbol", "market_type", "o", "h", "l", "c", "v", "quote_factor"]
PAUSE = 0.2                                   # seconds between calls to the listed-companies API
TYPE_CLASS = {"ON": 3, "PN": 4, "PNA": 5, "PNB": 6, "PNC": 7, "PND": 8, "UNT": 11}
ISIN_CLASS = {"ACNOR": 3, "ACNPR": 4, "ACNPA": 5, "ACNPB": 6, "ACNPC": 7, "ACNPD": 8}   # ISIN chars 7-11; units: CDAM
CASH_ACTIONS = {"DIVIDENDO", "JRS CAP PROPRIO", "RENDIMENTO"}
log = logging.getLogger(__name__)


def datasets() -> list[str]:
    return ["bar_1d", "series/dividend", "series/split"]


def read_year(payload: bytes) -> pd.DataFrame:
    """One COTAHIST zip → cash-market daily bars (`symbol, d, o, h, l, c, v`)."""
    with ZipFile(io.BytesIO(payload)) as zf:
        text = zf.read(next(n for n in zf.namelist() if n.upper().startswith("COTAHIST")))   # COTAHIST.A1998, _A2001…
    df = pd.read_fwf(io.BytesIO(text), colspecs=COLSPECS, names=NAMES, dtype=str, encoding="latin1")
    df = df[(df["record_type"] == "01") & (df["market_type"] == "010")].copy()
    df["symbol"] = df["symbol"].str.strip()
    df["d"] = pd.to_datetime(df["date"], format="%Y%m%d", errors="coerce")
    factor = pd.to_numeric(df["quote_factor"], errors="coerce").fillna(1.0).clip(lower=1.0)
    for c in ("o", "h", "l", "c"):
        df[c] = pd.to_numeric(df[c], errors="coerce") / 100.0 / factor
    df["v"] = pd.to_numeric(df["v"], errors="coerce").astype(float)
    df = df.dropna(subset=["d", "o", "h", "l", "c"]).drop_duplicates(["symbol", "d"], keep="last")
    return df[["symbol", "d", "o", "h", "l", "c", "v"]]


def _write(con, frame: pd.DataFrame) -> int:
    con.register("_b3", frame)
    try:
        return store.put_bars_query(con, name, "br-equity", "1d", "select * from _b3")
    finally:
        con.unregister("_b3")


def import_local(root: Path, con) -> dict[str, int]:
    """The raw yearly zips hold every symbol; the per-symbol parquets beside them are extracts (not read)."""
    n = 0
    for p in sorted((root / "quantlab/data/br/b3/raw").glob("COTAHIST_A*.ZIP")):
        n += _write(con, read_year(p.read_bytes()))
    return {"bar_1d": n}


def _call(endpoint: str, payload: dict):
    """One listed-companies API call: the JSON payload goes base64-encoded at the end of the URL."""
    arg = base64.b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
    return json.loads(http_get(f"{LISTED}{endpoint}/{arg}", timeout=60))


def _pages(endpoint: str, payload: dict) -> list[dict]:
    rows, page = [], 1
    while True:
        answer = _call(endpoint, {**payload, "pageNumber": page, "pageSize": 120})
        rows += answer["results"]
        if page >= answer["page"]["totalPages"]:
            return rows
        page += 1
        time.sleep(PAUSE)


def _num(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def _ex_date(text: str) -> pd.Timestamp:
    return pd.to_datetime(text, format="%d/%m/%Y") + pd.offsets.BDay(1)


def parse_dividends(issuer: str, rows: list[dict]) -> dict[str, pd.Series]:
    """Cash-event rows of one company → {ticker: gross cash per share by ex date}; unknown classes and actions skip."""
    paid: dict[tuple[str, pd.Timestamp], float] = {}
    for r in rows:
        if r["typeStock"] in TYPE_CLASS and r["corporateAction"] in CASH_ACTIONS:
            key = (f"{issuer}{TYPE_CLASS[r['typeStock']]}", _ex_date(r["lastDatePriorEx"]))
            paid[key] = paid.get(key, 0.0) + _num(r["valueCash"]) / _num(r["ratio"])   # `ratio`: shares the cash covers
    return _by_ticker(paid)


def parse_splits(rows: list[dict]) -> dict[str, pd.Series]:
    """Stock-event rows → {ticker: share-count multiplier by ex date}; the ticker comes from the ISIN of the share."""
    seen = {(r["isinCode"], r["label"], r["factor"], r["lastDatePrior"]) for r in rows}   # one row per issued asset
    mult: dict[tuple[str, pd.Timestamp], float] = {}
    for isin, label, factor, last in sorted(seen):
        cls = 11 if isin[6:10] == "CDAM" else ISIN_CLASS.get(isin[6:11])
        if cls is None or label not in ("DESDOBRAMENTO", "BONIFICACAO", "GRUPAMENTO"):
            continue
        by = _num(factor) if label == "GRUPAMENTO" else 1 + _num(factor) / 100
        key = (f"{isin[2:6]}{cls}", _ex_date(last))
        mult[key] = mult.get(key, 1.0) * by
    return _by_ticker(mult)


def _by_ticker(events: dict[tuple[str, pd.Timestamp], float]) -> dict[str, pd.Series]:
    out: dict[str, dict] = {}
    for (ticker, d), v in events.items():
        out.setdefault(ticker, {})[d] = v
    return {t: pd.Series(p, dtype=float).sort_index() for t, p in out.items()}


def _sync_actions(con, symbols) -> dict[str, int]:
    """Cash dividends and splits of the companies that have stock bars in the store (or of `symbols`)."""
    known = {r[0] for r in con.execute("select symbol from instrument where provider = ?", [name]).fetchall()}
    wanted = {s[:4] for s in (symbols or known)}
    companies = _pages("GetInitialCompanies", {"language": "pt-br"})
    issuers_of: dict[str, set[str]] = {}
    for c in companies:
        issuers_of.setdefault(c["tradingName"].strip(), set()).add(c["issuingCompany"])
    dividends: dict[str, pd.Series] = {}
    splits: dict[str, pd.Series] = {}
    failed = []
    for c in companies:
        issuer, trading = c["issuingCompany"], c["tradingName"].strip()
        if issuer not in wanted:
            continue
        if len(issuers_of[trading]) > 1:           # the dividend endpoint is keyed by trading name only
            log.warning("b3: %s skipped, trading name %r is shared by %s", issuer, trading, sorted(issuers_of[trading]))
            continue
        try:
            dividends |= parse_dividends(issuer, _pages("GetListedCashDividends",
                                                       {"language": "pt-br", "tradingName": trading}))
            time.sleep(PAUSE)
            supplement = _call("GetListedSupplementCompany", {"issuingCompany": issuer, "language": "pt-br"})
            splits |= parse_splits(supplement[0]["stockDividends"])
        except (OSError, ValueError, KeyError, IndexError) as e:
            failed.append(issuer)
            log.warning("b3: %s skipped (%s: %s)", issuer, type(e).__name__, e)
        time.sleep(PAUSE)
    if failed:
        log.warning("b3: no dividends or splits for %d companies: %s", len(failed), ", ".join(failed))
    return {f"series/{kind}": sum(store.put_series(con, name, kind, t, s) for t, s in found.items() if t in known)
            for kind, found in (("dividend", dividends), ("split", splits))}


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """Yearly files from `since` (default: the current year) to this year, then dividends and splits; `symbols`
    filters what is written (bars: exact tickers; actions: every class of the listed tickers' companies)."""
    this = pd.Timestamp.today().year
    n = 0
    for year in range(pd.Timestamp(since).year if since else this, this + 1):
        frame = read_year(http_get(URL.format(year=year), timeout=300))
        if symbols:
            frame = frame[frame.symbol.isin(symbols)]
        n += _write(con, frame)
    return {"bar_1d": n, **_sync_actions(con, symbols)}
