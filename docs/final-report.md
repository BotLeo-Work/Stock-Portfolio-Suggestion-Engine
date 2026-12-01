# Stock Portfolio Suggestion Engine: Final Project Report

**Team:** Barkath Mirza (Module 4), Andy Ngo (module 2), Aarav Baphna (Module 3), and Connor Corona (Module 1)
**Course:** CMPE 165: Software Engineering Process Management 
**Date:** December 1, 2026  
**Status:** Draft for team review; confirm the AI-use disclosure and reflection before submission.

## 1. Problem and target users

First-time investors may understand that investment prices change without knowing how individual stocks combine into a portfolio. The relationship between allocation, risk and diversification can be difficult to see. This project addresses that educational gap for beginners, particularly students and users exploring investment concepts for the first time.

Portfolio Lab lets users experiment with a hypothetical investment rather than execute trades. It explains where an amount would be allocated, compares an optimized allocation with a simple equal-weight alternative, and shows the effect of a shared decline. The application uses historical observations as learning material, not as a promise about future performance.

## 2. Objective and requirements

The objective was to build a clear, reproducible application that suggests a four-stock portfolio based on an investment amount, a risk profile, historical prices and diversification. Users choose Conservative, Balanced or Growth and enter a positive US dollar amount. The application must handle invalid input, identify companies and sectors, calculate historical stock and portfolio returns, and explain its selection and allocation.

Each suggestion must contain four distinct stocks from at least three industry sectors and allocate 100% of the investment. The interface must show both percentage and dollar allocations, compare the same stocks with a 25%-each portfolio, and calculate the loss and remaining value if all four stocks decline by 10%. No account, trade execution or runtime AI-generated strategy is required.

## 3. Scope and assumptions

The project is a local Flask web application backed by a fixed dataset. It considers 16 stocks and three profiles, using approximately one year of daily adjusted closing prices. It assumes fractional stock allocations, amounts denominated in US dollars, and no transaction fees or taxes. Users can enter positive amounts up to $1 trillion with at most two decimal places.

The 10% scenario applies to the original amount. Estimated final value describes the historical period; it is not a forecast. The application does not provide personal advice, brokerage access or live prices.

## 4. Data source and historical period

Prices and company metadata were obtained from Yahoo Finance through the yfinance library. The dataset uses the Adjusted Close field, requested for calendar year 2025 with `auto_adjust=False`. Its common trading period is 2 January to 31 December 2025, containing 250 dates. The frozen files were retrieved on 30 November 2026 and are identified by `sha256:157ccdb982fe`.

The selected pool is AAPL, MSFT, NVDA, GOOGL; JPM, BAC, WFC, GS; DE, ADM, TSN, BG; and JNJ, PFE, MRK, ABBV. Diversification uses Yahoo’s sector labels: Technology, Communication Services, Financial Services, Industrials, Consumer Defensive and Healthcare. For example, GOOGL is Communication Services and DE is Industrials.

The repository includes prices, metadata and provenance. Loading verifies fingerprints, sorts dates, collapses identical duplicates, rejects conflicting records and non-positive prices, and drops incomplete dates instead of inventing prices. At least 240 common dates are required; the committed dataset contained no gaps requiring removal. The frozen data supports reproducibility; the provider may revise prices later.

## 5. Stock-analysis calculations

Historical return for each stock is:

**Stock return = (final adjusted close − initial adjusted close) / initial adjusted close.**

For example, prices of $100 initially and $108.90 finally give `(108.90 − 100) / 100 = 0.089`, or 8.9%. The application also calculates simple daily returns, their sample covariance and annualizes the covariance by multiplying by 252. Annualized volatility is the square root of variance; covariance captures how stocks move together.

Portfolio historical return is the sum of each stock’s historical return multiplied by its full-precision weight. Estimated final value is the investment multiplied by one plus that return. Displayed percentages are rounded only for presentation. Dollar allocations use decimal arithmetic and distribute rounding differences so that the displayed allocations add exactly to the entered amount. Consequently, multiplying a displayed rounded percentage by the investment may differ by a cent from the displayed dollar allocation.

## 6. Portfolio-suggestion strategy

The optimizer enumerates four-stock combinations that meet the three-sector rule. For each eligible group, SciPy’s SLSQP solver seeks weights totaling 100%, with each stock constrained to 10–40%. These bounds prevent a stock from receiving a negligible allocation or dominating the example. Solver results are checked for convergence, finite values, bounds and totals; failed candidates are skipped.

