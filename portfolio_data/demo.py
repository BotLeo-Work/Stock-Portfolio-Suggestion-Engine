"""Command-line demo of Member 1's dataset and analytics (offline).

    python -m portfolio_data.demo                  # stocks + all three profiles
    python -m portfolio_data.demo --profile Growth # one profile
    python -m portfolio_data.demo --sort return    # order the stock table
    python -m portfolio_data.demo --no-optimize    # analytics only

``python -m portfolio_data`` runs the same demo. This is a developer/demo
tool, not part of the web app. It prints historical figures only; they are not
predictions.
"""
import argparse
import sys

from .analytics import analyze_stocks
from .dataset import DEFAULT_DATA_DIR, DatasetError, load_dataset

PROFILES = ("Conservative", "Balanced", "Growth")
SORT_KEYS = ("pool", "ticker", "return", "volatility", "sector")


def pct(value):
    return f"{value:.2%}"


def stock_table(analysis, sort="pool"):
    rows = list(zip(analysis.tickers, analysis.company_names, analysis.sectors,
                    analysis.historical_returns, analysis.volatility))
    key = {"ticker": lambda r: r[0], "sector": lambda r: (r[2], r[0]),
           "return": lambda r: -r[3], "volatility": lambda r: r[4]}.get(sort)
    if key:
        rows.sort(key=key)
    name_w = max(len("Company"), *(len(r[1]) for r in rows))
    sector_w = max(len("Sector"), *(len(r[2]) for r in rows))
    lines = [f"{'Ticker':<7}{'Company':<{name_w + 2}}{'Sector':<{sector_w + 2}}"
             f"{'Return':>9}{'Volatility':>12}"]
    lines.append("-" * len(lines[0]))
    for ticker, name, sector, ret, vol in rows:
        lines.append(f"{ticker:<7}{name:<{name_w + 2}}{sector:<{sector_w + 2}}"
                     f"{pct(ret):>9}{pct(vol):>12}")
    return lines


def profile_lines(analysis, profile):
    from portfolio_optimizer import OptimizationError, suggest_portfolio
    try:
        s = suggest_portfolio(analysis, profile)
    except OptimizationError as exc:
        return [f"{profile}: no valid portfolio ({exc})"]
    lookup = {t: i for i, t in enumerate(analysis.tickers)}
    lines = [f"{profile}: return {pct(s.historical_return)}, "
             f"volatility {pct(s.annualized_variance ** 0.5)} "
             f"({s.eligible_candidates} combinations, {s.failed_candidates} failed)"]
    for ticker, weight in sorted(zip(s.tickers, s.weights), key=lambda p: -p[1]):
        i = lookup[ticker]
        lines.append(f"  {ticker:<6}{pct(weight):>8}  {analysis.sectors[i]:<24}"
                     f"return {pct(analysis.historical_returns[i])}")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m portfolio_data.demo",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--profile", choices=PROFILES, action="append",
                        help="show only this profile (repeatable)")
    parser.add_argument("--sort", choices=SORT_KEYS, default="pool")
    parser.add_argument("--no-optimize", action="store_true",
                        help="skip the Member 2 optimizer")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR,
                        help="dataset folder (default: data/)")
    args = parser.parse_args(argv)

    try:
        dataset = load_dataset(args.data_dir)
        analysis = analyze_stocks(dataset)
    except DatasetError as exc:
        print(f"Dataset error: {exc}", file=sys.stderr)
        return 1

    out = [f"Period:  {analysis.data_period} ({len(dataset.dates)} trading days)",
           f"Source:  {analysis.data_source}",
           f"Sectors: {len(set(analysis.sectors))} provider sectors",
           *(f"Cleaning: {step}" for step in dataset.cleaning),
           "",
           "Historical return = (final - initial adj close) / initial; "
           "volatility is annualized (daily x 252). Dividends included.",
           "", *stock_table(analysis, args.sort)]
    if not args.no_optimize:
        for profile in args.profile or PROFILES:
            out += ["", *profile_lines(analysis, profile)]
    out += ["", "Historical results only; past performance does not predict future returns."]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
