# Stock Portfolio Suggestion Engine


An educational Flask application for exploring four-stock portfolios, historical
return, diversification, and risk. It does not execute trades or guarantee returns.

## Current build: Member 4 interface

The form, results screen, route tests, and CI workflow are implemented. The app
starts in **interface preview mode**, with prominently labelled synthetic results.
The real historical dataset, optimizer, and Member 3 service are not connected.
This is not yet the complete portfolio suggestion engine.

### Run locally

Requires Python 3.12 or newer. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m flask --app portfolio_web:create_app run --port 5000
```

On Windows, activate with `.venv\Scripts\activate` instead. Open
[http://127.0.0.1:5000](http://127.0.0.1:5000). Stop the server with Ctrl+C.
For runtime dependencies alone, install `requirements.txt`.

### Test

```bash
python -m pytest -q
```

GitHub Actions runs this command for pushes and pull requests. Tests cover the
form, all profiles, required result fields, invalid inputs, safe service errors,
service injection, and sample allocation arithmetic. Real data and optimizer
acceptance tests remain the other module owners' responsibility.

### Interface design

The interface uses a navy base, off-white panels, and muted blue controls. Green
and red identify market gains and losses only; form errors use amber.
The no-slop-design refinement adds labelled allocation diagrams, a compact form,
profile explanations on demand, a downside graphic, and direct result navigation
on submission. Styles consume generated tokens from `tokens/interface.json`.
See [design decisions and checks](design/DESIGN.md). The data remains synthetic
until the team service is connected.

### Connect the team service

See [the proposed integration contract](docs/web-service-contract.md) for the
expected inputs, result fields, and real-service wiring. Member 3 can supply
`build_result` through the Flask app factory; no import path is assumed yet.

The interface displays company/ticker, provider sector, historical return,
percentage and dollar allocation, portfolio return/value, the same holdings at
25% each, stock-selection reasons, and a hypothetical 10% decline. Server-side
form checks reject blank, non-numeric, non-finite, non-positive, over-limit, and
more-than-two-decimal inputs. Amounts are USD, up to $1 trillion. Fractional
allocations are assumed; fees and taxes are excluded.

### Team stock pool

- Technology group: AAPL, MSFT, NVDA, GOOGL.
- Banking group: JPM, BAC, WFC, GS.
- Agriculture group: DE, ADM, TSN, BG.
- Pharmaceutical group: JNJ, PFE, MRK, ABBV.

These are team groupings. Actual provider sector labels must be verified by
Member 1 and used by Member 2 for the three-sector constraint. No real market
dataset is included yet; see the integration contract for pending work.

### Submission items still to complete

Team-member names, data-source/period and acquisition instructions, final report,
presentation, Loom URL, real calculation-verification evidence, and final test
results must be added before submission. The report and presentation are shared
team deliverables outside this interface implementation.

AI-use disclosure: Codex assisted with the Flask UI, demonstration adapter,
route tests, CI configuration, and technical setup documentation. The team must
review this work and extend this disclosure for other AI assistance. No runtime
AI calls are used.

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
   git switch -c feature/employee-management
   ```

   Examples: `feature/schedule-view`, `feature/shift-validation`, `fix/time-overlap`.

3. Make changes only related to that task. Test them before committing.

4. Check what changed:

   ```bash
   git status
   git diff
   ```

5. Save a clear checkpoint:

   ```bash
   git add .
   git commit -m "Add employee creation form"
   ```

6. Push your branch:

   ```bash
   git push -u origin feature/employee-management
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

