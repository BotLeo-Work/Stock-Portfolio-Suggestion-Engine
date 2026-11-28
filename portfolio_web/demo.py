"""Synthetic UI fixtures only: no market data or portfolio optimization."""
from decimal import Decimal, ROUND_DOWN


def build_demo_result(amount, profile):
    stocks = [
        ("AAPL", "Apple Inc.", "Technology", "0.10"),
        ("JPM", "JPMorgan Chase & Co.", "Financial Services", "0.00"),
        ("ADM", "Archer-Daniels-Midland Co.", "Consumer Defensive", "-0.10"),
        ("MRK", "Merck & Co. Inc.", "Healthcare", "0.20"),
    ]
    weights = {
        "Conservative": ("0.20", "0.30", "0.30", "0.20"),
        "Balanced": ("0.25", "0.25", "0.25", "0.25"),
        "Growth": ("0.30", "0.20", "0.10", "0.40"),
    }[profile]
    weights = [Decimal(w) for w in weights]
    # Largest remainder distribution keeps even a one-cent input fully allocated.
    cents = int(amount * 100)
    exact = [cents * w for w in weights]
    allocated = [int(x.to_integral_value(rounding=ROUND_DOWN)) for x in exact]
    order = sorted(range(4), key=lambda i: (-(exact[i] - allocated[i]), i))
    for i in order[:cents - sum(allocated)]:
        allocated[i] += 1
    holdings = [dict(ticker=s[0], company_name=s[1], sector=s[2],
                     historical_return=Decimal(s[3]), weight=w,
                     allocation=Decimal(c) / 100,
                     reason="Included to demonstrate the results layout across different sectors.")
                for s, w, c in zip(stocks, weights, allocated)]
    portfolio_return = sum(h["weight"] * h["historical_return"] for h in holdings)
    equal_return = sum(h["historical_return"] for h in holdings) / 4
    return {
        "amount": amount, "profile": profile, "holdings": holdings,
        "portfolio_return": portfolio_return,
        "final_value": amount * (1 + portfolio_return),
        "equal_weight_return": equal_return,
        "equal_weight_final_value": amount * (1 + equal_return),
        "decline_loss": amount * Decimal("0.10"),
        "decline_remaining": amount * Decimal("0.90"),
        "explanation": "These illustrative weights change with the selected profile so you can preview the interface. They are not optimized or based on historical market data.",
        "data_period": "Synthetic example — no historical dataset connected",
        "data_source": "Built-in UI demonstration fixtures",
    }
