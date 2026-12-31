# The regex redactor misses some personal data

- type: bug, epic: E4 (or the next ticket that edits `backend/src/pii/fallback.py`). Human only: no
- from: E2-T17 review (E2-T17/review.md, history/)

Why: `RegexRedactor` (`backend/src/pii/fallback.py:24-29`) leaves the first 6 digits of a 16-digit card number without spaces, leaves the part before the plus sign of a plus-address, and matches no names. Chat questions and feedback comments both use it.
Do: match card numbers without spaces and plus-addresses in full, with one test for each; decide whether names need the full redactor.
