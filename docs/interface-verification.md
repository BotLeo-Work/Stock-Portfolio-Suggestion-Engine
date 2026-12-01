# Final Member 4 interface and integration verification

## Current post-merge verification — 2026-11-30

Tested merged main **`97e27d8ea3004071177eb7cf5e52ec254757ebaa`** (PR #3)
on `codex/final-main-verification`. Source, dataset, templates, styles and tests
match that merge; this follow-up updates documentation only. The
[machine-readable record](final-test-results.json) contains module counts,
environment, source/test fingerprint and the preserved earlier 313-test record.

| Check | Current result |
|---|---|
| Full Python suite | **316 passed, 0 failures/errors/skips; 21.02 s** |
| JavaScript animation suite | **8 passed, 0 failures/errors/skips** |
| Fresh temporary source copy, new venv and declared dev dependencies | **316 passed, no skips; 27.59 s** |
| Merged-main GitHub Actions | **Success**, exact SHA above, Python 3.12 |
| JS syntax, token validation and whitespace | Pass; 66 base tokens |
| Documented color pairs | All 14 meet WCAG AA contrast |
| Real-data browser journey | All three profiles, invalid input/recovery, comparison/downside, hero navigation and motion |
| Responsive layout | 375px viewport and page width; table overflow contained inside its scroll region |

Commands:

```bash
python -m pytest -q -ra --junitxml=/tmp/portfolio-merged-main-results.xml
node --test tests/test_home_motion.mjs tests/test_workspace_motion.cjs
node --check portfolio_web/static/home.js
node --check portfolio_web/static/workspace.js
```

[GitHub Actions run](https://github.com/BotLeo-Work/Stock-Portfolio-Suggestion-Engine/actions/runs/46559170486)
was confirmed successful for the merged commit. It runs Python tests; the eight
Node tests were run locally. The new documentation changes have not been pushed
or checked by remote CI.

### Current real-data browser evidence

All three profiles were submitted with $1,000 and the frozen dataset
`sha256:157ccdb982fe`, period 2025-01-02 to 2025-12-31. Results were:
Conservative **+27.55%, $1,275.51**; Balanced **+54.37%, $1,543.68**;
Growth **+57.27%, $1,572.70**. Each table showed four stocks with company names,
provider sectors, returns, weights and dollar allocations. The comparison and
10% decline sections rendered correctly. Balanced's equal-weight comparison
showed **+50.44%, $1,504.40**; the $1,000 scenario showed **$100 loss, $900 remaining**.

A negative amount displayed a safe form error. Recovery with $1,234.57/Growth
showed **$1,941.61**, with **$123.46 loss and $1,111.11 remaining** in the downside
scenario. The hero remained available after submissions. The glass sculpture
rendered, its pause control changed state, and the continuous navy-to-slate
background was on the body with no separate hero background. The reading guide
was opacity 0 offscreen, 1 on arrival, and 0 again on returning Home. The browser
reported no console errors or warnings. At 375px the document was also 375px wide;
the stock table scrolled within its own container.

### Scope and remaining deliverables

The eight acceptance criteria below are covered by the current suite; financial
checks include independently calculated endpoint returns, cent/weight totals,
all profiles, invalid inputs, safe data failures and socket-blocked offline use.
The isolated run installed the declared requirements into a new venv in a temporary
source copy; it was not a Git clone or a Windows test. The frozen prices were not
re-downloaded, and provider accuracy was not independently audited. Contrast
checks cover documented pairs, not a complete screen-reader/accessibility audit.
Team names, report, slides, Loom link and members 1–3 AI disclosures still need
the team's content. No functional failures were found in the checks above.

## Historical verification records

Everything below records earlier revisions or intermediate UI states. Historical
counts, palette descriptions and CI statuses do not describe the current merged
revision; the current results and JSON above supersede them.


Verified **2026-11-30** on `codex/member4-final-verification`, based on PR #2 head
`15e1898150e6f85cd8fe30ef997f3ce2ddd17e68`. This branch adds corrected setup and
contract documentation, pandas in the development requirements, and three
real-data table-rendering acceptance tests. Application/strategy/data code is unchanged.

## Test run

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q -ra --junitxml=/tmp/portfolio-final-results.xml
```

**313 passed, 0 failed, 0 skipped, in 25.32 seconds.**
Environment: macOS arm64, Python 3.14.6, Flask 3.1.3, NumPy 2.3.5,
SciPy 1.17.0, pandas 3.1.1, pytest 9.2.0.
[Machine-readable summary](final-test-results.json) records counts by test module
and a source/test fingerprint. The earlier PR-head run had 309 passed and one
pandas-dependent skip; installing the declared test dependency runs that test,
and the new rendering acceptance tests add three more.

PR #2's original Python 3.12 GitHub CI passed at the reviewed head. These local
changes have not been pushed; their remote CI result is not yet available.

## Isolated setup check

Copied the source and tests into a new temporary checkout without the existing
virtual environment, created a fresh venv, installed `requirements-dev.txt`, and
ran `python -m pytest -q -ra`: **313 passed, 0 skipped, in 29.69 seconds**.
This verifies the documented dependency installation without relying on packages
already installed in the working project's environment. It was a source-copy
check, not a second GitHub clone or a Windows-machine test.

## Eight acceptance criteria

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 | Consistent real adjusted prices, ~one year, ≤20 stocks, ≥3 sectors | Fingerprint/provenance and dataset validation tests; 16 stocks, 250 common dates, six actual provider sectors | Pass |
| 2 | Correct stock return, daily-return/covariance analysis | `test_analytics.py` hand-calculated fixture and independent covariance check; Module 1 verification | Pass |
| 3 | Every risk profile selects four distinct stocks across ≥3 sectors within 10–40% bounds | Optimizer tests, real-data integration tests, three browser submissions | Pass |
| 4 | Allocation totals are exactly the amount and displayed 100.00% | Calculation and integration tests across tiny/awkward/large inputs; parsed HTML table tests | Pass |
| 5 | Complete company/sector/return/allocation display and explanations | `test_web_real_data.py` parses four rows and checks returns against frozen endpoint prices; browser inspection | Pass |
| 6 | Historical portfolio return/final value and same-stock 25% comparison are correct | Calculation tests, independent equal-weight return from frozen prices, browser values below | Pass |
| 7 | 10% scenario, input validation and safe unavailable-data errors | Calculation, service and route tests; negative-input browser error/recovery | Pass |
| 8 | Offline, runnable, responsive application using the real service | Socket-blocked integration test, isolated setup check, 1280/768/375px browser walkthrough | Pass within limits below |

## Real-data browser walkthrough

Started with `python -m flask --app portfolio_service.app:create_real_app run --port 5050`.
Used the Codex in-app browser through CUA. Browser interactions submitted the
actual form, not static screenshots or the synthetic adapter.

- Initial page: **Explore portfolio** button; no synthetic preview banner.
- Conservative, Balanced, Growth at $1,000: four holdings, provider labels,
  percentage/dollar allocations, real source and date range, explanations.
- Balanced comparison: 50.44% and $1,504.40 equal-weight value, against 54.37%
  and $1,543.68 suggested value. $100 decline loss and $900 remaining.
- Phone at 375×812: Growth at $1,234.57; result reached at ~24px from viewport
  top, document width exactly 375px. Source wraps, labels readable, table scroll
  cue available. Decline loss $123.46, remaining $1,111.11.
- Tablet at 768×1024: Balanced result and form visible; document width 768px.
- Desktop at 1280px: Conservative allocation graph and table inspected.
- Negative amount: useful inline error; correcting the input submits successfully.
- Keyboard spot check: Tab from amount reaches profile; Enter toggles native
  profile-explanation details; native form submission works. This is not a full
  assistive-technology audit.

Screenshots were inspected during the session; image files are not committed.
There are no JavaScript dependencies in this flow; a separate browser no-JS
setting was not toggled. Offline behavior is verified by automated socket blocking,
not by disconnecting the user's computer from its network.

## Numerical checkpoint — $1,000, frozen dataset

Dataset: `sha256:157ccdb982fe`, 2025-01-02 through 2025-12-31.
These are historical in-sample calculations, not future-return estimates.

| Profile | Holdings (shown percentage) | Return | Final value | Equal-weight return | Equal-weight final value |
|---|---|---:|---:|---:|---:|
| Conservative | BG 10%, JNJ 40%, MSFT 35.27%, TSN 14.73% | 27.55% | $1,275.51 | 21.93% | $1,219.33 |
| Balanced | ABBV 10%, GOOGL 40%, GS 10%, JNJ 40% | 54.37% | $1,543.68 | 50.44% | $1,504.40 |
| Growth | GOOGL 40%, GS 40%, JNJ 10%, JPM 10% | 57.27% | $1,572.70 | 51.77% | $1,517.68 |

All allocate exactly $1,000.00. All hypothetical declines give a $100.00 loss
and $900.00 remaining. Full-precision weights drive calculations; displayed
percentages are rounded. For example Conservative MSFT is $352.68 while its
shown weight is 35.27%; multiplying a rounded weight cannot reproduce every cent.

## Limits and remaining team work

The checks verify the committed prices and calculation pipeline, not the external
provider's financial accuracy. The dataset was not re-downloaded. Windows launch
instructions and Python 3.12 were not executed locally; the PR-head CI provides
separate Python 3.12 evidence. No live trades or runtime AI calls are involved.

Team names, final report, slides and Loom link still require the team's supplied
content. See README. This verification does not claim those deliverables are done.

## Earlier interface-only verification

The 2026-11-27 stage passed 30 UI/fixture tests; later palette changes included
navy, blue and gold. That was synthetic-data evidence. The real-data checks above
supersede its integration-pending status while preserving that historical context.

## Animated home follow-up

Branch codex/animated-home, based on merged main. The current follow-up passes
**315 tests, 0 skipped** in 22.29s; the 313-test run above remains historical.
New tests verify the GET home, local asset URLs, anchor destinations, SVG, and
absence of the home animation on successful/error POST responses. Node syntax
check and VM checks for reduced-motion/import-failure passed. Actual 3D rendering,
Home/Portfolio navigation, mobile/tablet reflow and real-data Balanced submission
were checked in CUA with no console errors. See design/DESIGN.md for limitations.
The prior machine-readable result file describes its original revision, not this
new follow-up; it has deliberately not been relabelled as a new run.

### Scroll-controlled assembly refinement

Assembly now maps only to scroll position, not a timer. Four Node tests pass via
`node --test tests/test_home_motion.mjs`. CUA confirmed down/up reversal on
desktop, two-tone backgrounds, and phone page width matching 375px. Reduced
motion still skips the WebGL path. Node is an optional test tool, not a new app
runtime dependency.

### Dark workspace and carousel

The workspace now uses navy surface steps and off-white text with 16 documented
WCAG AA contrast checks. Real-data Balanced browser checks covered next/end
boundaries, opt-in playback state, keyboard Home/End, and a corrected 375px layout
(no page overflow). Added a rendering check for four carousel slides, controls,
static script and table fallback. No financial algorithms changed.

Final carousel run: **316 passed, 0 skipped, in 20.63 seconds**; four Node
scroll-mapping tests also pass. JavaScript syntax checks and git diff --check pass.

## Hero retention and table restoration

User requested removal of the carousel. It has been removed from markup,
JavaScript and styles; four stocks are displayed together in the original table.
The hero now renders on GET and POST, including validation errors. Submissions
still open at #results, but scrolling up or using Home reaches the hero on the
same document and preserves the submitted results. Dark palette and section
scroll reveals remain. Earlier carousel verification is historical.

## Reversible workspace reveals

Replaced the one-time effect with viewport visibility tracking for individual
workspace components, including sections within the results panel. Components
fade and reveal as they enter, hide when they leave, and repeat in either scroll
direction. Keyboard focus keeps the active component visible; reduced motion
keeps all content visible. Without JavaScript or IntersectionObserver, content
retains its default visible state.

Browser verification on the real app confirmed the reading guide changed from
opacity 0 offscreen to 1 on entry, back to 0 after returning Home, and back to 1
on a second entry. Eight Node tests pass: four hero scroll-mapping checks and
four workspace checks covering repeated entry/exit, live reduced-motion changes,
keyboard focus, and missing observer support.

Regression run: **316 Python tests passed in 20.58 seconds**, with no skips.
JavaScript syntax validation and `git diff --check` also passed.

## Glass sculpture and slower reveals

Reveal duration increased from 400 to 900 ms. The hero uses transmissive physical
glass with locally generated studio reflections, subtle idle floating, and
projected labels for technology, banking, agriculture and pharmaceuticals.
The caption identifies the diagram as illustrative. Pause/resume controls idle
motion independently of scroll assembly; rendering stops offscreen and in hidden
tabs. Reduced motion retains the labelled static SVG.

Desktop browser checks confirmed WebGL rendering, changing label positions during
floating, and identical positions across observations while paused. At 375px all
four labels stayed inside the viewport and document width remained 375px. Computed
reveal duration was 0.9s. Three home rendering tests and eight Node animation tests
passed; syntax and whitespace checks passed.
