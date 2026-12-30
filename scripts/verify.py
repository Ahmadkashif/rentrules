"""Fetch each edition of the two laws once into data/, then look for every quote in every edition.

    uv run python scripts/verify.py          # about 30 MB the first time
    uv run python scripts/verify.py --live   # fetch the current sections again and compare
"""

import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from rentrules.check import CHECKED
from rentrules.rules import RULES

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCE = {"MN": "https://www.revisor.mn.gov/statutes/{}/cite/325F/pdf", "IA": "https://www.legis.iowa.gov/docs/code/{}/537.pdf"}
HEADER = re.compile(r"(?m)^.*(CONSUMER CREDIT CODE|Iowa Code (20\d\d|Supplement)|MINNESOTA STATUTES (19|20)\d\d|Official Publication|Revisor of Statutes|Copyright ©).*$|^\s*\d+\s+[A-Z ;,.]+\s+325F\.\d+\s*$|^\s*325F\.\d+\s+[A-Z ;,.]+\s+\d+\s*$")


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9$]+", " ", text.lower()).split())


def fetch(url, path):
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rentrules-fetch/0.1"}), timeout=60) as r:
            path.write_bytes(r.read())
        time.sleep(1)
    return path


def words(path):
    raw = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
    return plain(HEADER.sub("", raw))


missing, seen = [], {}
for state, info in CHECKED.items():
    for year in info["editions"] + ([2027] if state == "IA" else []):
        path = DATA / f"{state.lower()}-{year}.pdf"
        if "--live" in sys.argv and year == info["editions"][-1]:
            path.unlink(missing_ok=True)
        text = words(fetch(SOURCE[state].format(year), path))
        quotes = [r for r in RULES if r["state"] == state]
        gone = [r["section"] + " " + r["about"] for r in quotes if plain(r["quote"]) not in text]
        seen[f"{state} {year}"] = {"quotes": len(quotes), "found": len(quotes) - len(gone), "missing": gone}
        print(state, year, f"{len(quotes) - len(gone)} of {len(quotes)} quotes found", *gone, sep="  ")
        missing += gone
(DATA.parent / "study/editions.json").write_text(json.dumps(seen, indent=1) + "\n")
sys.exit(bool(missing))
