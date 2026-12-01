# Module 2 verification

## Current integration status

Merged main `97e27d8` uses the optimizer with the frozen real dataset through
`portfolio_service.app:create_real_app`. All 316 Python tests and 8 Node animation
tests pass in the post-merge check; the Python suite includes real-data integration
and table/calculation verification. See [final verification](interface-verification.md).

## Historical optimizer-only run

Base revision: `27e4f9eb4bd91cc8593215432b65c22d6033d6ca`.

Executed from repository root: `python -m pytest -q`.
Result: **77 passed in 8.11 seconds**.

`git diff --check` passed. Original `tests/test_web.py` is unchanged.

Environment: Python 3.12, Flask 3.1.3, NumPy 2.3.5, SciPy 1.17.0, pytest 9.2.0.
One host-only anyio plugin warning concerns a future pytest 10 deprecation.

Verified through Flask's test client, not a manual browser walkthrough. At the time of this earlier run, no real market dataset or final Module 3 service was available. Tests use synthetic analysis and do not establish the full project's real-data acceptance criteria.

Group correction: removed Energy from the optimizer fixture, replaced generic preview labels with Tech/Finance/Agriculture/Health, and verified the exact 16-stock group mapping plus three-group acceptance and two-group rejection for every profile.
