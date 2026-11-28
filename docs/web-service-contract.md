# Proposed web/service contract — for Member 3 review

Member 4 owns `portfolio_web/`, the web tests, and application setup. The sample
adapter in `portfolio_web/demo.py` is synthetic UI scaffolding, not a completed
portfolio strategy or verified market dataset. Its four tickers come from the
team's selected 16-stock pool. All metadata and returns must be replaced by
Member 1's verified dataset through Member 3's service.

## Connect the real service

The Flask application factory accepts a callable in `RESULT_BUILDER`. This
avoids assuming Member 3's module location or duplicating that member's service.
Create a small entrypoint when the service is ready:

```python
from portfolio_web import create_app
from your_actual_service_module import build_result

app = create_app({"DEMO_MODE": False, "RESULT_BUILDER": build_result})
```

`your_actual_service_module` is a placeholder: replace it with Member 3's agreed
import path. Run that entrypoint with Flask. Never disable the demo banner while
using sample data. With demo mode off and no builder, submissions return 503.

## Inputs and result

Call: `build_result(amount: Decimal, profile: str) -> dict`.
Profiles are exactly `Conservative`, `Balanced`, `Growth`. Amount is USD, positive,
no more than $1 trillion, with at most two decimal places. Web validation is a
first boundary; Member 3 should validate inputs for other callers too.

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

## Integration checklist

1. Agree on this proposed mapping with Member 3 before connecting the service.
2. Replace fixtures with the actual service and disable demo mode together.
3. Test every profile with Member 1's fixed data and Member 2's optimizer.
4. Check allocations, dates, equal-weight comparison, errors, and downside values.
5. Confirm the app still works with network access disabled.

These final integration checks remain pending until the other modules arrive.
