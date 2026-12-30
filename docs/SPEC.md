# rentrules: spec

**User.** Someone at a rent-to-own store or a consumer office who needs to know whether an agreement follows the state's law, and where it does not.

**Core idea.** Each rule is a small check tied to one section and the words it rests on. An agreement is a short list of fields.

## Acceptance criteria

1. Every answer names its section, quotes it and links to it, and every quote is found word for word in each checked edition of the law.
2. Every amount is exact: the most allowed passes and one cent more does not.
3. Hand-written cases, with the expected sections written down from the law, all come out as expected.
4. What the agreement leaves out is `not stated`. What the law leaves out is `unclear`. Neither is guessed.
5. An agreement signed outside the dates whose editions were compared is `not checked`.
6. The tool says what it does not cover, above all that Minnesota's sections set no price limit and that court rulings are not checked.
7. Bad input gives a clear error, and the demo runs offline.

## Out of scope

- Other states, court rulings, interest limits and federal law.
- Default notices, how a lessor may contact a renter, advertising, type size and layout.
- Reading a scanned or free-text contract. Someone fills in the fields.
