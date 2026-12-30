"""The rules. Each has its section, the words it rests on, and a check.

A check returns None when the rule has nothing to say, else (answer, what we found).
Answers: "breaks", "ok", "not stated" (the agreement leaves it out), "unclear" (the law leaves it out).
"""

from decimal import ROUND_HALF_UP, Decimal as D

CENT = D("0.01")
MN_URL, IA_URL = "https://www.revisor.mn.gov/statutes/cite/{}", "https://www.legis.iowa.gov/docs/code/2026/{}.pdf"
RULES = []


def usd(x):
    """Cents, or more places where a percentage does not end on a cent."""
    return f"${x:,.2f}" if x == round(x, 2) else f"${x.normalize():,f}"


def rule(state, section, about, quote):
    def keep(f):
        RULES.append({"state": state, "section": section, "about": about, "quote": quote, "check": f,
                      "url": (MN_URL if state == "MN" else IA_URL).format(section.split("(")[0].split(",")[0])})
        return f
    return keep


def at_most(got, limit, what, why=""):
    if got is None:
        return "not stated", f"{what} is not given"
    text = f"{what} is {usd(got)}, the most allowed is {usd(limit)}{why}"
    return ("breaks" if got > limit else "ok"), text


def fee(name, limit, what):
    return lambda a: at_most(a["fees"][name], limit, what)


# ---- Minnesota ----
@rule("MN", "325F.93", "Early purchase price", "At any time after the first periodic payment is made, the lessee may acquire ownership of the property by tendering 55 percent of the difference between the total of scheduled payments and the total amount paid on the account.")
def mn_buyout(a):
    return _buyouts(a, lambda paid: D("0.55") * (a["total"] - paid), a["total"])


def _buyouts(a, most, needed):
    if not a["buyouts"] or needed is None or a["total"] is None:
        return "not stated", "no early purchase price is given"
    # The law gives a formula here, not a ceiling, so its result is rounded to the nearest cent.
    rows = [(n, price, max(D(0), most(a["payment"] * n)).quantize(CENT, ROUND_HALF_UP)) for n, price in a["buyouts"]]
    n, price, limit = max(rows, key=lambda r: r[1] - r[2])
    return at_most(price, limit, "Early purchase price", f" after {n} payments")


@rule("MN", "325F.91, subd. 1(5)", "Extra payment to own", "requiring a separate payment in addition to lease payments in order to acquire ownership of the property, other than by exercising an early purchase option pursuant to section 325F.93")
def mn_final(a):
    return at_most(a["final_payment"], D(0), "Extra payment to own")


@rule("MN", "325F.91, subd. 1(4)", "Late charge", "requiring the payment of a late charge unless a lease payment is delinquent for more than two business days for a weekly lease or three business days for a monthly lease, and the charge or fee shall not be in an amount more than the greater of five percent of the delinquent lease payment or $3")
def mn_late(a):
    late, wait = a["fees"]["late"], a["fees"]["late_after_business_days"]
    if late is None or late == 0:
        return ("not stated", "late charge is not given") if late is None else ("ok", "no late charge")
    if a["payment"] is None:
        return "not stated", "payment is not given"
    answer, text = at_most(late, max(D(3), D("0.05") * a["payment"]), "Late charge")
    if answer == "breaks":
        return answer, text
    if a["every"] is None or wait is None:
        return "not stated", "how often payments fall due, or when the late charge starts, is not given"
    if a["every"] == "two weeks":
        return "unclear", f"{text}. The law gives a waiting time for weekly and monthly leases, not for two weeks"
    need = 2 if a["every"] == "week" else 3
    return ("breaks" if wait < need else "ok"), f"{text}. It starts after {wait} business days, and the law asks for more than {need} days late"


@rule("MN", "325F.91, subd. 1(6)", "Charge for ending early", "authorizing a lessor to charge a penalty for early termination of a rental-purchase agreement")
def mn_early_end(a):
    return at_most(a["fees"]["early_end"], D(0), "Charge for ending early")


