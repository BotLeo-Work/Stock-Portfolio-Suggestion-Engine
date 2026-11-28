"""Member 4 web interface. Inject Member 3's service with RESULT_BUILDER."""
import re
from decimal import Decimal, InvalidOperation

from flask import Flask, current_app, render_template, request

PROFILES = ("Conservative", "Balanced", "Growth")


class ServiceUnavailable(Exception):
    """The portfolio service cannot currently produce a result."""


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(DEMO_MODE=True, RESULT_BUILDER=None, DEMO_NOTICE=None)
    if config:
        app.config.update(config)

    @app.template_filter("money")
    def money(value):
        return f"${Decimal(str(value)):,.2f}"

    @app.template_filter("percent")
    def percent(value):
        return f"{Decimal(str(value)) * 100:,.2f}%"

    def page(result=None, error=None, status=200):
        return render_template(
            "index.html", profiles=PROFILES, result=result, error=error,
            amount=request.form.get("amount", ""),
            profile=request.form.get("profile", "Balanced"),
            demo=current_app.config["DEMO_MODE"],
            demo_notice=current_app.config["DEMO_NOTICE"],
        ), status

    @app.get("/")
    def index():
        return page()

    @app.post("/suggest")
    def suggest():
        raw = request.form.get("amount", "").strip()
        profile = request.form.get("profile", "")
        try:
            if len(raw) > 20 or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", raw):
                raise ValueError("Enter a positive USD amount with at most two decimal places.")
            amount = Decimal(raw)
            if not Decimal("0") < amount <= Decimal("1000000000000"):
                raise ValueError("Enter an amount greater than $0 and no more than $1 trillion.")
            if profile not in PROFILES:
                raise ValueError("Choose Conservative, Balanced, or Growth.")
        except (ValueError, InvalidOperation) as exc:
            return page(error=str(exc), status=400)

        builder = current_app.config["RESULT_BUILDER"]
        if builder is None and current_app.config["DEMO_MODE"]:
            from .demo import build_demo_result
            builder = build_demo_result
        if builder is None:
            return page(error="Portfolio results are currently unavailable. Please try again later.", status=503)
        try:
            result = builder(amount, profile)
            return page(result=result)
        except ValueError as exc:
            return page(error=str(exc), status=400)
        except ServiceUnavailable:
            return page(error="Portfolio results are currently unavailable. Please try again later.", status=503)
        except Exception:
            current_app.logger.exception("Portfolio service failed")
            return page(error="We could not create your portfolio. Please try again later.", status=500)

    return app
