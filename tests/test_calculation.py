"""Unit tests for pure Decimal/Fraction calculation (manual IDs M20–M34, M40)."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

import pytest

from rebalancing.calculation import (
    apply_rounding,
    dollar_delta,
    fraction_to_decimal,
    round_shares_half_away_from_zero,
    shares_fraction,
    shares_signed,
)


def test_m20_pure_buy_expected_negative_fifty_shares():
    """M20: variance -5, price 100, assets 100k -> buy 50 shares (signed -50)."""
    expected = Fraction(-50)
    actual = shares_fraction(Decimal("-5"), Decimal("100"), Decimal("100000"))
    assert actual == expected, f"expected {expected} buy shares, got {actual}"
    assert shares_signed(Decimal("-5"), Decimal("100"), Decimal("100000")) == Decimal("-50")


def test_m21_pure_sell_expected_positive_fifty_shares():
    """M21: variance +5, price 100, assets 100k -> sell 50 shares (signed +50)."""
    expected = Fraction(50)
    actual = shares_fraction(Decimal("5"), Decimal("100"), Decimal("100000"))
    assert actual == expected, f"expected {expected} sell shares, got {actual}"
    assert shares_signed(Decimal("5"), Decimal("100"), Decimal("100000")) == Decimal("50")


def test_m30_orcl_recurring_decimal_exact_quotient():
    """M30: 10000/220 is recurring 45.45… — exact Fraction 500/11, Decimal rendering repeats."""
    actual_frac = shares_fraction(Decimal("10"), Decimal("220"), Decimal("100000"))
    assert actual_frac == Fraction(500, 11)
    assert actual_frac == Fraction(10000, 220)
    # Exact cash identity via rational arithmetic
    assert actual_frac * Fraction(220) == Fraction(10000)
    rendered = shares_signed(Decimal("10"), Decimal("220"), Decimal("100000"))
    assert rendered == fraction_to_decimal(Fraction(500, 11))
    assert rendered != Decimal("45.45")
    assert "45454545" in str(rendered)


def test_m31_ibm_recurring_decimal_exact_quotient():
    """M31: -10000/150 is recurring -66.6… — exact Fraction -200/3, Decimal rendering repeats."""
    actual_frac = shares_fraction(Decimal("-10"), Decimal("150"), Decimal("100000"))
    assert actual_frac == Fraction(-200, 3)
    assert actual_frac == Fraction(-10000, 150)
    assert actual_frac * Fraction(150) == Fraction(-10000)
    rendered = shares_signed(Decimal("-10"), Decimal("150"), Decimal("100000"))
    assert rendered == fraction_to_decimal(Fraction(-200, 3))
    assert rendered != Decimal("-66.67")
    assert "66666666" in str(rendered)


def test_m32_very_small_price_buys_one_hundred_thousand_shares():
    """M32: variance -1, price 0.01, assets 100k -> signed shares -100000."""
    expected = Fraction(-100000)
    actual = shares_fraction(Decimal("-1"), Decimal("0.01"), Decimal("100000"))
    assert actual == expected
    assert shares_signed(Decimal("-1"), Decimal("0.01"), Decimal("100000")) == Decimal("-100000")


def test_m33_high_price_buys_point_two_shares():
    """M33: variance -1, price 5000, assets 100k -> signed shares -1/5."""
    assert shares_fraction(Decimal("-1"), Decimal("5000"), Decimal("100000")) == Fraction(-1, 5)
    assert shares_signed(Decimal("-1"), Decimal("5000"), Decimal("100000")) == Decimal("-0.2")


def test_m40_total_assets_scales_linearly():
    """M40: half the assets => half the dollar delta; shares price back to that delta."""
    assert dollar_delta(Decimal("-10"), Decimal("50000")) == Decimal("-5000")
    half = shares_fraction(Decimal("-10"), Decimal("150"), Decimal("50000"))
    assert half * Fraction(150) == Fraction(-5000)
    assert dollar_delta(Decimal("-10"), Decimal("100000")) == Decimal("-10000")
    assert dollar_delta(Decimal("-10"), Decimal("100000")) / Decimal("2") == Decimal("-5000")


def test_zero_variance_yields_zero_shares():
    """Boundary: variance 0 always yields exactly 0."""
    assert shares_fraction(Decimal("0"), Decimal("99.99"), Decimal("100000")) == Fraction(0)
    assert shares_signed(Decimal("0"), Decimal("99.99"), Decimal("100000")) == Decimal("0")


def test_m34_half_away_rounding_on_recurring_quantities():
    """M34 helpers: -66.6… -> -67; 45.45… -> 45."""
    ibm = shares_signed(Decimal("-10"), Decimal("150"), Decimal("100000"))
    orcl = shares_signed(Decimal("10"), Decimal("220"), Decimal("100000"))
    assert round_shares_half_away_from_zero(ibm) == Decimal("-67")
    assert round_shares_half_away_from_zero(orcl) == Decimal("45")
    assert apply_rounding(ibm, "nearest") == Decimal("-67")
    assert apply_rounding(orcl, "none") == orcl


@pytest.mark.parametrize(
    "value,expected",
    [
        (Decimal("1.5"), Decimal("2")),
        (Decimal("-1.5"), Decimal("-2")),
        (Decimal("1.4"), Decimal("1")),
        (Decimal("-1.4"), Decimal("-1")),
        (Decimal("0"), Decimal("0")),
    ],
)
def test_half_away_from_zero_boundaries(value: Decimal, expected: Decimal):
    """Boundary: .5 magnitudes round away from zero on both signs."""
    assert round_shares_half_away_from_zero(value) == expected
