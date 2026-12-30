"""Offline demo: made-up agreements checked in both states, on one page."""

import copy
import json
from pathlib import Path

from .check import check
from .study import EVERYTHING, changed

ROOT = Path(__file__).resolve().parents[2]


def agreements():
    base = json.loads((ROOT / "study/cases.json").read_text())["base"]
    mn, ia = base["MN"], base["IA"]
    three = {"name": "Phone, three times the price", "cash_price": 400, "payment": 23, "payments": 52, "stated_total": 1196, "stated_cost_of_lease_services": 796, "buyouts": [{"after": 12, "price": 506}]}
    fees = {"name": "Sofa, every two weeks", "every": "two weeks", "payment": 30, "payments": 39, "fees.deposit": 25, "fees.late": 5, "fees.damage_waiver": 4, "buyouts": [{"after": 10, "price": 522}]}
    big = {"name": "TV, monthly", "cash_price": 900, "every": "month", "payment": 100, "payments": 18, "stated_total": 1800, "stated_cost_of_lease_services": 900,
           "fees.late": 5, "fees.late_after_business_days": 5, "fees.delivery": 10, "fees.damage_waiver": 8, "buyouts": [{"after": 6, "price": 600}]}
    out = [changed(mn, {"name": "Sofa, weekly"}), changed(mn, fees), changed(mn, big), changed(mn, three), changed(ia, {"name": "Washer, weekly"})]
    for a in out:
        a["says"] = EVERYTHING
    return out


def write(out: Path) -> None:
    rows = []
    for a in agreements():
        rows.append({"agreement": a, "results": {s: check(copy.deepcopy(a) | {"state": s}) for s in ("MN", "IA")}})
    study = json.loads((ROOT / "study/results.json").read_text())
    page = (Path(__file__).parent / "page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", json.dumps({"rows": rows, "study": study}).replace("</", "<\\/")))
    print(f"{'made-up agreement':<32}{'Minnesota':<34}Iowa")
    for r in rows:
        cells = []
        for s in ("MN", "IA"):
            bad = sorted({x["section"] for x in r["results"][s]["rules"] if x["answer"] == "breaks"})
            cells.append(f"breaks {len(bad)} section{'s' * (len(bad) != 1)}" if bad else "breaks nothing")
        print(f"{r['agreement']['name']:<32}{cells[0]:<34}{cells[1]}")
    h = study["hand_written"]
    print(f"\nSaved study: right sections in {h['same_sections']} of {h['cases']} hand-written cases")
    print("Not legal advice.\nwrote", out)
