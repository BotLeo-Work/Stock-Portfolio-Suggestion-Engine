# Stock Portfolio Suggestion Engine

An educational Flask application that selects four stocks from a fixed 16-stock
pool based on an investment amount, risk profile, historical return, volatility,
and diversification. It does not execute trades or guarantee returns.

## Run the application with real historical data

Use Python 3.12 or newer. From the repository root on macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m flask --app portfolio_service.app:create_real_app run --port 5000
```

On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m flask --app portfolio_service.app:create_real_app run --port 5000
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Select **Build your portfolio**
on the animated home section, or scroll to the builder. Enter an amount, select a
profile, and click **Explore portfolio**. Stop the server with Ctrl+C. If port
5000 is occupied, use `--port 5050` and open that port instead.

The committed dataset is loaded locally: no API key, network connection, or
re-download is required after dependency installation. Runtime dependencies are
Flask, NumPy, and SciPy in `requirements.txt`; `requirements-dev.txt` adds pytest
and pandas (for the acquisition-format test). Runtime-only installations can use
`python -m pip install -r requirements.txt`.

The original UI fixture is still available explicitly with
`python -m flask --app portfolio_web:create_app run`; the optimizer/service demo
uses `portfolio_service.app:create_synthetic_app`. Both use synthetic data and
keep their preview banner. Use `create_real_app` for the project demonstration.

## Demo
- https://www.loom.com/share/6b7ec99a51bd43f58c727d0cd3505121

## Animated home

The home section uses locally served Three.js r180 for a four-piece allocation
sculpture whose pieces assemble as you scroll down and separate as you scroll
back up, with gentle fine-pointer tilt. Glass segments carry sector labels and
float gently while the hero is visible. The pause/resume control stops the idle
floating; scroll assembly remains available. One continuous background blends
from deep navy at the top of the page to slate at the bottom, flowing behind
both the hero and portfolio workspace without restarting between sections.
No Node build step or internet connection is needed at runtime. Reduced motion
uses the static SVG; the same illustration remains if JavaScript/WebGL cannot
load. All navigation and portfolio forms work without JavaScript. Submitted
results and errors open at the builder via #results; the hero stays above them
and the Home link scrolls back up without discarding the results.
Third-party source, hashes and MIT license are in the vendored Three.js directory.

For the four scroll-mapping checks, optionally run
`node --test tests/test_home_motion.mjs` with Node.js 20 or newer. Node is not
required to run the Flask app.

Workspace components reveal over 900 ms as they enter view and hide again when they leave,
repeating in either scroll direction. Reduced motion keeps content visible;
keyboard focus also keeps the active component visible. Content remains readable
with JavaScript disabled. Run the four workspace behavior checks with
`node --test tests/test_workspace_motion.cjs`.

## Screenshots

The following captures show the real-data application using the frozen 2025
dataset. The portfolio examples use a hypothetical $1,000 Balanced profile;
historical results are not predictions.

![Home page](docs/screenshots/home.jpg)

![Balanced portfolio results](docs/screenshots/balanced-results.jpg)

![Equal-weight comparison and 10% downside scenario](docs/screenshots/comparison-downside.jpg)

## Features and strategy

- Accepts a positive USD amount, up to $1 trillion and two decimal places, and
  Conservative, Balanced, or Growth. Invalid values receive form errors.
- Selects four distinct stocks across at least three provider-defined sectors,
  with 10–40% per stock and 100% total allocation.
- Shows ticker, company name, sector, historical return, percentage/dollar
  allocation, selection explanations, portfolio return, and estimated final value.
- Compares the same four stocks at 25% each using return and final value.
- Shows the loss and remaining original investment if every holding falls 10%.
- Uses deep navy backgrounds, lighter navy panels, off-white text, sky-blue
  actions and restrained gold. Emerald/coral indicate market gains/losses.
- Presents all four selected stocks together in the allocation table.


The optimizer enumerates eligible four-stock groups and uses SciPy SLSQP for
weights. Conservative minimizes annualized variance; Balanced maximizes historical
return minus three times annualized variance; Growth maximizes historical return.
Daily simple-return sample covariance is annualized by 252. The Strategy pattern
keeps these objectives separate. No AI API generates runtime suggestions.

Historical stock return = `(final adjusted close - initial adjusted close) / initial adjusted close`.
Portfolio return = `sum(full-precision weight * stock return)`.
Estimated final value = `investment * (1 + portfolio return)`.
Money uses decimal arithmetic and cent rounding; displayed weights total 100.00%.
The downside calculation applies to the original amount, not the historical final value.
Fractional allocations are assumed; fees and taxes are excluded.

## Dataset and stock pool

Source: Yahoo Finance via yfinance. Prices are **Adjusted Close**, downloaded with
`auto_adjust=False`. Company names and sectors also come from Yahoo through
yfinance company metadata. Requested period: calendar year 2025; actual period:
**2025-01-02 to 2025-12-31**, **250 common trading dates**, **16 stocks**.
Retrieved 2026-11-30 UTC. Frozen dataset ID: **`sha256:157ccdb982fe`**.

- Technology group: AAPL, MSFT, NVDA, GOOGL.
- Banking group: JPM, BAC, WFC, GS.
- Agriculture group: DE, ADM, TSN, BG.
- Pharmaceutical group: JNJ, PFE, MRK, ABBV.

Team groupings differ from provider sectors. The actual six sectors are Technology,
Communication Services, Financial Services, Industrials, Consumer Defensive, and
Healthcare. For example, GOOGL is Communication Services and DE is Industrials.
The three-sector constraint uses provider labels.

[data/prices.csv](data/prices.csv), [metadata](data/metadata.csv), and
[provenance](data/provenance.json) are the source of truth. Loading verifies their
fingerprints, sorts dates, collapses identical duplicates, rejects conflicting
records/non-positive prices, and drops dates with missing values rather than
filling prices. At least 240 common dates are required. The committed data has
no gaps and needed no dates dropped.

For acquisition instructions, see [Module 1](docs/module-1.md). Optional downloads
need `requirements-data.txt`; use `python -m portfolio_data.acquire --out-dir /tmp/portfolio-new-data`
(or another new directory) to avoid replacing the frozen dataset. A new download
may differ because adjusted prices can be revised. Deliberate dataset replacement
requires validating/committing all three files and restarting the application to
clear its caches. Do not edit individual CSV values by hand.

## Architecture and module interfaces

```text
Frozen CSVs -> portfolio_data -> portfolio_optimizer -> portfolio_service -> portfolio_web
                 analytics         strategy              evaluation          Flask/Jinja
