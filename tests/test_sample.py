"""Happy-path tests for assessment sample account ABC (manual IDs M01–M03)."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

from rebalancing.portfolio import (
    executed_net_notional,
    planned_net_notional,
    rebalance_portfolio,
)
from rebalancing.sample import SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS


def test_m01_sample_share_counts_per_security():
    """M01: fractional shares for sample ABC match assessment formula exactly."""
    trades = {t.security: t for t in rebalance_portfolio(SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS)}

    assert trades["IBM"].action == "BUY"
    assert trades["IBM"].dollar_delta == Decimal("-10000")
    assert trades["IBM"].shares_fraction == Fraction(-200, 3)
    assert trades["IBM"].shares_exact_fraction == Fraction(-10000, 150)
    assert trades["IBM"].shares_to_buy_fraction == Fraction(200, 3)
    assert "66666666" in str(trades["IBM"].shares)

    assert trades["MSFT"].action == "HOLD"
    assert trades["MSFT"].shares_fraction == Fraction(0)
    assert trades["MSFT"].shares == Decimal("0")

    assert trades["ORCL"].action == "SELL"
    assert trades["ORCL"].dollar_delta == Decimal("10000")
    assert trades["ORCL"].shares_fraction == Fraction(500, 11)
    assert trades["ORCL"].shares_exact_fraction == Fraction(10000, 220)
    assert trades["ORCL"].shares_to_sell_fraction == Fraction(500, 11)
    assert "45454545" in str(trades["ORCL"].shares)

    assert trades["AAPL"].shares_fraction == Fraction(0)
    assert trades["AAPL"].action == "HOLD"
    assert trades["HD"].shares_fraction == Fraction(0)
    assert trades["HD"].action == "HOLD"


def test_m02_sample_cash_conservation_fractional():
    """M02: fractional mode conserves cash — planned and executed notionals are 0."""
    trades = rebalance_portfolio(SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS)
    assert planned_net_notional(trades) == Decimal("0")
    assert executed_net_notional(trades) == Decimal("0")
    assert trades[0].executed_notional + trades[2].executed_notional == Decimal("0")


def test_m03_sample_variance_equals_current_minus_target():
    """M03: every sample row satisfies target_variance == current% - target%."""
    for position in SAMPLE_POSITIONS:
        expected = position.current_pct - position.target_pct
        assert position.target_variance == expected, (
            f"{position.security}: variance {position.target_variance} != {expected}"
        )
