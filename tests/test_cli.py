import json
import re
from pathlib import Path

import pytest

from rentrules.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_exit_codes_and_text(capsys):
    assert main(["check", str(ROOT / "examples/minnesota-clean.json")]) == 0
    assert main(["check", str(ROOT / "examples/minnesota-problems.json")]) == 1
    out = capsys.readouterr().out
    assert "BREAKS: Security deposit" in out and '"A lessor may not charge a security deposit."' in out and "Not legal advice" in out


@pytest.mark.parametrize("change, message", [
    ({"cash_prise": 1}, "did you mean 'cash_price'"), ({"state": "TX"}, "state must be MN or IA"), ({"signed": "soon"}, "signed must be a date"),
    ({"payment": -5}, "cannot be negative"), ({"payment": "NaN"}, "endless"), ({"payment": True}, "must be an amount"), ({"payments": 0}, "at least 1"),
    ({"buyouts": [{"after": 500, "price": 1}]}, "only 78"), ({"says": "all"}, "must be a list"), ({"clauses": ["bad"]}, "unknown entry"), ({"every": "day"}, "every must be")])
def test_bad_input_is_an_error(change, message, tmp_path, capsys):
    a = json.loads((ROOT / "examples/minnesota-clean.json").read_text()) | change
    (tmp_path / "a.json").write_text(json.dumps(a))
    assert main(["check", str(tmp_path / "a.json")]) == 2
    assert message in capsys.readouterr().err


def test_limits(capsys):
    assert main(["limits", "--state", "IA", "--cash", "600", "--every", "week", "--payments", "78"]) == 0
    out = capsys.readouterr().out
    assert "$15.38" in out and "$1,200.00" in out
    assert main(["limits", "--state", "MN", "--cash", "600", "--every", "week", "--payments", "78"]) == 0
    assert "no limit in these sections" in capsys.readouterr().out
    assert main(["limits", "--state", "IA", "--cash", "nan", "--every", "week", "--payments", "78"]) == 2


def test_demo_page_is_self_contained(tmp_path):
    page = tmp_path / "index.html"
    assert main(["demo", "--out", str(page)]) == 0
    text = page.read_text()
    assert "/*DATA*/null" not in text and not re.search(r"\b(src|href)=", text) and "Not legal advice" in text