@rule("MN", "325F.91, subd. 3", "Delivery charge", "A lessor may not charge a delivery charge that is greater than $15 for five items or less or $30 for more than five items.")
def mn_delivery(a):
    return _delivery(a, D(15), D(30))


def _delivery(a, few, many):
    got, items = a["fees"]["delivery"], a["items"]
    if got is not None and got > few and items is None and got <= many:
        return "not stated", f"Delivery charge is {usd(got)}, and the number of items is not given"
    return at_most(got, many if (items or 0) > 5 else few, "Delivery charge")


@rule("MN", "325F.91, subd. 3", "Security deposit", "A lessor may not charge a security deposit.")
def mn_deposit(a):
    return at_most(a["fees"]["deposit"], D(0), "Security deposit")


PICKUP = "this charge shall not be assessed more than three times in any three-month period"


def _pickup(a):
    got, times = a["fees"]["pickup"], a["fees"]["pickups_allowed"]
    answer, text = at_most(got, D(7), "Charge for collecting a payment at home")
    if answer != "ok" or got == 0:
        return answer, text
    if times is None:
        return "not stated", text + ", but how often it can be charged is not given"
    span = "six months" if a["every"] == "month" else "three months"
    return ("breaks" if times > 3 else "ok"), f"{text}. It can be charged {times} times in {span}, and the most allowed is 3"


rule("MN", "325F.91, subd. 3", "Home collection charge", "A charge assessed pursuant to this subdivision shall not exceed $7.")(_pickup)
rule("MN", "325F.90, subd. 2", "Reinstatement fee", "a reinstatement fee not to exceed $5 for each reinstatement")(fee("reinstatement", D(5), "Reinstatement fee"))


def _days(got, need, what):
    if got is None:
        return "not stated", f"{what} is not given"
    return ("breaks" if got < need else "ok"), f"{what} is {got} days, the least allowed is {need}"


@rule("MN", "325F.90, subd. 1(2)", "Time to reinstate", "not more than 60 days have passed since the lessee returned the property")
def mn_reinstate(a):
    return _days(a["reinstate_days"], 60, "Time to reinstate")


@rule("MN", "325F.90, subd. 1(2)", "Time to reinstate, over 60% paid", "the lessee's rights to reinstate shall be extended for a period of not less than 180 days after the lessee has returned the property")
def mn_reinstate_long(a):
    return _days(a["reinstate_days_after_60_percent"], 180, "Time to reinstate after paying over 60%")


@rule("MN", "325F.95, subd. 2", "Damage waiver", "The cost of the liability damage waiver may not exceed ten percent of the lessee's lease payment.")
def mn_waiver(a):
    if a["payment"] is None:
        return "not stated", "payment is not given"
    return at_most(a["fees"]["damage_waiver"], a["payment"] / 10, "Damage waiver for each payment")


@rule("MN", "325F.86(a)", "Stated total", "The total of payments necessary to acquire ownership of the property")
def total_adds_up(a):
    if a["stated_total"] is None or a["total"] is None:
        return "not stated", "the stated total, the payment or the number of payments is not given"
    fits = {a["total"], a["total"] + (a["taxes_and_fees"] or 0)}
    return ("ok" if a["stated_total"] in fits else "breaks"), f"Stated total is {usd(a['stated_total'])}, and {a['payments']} payments of {usd(a['payment'])} make {usd(a['total'])}"


@rule("MN", "325F.86(c)", "Stated cost of lease services", "The difference between the amount disclosed under paragraph (a) and the cash price of the leased property, using the term \"cost of lease services\" to mean the difference between these amounts.")
def mn_services(a):
    s, t, c = a["stated_cost_of_lease_services"], a["stated_total"], a["cash_price"]
    if None in (s, t, c):
        return "not stated", "the stated cost of lease services, the stated total or the cash price is not given"
    return ("ok" if s == t - c else "breaks"), f"Stated cost of lease services is {usd(s)}, and the stated total less the cash price is {usd(t - c)}"


def says(state, section, about, key, quote, when=lambda a: True):
    def f(a):
        if not when(a):
            return None
        if a["says"] is None:
            return "not stated", "what the agreement discloses is not given"
        return ("ok", "It is there") if key in a["says"] else ("breaks", "It is missing")
    rule(state, section, about, quote)(f)


