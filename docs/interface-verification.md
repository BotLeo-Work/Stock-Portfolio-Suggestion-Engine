# Member 4 interface verification

Verified locally on 2026-11-27 using Python 3.14, Flask 3.1.3, and pytest 9.2.0.
CI is configured for Python 3.12; its remote run has not been observed yet.

Command: `python -m pytest -q`

Result: **30 passed**.

Covered: initial page and CSS, three profile submissions, required result
sections, invalid inputs and HTML escaping, preservation of submitted values,
cent allocation for small/awkward amounts, known demonstration arithmetic,
injected service calls, missing service, and safe handling of service failures.

Browser check: opened the local Flask app, submitted $1,000 with Balanced,
and inspected the rendered narrow layout and allocation table. It displayed
four $250 allocations, a synthetic 5% historical return, a $1,050 final value,
a $100 hypothetical loss, and $900 remaining. The synthetic-data warning was
visible. Desktop and additional device/browser checks remain for final review.

These checks validate the interface and sample adapter only. They do not verify
real historical prices, source sectors, optimization, or full integration.
The final acceptance suite must run after Members 1–3 connect their modules.

## Interface refinement

On 2026-11-27, rechecked 30 passing tests and reviewed the revised layout at
1280, 768, and 375px through CUA. A phone submission scrolled directly to the
result (24px from viewport top); document width matched the 375px viewport.
Checked negative input error in browser. Eleven colour pairs pass WCAG AA;
no-slop-design lint grades the interface A. See design/DESIGN.md for limitations.
