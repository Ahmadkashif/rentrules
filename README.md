# rentrules

A rent-to-own deal has to follow a state law that sets its fees, its early purchase price and what the contract must say, and the law next door is different. rentrules checks an agreement against Minnesota's and Iowa's law and quotes the section behind every answer.

![Demo page: a made-up sofa deal that breaks four Minnesota rules, each with its section and words](demo/screenshot.png)

**Not legal advice.** Court rulings are not checked.

## Quick start

```sh
uv run rentrules demo                                      # offline, writes demo/index.html
uv run rentrules check examples/minnesota-problems.json    # exit code 1 if a rule is broken
uv run rentrules limits --state IA --cash 600 --every week --payments 78
```

An agreement is a JSON file with the price, the payments, the fees and a list of what the contract says. Copy `examples/minnesota-clean.json` to start. Leave out what you don't know.

## How it works

There are 28 rules for Minnesota and 21 for Iowa. Each is a few lines of code next to its section, its quote and its link. Every rule gives one of four answers:

- `breaks`: the agreement goes past what the section allows, or lacks something it asks for.
- `ok`
- `not stated`: the agreement file does not say.
- `unclear`: the law does not say. Minnesota gives a waiting time before a late charge for weekly and monthly leases, but not for payments every two weeks.

**Dates.** We looked for every quote in six editions of each law, 2008 to 2026 for Minnesota and 2009 to 2026 for Iowa. All were there, word for word. Agreements signed before 2009 or after the day we read the law get `not checked`.

No language model is used.

## The two laws side by side

| | Minnesota | Iowa |
|---|---|---|
| All payments together | no limit in these sections | twice the cash price, 537.3608(1) |
| Early purchase price | 55% of the payments left, 325F.93 | cash price less half of what was paid, 537.3608(2) |
| Security deposit | none, 325F.91 | allowed if disclosed, 537.3612(1) |
| Delivery, up to five items | $15, 325F.91 | $10, and not on top of a starting fee, 537.3612(2) |
| Late charge, weekly | greater of 5% and $3, 325F.91 | $3, 537.3612(4) |
| Reinstatement fee | $5, 325F.90 | $5, 537.3613 |

**So one contract does not fit both.** We took a weekly contract that charges Iowa's limits and checked it in Minnesota: its deposit breaks 325F.91. A clean Minnesota contract breaks three Iowa rules: early purchase price, delivery charge and late charge.

## Measured results

We wrote 44 small changes to a clean contract, with the expected sections taken by hand from the law. In 34 a rule is broken and in 10 none is.

| Checker | Bad deals caught | Good deals wrongly flagged |
|---|---|---|
| **rentrules** | 34 of 34 | 0 of 10 |
| The other state's rules | 34 of 34 | 10 of 10 |
| Only: total over twice the cash price | 2 of 34 | 2 of 10 |

rentrules named exactly the expected sections in all 44. **The same person wrote the rules and the cases**, so this shows that the code does what we read in the law. It does not show that a lawyer would read it the same way.

We also set 18 kinds of amount to the most allowed and then one cent past it, 300 times each on random contracts, with the limits worked out separately in whole cents. All 5,400 came out right. The first run of this test did not: our code let percentage limits slip by a fraction of a cent, and we fixed that.

```sh
uv run rentrules study
uv run python scripts/verify.py    # finds every quote in every edition, needs pdftotext
```

## Limits

- **Minnesota's price is not judged.** These sections set no limit on the total. Court rulings and the state's interest limit (section 334.01) may, and we could not open the rulings, so the tool says this every time.
- Two states. We tried California, Ohio and West Virginia, but their sites refuse or did not answer automated reading.
- It checks the fields you type in, not a scanned contract. If the contract says something vague, that is your call.
- Iowa's law leaves out agreements above a federal dollar threshold. That is not checked.
- Default notices, contact with renters, advertising and print size are not checked.
- The early purchase formula is rounded to the nearest cent. The law does not mention rounding.

## Data

The two laws, from the states' own sites. All agreements are made up. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
