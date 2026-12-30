import copy
import json
import re
from pathlib import Path

import pytest

from rentrules import check
from rentrules.rules import RULES
from rentrules.study import at_limits, broken, carried_over, changed

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "study/cases.json").read_text())
MN, IA = CASES["base"]["MN"], CASES["base"]["IA"]


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: f"{c['state']} {c['what']}")
def test_hand_written_case(case):
    assert broken(changed(CASES["base"][case["state"]], case["change"])) == case["breaks"]


def test_every_limit_holds_to_the_cent():
    for name, r in at_limits(CASES, tries=60, seed=7).items():
        assert r["right"] == r["tries"] == 60, name


def row(a, about):
    return next(r for r in check(a)["rules"] if r["about"] == about)


def test_a_percentage_that_ends_between_cents():
    # 5% of $63.33 is $3.1665. "Not more than" means $3.16 passes and $3.17 does not.
    a = changed(MN, {"payment": 63.33, "fees.late": 3.16})
    assert row(a, "Late charge")["answer"] == "ok"
    assert row(changed(a, {"fees.late": 3.17}), "Late charge")["answer"] == "breaks"


def test_what_the_law_leaves_out_is_unclear_not_guessed():
    a = changed(MN, {"every": "two weeks"})
    assert row(a, "Late charge")["answer"] == "unclear"
    assert row(changed(a, {"fees.late": 9}), "Late charge")["answer"] == "breaks"  # too much whatever the waiting time


def test_what_the_agreement_leaves_out_is_not_stated():
    bare = {"state": "MN", "signed": "2026-10-01"}
    r = check(bare)
    assert r["answer"] == "not stated" and {x["answer"] for x in r["rules"]} == {"not stated"}
    assert {x["answer"] for x in check(bare | {"state": "IA"})["rules"]} == {"not stated"}


def test_dates_outside_what_was_compared_are_not_checked():
    for state, day in (("MN", "2008-12-31"), ("IA", "2008-12-31"), ("MN", "2027-01-01")):
        r = check(changed(CASES["base"][state], {"signed": day}))
        assert r["answer"] == "not checked" and not r["rules"]
    assert check(changed(MN, {"signed": "2009-01-01"}))["answer"] == "ok"


def test_a_long_first_period_is_outside_this_law():
    assert check(changed(MN, {"first_period_days": 365}))["answer"] == "not checked"


def test_minnesota_price_is_never_called_fine_without_the_warning():
    a = changed(MN, CASES["cases"][26]["change"])
    assert a["payment"] * a["payments"] == 3 * a["cash_price"]
    assert "no limit on the total of payments" in check(a)["note"] and "Court rulings" in check(a)["note"]


def test_each_answer_carries_its_section_and_words():
    for a in (MN, IA):
        for r in check(a)["rules"]:
            assert r["section"] and len(r["quote"]) > 25 and r["url"].startswith("https://www.")
            assert re.split(r"[(,]", r["section"])[0] in r["url"]


def test_quotes_were_found_in_every_edition():
    editions = json.loads((ROOT / "study/editions.json").read_text())
    for name, e in editions.items():
        assert e["found"] == e["quotes"] == sum(r["state"] == name[:2] for r in RULES), name


def test_saved_results_match_a_fresh_run():
    saved = json.loads((ROOT / "study/results.json").read_text())
    assert saved["carried_over"] == carried_over(CASES)
    assert saved["hand_written"]["misses"] == []


def test_input_is_not_changed():
    before = copy.deepcopy(MN)
    check(MN)
    assert MN == before
