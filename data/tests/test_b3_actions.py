"""B3 provider: COTAHIST quote factor, and dividends and splits from the listed-companies API (network faked)."""
import base64
import io
import json
import logging
import zipfile

import pandas as pd
import pytest

from oq_data import store
from oq_data.provider import discover

b3 = discover()["b3"]


def cotahist_line(symbol, close, quote_factor="0000001", market="010"):
    rec = list(" " * 245)
    for (a, b), v in {(0, 2): "01", (2, 10): "20240102", (12, 24): symbol.ljust(12), (24, 27): market,
                      (56, 69): "0000000003000", (69, 82): "0000000003100", (82, 95): "0000000002900",
                      (108, 121): f"{close:013d}", (152, 170): "000000000000001000", (210, 217): quote_factor}.items():
        rec[a:b] = v
    return "".join(rec)


def cotahist_zip(lines, member="COTAHIST_A2024.TXT"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(member, "\n".join(lines))
    return buf.getvalue()


def test_read_year_divides_the_quote_factor_out():
    frame = b3.read_year(cotahist_zip([cotahist_line("OLD3", 723, "0001000"), cotahist_line("NEW3", 723),
                                       cotahist_line("BLK3", 723, "       ")]))
    assert frame.set_index("symbol").c.to_dict() == pytest.approx({"OLD3": 0.00723, "NEW3": 7.23, "BLK3": 7.23})


@pytest.mark.parametrize("member", ["COTAHIST.A1998", "COTAHIST_A2001", "COTAHIST_A2024.TXT"])
def test_read_year_accepts_every_member_name_of_the_archive(member):
    assert len(b3.read_year(cotahist_zip([cotahist_line("OLD3", 723)], member))) == 1


def company(code, name):
    return {"issuingCompany": code, "tradingName": name, "status": "A"}


def cash(kind, action, value, last, ratio="1"):
    return {"typeStock": kind, "corporateAction": action, "valueCash": value, "ratio": ratio, "lastDatePriorEx": last}


def stock(isin, label, factor, last, asset="x"):
    return {"assetIssued": asset, "isinCode": isin, "label": label, "factor": factor, "lastDatePrior": last}


COMPANIES = [company("BBAS", "BRASIL  "), company("TAEE", "TAESA"), company("DUPA", "TWIN"), company("DUPB", "TWIN"),
             company("ERRO", "BROKEN"), company("EMPT", "EMPTY"), company("NOCO", "NO BARS")]
DIVIDENDS = {
    "BRASIL": [[cash("ON", "DIVIDENDO", "0,2", "15/04/2024"), cash("ON", "JRS CAP PROPRIO", "0,1", "15/04/2024"),
                cash("ON", "DIVIDENDO", "500,0", "19/04/2024", ratio="1000"), cash("PN", "DIVIDENDO", "9,0", "15/04/2024")],
               [cash("ON", "AMORTIZACAO", "9,0", "15/04/2024"), cash("XX", "DIVIDENDO", "9,0", "15/04/2024")]],
    "TAESA": [[cash("UNT", "RENDIMENTO", "1.234,5", "02/05/2024")]],
}
SUPPLEMENT = {
    "BBAS": [stock("BRBBASACNOR3", "DESDOBRAMENTO", "100,00000000000", "15/04/2024", "a"),
             stock("BRBBASACNOR3", "DESDOBRAMENTO", "100,00000000000", "15/04/2024", "b"),   # same event, other asset
             stock("BRBBASACNOR3", "GRUPAMENTO", "0,00100000000", "23/01/2004"),
             stock("BRBBASACNOR3", "BONIFICACAO", "20,0", "10/05/2010"),
             stock("BRBBASACNOR3", "BONIFICACAO", "30,0", "10/05/2010"),
             stock("BRBBASA04OR8", "DESDOBRAMENTO", "100,0", "15/04/2024"),                  # not a plain share
             stock("BRBBASACNOR3", "CIS RED CAP", "25,0", "15/04/2024")],                    # not a split
    "TAEE": [stock("BRTAEECDAM10", "DESDOBRAMENTO", "200,0", "04/12/2012"),
             stock("BRTAEEACNPR6", "DESDOBRAMENTO", "200,0", "04/12/2012")],                 # TAEE4 has no bars
}
CALLS = []


def fake_http(url, data=None, headers=None, timeout=0):
    if not url.startswith(b3.LISTED):
        return cotahist_zip([cotahist_line(s, 1000) for s in ("BBAS3", "TAEE11", "DUPA3", "DUPB3", "ERRO3", "EMPT3")]
                            + [cotahist_line("BBAS3F", 1000, market="020")])
    endpoint, arg = url.removeprefix(b3.LISTED).split("/")
    payload = json.loads(base64.b64decode(arg))
    CALLS.append((endpoint, payload))
    page = payload.get("pageNumber", 1)
    if endpoint == "GetInitialCompanies":
        rows = COMPANIES[:4] if page == 1 else COMPANIES[4:]
        return json.dumps({"page": {"totalPages": 2}, "results": rows}).encode()
    if endpoint == "GetListedCashDividends":
        name = payload["tradingName"]
        if name == "BROKEN":
            raise OSError("503")
        if name == "EMPTY":
            return b""
        pages = DIVIDENDS.get(name, [[]])
        return json.dumps({"page": {"totalPages": len(pages)}, "results": pages[page - 1]}).encode()
    return json.dumps([{"stockDividends": SUPPLEMENT.get(payload["issuingCompany"], [])}]).encode()


@pytest.fixture
def api(monkeypatch):
    CALLS.clear()
    monkeypatch.setattr(b3, "http_get", fake_http)
    monkeypatch.setattr(b3, "PAUSE", 0)


def read(kind, ticker):
    s = store.read(kind, ticker)
    return {d.strftime("%Y-%m-%d"): v for d, v in s.items()}


def test_sync_writes_bars_dividends_and_splits(db, api, caplog):
    with caplog.at_level(logging.WARNING), store.writer() as con:
        counts = b3.sync(con)
    assert counts == {"bar_1d": 6, "series/dividend": 3, "series/split": 4}
    # 15/04 (Mon) → ex 16/04: 0.2 + 0.1 summed; 19/04 (Fri) → ex 22/04: 500 per 1000 shares; PN and bad rows skipped
    assert read("dividend", "BBAS3") == pytest.approx({"2024-04-16": 0.3, "2024-04-22": 0.5})
    assert read("dividend", "TAEE11") == pytest.approx({"2024-05-03": 1234.5})
    # split 1:2 (rows for two assets count once), reverse split on Mon 26/01/2004, two bonus issues on one day multiply
    assert read("split", "BBAS3") == pytest.approx({"2004-01-26": 0.001, "2010-05-11": 1.2 * 1.3, "2024-04-16": 2.0})
    assert read("split", "TAEE11") == pytest.approx({"2012-12-05": 3.0})
    assert not store.has("dividend", "BBAS4") and not store.has("split", "TAEE4")
    assert "TWIN" in caplog.text and "ERRO, EMPT" in caplog.text
    assert not any(p.get("issuingCompany") == "NOCO" or p.get("tradingName") == "NO BARS" for _, p in CALLS)
    assert [p["pageNumber"] for e, p in CALLS if e == "GetListedCashDividends" and p["tradingName"] == "BRASIL"] == [1, 2]


def test_sync_symbols_limit_the_companies(db, api, caplog):
    with caplog.at_level(logging.WARNING), store.writer() as con:
        counts = b3.sync(con, symbols=["BBAS3", "TAEE11"])
    assert counts == {"bar_1d": 2, "series/dividend": 3, "series/split": 4}
    with store.writer() as con:
        assert b3.sync(con, symbols=["BBAS3"]) == {"bar_1d": 1, "series/dividend": 2, "series/split": 3}
    assert caplog.text == ""
    assert b3.datasets() == ["bar_1d", "series/dividend", "series/split"]
