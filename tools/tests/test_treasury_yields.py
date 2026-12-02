import pytest

from open_quant_tools.features import treasury_yields as ty


def test_run_rejects_invalid_source():
    with pytest.raises(ValueError):
        ty.run({"source": "nope"})


def _by_label(c):
    return {r["label"]: r for r in c}


def test_curve_weekend_uses_previous_friday():
    assert ty.curve("2020-03-14") == ty.curve("2020-03-13")


def test_curve_1950_extended_only():
    c = ty.curve("1950-06-15")
    assert len(c) == 11
    ext = [r for r in c if r["value"] is not None]
    assert len(ext) == 8 and all(r["code"].endswith("EXT") for r in ext)
    by = _by_label(c)
    assert all(by[k]["value"] is None and by[k]["code"] is None for k in ("1M", "3M", "6M"))


def test_curve_2020_original():
    c = ty.curve("2020-03-13")
    assert len(c) == 11 and all(r["value"] is not None and not r["code"].endswith("EXT") for r in c)
    assert [r["label"] for r in c][:4] == ["1M", "3M", "6M", "1Y"]


def test_curve_1981_12_09_no_3m():
    by = _by_label(ty.curve("1981-12-09"))
    assert by["3M"]["value"] is None and by["3M"]["code"] is None
    assert by["10Y"]["code"] == "DGS10"