def first_charge(a):
    return any(a["fees"][k] for k in ("initial", "delivery", "deposit"))


for part, about, key, quote in (
    ("(a)", "Total of payments shown", "total_of_payments", "total dollar amount of payments you will have to make to acquire ownership"),
    ("(b)", "Payment schedule shown", "payment_schedule", "The total number, amounts, and timing of all payments and other charges including taxes or official fees"),
    ("(c)", "Cost of lease services shown", "cost_of_lease_services", "using the term \"cost of lease services\" to mean the difference between these amounts"),
    ("(e)", "Says when ownership passes", "no_ownership_until_paid", "A statement that the lessee will not own the property until the lessee has made the total of payments necessary to acquire ownership of the property."),
    ("(f)", "Lists extra charges", "extra_charges", "A statement that the total of payments does not include additional charges such as late payment charges, and a separate listing and explanation of these charges, as applicable."),
    ("(g)", "Says who pays for loss", "loss_liability", "A statement that the lessee is liable for loss or damage to the property and the maximum amount for which the lessee is liable"),
    ("(h)", "Says the waiver is optional", "waiver_optional", "A statement that the lessee is not required to purchase a liability damage waiver from the lessor."),
    ("(i)", "Describes the item", "item_description", "A description of the goods or merchandise including model numbers as applicable and a statement indicating whether the property is new or used."),
    ("(j)", "Explains early purchase", "purchase_option", "A statement that the lessee has the option to purchase the leased property during the terms of the rental-purchase agreement and at what price, formula, or by what method the price is to be determined."),
    ("(k)", "Cash price shown", "cash_price", "The cash price of the merchandise."),
    ("(l)", "Lists the renter's rights", "lessee_rights", "reinstatement rights under section 325F.90, default notice under section 325F.89, and consumer warranties under sections 325G.17 to 325G.20"),
):
    says("MN", "325F.86" + part, about, key, quote)
says("MN", "325F.86(d)", "First charges shown", "first_payment", "Any initial or advance payment such as a delivery charge or trade-in allowance.", first_charge)

for n, about, key, quote in (
    (1, "Gives up court defence", "confession_of_judgment", "requiring a confession of judgment"),
    (2, "Allows forced repossession", "breach_of_peace", "authorizing a lessor or an agent of the lessor to commit a breach of the peace in the repossession of property"),
    (3, "Waives the renter's claims", "waives_defenses", "waiving a defense, counterclaim, or right the lessee may have against the lessor or an agent of the lessor"),
):
    rule("MN", f"325F.91, subd. 1({n})", about, quote)(
        lambda a, key=key: ("not stated", "the list of clauses is not given") if a["clauses"] is None
        else ("breaks", "The agreement has this clause") if key in a["clauses"] else ("ok", "No such clause"))


# ---- Iowa ----
@rule("IA", "537.3608(1)", "Total against cash price", "A lessor shall not offer a consumer rental purchase agreement in which fifty percent of all lease payments necessary to acquire ownership of the leased property exceeds the cash price of the leased property.")
def ia_cap(a):
    if a["cash_price"] is None:
        return "not stated", "cash price is not given"
    return at_most(a["total"], 2 * a["cash_price"], "All payments together", ", twice the cash price")


@rule("IA", "537.3608(2)", "Early purchase price", "by tendering an amount equal to the amount by which the cash price of the leased property exceeds fifty percent of all lease payments made by the lessee")
def ia_buyout(a):
    return _buyouts(a, lambda paid: a["cash_price"] - paid / 2, a["cash_price"])


@rule("IA", "537.3610", "Large last payment", "A lessee shall not be required, as a condition to acquiring ownership, to make a payment that is more than twice the amount of a regular rental payment")
def ia_balloon(a):
    if a["payment"] is None:
        return "not stated", "payment is not given"
    return at_most(a["final_payment"], 2 * a["payment"], "Extra payment to own")


rule("IA", "537.3612(1)", "Starting fee", "an initial nonrefundable administrative fee not to exceed ten dollars")(fee("initial", D(10), "Starting fee"))


