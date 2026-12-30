"""Hand-written cases, limits tested to the cent, and one state's contract checked in the other."""

import copy
import json
import random
from decimal import Decimal as D
from pathlib import Path

from .agreement import DISCLOSURES
from .check import check, limits


EVERYTHING = list(DISCLOSURES)


def changed(base, change):
    a = copy.deepcopy(base)
    for k, v in change.items():
        if k.startswith("fees."):
            a["fees"][k[5:]] = v
        else:
            a[k] = v
    return a


def broken(a):
    return sorted({r["section"] for r in check(a)["rules"] if r["answer"] == "breaks"})


def hand_cases(cases):
    rows = []
    for c in cases["cases"]:
        a = changed(cases["base"][c["state"]], c["change"])
        other = changed(a, {"state": "IA" if c["state"] == "MN" else "MN"})
        if "says" not in c["change"]:  # do not blame the other state's rules for wording only it asks for
            other["says"] = EVERYTHING
        rows.append({"state": c["state"], "what": c["what"], "expected": c["breaks"], "found": broken(a),
                     "other_state": bool(broken(other)), "twice_cash": a["payment"] * a["payments"] > 2 * a["cash_price"]})
    bad = lambda r: bool(r["expected"])
    count = lambda f: {"bad_caught": sum(bad(r) and bool(f(r)) for r in rows), "good_wrongly_flagged": sum(not bad(r) and bool(f(r)) for r in rows)}
    return {"cases": len(rows), "bad": sum(map(bad, rows)), "good": sum(not bad(r) for r in rows), "same_sections": sum(r["expected"] == r["found"] for r in rows),
            "misses": [r for r in rows if r["expected"] != r["found"]],
            "rentrules": count(lambda r: r["found"]), "the other state's rules": count(lambda r: r["other_state"]), "only: total over twice the cash price": count(lambda r: r["twice_cash"])}


def at_limits(cases, tries=300, seed=49):
    """Set each amount to the most allowed, then one step past it. Limits here are worked out in whole cents, apart from the rule code."""
    rng, results = random.Random(seed), {}
    for _ in range(tries):
        for state in ("MN", "IA"):
            every, n = rng.choice([("week", rng.randint(40, 104)), ("month", rng.randint(9, 24))])
            pay = rng.randint(1000, 20000) // 5 * 5  # cents
            cash = -(-pay * n // 2) if state == "IA" else rng.randint(pay * n // 4, pay * n)
            k, items = rng.randint(1, n // 2), rng.randint(1, 10)
            total, paid = pay * n, pay * k
            month, usd = every == "month", lambda c: str(D(c) / 100)
            a = changed(cases["base"][state], {"every": every, "payments": n, "payment": usd(pay), "cash_price": usd(cash), "items": items, "stated_total": usd(total), "buyouts": []})
            if state == "MN":
                a["stated_cost_of_lease_services"] = usd(total - cash)
                a["fees"] |= {"damage_waiver": 0, "late": 0, "late_after_business_days": 3}
                top = {"fees.late": max(300, pay * 5 // 100), "fees.delivery": 3000 if items > 5 else 1500, "fees.deposit": 0, "fees.damage_waiver": pay // 10,
                       "final_payment": 0, "fees.early_end": 0, "buyouts": ((total - paid) * 55 + 50) // 100}
            else:
                a["fees"] |= {"late_after_business_days": 5, "initial": 0, "delivery": 0}
                top = {"fees.late": 500 if month else 300, "fees.delivery": 2500 if items > 5 else 1000, "fees.initial": 1000, "final_payment": 2 * pay, "fees.early_end": 0,
                       "buyouts": cash - paid // 2}
            top |= {"fees.pickup": 700, "fees.reinstatement": 500}
            set_ = lambda f, c: changed(a, {f: [{"after": k, "price": usd(c)}] if f == "buyouts" else usd(c)})
            for f, c in top.items():
                r = results.setdefault(f"{state} {f}", {"tries": 0, "right": 0})
                r["tries"] += 1
                r["right"] += not broken(set_(f, c)) and len(broken(set_(f, c + 1))) == 1
            if state == "IA":
                r = results.setdefault("IA cash_price", {"tries": 0, "right": 0})
                r["tries"] += 1
                r["right"] += not broken(a) and broken(changed(a, {"cash_price": usd(cash - 1)})) == ["537.3608(1)"]
    return results


def carried_over(cases):
    """A contract that charges the most one state allows, checked in the other."""
    out = {}
    for home, away in (("IA", "MN"), ("MN", "IA")):
        a = copy.deepcopy(cases["base"][home])
        top = limits(home, D(a["cash_price"]), a["every"], a["payments"])
        if home == "IA":
            a |= {"payment": str(top["payment"]), "stated_total": str(top["payment"] * a["payments"])}
            a["buyouts"] = [{"after": 10, "price": str(D(600) - top["payment"] * 5)}]
        a["says"] = EVERYTHING  # wording is not the point here
        assert not broken(a)
        out[f"{home} contract in {away}"] = [{"section": r["section"], "about": r["about"], "found": r["found"]} for r in check(a | {"state": away})["rules"] if r["answer"] == "breaks"]
    return out


def run(folder: Path) -> dict:
    cases = json.loads((folder / "cases.json").read_text())
    return {"hand_written": hand_cases(cases), "at_limits": at_limits(cases), "carried_over": carried_over(cases)}
