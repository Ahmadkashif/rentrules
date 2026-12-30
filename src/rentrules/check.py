import datetime as dt
from decimal import ROUND_DOWN, Decimal as D

from .agreement import read
from .rules import RULES

READ_ON = "2026-12-31"
# Every quote was found in the oldest and newest of these editions, and in those between.
CHECKED = {"MN": {"from": dt.date(2009, 1, 1), "editions": [2008, 2010, 2014, 2020, 2025, 2026]},
           "IA": {"from": dt.date(2009, 1, 1), "editions": [2009, 2013, 2015, 2020, 2025, 2026]}}
ORDER = ("breaks", "unclear", "not stated", "ok")
NOTES = {"MN": "These sections set no limit on the total of payments. Court rulings and Minnesota's interest limits (section 334.01) are not checked, and they may matter.",
         "IA": "Agreements above a federal dollar threshold fall outside this law (537.3604(8)(e)). That threshold is not checked."}


def check(raw: dict) -> dict:
    """Every rule of the agreement's state, with an answer, the section and its words."""
    a = read(raw)
    state, out = a["state"], {"name": a["name"], "state": a["state"], "note": NOTES[a["state"]], "read_on": READ_ON}
    if a["signed"] < CHECKED[state]["from"] or a["signed"] > dt.date.fromisoformat(READ_ON):
        return out | {"answer": "not checked", "why": f"The rules were compared with editions from {CHECKED[state]['editions'][0]} on and read on {READ_ON}. This agreement was signed on {a['signed']}.", "rules": []}
    if a["first_period_days"] and a["first_period_days"] > 124:
        return out | {"answer": "not checked", "why": "The first period is longer than four months, so this is not a rental-purchase agreement under this law.", "rules": []}
    rows = []
    for r in RULES:
        found = r["check"](a) if r["state"] == state else None
        if found:
            rows.append({k: r[k] for k in ("section", "about", "quote", "url")} | {"answer": found[0], "found": found[1]})
    rows.sort(key=lambda r: ORDER.index(r["answer"]))
    return out | {"answer": rows[0]["answer"], "why": "", "rules": rows}


def limits(state: str, cash: D, every: str, payments: int, items: int = 1) -> dict:
    """The most each charge can be. None means these sections set no limit."""
    down = lambda x: x.quantize(D("0.01"), ROUND_DOWN)
    month = every == "month"
    if state == "IA":
        return {"payment": down(2 * cash / payments), "total": 2 * cash, "starting fee": D(10), "delivery (instead of a starting fee)": D(25 if items > 5 else 10),
                "late charge": D(5 if month else 3), "home collection": D(7), "reinstatement": D(5)}
    return {"payment": None, "total": None, "deposit": D(0), "delivery": D(30 if items > 5 else 15), "late charge": "greater of $3.00 and 5% of the payment",
            "home collection": D(7), "reinstatement": D(5), "damage waiver": "10% of the payment"}
