"""Canonical sample account ABC from the assessment brief."""

from __future__ import annotations

from decimal import Decimal

from .models import SecurityPosition

SAMPLE_TOTAL_ASSETS = Decimal("100000")

SAMPLE_POSITIONS: tuple[SecurityPosition, ...] = (
    SecurityPosition(
        security="IBM",
        target_pct=Decimal("20"),
        current_pct=Decimal("10"),
        target_variance=Decimal("-10"),
        unit_price=Decimal("150"),
    ),
    SecurityPosition(
        security="MSFT",
        target_pct=Decimal("20"),
        current_pct=Decimal("20"),
        target_variance=Decimal("0"),
        unit_price=Decimal("90"),
    ),
    SecurityPosition(
        security="ORCL",
        target_pct=Decimal("20"),
        current_pct=Decimal("30"),
        target_variance=Decimal("10"),
        unit_price=Decimal("220"),
    ),
    SecurityPosition(
        security="AAPL",
        target_pct=Decimal("20"),
        current_pct=Decimal("20"),
        target_variance=Decimal("0"),
        unit_price=Decimal("450"),
    ),
    SecurityPosition(
        security="HD",
        target_pct=Decimal("20"),
        current_pct=Decimal("20"),
        target_variance=Decimal("0"),
        unit_price=Decimal("70"),
    ),
)