```

The web form calls a `PortfolioService` instance supplied as `RESULT_BUILDER`.
`create_real_app` adapts `load_analysis()` to `MarketDataset`; the service selects
and caches a portfolio for each profile, calculates the result, and returns the
mapping rendered by the interface. Network access is confined to optional data
acquisition. The default UI factory remains a separate labelled fixture.

- [Data and analytics](docs/module-1.md)
- [Optimizer and risk profiles](docs/module-2.md)
- [Application service and calculations](docs/module-3.md)
- [Web/service contract](docs/web-service-contract.md)
- [Design decisions](design/DESIGN.md)

## Tests and verification

```bash
python -m pytest -q -ra
```

[Final verification](docs/interface-verification.md) and
[machine-readable results](docs/final-test-results.json) record the **2026-11-30
post-merge check of main `97e27d8`**: **316 Python tests passed, no failures or
skips**, and **8 JavaScript animation tests passed**. A fresh temporary source
copy with a new virtual environment and installed development requirements also
passed all 316 Python tests. Real-data browser checks covered all profiles,
invalid-input recovery, comparison/downside values, hero navigation and motion,
the continuous background, and a 375px layout without page overflow.

Run the optional JavaScript checks with Node.js 20 or newer:

```bash
node --test tests/test_home_motion.mjs tests/test_workspace_motion.cjs
```

[Module 1 calculation checks](docs/module-1-verification.md) and
[optimizer verification](docs/module-2-verification.md) retain earlier module
results and link to the current integrated evidence. GitHub Actions runs pytest
on Python 3.12 for pushes and pull requests; the
[merged-main run](https://github.com/BotLeo-Work/Stock-Portfolio-Suggestion-Engine/actions/runs/46559170486)
completed successfully for `97e27d8ea3004071177eb7cf5e52ec254757ebaa`.
The 8 Node tests are currently local checks, not part of that CI workflow.
Documentation edits after this verification have not yet run in remote CI.

The [PR #2 review](docs/pr-2-review.md) records the review scope and the setup
documentation issue already corrected in merged main.

## Limitations

Historical optimization fits the same single-year dataset used for comparison;
this is not an out-of-sample backtest or a forecast. Four stocks do not represent
a fully diversified investment plan. Conservative is relative to this stock-only
model, not a guarantee against losses. No accounts, trade execution, or live feeds.

## Team and submission materials

The team must supply these remaining items before submitting the repository URL:

| Item | Status |
|---|---|
| Team-member names and roles | Barkath Mirza(Moduler 4), Andy Ngo (Module 2), Aarav Baphna (Module 3), and Connor Corona (Module 1) |
| Final report | [Draft report (PDF)](docs/final-report.pdf) · [Editable source](docs/final-report.md); team review and details required |
| Presentation (at most 6 slides / 5 minutes) | Shared deliverable; upload and link here |
| Loom demonstration (at most 1 minute) | https://www.loom.com/share/6b7ec99a51bd43f58c727d0cd3505121 |

### Updating the report PDF

Edit `docs/final-report.md` and merge the change into `main`. The **Update report
PDF** GitHub Actions workflow regenerates and commits `docs/final-report.pdf` to
`main`. The workflow requires repository Actions to have contents-write permission
and branch protection to permit its bot to push; check the Actions run if the PDF
does not update. Changes on feature branches appear in the PDF after merging.

To regenerate locally before opening a pull request:

```bash
python -m pip install -r requirements-report.txt
python scripts/render_report.py
```

Commit both the edited Markdown and regenerated PDF when using the local command.
The PDF is generated; make text edits in the Markdown source.

AI-use disclosure: Codex assisted Barkath Mirza (Member 4) with the Flask interface, fixture,
route/rendering tests, CI/setup documentation, design refinements, PR review, and
integration verification. Claude Code assisted Connor Corona (Member 1) with the
stock analytics module, data validation/retrieval, requirements/design documentation, unit and 
integration testing. Members 1–2 should confirm and add their own AI usage
before submission. Tests are evidence of behavior, not a claim of independent
human authorship. No runtime AI calls are used.

## Team workflow

Use this team workflow every time:

```text
main (stable shared code)
  ↓ pull latest