The profiles use the same data and constraints but different objectives:

- **Conservative** minimizes annualized portfolio variance, seeking lower historical volatility within the model.
- **Balanced** maximizes historical return minus three times annualized variance, trading some return for lower volatility. The coefficient is a project design choice, not a universal measure of risk tolerance.
- **Growth** maximizes historical return, without the variance penalty used by Balanced.

These objectives make profile differences explicit and testable under consistent diversification and position limits. The solver reports numerical solutions rather than a formal proof of global optimality. Profiles can select overlapping stocks, and Conservative remains a stock-only portfolio that can lose money.

For a $1,000 input on the frozen dataset, the recorded results were Conservative: 27.55% historical return and $1,275.51 final value; Balanced: 54.37% and $1,543.68; Growth: 57.27% and $1,572.70.

## 7. Architecture and application design

The application uses a layered architecture with a server-rendered Flask interface. Layers separate financial calculations from the interface; local files support repeatable offline demonstrations.

```text
Frozen prices and metadata
          ↓
Data loading and stock analytics
          ↓
Portfolio optimizer and strategies
          ↓
Portfolio service and calculations
          ↓
Flask routes → Jinja interface → User
```

The five main modules and their responsibilities are:

1. **Data loading (`portfolio_data.dataset`)** validates and cleans frozen prices and metadata, checks provenance and creates a consistent dataset.
2. **Stock analytics (`portfolio_data.analytics`)** calculates historical returns, daily returns, covariance and volatility in a shared ticker order.
3. **Optimizer (`portfolio_optimizer`)** validates inputs, evaluates eligible combinations and applies the selected risk-profile objective.
4. **Service and calculations (`portfolio_service`)** validate requests, call the optimizer, cache selections, calculate money, comparisons and downside scenarios, and provide results to the interface.
5. **Web interface (`portfolio_web`)** handles Flask routes and renders the form, explanations, allocation table and educational disclosures with Jinja templates.

The application factory connects the dataset adapter and service. The form sends the amount and profile to the service, and the template formats its results. Invalid inputs and unavailable data receive safe errors.

The **Strategy design pattern** separates Conservative, Balanced and Growth objectives behind a common optimization process. This lets a profile change the objective without duplicating validation and portfolio constraints. It also permits objective-specific tests and future extensions. The trade-off is additional abstraction and the need to keep strategies consistent with shared rules and validate solver results.

## 8. Acceptance criteria

| Criterion | Test and outcome |
|---|---|
| Load a consistent dataset with no more than 20 stocks, at least three sectors and approximately one year of prices. | Dataset, provenance and fingerprint tests passed for 16 stocks, six provider sectors and 250 dates. |
| Calculate stock returns and covariance using the documented definitions. | Hand-calculated fixtures and an independent covariance check passed. |
| For each profile, select four distinct stocks spanning at least three sectors within weight bounds. | Optimizer and real-data integration tests passed for all three profiles. |
| Allocate the entered amount and display weights totaling 100.00%. | Cent and percentage allocation tests, including small and awkward amounts, passed. |
| Display company, ticker, sector, return, allocations and selection explanation. | Real-data table tests and browser checks passed for all three profiles. |
| Show the suggested and equal-weight historical returns and estimated values. | Calculation and rendered-result tests passed; the comparison uses the same four stocks. |
| Show the 10% decline loss and remaining value, and reject invalid amounts. | Calculation, route and browser error-recovery checks passed. |
| Run the real-data application without a runtime network connection. | Socket-blocked integration tests passed; a fresh local installation also passed the suite. |

## 9. Testing and calculation verification

After the application and animated interface were merged, the team’s recorded check of main commit `97e27d8` passed **316 Python tests with no failures or skips**, plus **8 JavaScript animation tests**. A fresh temporary source copy with a new virtual environment and installed development dependencies also passed all 316 Python tests. GitHub Actions passed its Python 3.12 workflow on the merged application; the JavaScript tests were run locally and were not part of that workflow.

Real-data browser checks submitted each profile with $1,000 and inspected holdings, explanations and comparisons. The Balanced equal-weight example returned 50.44%, or $1,504.40. The 10% scenario on $1,000 produced a $100 loss and $900 remaining. An invalid amount produced an error and a subsequent valid submission succeeded. The mobile check found no page-level overflow at 375 pixels; the allocation table had its own scroll region.

