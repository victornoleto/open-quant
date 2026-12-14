"""Each provider's import_local on a minimal copy of its on-disk layout, generated here."""
import gzip
import io
import json
import zipfile
from datetime import date
from urllib.error import HTTPError

import pandas as pd
import pytest

from oq_data import store
from oq_data.provider import discover

P = discover()


def gz(path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))


def put(path, text: str | bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    (path.write_bytes if isinstance(text, bytes) else path.write_text)(text)


def run(name, root):
    with store.writer() as con:
        return P[name].import_local(root, con)


def test_fred(db, tmp_path):
    fred = "observation_date,DGS10\n2020-01-02,1.88\n2020-01-03,.\n2020-01-06,1.81\n"
    gz(tmp_path / "portfolio/storage/raw/fred/v2/DGS10.csv.gz", fred.encode())
    put(tmp_path / "tactical-backtester/data/proxy/FRED_DGS10.csv", "observation_date,DGS10\n2019-12-31,1.92\n2020-01-02,1.88\n")
    put(tmp_path / "tactical-backtester/data/proxy/FRED_UNRATE.csv", "observation_date,UNRATE\n2020-01-01,3.5\n")
    counts = run("fred", tmp_path)
    assert counts == {"series/rate": 3, "series/indicator": 1}
    assert store.read("rate", "DGS10").tolist() == [1.92, 1.88, 1.81]
    assert store.read("indicator", "UNRATE").tolist() == [3.5]


def ken_french_csv(col, rows):
    lines = ["This file was created by ...", "", f",{col}"] + [f"{d},{v}" for d, v in rows] + ["", "Copyright"]
    return "\n".join(lines).encode()


def test_ken_french(db, tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("F.csv", ken_french_csv("Mkt-RF,SMB,HML,RF", [("20200102", "0.86,-0.97,-0.35,0.006")]))
    gz(tmp_path / "portfolio/storage/raw/kenfrench/v3/F-F_Research_Data_Factors_daily.zip.gz", buf.getvalue())
    put(tmp_path / "quantlab/data/factors/ken_french/F-F_Momentum_Factor_daily.csv",
        ken_french_csv("Mom", [("20200102", "1.5"), ("20200103", "-0.2")]))
    assert run("ken_french", tmp_path) == {"series/factor": 6}
    assert store.read("factor", "MKT-RF").tolist() == [0.86]
    assert store.read("factor", "MOM").tolist() == [1.5, -0.2]


def test_ken_french_five_factor_file_adds_only_rmw_and_cma(db, tmp_path):
    """The 5-factor file carries its own SMB; only RMW and CMA are written from it, SMB stays the 3-factor one."""
    def zipped(csv_bytes):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("F.csv", csv_bytes)
        return buf.getvalue()

    gz(tmp_path / "portfolio/storage/raw/kenfrench/v3/F-F_Research_Data_Factors_daily.zip.gz",
       zipped(ken_french_csv("Mkt-RF,SMB,HML,RF", [("20200102", "0.86,-0.97,-0.35,0.006")])))
    gz(tmp_path / "portfolio/storage/raw/kenfrench/v3/F-F_Research_Data_5_Factors_2x3_daily.zip.gz",
       zipped(ken_french_csv("Mkt-RF,SMB,HML,RMW,CMA,RF", [("20200102", "0.86,-5.5,-0.35,0.12,-0.04,0.006")])))
    assert run("ken_french", tmp_path) == {"series/factor": 6}
    assert store.read("factor", "SMB").tolist() == [-0.97]
    assert store.read("factor", "RMW").tolist() == [0.12]
    assert store.read("factor", "CMA").tolist() == [-0.04]


def test_bcb(db, tmp_path):
    chunk = json.dumps([{"data": "02/01/2020", "valor": "4.0213"}, {"data": "03/01/2020", "valor": "4.0507"}])
    gz(tmp_path / "portfolio/storage/raw/bcb/v5/1-0.json.gz", chunk.encode())
    put(tmp_path / "tactical-backtester/data/bcb/sgs_12.csv", "date,v\n2020-01-02,0.017\n")
    put(tmp_path / "tactical-backtester/data/ptax.csv", "date,ptax_venda\n2019-12-31,4.0307\n2020-01-02,4.0213\n")
    counts = run("bcb", tmp_path)
    assert counts["series/price"] == 3 and counts["series/rate"] == 1
    assert store.read("price", "SGS1").tolist() == [4.0307, 4.0213, 4.0507]


def test_anbima(db, tmp_path):
    day = "IMA-B;19/05/2023;9.213,470092;x\nIMA-B 5;19/05/2023;8.460,316574;x\n"
    put(tmp_path / "tactical-backtester/data/anbima/20230519.csv", day.encode("latin1"))
    assert run("anbima", tmp_path) == {"series/total": 2}
    assert store.read("total", "IMA-B").tolist() == [9213.470092]


IMA_CSV = "estudo-ciclo-de-vida/data/raw/anbima_ima_mensal.csv"


def ima_csv(root, rows):
    put(root / IMA_CSV, "\n".join(["indice,data,nivel", *(f"{i},{d},{v}" for i, d, v in rows)]))


def test_anbima_import_merges_with_stored_daily_points(db, tmp_path):
    daily = pd.Series([9213.47, 9196.68], index=pd.to_datetime(["2023-05-19", "2023-05-22"]))
    store.write("total", "IMA-B", daily, "anbima")
    ima_csv(tmp_path, [("IMA-B", "2003-09-30", 1000.0), ("IMA-B", "2023-05-31", 9300.0)])
    assert run("anbima", tmp_path) == {"series/total": 4}
    assert store.read("total", "IMA-B", provider="anbima").tolist() == [1000.0, 9213.47, 9196.68, 9300.0]


def test_anbima_drops_the_span_the_central_bank_republishes(db, tmp_path):
    days = ["2004-03-31", "2004-04-30", "2023-05-18", "2023-05-31"]
    ima_csv(tmp_path, [(i, d, 1.0) for i in ("IMA-B 5", "IMA-S", "IMA-GERAL") for d in days])
    assert run("anbima", tmp_path) == {"series/total": 6}
    assert [str(d.date()) for d in store.read("total", "IMA-B 5").index] == ["2004-03-31", "2023-05-31"]
    assert [str(d.date()) for d in store.read("total", "IMA-S").index] == days
    assert not store.has("total", "IMA-GERAL")


def test_anbima_sync_drops_the_central_bank_span_too(db, monkeypatch):
    def fake_day(d):
        return {i: (d.to_pydatetime(), 1.0) for i in ("IMA-B", "IMA-S")} if d == pd.Timestamp("2010-01-04") else {}

    monkeypatch.setattr(P["anbima"], "fetch_day", fake_day)
    monkeypatch.setattr(pd.Timestamp, "today", classmethod(lambda cls: pd.Timestamp("2010-01-05")))
    with store.writer() as con:
        assert P["anbima"].sync(con, since="2010-01-04") == {"series/total": 1}
    assert store.has("total", "IMA-S") and not store.has("total", "IMA-B")


def test_tesouro(db, tmp_path):
    rows = ["Tipo Titulo;Data Vencimento;Data Base;Taxa Compra Manha;Taxa Venda Manha;PU Compra Manha;PU Venda Manha;PU Base Manha"]
    for mat, rate in [("02/01/2021", "5,00"), ("02/01/2025", "9,00")]:
        rows.append(f"Tesouro Prefixado;{mat};02/01/2020;0;{rate};0;0;0")
    put(tmp_path / "quantlab/data/br/tesouro/raw/PrecoTaxaTesouroDireto.csv", "\n".join(rows))
    run("tesouro", tmp_path)
    assert store.read("yield", "BRPRE2Y").iloc[0] == pytest.approx(6.0, abs=0.01)
    assert not store.has("yield", "BRPRE6M") and not store.has("yield", "BRREAL2Y")


def test_tesouro_ten_year_tenor(db, tmp_path):
    rows = ["Tipo Titulo;Data Vencimento;Data Base;Taxa Compra Manha;Taxa Venda Manha;PU Compra Manha;PU Venda Manha;PU Base Manha"]
    for title, mat, rate in [("Tesouro IPCA+", "02/01/2025", "5,00"), ("Tesouro IPCA+", "02/01/2035", "7,00"),
                             ("Tesouro Prefixado", "02/01/2025", "5,00"), ("Tesouro Prefixado", "02/01/2027", "9,00")]:
        rows.append(f"{title};{mat};02/01/2020;0;{rate};0;0;0")
    put(tmp_path / "quantlab/data/br/tesouro/raw/PrecoTaxaTesouroDireto.csv", "\n".join(rows))
    run("tesouro", tmp_path)
    assert store.read("yield", "BRREAL10Y").iloc[0] == pytest.approx(6.0, abs=0.01)
    assert not store.has("yield", "BRPRE10Y")


def pink_sheet(jan=None, feb=None, drop=()) -> bytes:
    """A Pink Sheet with every column the provider reads (1.0 in 2020M01 and 2020M02 unless overridden), minus `drop`."""
    names = [n for n in P["worldbank"].COLUMNS.values() if n not in drop]
    rows = [["", *names]] + [[month, *[(over or {}).get(n, 1.0) for n in names]]
                             for month, over in (("2020M01", jan), ("2020M02", feb))]
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, sheet_name="Monthly Prices", header=False, index=False)
    return buf.getvalue()


def test_shiller_and_worldbank(db, tmp_path):
    shiller = pd.DataFrame([["Date", "P", "D", "E", "CAPE"], [1871.01, 4.44, 0.26, 0.4, None],
                            [1871.1, 4.5, 0.27, 0.4, 10.0]])
    buf = io.BytesIO()
    shiller.to_excel(buf, sheet_name="Data", header=False, index=False)
    gz(tmp_path / "portfolio/storage/raw/shiller/v1/ie_data.xls.gz", buf.getvalue())
    gz(tmp_path / "portfolio/storage/raw/worldbank/v1/pink_sheet_monthly.xlsx.gz", pink_sheet({"Gold": 1560.67}, {"Gold": "..", "Beef **": ".."}))
    run("shiller", tmp_path)
    run("worldbank", tmp_path)
    spx = store.read("price", "SHILLER_SPX")
    assert spx.tolist() == [4.44, 4.5] and list(spx.index.month) == [1, 10]
    assert store.read("indicator", "SHILLER_CAPE").tolist() == [10.0]
    assert store.read("price", "WB_GOLD").tolist() == [1560.67]
    assert store.read("price", "WB_MAIZE").tolist() == [1.0, 1.0]
    assert store.read("price", "WB_BEEF").tolist() == [1.0]  # ".." in the second month is skipped


def test_worldbank_sync_writes_every_commodity(db, monkeypatch):
    monkeypatch.setattr(P["worldbank"], "http_get", lambda url, **kw: pink_sheet({"Copper": 9000.5}))
    with store.writer() as con:
        counts = P["worldbank"].sync(con)
    assert counts == {"series/price": 2 * len(P["worldbank"].COLUMNS)}
    assert store.read("price", "WB_COPPER").tolist() == [9000.5, 1.0]
    assert store.read("price", "WB_SUGAR_WORLD").index[0] == pd.Timestamp(2020, 1, 1)


def test_worldbank_missing_column_names_it():
    with pytest.raises(ValueError, match="Silver"):
        P["worldbank"].parse(pink_sheet(drop=("Silver",)))


def test_aqr(db, tmp_path):
    sheet = pd.DataFrame([["note", None]] * 18 + [["Date", "All Macro Carry"], ["07/30/1926", 0.01], ["08/31/1926", -0.02]])
    buf = io.BytesIO()
    sheet.to_excel(buf, sheet_name="Century of Factor Premia", header=False, index=False)
    put(tmp_path / "quantlab/data/factors/external/aqr/century_factor_premia_monthly.xlsx", buf.getvalue())
    assert run("aqr", tmp_path) == {"series/factor": 2}
    assert store.read("factor", "AQR_All_Macro_Carry").tolist() == pytest.approx([1.0, -2.0])


def test_gfp_import_reads_the_legacy_extract(db, tmp_path):
    put(tmp_path / "quantlab/studies/etf/mf-long-proxy/data/gfp_trend.csv",
        "date,EQ,FI,COM,FX,MA\n1800-01-31,-0.05,-0.01,,,-0.04\n1800-02-28,0.02,0.015,0.01,-0.002,0.02\n")
    assert run("gfp", tmp_path) == {"series/factor": 8}  # empty cells are not points
    assert store.read("factor", "GFP_TREND_MA").tolist() == pytest.approx([-4.0, 2.0])
    assert store.read("factor", "GFP_TREND_COM").tolist() == pytest.approx([1.0])


def test_gfp_sync_parses_the_workbook(db, monkeypatch):
    head = [[None] * 7] * 6
    rows = [[1800, 1, -0.05, -0.01, "NA", "NA", -0.04], [1800, 2, 0.02, 0.015, 0.01, -0.002, 0.02],
            [None, None, None, None, None, None, None]]
    buf = io.BytesIO()
    pd.DataFrame(head + rows).to_excel(buf, sheet_name="Data BSV_JFE", header=False, index=False)
    monkeypatch.setattr(P["gfp"], "http_get", lambda url, **kw: buf.getvalue())
    with store.writer() as con:
        assert P["gfp"].sync(con) == {"series/factor": 8}
    eq = store.read("factor", "GFP_TREND_EQ")
    assert list(eq.index) == [pd.Timestamp(1800, 1, 31), pd.Timestamp(1800, 2, 28)]
    assert eq.tolist() == pytest.approx([-5.0, 2.0])
    assert store.read("factor", "GFP_TREND_FX").tolist() == pytest.approx([-0.2])


def sgs_payload(rows):
    return json.dumps([{"data": d, "valor": v} for d, v in rows]).encode()


def test_bcb_sync_selic_and_eur_ptax(db, monkeypatch):
    """Selic (11, 432) and EUR PTAX (21620) come from the SGS API; a 10-year window without data answers 404."""
    rows = {11: [("02/01/1986", "0.0300"), ("03/01/1986", "")], 432: [("02/01/1986", "1.50")],
            21620: [("02/01/1986", "0.5")]}

    def fake_get(url, **kwargs):
        if "dataInicial=01/01/1986" not in url:
            raise HTTPError(url, 404, "not found", None, None)
        return sgs_payload(rows[int(url.split("sgs.")[1].split("/")[0])])

    monkeypatch.setattr(P["bcb"], "http_get", fake_get)
    with store.writer() as con:
        counts = P["bcb"].sync(con, symbols=["SGS11", "432", 21620])
    assert counts["series/rate"] == 2 and counts["series/price"] == 1
    assert store.read("rate", "SGS11").tolist() == [0.03]
    assert store.read("rate", "SGS432").tolist() == [1.5]
    assert store.read("price", "SGS21620").tolist() == [0.5]


def test_bcb_fetch_without_any_data_is_empty(monkeypatch):
    def down(url, **kwargs):
        raise HTTPError(url, 404, "not found", None, None)
    monkeypatch.setattr(P["bcb"], "http_get", down)
    assert P["bcb"].fetch(11, date(2020, 1, 1), date(2020, 2, 1)).empty


@pytest.mark.parametrize("error", [HTTPError("u", 500, "server error", None, None), TimeoutError("timed out")])
def test_bcb_fetch_raises_on_any_failure_but_404(monkeypatch, error):
    """A transient failure used to leave a silent 10-year hole (the CDI, 1996-2005); now it stops the sync."""
    def down(url, **kwargs):
        raise error
    monkeypatch.setattr(P["bcb"], "http_get", down)
    with pytest.raises(type(error)):
        P["bcb"].fetch(11, date(2020, 1, 1), date(2020, 2, 1))


def test_anbima_sync_asks_every_business_day_and_skips_holidays(db, monkeypatch):
    asked = []
    levels = {"2024-03-11": 100.0, "2024-03-12": 101.0, "2024-03-14": 103.0, "2024-03-15": 104.0}   # 13th: holiday

    def fake_day(d):
        asked.append(d.strftime("%Y-%m-%d"))
        key = d.strftime("%Y-%m-%d")
        return {"IMA-B": (d.to_pydatetime(), levels[key])} if key in levels else {}

    monkeypatch.setattr(P["anbima"], "fetch_day", fake_day)
    with store.writer() as con:
        store.put_series(con, "anbima", "total", "IMA-B", pd.Series([90.0], index=pd.to_datetime(["2024-03-08"])))
        assert P["anbima"].sync(con, since="2024-03-11") == {"series/total": 5}
    assert asked[:5] == ["2024-03-11", "2024-03-12", "2024-03-13", "2024-03-14", "2024-03-15"]
    assert store.read("total", "IMA-B").tolist() == [90.0, 100.0, 101.0, 103.0, 104.0]


def test_anbima_fetch_day_posts_the_reference_date(monkeypatch):
    sent = {}

    def fake_get(url, data=None, timeout=0):
        sent.update(url=url, body=data.decode())
        return "Titulo;ignored\nIMA-B;19/05/2023;9.213,47;x\nIMA-GERAL;19/05/2023;1,0;x\n".encode("latin1")

    monkeypatch.setattr(P["anbima"], "http_get", fake_get)
    day = P["anbima"].fetch_day(pd.Timestamp("2023-05-19"))
    assert list(day) == ["IMA-B"] and day["IMA-B"][1] == 9213.47
    assert "Dt_Ref=19%2F05%2F2023" in sent["body"] and "Dt_Ref_Ver=20230519" in sent["body"]


def test_bcb_import_without_a_ptax_csv(db, tmp_path):
    put(tmp_path / "tactical-backtester/data/bcb/sgs_12.csv", "date,v\n2020-01-02,0.017\n")
    assert run("bcb", tmp_path)["series/rate"] == 1
