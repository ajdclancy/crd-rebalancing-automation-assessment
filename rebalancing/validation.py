"""Field-level / input validation.

These checks are **assumptions** about a testable API surface — the assessment
brief does not specify validation behaviour. Callers that want a permissive
calculator can use `rebalancing.calculation` directly.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from .models import SecurityPosition


class ValidationError(ValueError):
    """Raised when a single field or value fails input validation."""


def to_decimal(name: str, value: Any) -> Decimal:
    """Coerce ints/str/Decimal to Decimal; reject float NaN/inf and bad strings."""
    if isinstance(value, bool):
        raise ValidationError(f"{name} must be numeric, got bool")
    if isinstance(value, float):
        # Assumption: reject IEEE non-finites; prefer Decimal/str inputs for money.
        if value != value or value in (float("inf"), float("-inf")):
            raise ValidationError(f"{name} must be a finite number, got {value!r}")
        value = str(value)
    try:
        decimal_value = value if isinstance(value, Decimal) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValidationError(f"{name} must be a decimal-compatible number, got {value!r}") from exc
    if not decimal_value.is_finite():
        raise ValidationError(f"{name} must be a finite number, got {value!r}")
    return decimal_value


def require_positive(name: str, value: Decimal) -> Decimal:
    if value <= 0:
        raise ValidationError(f"{name} must be > 0, got {value}")
    return value

def validate_percentage(name: str, value: Any) -> Decimal:
    """Validate a percentage is between 0 and 100 inclusive."""
    percentage = to_decimal(name, value)

    if not Decimal("0") <= percentage <= Decimal("100"):
        raise ValidationError(
            f"{name} must be between 0 and 100, got {percentage}"
        )

    return percentage


def require_non_empty_security(security: str) -> str:
    if security is None or not str(security).strip():
        raise ValidationError("security id must be non-empty")
    return str(security).strip()


def validate_total_assets(total_assets: Any) -> Decimal:
    return require_positive("total_assets", to_decimal("total_assets", total_assets))


def validate_unit_price(unit_price: Any) -> Decimal:
    return require_positive("unit_price", to_decimal("unit_price", unit_price))


def validate_position_fields(position: SecurityPosition) -> SecurityPosition:
    """Validate identifiers and numeric finiteness/positivity on one position."""
    security = require_non_empty_security(position.security)
    target_pct = validate_percentage("target_pct", position.target_pct)
    current_pct = validate_percentage("current_pct", position.current_pct)
    target_variance = to_decimal("target_variance", position.target_variance)
    unit_price = validate_unit_price(position.unit_price)
    return SecurityPosition(
        security=security,
        target_pct=target_pct,
        current_pct=current_pct,
        target_variance=target_variance,
        unit_price=unit_price,
    )
