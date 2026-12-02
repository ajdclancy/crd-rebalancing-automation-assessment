"""Portfolio orchestration and portfolio-level validation.

Layers:
  validation.py  -> per-field checks
  calculation.py -> Decimal share math
  portfolio.py   -> cross-row rules + trade list assembly

Portfolio rules below are **assumptions** (brief only requires correct share
counts per security for a given table).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable, Sequence

from fractions import Fraction

from .calculation import compute_trade_quantities
from .models import Action, RoundingMode, SecurityPosition, TradeInstruction
from .validation import ValidationError, validate_position_fields, validate_total_assets


class PortfolioValidationError(ValidationError):
    """Raised when cross-security / book-level checks fail."""


def action_for_shares(shares: Decimal) -> Action:
    if shares < 0:
        return "BUY"
    if shares > 0:
        return "SELL"
    return "HOLD"


def validate_no_duplicate_securities(positions: Sequence[SecurityPosition]) -> None:
    seen: set[str] = set()
    for position in positions:
        key = position.security.strip().upper()
        if key in seen:
            raise PortfolioValidationError(
                f"duplicate security id not allowed: {position.security!r}"
            )
        seen.add(key)


def validate_variance_consistency(
    positions: Sequence[SecurityPosition],
    *,
    tolerance: Decimal = Decimal("0"),
) -> None:
    """Assumption: target_variance must equal current_pct - target_pct."""
    for position in positions:
        expected = position.current_pct - position.target_pct
        if abs(position.target_variance - expected) > tolerance:
            raise PortfolioValidationError(
                "inconsistent target_variance for "
                f"{position.security}: given {position.target_variance}, "
                f"expected current_pct - target_pct = {expected}"
            )


def validate_allocation_sums(
    positions: Sequence[SecurityPosition],
    *,
    expected_total: Decimal = Decimal("100"),
    tolerance: Decimal = Decimal("0"),
) -> None:
    """Assumption: target% and current% each sum to 100 (fully invested book)."""
    if not positions:
        return
    target_sum = sum((p.target_pct for p in positions), Decimal("0"))
    current_sum = sum((p.current_pct for p in positions), Decimal("0"))
    if abs(target_sum - expected_total) > tolerance:
        raise PortfolioValidationError(
            f"target_pct allocations must sum to {expected_total}, got {target_sum}"
        )
    if abs(current_sum - expected_total) > tolerance:
        raise PortfolioValidationError(
            f"current_pct allocations must sum to {expected_total}, got {current_sum}"
        )


def validate_portfolio(
    positions: Sequence[SecurityPosition],
    *,
    check_variance_consistency: bool = True,
    check_allocation_sums: bool = True,
    allocation_tolerance: Decimal = Decimal("0"),
    variance_tolerance: Decimal = Decimal("0"),
) -> list[SecurityPosition]:
    """Run field + portfolio checks; return normalized positions."""
    normalized = [validate_position_fields(p) for p in positions]
    validate_no_duplicate_securities(normalized)
    if check_variance_consistency:
        validate_variance_consistency(normalized, tolerance=variance_tolerance)
    if check_allocation_sums:
        validate_allocation_sums(normalized, tolerance=allocation_tolerance)
    return normalized


def trade_for_position(
    position: SecurityPosition,
    total_assets: Decimal,
    *,
    rounding: RoundingMode = "none",
) -> TradeInstruction:
    """Build one trade from an already-validated position."""
    delta, exact_frac, result_frac, shares = compute_trade_quantities(
        position.target_variance,
        position.unit_price,
        total_assets,
        rounding=rounding,
    )
    return TradeInstruction(
        security=position.security,
        dollar_delta=delta,
        shares=shares,
        shares_fraction=result_frac,
        unit_price=position.unit_price,
        action=action_for_shares(shares),
        shares_exact_fraction=exact_frac,
    )


def rebalance_portfolio(
    positions: Sequence[SecurityPosition] | Iterable[SecurityPosition],
    total_assets: Decimal | int | str,
    *,
    rounding: RoundingMode = "none",
    validate: bool = True,
    check_variance_consistency: bool = True,
    check_allocation_sums: bool = True,
) -> list[TradeInstruction]:
    """Compute buy/sell share instructions for every security.

    Assumption: empty portfolio yields an empty trade list (not an error).
    """
    assets = validate_total_assets(total_assets)
    position_list = list(positions)
    if validate:
        position_list = validate_portfolio(
            position_list,
            check_variance_consistency=check_variance_consistency,
            check_allocation_sums=check_allocation_sums,
        )
    else:
        position_list = [validate_position_fields(p) for p in position_list]

    return [trade_for_position(p, assets, rounding=rounding) for p in position_list]


def planned_net_notional(trades: Sequence[TradeInstruction]) -> Decimal:
    """Sum of formula dollar_delta values (pre-lot-rounding cash plan)."""
    return sum((t.dollar_delta for t in trades), Decimal("0"))


def executed_net_notional(trades: Sequence[TradeInstruction]) -> Decimal:
    """Sum of exact (shares_fraction * unit_price), signed; buys negative."""
    total = sum(
        (t.shares_fraction * Fraction(t.unit_price) for t in trades),
        Fraction(0),
    )
    return Decimal(total.numerator) / Decimal(total.denominator)


def whole_share_cash_residual(trades: Sequence[TradeInstruction]) -> Decimal:
    """Cash residual after whole-share rounding vs a cash-flat plan.

    Defined as executed_net_notional (signed). For the sample with nearest
    rounding: IBM -67 * 150 + ORCL 45 * 220 = -10050 + 9900 = **-150**.
    Negative => net cash outflow / shortfall of abs(residual).
    """
    return executed_net_notional(trades)
