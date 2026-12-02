"""Input / field-level validation tests (manual IDs M50–M54)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from rebalancing.models import SecurityPosition
from rebalancing.portfolio import rebalance_portfolio
from rebalancing.validation import (
    ValidationError,
    to_decimal,
    validate_position_fields,
    validate_total_assets,
    validate_unit_price,
)


def test_m50_zero_unit_price_rejected():
    """M50: unit_price 0 must raise ValidationError mentioning unit_price."""
    with pytest.raises(ValidationError, match="unit_price"):
        validate_unit_price(0)


def test_m50_negative_unit_price_rejected():
    """M50: negative unit_price must raise ValidationError."""
    with pytest.raises(ValidationError, match="unit_price"):
        validate_unit_price(Decimal("-5"))


def test_m51_zero_total_assets_rejected():
    """M51: total_assets 0 must raise ValidationError mentioning total_assets."""
    with pytest.raises(ValidationError, match="total_assets"):
        validate_total_assets(0)


def test_m51_negative_total_assets_rejected():
    """M51: negative total_assets must raise ValidationError."""
    with pytest.raises(ValidationError, match="total_assets"):
        validate_total_assets("-1")


def test_m52_empty_security_id_rejected():
    """M52: blank security id must raise ValidationError."""
    position = SecurityPosition("  ", Decimal("10"), Decimal("10"), Decimal("0"), Decimal("1"))
    with pytest.raises(ValidationError, match="security"):
        validate_position_fields(position)


def test_m53_non_finite_float_variance_rejected():
    """M53: NaN / Inf inputs must raise ValidationError (finite required)."""
    with pytest.raises(ValidationError, match="finite"):
        to_decimal("target_variance", float("nan"))
    with pytest.raises(ValidationError, match="finite"):
        to_decimal("target_variance", float("inf"))


def test_m54_empty_portfolio_returns_empty_trade_list():
    """M54 assumption: empty portfolio -> [] (not an error)."""
    result = rebalance_portfolio([], Decimal("100000"))
    assert result == [], f"expected empty list, got {result!r}"


def test_bool_rejected_as_numeric():
    """Boundary: bool must not silently coerce via int subclassing."""
    with pytest.raises(ValidationError, match="bool"):
        to_decimal("target_pct", True)


def test_trade_for_position_still_requires_valid_price_via_portfolio_path():
    """Invalid price on a position fails before shares are computed."""
    bad = SecurityPosition("IBM", Decimal("20"), Decimal("10"), Decimal("-10"), Decimal("0"))
    with pytest.raises(ValidationError, match="unit_price"):
        rebalance_portfolio([bad], Decimal("100000"), check_allocation_sums=False)

@pytest.mark.parametrize("percentage", [
    Decimal("0"),
    Decimal("50"),
    Decimal("100"),
])
def test_valid_allocation_percentages_accepted(percentage):
    """Allocation percentages between 0 and 100 inclusive are accepted."""
    position = SecurityPosition(
        "IBM",
        percentage,
        percentage,
        Decimal("0"),
        Decimal("150"),
    )

    result = validate_position_fields(position)

    assert result.target_pct == percentage
    assert result.current_pct == percentage


@pytest.mark.parametrize("percentage", [
    Decimal("-1"),
    Decimal("101"),
])
def test_out_of_range_allocation_percentages_rejected(percentage):
    """Allocation percentages outside 0–100 raise ValidationError."""
    position = SecurityPosition(
        "IBM",
        percentage,
        Decimal("50"),
        Decimal("0"),
        Decimal("150"),
    )

    with pytest.raises(ValidationError, match="between 0 and 100"):
        validate_position_fields(position)


@pytest.mark.parametrize("percentage", [
    Decimal("-1"),
    Decimal("101"),
])
def test_out_of_range_current_percentages_rejected(percentage):
    """Invalid current allocation percentages raise ValidationError."""
    position = SecurityPosition(
        "IBM",
        Decimal("50"),
        percentage,
        Decimal("0"),
        Decimal("150"),
    )

    with pytest.raises(ValidationError, match="between 0 and 100"):
        validate_position_fields(position)