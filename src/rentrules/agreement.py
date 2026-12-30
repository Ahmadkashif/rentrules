"""An agreement as plain fields. Anything left out is reported as not stated, never assumed."""

import datetime as dt
import difflib
from decimal import Decimal

MONEY = ("cash_price", "payment", "final_payment", "taxes_and_fees", "stated_total", "stated_cost_of_lease_services")
WHOLE = ("payments", "items", "first_period_days", "reinstate_days", "reinstate_days_after_60_percent")
FEES = ("initial", "delivery", "deposit", "late", "pickup", "reinstatement", "damage_waiver", "early_end")
FEE_WHOLE = ("late_after_business_days", "pickups_allowed")
DISCLOSURES = ("total_of_payments", "payment_schedule", "cost_of_lease_services", "first_payment", "no_ownership_until_paid", "extra_charges",
               "loss_liability", "waiver_optional", "item_description", "purchase_option", "cash_price", "lessee_rights", "notice_to_lessee")
CLAUSES = ("confession_of_judgment", "breach_of_peace", "waives_defenses")
OTHER = ("name", "state", "signed", "every", "fees", "buyouts", "says", "clauses")
EVERY = ("week", "two weeks", "month")


def _known(keys, allowed, where):
    for k in keys:
        if k not in allowed:
            near = difflib.get_close_matches(str(k), allowed, 1)
            raise ValueError(f"{where}: unknown entry {k!r}" + (f", did you mean {near[0]!r}?" if near else ""))


def _money(v, where):
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise ValueError(f"{where} must be an amount")
    try:
        d = Decimal(str(v))
    except ArithmeticError:
        raise ValueError(f"{where} must be an amount, got {v!r}") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"{where} cannot be negative or endless")
    return d


def _whole(v, where, least=0):
    if isinstance(v, bool) or not isinstance(v, int) or v < least:
        raise ValueError(f"{where} must be a whole number of at least {least}")
    return v


def read(raw: dict) -> dict:
    """Check the shape and turn amounts into exact decimals."""
    if not isinstance(raw, dict):
        raise ValueError("an agreement must be a JSON object")
    _known(raw, MONEY + WHOLE + OTHER, "agreement")
    if raw.get("state") not in ("MN", "IA"):
        raise ValueError(f"state must be MN or IA, got {raw.get('state')!r}")
    if "every" in raw and raw["every"] not in EVERY:
        raise ValueError(f"every must be one of {', '.join(EVERY)}")
    try:
        signed = dt.date.fromisoformat(raw["signed"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("signed must be a date such as 2026-10-01") from None
    fees, buyouts = raw.get("fees", {}), raw.get("buyouts", [])
    if not isinstance(fees, dict) or not isinstance(buyouts, list):
        raise ValueError("fees must be an object and buyouts a list")
    _known(fees, FEES + FEE_WHOLE, "fees")
    a = {k: _money(raw[k], k) if k in raw else None for k in MONEY}
    a |= {k: _whole(raw[k], k, 1 if k in ("payments", "items", "first_period_days") else 0) if k in raw else None for k in WHOLE}
    a["fees"] = {k: _money(fees[k], f"fees.{k}") if k in fees else None for k in FEES}
    a["fees"] |= {k: _whole(fees[k], f"fees.{k}") if k in fees else None for k in FEE_WHOLE}
    a["buyouts"] = []
    for b in buyouts:
        if not isinstance(b, dict) or set(b) != {"after", "price"}:
            raise ValueError("each buyout needs after (payments made) and price")
        a["buyouts"].append((_whole(b["after"], "buyout after", 1), _money(b["price"], "buyout price")))
        if a["payments"] and b["after"] > a["payments"]:
            raise ValueError(f"buyout after {b['after']} payments, but there are only {a['payments']}")
    for k, allowed in (("says", DISCLOSURES), ("clauses", CLAUSES)):
        if k in raw:
            if not isinstance(raw[k], list):
                raise ValueError(f"{k} must be a list")
            _known(raw[k], allowed, k)
        a[k] = raw.get(k)
    return a | {"name": str(raw.get("name", "")), "state": raw["state"], "signed": signed, "every": raw.get("every"),
                "total": a["payment"] * a["payments"] if a["payment"] is not None and a["payments"] else None}
