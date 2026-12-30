import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import demo, study
from .check import check, limits

ROOT = Path(__file__).resolve().parents[2]


def show(r, every_rule=False):
    print(f"{r['name'] or 'Agreement'} ({r['state']}): {r['answer']}. {r['why']}".rstrip())
    for x in r["rules"]:
        if every_rule or x["answer"] != "ok":
            print(f"\n  {x['answer'].upper()}: {x['about']}. {x['found']}.\n    {x['section']}: \"{x['quote']}\"\n    {x['url']}")
    n = sum(x["answer"] == "ok" for x in r["rules"])
    print(f"\n  {n} of {len(r['rules'])} rules are met. {r['note']}\n  Rules read on {r['read_on']}. Not legal advice.")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="rentrules", description="Checks rent-to-own agreements against Minnesota and Iowa law. Not legal advice.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="check one or more agreements (JSON)")
    c.add_argument("files", type=Path, nargs="+")
    c.add_argument("--all", action="store_true", help="show met rules too")
    c.add_argument("--json", action="store_true")
    m = sub.add_parser("limits", help="the most a new agreement can charge")
    m.add_argument("--state", choices=("MN", "IA"), required=True)
    m.add_argument("--cash", required=True)
    m.add_argument("--every", choices=("week", "two weeks", "month"), required=True)
    m.add_argument("--payments", type=int, required=True)
    m.add_argument("--items", type=int, default=1)
    sub.add_parser("study", help="rerun the measurements")
    d = sub.add_parser("demo", help="offline demo, writes a page")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    a = p.parse_args(argv)
    try:
        if a.command == "check":
            results = []
            for f in a.files:
                try:
                    results.append(check(json.loads(f.read_text())))
                except ValueError as e:
                    raise ValueError(f"{f}: {e}") from None
            if a.json:
                print(json.dumps(results, indent=1))
            else:
                for r in results:
                    show(r, a.all)
            return int(any(r["answer"] == "breaks" for r in results))
        if a.command == "limits":
            try:
                cash = Decimal(a.cash)
            except InvalidOperation:
                raise ValueError("--cash must be an amount") from None
            if not cash.is_finite() or cash <= 0 or a.payments < 1 or a.items < 1:
                raise ValueError("cash price, payments and items must be above zero")
            for k, v in limits(a.state, cash, a.every, a.payments, a.items).items():
                print(f"{k:<40}{'no limit in these sections' if v is None else v if isinstance(v, str) else f'${v:,.2f}'}")
        elif a.command == "study":
            result = study.run(ROOT / "study")
            (ROOT / "study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            print(json.dumps(result, indent=1))
        else:
            demo.write(a.out)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
