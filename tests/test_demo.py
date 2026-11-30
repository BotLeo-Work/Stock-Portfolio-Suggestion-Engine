"""Command-line demo (python -m portfolio_data[.demo])."""
import subprocess
import sys

import pytest

from portfolio_data import TICKERS, demo


def run(capsys, *args):
    code = demo.main(list(args))
    out, err = capsys.readouterr()
    return code, out, err


def test_default_shows_dataset_stocks_and_all_profiles(capsys):
    code, out, _ = run(capsys)
    assert code == 0
    assert "Period:  2025-01-02 to 2025-12-31 (250 trading days)" in out
    assert "dataset sha256:" in out and "Dividends included" in out
    assert all(f"\n{t} " in out for t in TICKERS)
    assert all(f"\n{p}: return" in out for p in demo.PROFILES)
    assert "past performance does not predict future returns" in out


def test_single_profile_and_no_optimize(capsys):
    _, out, _ = run(capsys, "--profile", "Growth")
    assert "Growth: return" in out and "Conservative: return" not in out
    _, out, _ = run(capsys, "--no-optimize")
    assert not any(f"{p}: return" in out for p in demo.PROFILES)


def test_sort_by_return_is_descending(capsys):
    _, out, _ = run(capsys, "--sort", "return", "--no-optimize")
    returns = [float(line.split()[-2].rstrip("%")) for line in out.splitlines()
               if line.split() and line.split()[0] in TICKERS]
    assert len(returns) == 16 and returns == sorted(returns, reverse=True)


def test_dataset_error_exits_cleanly(capsys, tmp_path):
    code, out, err = run(capsys, "--data-dir", str(tmp_path))
    assert code == 1 and out == ""
    assert "Dataset error:" in err and "provenance.json not found" in err


def test_rejects_unknown_profile(capsys):
    with pytest.raises(SystemExit):
        demo.main(["--profile", "Aggressive"])


def test_module_entry_point_runs():
    result = subprocess.run([sys.executable, "-m", "portfolio_data", "--no-optimize"],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    assert "Historical return =" in result.stdout