Tests also compare rendered stock returns against independently calculated first and last prices. These checks validate the frozen files and implementation; they do not independently audit Yahoo’s underlying data. Full results, commands, environment and earlier records are in `docs/interface-verification.md` and `docs/final-test-results.json`.

## 10. Project risks and responses

| Risk | Response |
|---|---|
| Missing, changed or inconsistent price data could invalidate calculations. | Freeze prices and provenance, verify fingerprints, reject invalid values and drop incomplete dates under a documented rule. |
| Users might interpret historical performance as a prediction. | Label the period and source, explain limitations and avoid return guarantees. |
| Solver failure or invalid weights could produce an unusable suggestion. | Validate convergence, sector coverage, bounds and weight totals; handle unavailable results safely. |
| Rounding could cause displayed allocations to differ from the investment. | Use full precision for performance and distribute cents and basis points so displayed totals reconcile. |
| Integration or setup differences could prevent demonstration. | Provide a real-data entrypoint and setup instructions; run integration tests, CI and a fresh-environment installation check. |

## 11. Ethical concerns and limitations

A beginner may mistake an attractive result or a profile name for individualized advice. The application therefore identifies itself as educational, explains the historical period and warns that even the Conservative profile can lose money. Historical optimization uses the same year for selection and comparison, so it is in-sample and may overstate how well the approach would work on unseen data. Four stocks, a limited pool and a single year cannot capture the full range of investment risks. Fees, taxes, changing prices and users’ individual circumstances are outside scope.

The interface provides readable results, keyboard focus support and reduced-motion alternatives, but the recorded contrast checks are not a complete accessibility or screen-reader audit. Any future expansion should include broader usability testing and independent data review.

## 12. AI-assisted development

Codex was used to assist with the math for the portfolio optimizer alongside unit testing. Codex assisted Member 4 with the Flask interface, test and setup documentation, design refinements, code review and integration verification. Claude Code assisted Connor Corona (Member 1) with the stock analytics module, data validation/retrieval, requirements/design documentation, unit and integration testing. The team reviewed and tested the outputs using the evidence described above. **[Member 3: confirm and add the tools used, their contributions and how their outputs were checked.]** The application does not call an AI API at runtime to choose stocks or generate its strategy.

## 13. Final reflection

Separating data validation, optimization, calculations and the interface made independent testing and real-data integration possible. Reproducible data, provider-defined sectors and careful rounding all matter when explaining financial results to beginners.

Barkath Mirza (Member 4): My work on the interface taught me that a clear design must also explain what the figures mean. Integrating the real data helped me see why the company, provider sector and historical period need to be displayed accurately, and why an attractive return must be accompanied by its limitations. Checking the three profiles, invalid inputs and allocation totals showed me the value of testing the complete user journey as well as individual calculations. I also learned to consider keyboard access, reduced motion and smaller screens while refining the interface. If I continued the project, I would test the explanations with beginners and examine results on unseen data.

Andy Ngo (Member 2) What I would have done differently was to push my work sooner so that the team could have integrated their work quicker. 

Connor Corona (Member 1): My work on data retrieval and validation showed me that ensuring well-defined and reliably maintained data is essential to staying on the right track as the team works on their respective tasks. Seeing the requirements of the data my module would provide based on the needs of others helped me better understand the importance of 
proper and thorough documentation as well as collaboration for design choices. The tasks on this application also stressed the significance of well-planned test cases. Each step of the data-validation development showed why it is important to test every step of the way or risk wasting valuable time/effort. It also helps catch design issues earlier. 

**[Member 3: add your own lessons learned and collaboration experiences before submission.]**

## Supporting project records

- `README.md` — setup, strategy, dataset and limitations.
- `docs/module-1-verification.md` — dataset and hand-calculation evidence.
- `docs/module-2.md` — optimizer objectives, constraints and design details.
- `docs/interface-verification.md` and `docs/final-test-results.json` — integrated acceptance and test evidence.
- `data/provenance.json` — source, dates and dataset fingerprints.
- https://www.loom.com/share/6b7ec99a51bd43f58c727d0cd3505121 — video demo 
- `docs/CMPE 165 Final Project Presentation - Portfolio Lab.pptx` — presentation slides