import pytest

from open_quant_tools.features import pca




def test_pca_invalid():
    base = {"tickers": "SPYSIM TLTSIM", "start_date": "2010-01-01", "end_date": "2012-12-31",
            "target_currency": "USD", "frequency": "MONTHLY", "return_matrix": "CORRELATION"}
    with pytest.raises(NotImplementedError):
        pca.run({**base, "target_currency": "BRL"})
    for over in ({"tickers": "SPYSIM"}, {"tickers": "SPYSIM spysim"}, {"return_matrix": "X"}, {"frequency": "WEEKLY"}):
        with pytest.raises(ValueError):
            pca.run({**base, **over})
