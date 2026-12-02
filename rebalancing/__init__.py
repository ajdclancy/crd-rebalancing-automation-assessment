"""CRD rebalancing application under test.

Public surface used by tests and callers.
"""

from .calculation import (
    apply_rounding,
    dollar_delta,
    fraction_to_decimal,
    round_shares_half_away_from_zero,
    shares_fraction,
    shares_signed,
)
from .models import RoundingMode, SecurityPosition, TradeInstruction
from .portfolio import (
    PortfolioValidationError,
    executed_net_notional,
    planned_net_notional,
    rebalance_portfolio,
    trade_for_position,
    validate_allocation_sums,
    validate_no_duplicate_securities,
    validate_portfolio,
    validate_variance_consistency,
    whole_share_cash_residual,
)
from .sample import SAMPLE_POSITIONS, SAMPLE_TOTAL_ASSETS
from .validation import ValidationError, validate_total_assets, validate_unit_price

__all__ = [
    "SAMPLE_POSITIONS",
    "SAMPLE_TOTAL_ASSETS",
    "PortfolioValidationError",
    "RoundingMode",
    "SecurityPosition",
    "TradeInstruction",
    "ValidationError",
    "apply_rounding",
    "dollar_delta",
    "executed_net_notional",
    "fraction_to_decimal",
    "planned_net_notional",
    "rebalance_portfolio",
    "round_shares_half_away_from_zero",
    "shares_fraction",
    "shares_signed",
    "trade_for_position",
    "validate_allocation_sums",
    "validate_no_duplicate_securities",
    "validate_portfolio",
    "validate_total_assets",
    "validate_unit_price",
    "validate_variance_consistency",
    "whole_share_cash_residual",
]
