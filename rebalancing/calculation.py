"""Pure share/dollar calculation (no portfolio rules).

Assessment-supplied formula:
    dollar_delta = (target_variance / 100) * total_assets
    shares_signed = dollar_delta / unit_price

Assumptions:
  - Monetary amounts use decimal.Decimal.
  - Share quantities use fractions.Fraction so recurring values such as
    10000/150 (= 200/3 = 66.6…) and 10000/220 (= 500/11 = 45.45…) stay exact.
  - Decimal renderings of shares are derived from those fractions at a pinned
    working precision for display / whole-share rounding.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction
from typing import Tuple

from .models import RoundingMode

# Working precision for Decimal renderings (assumption; not in the brief).
WORKING_PRECISION = 50

def dollar_delta(target_variance: Decimal, total_assets: Decimal) -> Decimal:
    """Signed dollar adjustment implied by target variance."""
    with localcontext() as ctx:
        ctx.prec = WORKING_PRECISION
        return (target_variance / Decimal("100")) * total_assets


def shares_fraction(
    target_variance: Decimal,
    unit_price: Decimal,
    total_assets: Decimal,
) -> Fraction:
    """Exact signed share quantity as a rational (handles recurring decimals)."""
    delta = dollar_delta(target_variance, total_assets)
    return Fraction(delta) / Fraction(unit_price)


def fraction_to_decimal(value: Fraction) -> Decimal:
    """Render a Fraction as Decimal at WORKING_PRECISION."""
    with localcontext() as ctx:
        ctx.prec = WORKING_PRECISION
        return Decimal(value.numerator) / Decimal(value.denominator)


def shares_signed(
    target_variance: Decimal,
    unit_price: Decimal,
    total_assets: Decimal,
) -> Decimal:
    """Decimal rendering of the exact signed share quantity (no lot rounding)."""
    return fraction_to_decimal(shares_fraction(target_variance, unit_price, total_assets))


def round_shares_half_away_from_zero(shares: Decimal) -> Decimal:
    """Assumption: whole-share mode rounds magnitude half-away-from-zero, then restores sign."""
    if shares == 0:
        return Decimal("0")
    sign = Decimal("1") if shares > 0 else Decimal("-1")
    return sign * abs(shares).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def apply_rounding(shares: Decimal, rounding: RoundingMode) -> Decimal:
    if rounding == "none":
        return shares
    if rounding == "nearest":
        return round_shares_half_away_from_zero(shares)
    raise ValueError(f"unsupported rounding mode: {rounding!r}")


def compute_trade_quantities(
    target_variance: Decimal,
    unit_price: Decimal,
    total_assets: Decimal,
    *,
    rounding: RoundingMode = "none",
) -> Tuple[Decimal, Fraction, Fraction, Decimal]:
    """Return (dollar_delta, exact_fraction, result_fraction, result_decimal_shares)."""
    delta = dollar_delta(target_variance, total_assets)
    exact = shares_fraction(target_variance, unit_price, total_assets)
    if rounding == "none":
        return delta, exact, exact, fraction_to_decimal(exact)
    if rounding == "nearest":
        rounded = round_shares_half_away_from_zero(fraction_to_decimal(exact))
        return delta, exact, Fraction(rounded), rounded
    raise ValueError(f"unsupported rounding mode: {rounding!r}")
