"""Tesouro Direto (Tesouro Transparente open data): Brazilian government zero-coupon yield curves. Keyless.

From the daily morning sell rates of every security, two curves are interpolated linearly in time to maturity at
0.5, 1, 2, 3, 5 and 10 years (no extrapolation): nominal (`Tesouro Prefixado`, LTN) as `BRPRE<tenor>`, and real
(`Tesouro IPCA+`, NTN-B Principal) as `BRREAL<tenor>`, kind `yield`, % a year.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

from oq_data import store
from oq_data.provider import http_get

name = "tesouro"
CSV_URL = ("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/"
           "796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv")
CURVES = {"Tesouro Prefixado": "BRPRE", "Tesouro IPCA+": "BRREAL"}
TENORS = [0.5, 1.0, 2.0, 3.0, 5.0, 10.0]


def datasets() -> list[str]:
    return ["series/yield"]


def tenor_label(t: float) -> str:
    return "6M" if t == 0.5 else f"{t:g}Y"


def _interp(group: pd.DataFrame, base: pd.Timestamp) -> list[float]:
    ttm = (group["Data Vencimento"] - base).dt.days.to_numpy() / 365.25
    yld = group["Taxa Venda Manha"].to_numpy()
    order = np.argsort(ttm)
    ttm, yld = ttm[order], yld[order]
    keep = ttm > 0
    ttm, yld = ttm[keep], yld[keep]
    if len(ttm) < 2:
        return [np.nan] * len(TENORS)
    return [float(np.interp(t, ttm, yld)) if ttm[0] <= t <= ttm[-1] else np.nan for t in TENORS]


def curves(raw: pd.DataFrame) -> dict[str, pd.Series]:
    out = {}
    for title, prefix in CURVES.items():
        sub = raw[raw["Tipo Titulo"] == title]
        rows = {base: _interp(g, base) for base, g in sub.groupby("Data Base")}
        frame = pd.DataFrame.from_dict(rows, orient="index", columns=TENORS).sort_index()
        out |= {f"{prefix}{tenor_label(t)}": frame[t] for t in TENORS}
    return out


def read_raw(data: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(data), sep=";", decimal=",", parse_dates=["Data Base", "Data Vencimento"],
                       dayfirst=True)


def _write(con, raw: pd.DataFrame) -> dict[str, int]:
    return {"series/yield": sum(store.put_series(con, name, "yield", k, s.astype(float))
                                for k, s in curves(raw).items() if s.notna().any())}


def import_local(root: Path, con) -> dict[str, int]:
    return _write(con, read_raw((root / "quantlab/data/br/tesouro/raw/PrecoTaxaTesouroDireto.csv").read_bytes()))


def sync(con, since=None, symbols=None) -> dict[str, int]:
    """The open-data file is the whole history (~15 MB); the curves are rebuilt from it."""
    return _write(con, read_raw(http_get(CSV_URL, timeout=300)))
