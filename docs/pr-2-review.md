# Review of PR #2 — integrated portfolio service

Reviewed 2026-11-30: [PR #2](https://github.com/BotLeo-Work/Stock-Portfolio-Suggestion-Engine/pull/2),
head `15e1898150e6f85cd8fe30ef997f3ce2ddd17e68`, against main `8d80e92`.
Review evidence is local; this file is not a GitHub approval or merge.

**Current status:** the setup/contract documentation finding below was resolved
before the post-merge check of main `97e27d8`. The real-data entrypoint is documented
in README and all four modules are integrated. See
[current verification](interface-verification.md). The original review below is
retained as historical evidence, rather than an outstanding integration issue.

## Finding: setup instructions still launch the synthetic interface (P2)

At the reviewed PR head, README says the modules and real dataset are not
connected and tells users to run `portfolio_web:create_app`. Following those
instructions demonstrates invented fixture values despite a working real-data
pipeline being included in the PR. The web/service contract also contains an
unimplemented placeholder import and says integration is pending.

The Member 4 follow-up branch corrects README to launch
`portfolio_service.app:create_real_app`, documents actual data, provider-sector
labels and optional acquisition, and replaces the placeholder contract with the
implemented adapter/service wiring. That documentation follow-up is now included
in merged main; README launches the real-data grading/demo entrypoint.

## Code and behavior review

No additional blocking defect identified for the frozen-dataset application.
Reviewed the dataset fingerprint/validation and analytics path, optional
StockAnalysis additions, optimizer constraints/objectives, service adapter,
ticker-based lookup, cent/weight rounding, equal-weight comparison, decline
scenario, caching, error translation, and Flask rendering. Existing data and
optimizer definitions match the assignment's formulas and sector rule.

Evidence:
- Reviewed PR head previously passed 309 tests, one pandas-dependent skip.
- Member 4 follow-up passes 313 tests with no skips, including three additional
  real-data HTML table checks and the now-enabled extraction-format test.
- Real-data form walkthrough completed for all profiles at desktop/phone/tablet.
- A fresh isolated venv installed the documented dependencies and passed all 313
  tests with no skips (29.69 seconds).
- Offline and unavailable-data paths are automated tests, not live-provider tests.
- GitHub reported the reviewed head mergeable with green CI and no submitted
  reviews. Those statuses can change after new commits.

## Non-blocking maintenance notes

- `PortfolioService.reload()` calls the loader, but Member 1's `load_analysis()`
  has its own cache. Deliberate dataset replacement needs an app restart or
  `load_analysis.cache_clear()` before service reload. README/contract now say so.
  Hot data refresh is outside the fixed-dataset project requirement.
- The legacy UI fixture, optimizer preview, and synthetic service remain explicit
  developer entrypoints. They need not be deleted for correctness; do not use
  them as the real-data submission command.
- Earlier Module 1/3 verification notes predate integration. The final Member 4
  record is the current combined evidence; their old test counts are historical.

## Recommendation and limits

Use the working integration after applying the Member 4 documentation/test
follow-up and obtaining a teammate review. No merge was performed. No formal
GitHub approval was submitted. An owner reviewing their own PR is not a substitute
for the teammate-review step in the team's workflow.

This is a scoped code review and executed acceptance check, not a guarantee that
all possible numerical, concurrency, browser or external-data defects are absent.
Report/slides/video and team-name completion remain separate deliverables.
