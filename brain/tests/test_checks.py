"""Deterministic alerts of a distilled summary against its input: locators, numbers, cited ids, topics."""
from oq_brain.checks import check, foreign_emails, missing_repo_paths, unknown_tickers

INPUT = "[PAGE 3]\nThe fund returned 12.5% in 2024.\n[00:12:34] he says the ratio is 1.3\n[PAGE 4]\nmore"


def test_clean_summary_has_no_alerts():
    data = {"claims": [{"text": "Stacking adds return [book-carver-2023 p. 12]", "where": "p. 3"},
                       {"text": "spoken", "where": "t=760"}],
            "numbers": [{"value": "12.5 %", "metric": "return", "where": "p. 3"},
                        {"value": "40%", "metric": "chart", "where": "frame f012"}],
            "topics": ["leverage", "new:carry"], "confidence": 0.8}
    assert check(data, INPUT, topics={"leverage"}, known_ids={"book-carver-2023"}) == []


def test_locators_must_point_at_a_marker_in_the_input():
    data = {"claims": [{"where": "p. 9"}, {"where": "t=10"}, {"where": "t=754, p. 4"}, {}]}
    assert check(data, INPUT, topics=set(), known_ids=set()) == [
        "page p. 9 has no [PAGE 9] marker in the input",
        "t=10 has no speech within 30 s in the input",
    ]


def test_numbers_must_appear_in_the_input_unless_read_from_a_frame():
    data = {"numbers": [{"value": "−12.5%", "metric": "a"}, {"value": "7.1", "metric": "b", "where": "p. 3"},
                        {"value": "99", "where": "Frame f3"}]}
    assert check(data, "loss of -12.5%", topics=set(), known_ids=set()) == [
        "page p. 3 has no [PAGE 3] marker in the input",
        "number '7.1' (b) does not appear in the input",
    ]


def test_cited_ids_must_exist_and_links_or_checkboxes_are_not_ids():
    data = {"claims": [{"text": "see [rs-yt-AbC_1 t=5] and [book-missing-2020] and [a link](x) [x] [fund-x](u)"}]}
    assert check(data, "", topics=set(), known_ids={"rs-yt-AbC_1"}) == ["cited id does not exist: [book-missing-2020]"]


def test_topics_outside_the_vocabulary_and_duplicate_alerts_collapse():
    data = {"topics": ["leverage", "gold", "gold"]}
    assert check(data, "", topics={"leverage"}, known_ids=set()) == ["topic outside the vocabulary: gold"]


def test_a_number_must_sit_on_a_cited_page_or_next_to_it():
    text = "[PAGE 1]\nintro\n[PAGE 2]\nnothing\n[PAGE 3]\nnothing\n[PAGE 4]\nreturn of -42 percent\n"
    data = {"numbers": [{"value": "-42 percent", "metric": "a", "where": "p. 3"},     # next page: tolerated
                        {"value": "-42 percent", "metric": "b", "where": "p. 1, p. 2"},
                        {"value": "-42 percent", "metric": "c"}]}                     # no page cited: anywhere
    assert check(data, text, topics=set(), known_ids=set()) == [
        "number '-42 percent' (b) is not on p. 1, p. 2 or the page next to them"]


def test_percent_spelling_and_rounded_decimals_still_match_the_input():
    text = "[PAGE 1]\nGrowth of 13.14 percent; Sharpe 0.5786769963588398; ratio 1.25\n"
    data = {"numbers": [{"value": "13.14%", "metric": "a", "where": "p. 1"},
                        {"value": "0.578677", "metric": "b", "where": "p. 1"},
                        {"value": "0.5787", "metric": "c", "where": "p. 1"},
                        {"value": "1.3", "metric": "d", "where": "p. 1"}]}       # 1.25 is not long enough to round
    assert check(data, text, topics=set(), known_ids=set()) == ["number '1.3' (d) does not appear in the input"]


def test_a_number_inside_a_longer_number_does_not_match():
    text = "[PAGE 1]\nup 153% then 0.0453% and 0.5786769963, and a 53-week high\n"
    data = {"numbers": [{"value": "53%", "metric": "a"}, {"value": "0.578", "metric": "b"},
                        {"value": "53", "metric": "c"}]}
    assert check(data, text, topics=set(), known_ids=set()) == [
        "number '53%' (a) does not appear in the input", "number '0.578' (b) does not appear in the input"]


def test_composite_values_are_checked_part_by_part():
    text = "[PAGE 1]\nreturns of 113%, 131% and 121%; thresholds T_1 = 3 and T_2 = 10\n"
    data = {"numbers": [{"value": "113% / 131% / 121%", "metric": "a", "where": "p. 1"},
                        {"value": "T_1 = 3, T_2 = 10", "metric": "b", "where": "p. 1"},
                        {"value": "113%; 140%", "metric": "c", "where": "p. 1"}]}
    assert check(data, text, topics=set(), known_ids=set()) == ["number '113%; 140%' (c) does not appear in the input"]


def test_paragraph_locators_point_at_a_marker_and_numbers_sit_on_or_next_to_it():
    text = "[PARA 1]\nintro\n\n[PARA 2]\nnothing\n\n[PARA 3]\nnothing\n\n[PARA 4]\nup 7.5% in 2024\n"
    data = {"claims": [{"where": "para. 2"}, {"where": "para. 9"}],
            "numbers": [{"value": "7.5%", "metric": "a", "where": "para. 3"},
                        {"value": "7.5%", "metric": "b", "where": "para. 1"}]}
    assert check(data, text, topics=set(), known_ids=set()) == [
        "paragraph para. 9 has no [PARA 9] marker in the input",
        "number '7.5%' (b) is not on para. 1 or the paragraph next to them"]


def test_tickers_must_be_known_or_appear_in_the_input():
    assert unknown_tickers(["RSST", "SPY", "ZZZZ"], {"RSST"}, "compared with SPY") == ["ZZZZ"]


def test_emails_absent_from_the_input_are_reported():
    assert foreign_emails(["ask ir@fund.com", "me@home.org wrote"], "contact ir@fund.com") == ["me@home.org"]


def test_repo_paths_must_exist(tmp_path):
    (tmp_path / "studies" / "001-x").mkdir(parents=True)
    (tmp_path / "studies" / "001-x" / "REPORT.md").write_text("")
    strings = ["see `studies/001-x/REPORT.md#why` and `tools/src/nope.py:12` and `other/x.py`",
               "and `studies/001-x/`"]
    assert missing_repo_paths(strings, tmp_path) == ["tools/src/nope.py"]
