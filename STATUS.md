# Status

**State:** done.

**Tests:** `uv run pytest`: `69 passed`

**Demo:** `uv run rentrules demo` (offline, under a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Section, quote, link | `test_each_answer_carries_its_section_and_words`, `test_quotes_were_found_in_every_edition`, `study/editions.json` |
| 2. Exact to the cent | `test_every_limit_holds_to_the_cent`, `test_a_percentage_that_ends_between_cents` |
| 3. Hand-written cases | `test_hand_written_case` (44), `study/results.json` |
| 4. Not stated and unclear | `test_what_the_agreement_leaves_out_is_not_stated`, `test_what_the_law_leaves_out_is_unclear_not_guessed` |
| 5. Dates | `test_dates_outside_what_was_compared_are_not_checked` |
| 6. Says what is not covered | `test_minnesota_price_is_never_called_fine_without_the_warning` |
| 7. Errors and offline demo | `test_bad_input_is_an_error`, `test_demo_page_is_self_contained` |

## Known gaps

- No lawyer has read the rules, and court rulings are not covered.
- Two states only.
- The agreement has to be typed in as fields.