your own branch
  ↓ code + test
commit changes
  ↓ push branch
Pull Request
  ↓ teammate review / resolve conflicts
merge into main
```

1. Before starting work, update your local copy:

   ```bash
   git switch main
   git pull origin main
   ```

2. Create a branch for one focused task:

   ```bash
   git switch -c feature/portfolio-results
   ```

   Examples: `feature/data-validation`, `feature/portfolio-service`, `fix/allocation-rounding`.

3. Make changes only related to that task. Test them before committing.

4. Check what changed:

   ```bash
   git status
   git diff
   ```

5. Save a clear checkpoint:

   ```bash
   git add .
   git commit -m "Add portfolio results form"
   ```

6. Push your branch:

   ```bash
   git push -u origin feature/portfolio-results
   ```

7. On GitHub, open a Pull Request from your branch into `main`. Ask one teammate to review it before merging.

8. After the PR is merged, everyone updates their local `main` again before starting another task.

To avoid conflicts:

- One person owns a file or feature at a time. Announce it in your group chat first.
- Keep branches small and short-lived—finish and merge one feature before starting a large unrelated one.
- Do not work directly on `main`.
- Pull from `main` before creating a new branch.
- If someone merges while you are working, update your branch before opening the PR:

  ```bash
  git fetch origin
  git merge origin/main
  ```

If Git reports a conflict, do not guess: open the marked file, discuss which version should stay with the teammate who edited it, then resolve and commit the result.

