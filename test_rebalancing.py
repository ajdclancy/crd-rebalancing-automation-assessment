"""Automated tests for the CRD rebalancing AUT.

Manual case IDs (Mxx) map to sections in docs/assessment-answers.md.
"""

from __future__ import annotations

import math

import pytest

from rebalancing import (
    SAMPLE_POSITIONS,
    SAMPLE_TOTAL_ASSETS,
    SecurityPosition,
    net_trade_notional,
    rebalance_portfolio,
    shares_for_variance,
    trade_for_position,
)


# --- M01 / M02 / M03: sample happy path ---


def test_sample_share_counts_per_security():
    trades = {t.security: t for t in rebalance_portfolio(SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS)}

    assert trades["IBM"].action == "BUY"
    assert trades["IBM"].shares == pytest.approx(-10000 / 150)
    assert trades["IBM"].shares_to_buy == pytest.approx(200 / 3)

    assert trades["MSFT"].action == "HOLD"
    assert trades["MSFT"].shares == 0

    assert trades["ORCL"].action == "SELL"
    assert trades["ORCL"].shares == pytest.approx(10000 / 220)
    assert trades["ORCL"].shares_to_sell == pytest.approx(500 / 11)

    assert trades["AAPL"].shares == 0
    assert trades["HD"].shares == 0


def test_sample_cash_conservation_fractional():
    trades = rebalance_portfolio(SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS)
    assert net_trade_notional(trades) == pytest.approx(0.0)
    # Also verify via shares * price using the formula dollar_delta.
    assert sum(t.shares * next(p.unit_price for p in SAMPLE_POSITIONS if p.security == t.security) for t in trades) == pytest.approx(0.0)


def test_sample_variance_matches_current_minus_target():
    for pos in SAMPLE_POSITIONS:
        assert pos.target_variance == pytest.approx(pos.current_pct - pos.target_pct)


# --- M10 / M11: zero variance ---


def test_all_zero_variance_means_no_trades():
    positions = [
        SecurityPosition("X", 50, 50, 0, 10),
        SecurityPosition("Y", 50, 50, 0, 20),
    ]
    trades = rebalance_portfolio(positions, 100_000)
    assert all(t.shares == 0 and t.action == "HOLD" for t in trades)


def test_single_flat_security_in_mixed_book():
    positions = [
        SecurityPosition("BUYME", 30, 20, -10, 100),
        SecurityPosition("FLAT", 20, 20, 0, 50),
        SecurityPosition("SELLME", 50, 60, 10, 100),
    ]
    trades = {t.security: t for t in rebalance_portfolio(positions, 100_000)}
    assert trades["FLAT"].shares == 0
    assert trades["BUYME"].action == "BUY"
    assert trades["SELLME"].action == "SELL"


# --- M20 / M21 / M22: buy vs sell ---


def test_pure_buy():
    assert shares_for_variance(-5, 100, 100_000) == pytest.approx(-50)


def test_pure_sell():
    assert shares_for_variance(5, 100, 100_000) == pytest.approx(50)


def test_mixed_book_signs():
    positions = [
        SecurityPosition("U", 40, 30, -10, 25),
        SecurityPosition("O", 60, 70, 10, 40),
    ]
    trades = rebalance_portfolio(positions, 80_000)
    assert trades[0].shares < 0 and trades[0].action == "BUY"
    assert trades[1].shares > 0 and trades[1].action == "SELL"


# --- M30–M33: odd prices / edges ---


def test_odd_orcl_price():
    assert shares_for_variance(10, 220, 100_000) == pytest.approx(500 / 11)


def test_odd_ibm_price():
    assert shares_for_variance(-10, 150, 100_000) == pytest.approx(-200 / 3)


def test_very_small_price():
    assert shares_for_variance(-1, 0.01, 100_000) == pytest.approx(-100_000)


def test_high_price():
    # (−1/100)*100000 / 5000 = −0.2 shares
    assert shares_for_variance(-1, 5000, 100_000) == pytest.approx(-0.2)


# --- M34: optional whole-share rounding ---


def test_nearest_rounding_sample():
    trades = {t.security: t for t in rebalance_portfolio(SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS, rounding="nearest")}
    assert trades["IBM"].shares == -67
    assert trades["ORCL"].shares == 45
    assert trades["MSFT"].shares == 0


# --- M40 / M41: totals ---


def test_different_total_assets_scales_linearly():
    assert shares_for_variance(-10, 150, 50_000) == pytest.approx(-5000 / 150)


def test_multi_security_net_zero_notional():
    positions = [
        SecurityPosition("A", 25, 15, -10, 10),
        SecurityPosition("B", 25, 35, 10, 20),
        SecurityPosition("C", 50, 50, 0, 5),
    ]
    trades = rebalance_portfolio(positions, 200_000)
    assert net_trade_notional(trades) == pytest.approx(0.0)


# --- M50–M54: validation ---


@pytest.mark.parametrize(
    "kwargs",
    [
        {"target_variance": 1, "unit_price": 0, "total_assets": 100},
        {"target_variance": 1, "unit_price": -5, "total_assets": 100},
    ],
)
def test_rejects_non_positive_unit_price(kwargs):
    with pytest.raises(ValueError, match="unit_price"):
        shares_for_variance(**kwargs)


def test_rejects_non_positive_total_assets():
    with pytest.raises(ValueError, match="total_assets"):
        shares_for_variance(1, 10, 0)


def test_rejects_empty_security_id():
    with pytest.raises(ValueError, match="security"):
        trade_for_position(SecurityPosition("  ", 10, 10, 0, 1), 1000)


def test_rejects_non_finite_variance():
    with pytest.raises(ValueError, match="finite"):
        shares_for_variance(math.nan, 10, 1000)


def test_empty_portfolio_returns_empty_list():
    assert rebalance_portfolio([], 100_000) == []
