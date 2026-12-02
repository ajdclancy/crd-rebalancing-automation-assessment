"""Portfolio-level validation and orchestration tests."""

from __future__ import annotations

from decimal import Decimal

import pytest

from rebalancing.models import SecurityPosition
from rebalancing.portfolio import (
    PortfolioValidationError,
    executed_net_notional,
    planned_net_notional,
    rebalance_portfolio,
    validate_allocation_sums,
    validate_no_duplicate_securities,
    validate_variance_consistency,
    whole_share_cash_residual,
)
from rebalancing.sample import SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS


def _balanced_pair() -> list[SecurityPosition]:
    return [
        SecurityPosition("U", Decimal("40"), Decimal("30"), Decimal("-10"), Decimal("25")),
        SecurityPosition("O", Decimal("60"), Decimal("70"), Decimal("10"), Decimal("40")),
    ]


def test_m22_mixed_book_buy_and_sell_signs():
    """M22: underweight -> BUY (neg shares); overweight -> SELL (pos shares)."""
    trades = rebalance_portfolio(_balanced_pair(), Decimal("80000"))
    by_id = {t.security: t for t in trades}
    assert by_id["U"].action == "BUY"
    assert by_id["U"].shares < 0
    assert by_id["O"].action == "SELL"
    assert by_id["O"].shares > 0


def test_m10_all_zero_variance_means_hold_everywhere():
    """M10: every variance 0 -> all HOLD with shares 0."""
    positions = [
        SecurityPosition("X", Decimal("50"), Decimal("50"), Decimal("0"), Decimal("10")),
        SecurityPosition("Y", Decimal("50"), Decimal("50"), Decimal("0"), Decimal("20")),
    ]
    trades = rebalance_portfolio(positions, Decimal("100000"))
    assert [t.action for t in trades] == ["HOLD", "HOLD"]
    assert [t.shares for t in trades] == [Decimal("0"), Decimal("0")]


def test_m11_flat_security_in_mixed_book_stays_zero():
    """M11: flat row stays 0 while neighbors trade."""
    positions = [
        SecurityPosition("BUYME", Decimal("30"), Decimal("20"), Decimal("-10"), Decimal("100")),
        SecurityPosition("FLAT", Decimal("20"), Decimal("20"), Decimal("0"), Decimal("50")),
        SecurityPosition("SELLME", Decimal("50"), Decimal("60"), Decimal("10"), Decimal("100")),
    ]
    trades = {t.security: t for t in rebalance_portfolio(positions, Decimal("100000"))}
    assert trades["FLAT"].shares == Decimal("0")
    assert trades["FLAT"].action == "HOLD"
    assert trades["BUYME"].action == "BUY"
    assert trades["SELLME"].action == "SELL"


def test_m41_multi_security_planned_notional_nets_to_zero():
    """M41: balanced variance book -> sum(dollar_delta) == 0 under fractional mode."""
    positions = [
        SecurityPosition("A", Decimal("25"), Decimal("15"), Decimal("-10"), Decimal("10")),
        SecurityPosition("B", Decimal("25"), Decimal("35"), Decimal("10"), Decimal("20")),
        SecurityPosition("C", Decimal("50"), Decimal("50"), Decimal("0"), Decimal("5")),
    ]
    trades = rebalance_portfolio(positions, Decimal("200000"))
    assert planned_net_notional(trades) == Decimal("0")
    assert executed_net_notional(trades) == Decimal("0")


def test_m34_whole_share_cash_residual_is_negative_one_hundred_fifty():
    """M34: nearest rounding on sample -> residual signed notional -150 (not -550).

    IBM: -67 * 150 = -10050
    ORCL: 45 * 220 = 9900
    Net executed notional = -150 ($150 cash shortfall).
    """
    trades = rebalance_portfolio(
        SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS, rounding="nearest"
    )
    by_id = {t.security: t for t in trades}
    assert by_id["IBM"].shares == Decimal("-67")
    assert by_id["ORCL"].shares == Decimal("45")
    assert by_id["MSFT"].shares == Decimal("0")

    residual = whole_share_cash_residual(trades)
    assert residual == Decimal("-150"), (
        f"expected cash residual -150 from executed notionals, got {residual}"
    )
    assert by_id["IBM"].executed_notional == Decimal("-10050")
    assert by_id["ORCL"].executed_notional == Decimal("9900")


def test_duplicate_securities_rejected():
    """Assumption: duplicate security ids are invalid at portfolio level."""
    positions = [
        SecurityPosition("IBM", Decimal("50"), Decimal("40"), Decimal("-10"), Decimal("10")),
        SecurityPosition("ibm", Decimal("50"), Decimal("60"), Decimal("10"), Decimal("10")),
    ]
    with pytest.raises(PortfolioValidationError, match="duplicate security"):
        validate_no_duplicate_securities(
            [p for p in positions]  # raw; function uses strip/upper
        )
    with pytest.raises(PortfolioValidationError, match="duplicate security"):
        rebalance_portfolio(positions, Decimal("100000"))


def test_inconsistent_variance_rejected():
    """Assumption: target_variance must equal current_pct - target_pct."""
    positions = [
        SecurityPosition("A", Decimal("50"), Decimal("40"), Decimal("-5"), Decimal("10")),  # should be -10
        SecurityPosition("B", Decimal("50"), Decimal("60"), Decimal("10"), Decimal("10")),
    ]
    with pytest.raises(PortfolioValidationError, match="inconsistent target_variance"):
        validate_variance_consistency(positions)
    with pytest.raises(PortfolioValidationError, match="inconsistent target_variance"):
        rebalance_portfolio(positions, Decimal("100000"))


def test_allocation_sum_not_100_rejected():
    """Assumption: target% and current% must each sum to 100."""
    positions = [
        SecurityPosition("A", Decimal("40"), Decimal("40"), Decimal("0"), Decimal("10")),
        SecurityPosition("B", Decimal("40"), Decimal("40"), Decimal("0"), Decimal("10")),
    ]
    with pytest.raises(PortfolioValidationError, match="target_pct allocations"):
        validate_allocation_sums(positions)
    with pytest.raises(PortfolioValidationError, match="target_pct allocations"):
        rebalance_portfolio(positions, Decimal("100000"))


def test_current_allocation_sum_not_100_rejected():
    """Assumption: current% sum mismatch is rejected even if targets sum to 100."""
    positions = [
        SecurityPosition("A", Decimal("50"), Decimal("40"), Decimal("-10"), Decimal("10")),
        SecurityPosition("B", Decimal("50"), Decimal("40"), Decimal("-10"), Decimal("10")),
    ]
    with pytest.raises(PortfolioValidationError, match="current_pct allocations"):
        validate_allocation_sums(positions)


def test_validation_can_be_relaxed_for_partial_books():
    """Boundary: callers may disable portfolio checks while keeping field checks."""
    positions = [
        SecurityPosition("ONLY", Decimal("10"), Decimal("5"), Decimal("-5"), Decimal("100")),
    ]
    trades = rebalance_portfolio(
        positions,
        Decimal("100000"),
        check_allocation_sums=False,
        check_variance_consistency=True,
    )
    assert len(trades) == 1
    assert trades[0].shares == Decimal("-50")
