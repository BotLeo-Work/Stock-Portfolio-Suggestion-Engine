# Integrated web/service contract

Member 4 owns `portfolio_web/`, the web tests, and application setup. The sample
adapter in `portfolio_web/demo.py` is synthetic UI scaffolding, not a completed
portfolio strategy or verified market dataset. Its four tickers come from the
team's selected 16-stock pool. The real application obtains metadata and returns from
Member 1's verified dataset through Member 3's service.

## Connect the real service

The Flask application factory accepts a callable in `RESULT_BUILDER`. This
avoids assuming Member 3's module location or duplicating that member's service.
The integration entrypoint is already implemented:

```bash
python -m flask --app portfolio_service.app:create_real_app run
```

`portfolio_service.app.load_real_dataset()` adapts `portfolio_data.load_analysis()`
to `MarketDataset`. `create_service_app` injects a callable `PortfolioService` into
`portfolio_web.create_app`, with `DEMO_MODE=False`. The service validates inputs,
loads/caches the frozen dataset and selections, and returns the mapping below.

Synthetic modes are explicit: `portfolio_web:create_app` (UI fixture) and
`portfolio_service.app:create_synthetic_app` (synthetic optimizer/service). Keep
their banner enabled. With demo mode off and no builder, submissions return 503.

## Inputs and result

Call: `PortfolioService.build_result(amount: Decimal, profile: str) -> dict`;
the service instance is also callable with the same inputs.
Profiles are exactly `Conservative`, `Balanced`, `Growth`. Amount is USD, positive,
no more than $1 trillion, with at most two decimal places. Web validation is a
first boundary; Member 3 also validates inputs for other callers.

Return the following mapping. Money can be Decimal; returns/weights are numeric
fractions (0.10 means 10%), not strings with currency or percent symbols.

```python
{
    "amount": amount,
    "profile": profile,
    "holdings": [  # exactly four distinct stocks spanning at least three sectors
        {
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "sector": "provider-supplied label",
            "historical_return": 0.10,
            "weight": 0.25,
            "allocation": ...,  # USD, rounded to cents by the service
            "reason": "Explanation based on actual strategy output",
        },
        # three more holdings
    ],
    "portfolio_return": ...,
    "final_value": ...,
    "equal_weight_return": ...,
    "equal_weight_final_value": ...,
    "decline_loss": ...,
    "decline_remaining": ...,
    "explanation": "How the selected profile affected this suggestion",
    "data_period": "Actual first and last trading dates",
    "data_source": "Provider and frozen dataset identifier",
}
```

The service owns financial calculations, sector/weight constraints, and cent
rounding. The template formats numbers only. Dollar allocations must sum exactly
to the input amount; weights must display as 100.00% in total when formatted to
two decimal places. The current template reports that required total and trusts
the service contract; it is not a substitute for service-level constraint tests.

Comparison uses the same four stocks at 25% each. The 10% decline applies to the
original entered amount, not the historical estimated final value.

## Errors and routes

- `GET /`: form, HTTP 200.
- `POST /suggest`: form fields `amount`, `profile`; results, HTTP 200.
- Invalid input or safe user-facing `ValueError`: HTTP 400, preserve submitted form.
- `portfolio_web.ServiceUnavailable`: HTTP 503, generic retry message.
- Unexpected exceptions: HTTP 500, generic message; details logged server-side.

Return only safe explanatory messages in ValueError. An adapter can translate
Member 3's existing exception types to this contract. HTML output is escaped by
Jinja. No login, database, external frontend assets, or runtime AI API is used.

## Integrated verification

Real-data profile rendering, offline operation, unavailable-data errors, and
cent/weight totals are covered by `tests/test_integration.py`. Member 4's final
browser and test evidence is in [interface-verification.md](interface-verification.md).
The service also supplies `raw_weight`, volatility values, and `decline_rate`;
these additions do not change the required display fields. Historical performance
uses full-precision `raw_weight`, while `weight` is rounded for display.

The dataset is frozen. After intentional data replacement, restart the app (or
clear `load_analysis.cache_clear()` before `service.reload()`); service reload
alone does not clear Member 1's analysis cache.
