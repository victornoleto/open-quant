"""The committed results back the report: the registered bars, the verdicts recomputed from the written results, the n of
the trial family, the key numbers and the figures. Offline: it reads results/ and meta.yaml, never the market database."""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
import run  # noqa: E402

C = run.C

from oq_tools.validation import trials  # noqa: E402

META = C.META
SUMMARY = json.loads((STUDY / "results/summary.json").read_text())
VERDICTS = {"H1": False, "H2": False, "H3": True, "H4": False, "H5": False, "H6": True, "H7": True}
PREREG = ("docs(studies): brazil/007 pre-registration (hypotheses, bars, one registered real-yield rule, 8 trials, "
          "brazil-real-yield-tilt family) before the first run")
MIXES = ("40/60", "60/40")


def close(value, expected, tol=2e-3):
    assert value == pytest.approx(expected, abs=tol)


def test_verdicts_are_recomputed_from_the_written_results_and_match_the_summary():
    got = {h: v["pass"] for h, v in C.verdicts(SUMMARY["parts"]).items()}
    assert got == SUMMARY["verdicts"] == VERDICTS


def test_the_parts_are_the_numbers_of_the_blocks():
    p = SUMMARY["parts"]
    for m in MIXES:
        assert p["h1"][m] == SUMMARY["full"]["versus"][m]["ratio"] == pytest.approx(SUMMARY["robustness"]["base"]["h1"][m])
        assert p["h2"][m] == SUMMARY["windows"]["accumulation"]["10"]["versus"][m]["share"]
        assert p["h7"][m] == SUMMARY["gates"]["against"][m]["passed_required"]


def test_the_bars_are_the_registered_ones():
    assert SUMMARY["bars"] == json.loads(json.dumps(META["bars"], default=str))


def test_n_trials_family_and_ledger_are_the_registered_ones():
    assert META["n_trials"] == 8 == SUMMARY["n_trials"]
    assert META["family"] == SUMMARY["family"] == "brazil-real-yield-tilt"
    rows = META["validation"]["dsr"]["ledger_rows"]
    assert trials.family_n(META["family"], rows=rows) == 8 == SUMMARY["family_n"]["family_snapshot"]
    with open(trials.LEDGER, newline="") as fh:
        mine = [r for r in csv.DictReader(fh) if r["study"] == META["slug"]]
    assert len(mine) == 1 and mine[0]["n_configs"] == "8"
    assert SUMMARY["power"]["p_pass"] == META["power"]["p_pass_required_gates"] == 0.0


def test_the_pre_registration_comes_before_the_run_and_meta_did_not_change():
    try:
        meta = subprocess.run(["git", "log", "--format=%s", "--", "meta.yaml"], cwd=STUDY, capture_output=True,
                              text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    assert [x for x in meta if x] == [PREREG]


def test_the_window_has_no_proxy_month_and_the_regimes_are_counted():
    d = SUMMARY["data"]
    assert (d["first"], d["last"], d["months"]) == ("2005-08", "2026-11", 256)
    assert not any(d["proxy_months"].values())
    r = SUMMARY["full"]["regimes"]
    assert (r["count"], r["switches"], r["raw_crossings"]) == (5, 4, 10)
    for m in MIXES:
        v = SUMMARY["full"]["versus"][m]
        assert sum(v["contributions"]) == pytest.approx(v["log_ratio"])


def test_key_numbers_of_the_history():
    p = SUMMARY["parts"]
    close(p["h1"]["40/60"], 1.196)
    close(p["h1"]["60/40"], 0.883)
    close(p["h2"]["40/60"], 1.0)
    close(p["h2"]["60/40"], 0.380)
    close(p["h3"]["rule"]["m1"], 4.171, 5e-3)
    close(p["h3"]["40/60"]["m1"], 4.150, 5e-3)
    close(p["h3"]["60/40"]["m1"], 4.059, 5e-3)
    close(p["h3"]["rule"]["m2"], 3.562, 5e-3)
    close(p["h3"]["60/40"]["m2"], 3.309, 5e-3)
    close(p["h4"]["40/60"], 0.655)
    close(p["h4"]["60/40"], 0.471)


def test_key_numbers_of_the_forecasts_the_model_and_the_gates():
    p = SUMMARY["parts"]
    for years, t in (("3", 26.65), ("5", 8.04), ("10", 18.17)):
        close(p["h5"]["rf"][years]["t_slope"], t, 0.05)
    for years, t in (("3", -1.99), ("5", -2.02), ("10", -3.91)):
        close(p["h5"]["rv"][years]["t_slope"], t, 0.005)
    close(p["h6"]["linked"]["mean"], 0.786)
    close(p["h6"]["placebo"]["mean"], 0.753)
    assert p["h7"] == {"40/60": 3, "60/40": 1}


def test_the_matched_weight_control_added_after_the_first_run():
    m = SUMMARY["matched_weight"]
    close(m["full"]["ratio"], 1.000)
    close(m["full"]["mean_equity_target"], 0.5175)
    assert m["full"]["ratio"] == pytest.approx(m["full"]["rule_wealth_real"] / m["full"]["matched_wealth_real"])
    assert m["full"]["rule_wealth_real"] == pytest.approx(SUMMARY["full"]["accounts"]["rule"]["wealth_real"])
    for mix, share in (("40/60", "0.40"), ("60/40", "0.60")):          # the grid's ends are the registered mixes
        assert m["full"]["fixed_mixes"][share] == pytest.approx(SUMMARY["full"]["accounts"][mix]["wealth_real"])
    for years, n, share, median in (("5", 197, 0.817, 1.010), ("10", 137, 0.832, 1.022), ("15", 77, 0.610, 1.006)):
        v = m["windows"][years]
        assert v["windows"] == n == SUMMARY["windows"]["accumulation"][years]["windows"]
        close(v["share"], share, 5e-3)
        close(v["median_ratio"], median)


def test_every_variant_and_model_is_in_the_results():
    assert set(SUMMARY["robustness"]) == {"base", "limits 2/6", "limits 4/8", "steps", "5-year yield",
                                          "main on the 5-year window", "D+1", "costs 2x", "costs 3x"}
    for model in ("linked", "placebo"):
        assert set(SUMMARY["montecarlo"]["models"][model]["plans"]) == {"rule", *MIXES}
    assert SUMMARY["montecarlo"]["n"] == 10_000 and SUMMARY["montecarlo"]["seeds"] == [201, 202, 203, 204, 205]


def test_the_figures_the_tables_and_the_csvs_exist():
    for f in run.FIGURES:
        assert (STUDY / "assets" / f"{f}.png").stat().st_size > 10_000, f
    for f in ("windows", "segments", "prediction", "montecarlo", "signal"):
        assert (STUDY / "results" / f"{f}.csv").stat().st_size > 0, f
    assert "## Verdicts" in (STUDY / "results/tables.md").read_text()