@rule("IA", "537.3612(2)", "Delivery charge", "a delivery charge not to exceed ten dollars or, in the case of a consumer rental purchase agreement covering more than five items, a delivery charge not to exceed twenty-five dollars")
def ia_delivery(a):
    return _delivery(a, D(10), D(25))


@rule("IA", "537.3612(2)", "Starting fee and delivery together", "The delivery charge may be assessed in lieu of and not in addition to the initial administrative charge")
def ia_both(a):
    i, d = a["fees"]["initial"], a["fees"]["delivery"]
    if i and d:
        return "breaks", f"Both are charged: {usd(i)} to start and {usd(d)} for delivery"
    return ("ok", "At most one of them is charged") if i == 0 or d == 0 else ("not stated", "one of the two charges is not given")


rule("IA", "537.3612(3)", "Home collection charge", "A charge assessed pursuant to this subsection shall not exceed seven dollars.")(_pickup)


@rule("IA", "537.3612(4)", "Late charge", "with weekly or biweekly renewal dates, a late charge not exceeding three dollars may be assessed on any payments not made within three business days after either payment is due")
def ia_late(a):
    late, wait = a["fees"]["late"], a["fees"]["late_after_business_days"]
    if late is None or late == 0:
        return ("not stated", "late charge is not given") if late is None else ("ok", "no late charge")
    if a["every"] is None:
        return "not stated", "how often payments fall due is not given"
    most, need = (D(5), 5) if a["every"] == "month" else (D(3), 3)
    answer, text = at_most(late, most, "Late charge")
    if answer == "breaks":
        return answer, text
    if wait is None:
        return "not stated", text + ", but when it starts is not given"
    return ("breaks" if wait < need else "ok"), f"{text}. It starts after {wait} business days, the least allowed is {need}"


rule("IA", "537.3613", "Reinstatement fee", "plus an additional reinstatement fee that shall not exceed five dollars")(fee("reinstatement", D(5), "Reinstatement fee"))


@rule("IA", "537.3616(1)", "Time to reinstate", "Not more than sixty days has passed since the lessee has returned the property.")
def ia_reinstate(a):
    return _days(a["reinstate_days"], 60, "Time to reinstate")


@rule("IA", "537.3611(2)", "Charge for ending early", "A penalty for early termination of a consumer rental purchase agreement or for the return of an item at any point")
def ia_early_end(a):
    return at_most(a["fees"]["early_end"], D(0), "Charge for ending early")


rule("IA", "537.3605(1)", "Stated total", "The total of scheduled payments accompanied by an explanation")(total_adds_up)

for part, about, key, quote in (
    ("(1)", "Total of payments shown", "total_of_payments", "total dollar amount of lease payments you will have to make to acquire ownership"),
    ("(2)", "Payment schedule shown", "payment_schedule", "By item, the total number, amounts, and timing of all lease payments and other charges"),
    ("(4)", "Says when ownership passes", "no_ownership_until_paid", "A statement that the lessee will not own the property until the lessee has made the total of payments necessary to acquire ownership of the property."),
    ("(5)", "Lists extra charges", "extra_charges", "A statement that the total of payments does not include additional charges such as late payment charges, and a separate listing and explanation of these charges as applicable."),
    ("(7)", "Describes the item", "item_description", "A description of the goods or merchandise including model numbers as applicable and a statement indicating whether the property is new or used."),
    ("(8)", "Explains early purchase", "purchase_option", "A statement that at any time after the first periodic payment is made, the lessee may acquire ownership of the property by exercising the option to purchase the property"),
    ("(9)", "Cash price shown", "cash_price", "The cash price of the merchandise."),
):
    says("IA", "537.3605" + part, about, key, quote)
says("IA", "537.3605(3)", "First charges shown", "first_payment", "Any initial or advance payment such as a delivery charge, security deposit, or trade-in allowance.", first_charge)
says("IA", "537.3606(6)", "Notice above the signature", "notice_to_lessee", "Every consumer rental purchase agreement shall contain immediately above or adjacent to the place for the signature of the lessee, a clear, conspicuous, printed or typewritten notice")
