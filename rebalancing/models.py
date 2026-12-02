"""Domain models for the rebalancing AUT.

Assessment-supplied concepts: security, target%, current%, target variance,
unit price, and shares to buy/sell.

Assumption: monetary fields use Decimal; share quantities that may recur
(e.g. 66.6…, 45.45…) are retained exactly as fractions.Fraction, with a
Decimal rendering for display/comparisons that prefer decimal notation.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Literal


Action = Literal["BUY", "SELL", "HOLD"]
RoundingMode = Literal["none", "nearest"]


@dataclass(frozen=True)
class SecurityPosition:
    """One row of the assessment holdings table."""

    security: str
    target_pct: Decimal
    current_pct: Decimal
    target_variance: Decimal
    unit_price: Decimal


@dataclass(frozen=True)
class TradeInstruction:
    """Per-security output: signed shares and derived buy/sell/hold action."""

    security: str
    dollar_delta: Decimal
    shares: Decimal
    shares_fraction: Fraction
    unit_price: Decimal
    action: Action
    shares_exact_fraction: Fraction

    @property
    def shares_to_buy(self) -> Decimal:
        return abs(self.shares) if self.action == "BUY" else Decimal("0")

    @property
    def shares_to_sell(self) -> Decimal:
        return abs(self.shares) if self.action == "SELL" else Decimal("0")

    @property
    def shares_to_buy_fraction(self) -> Fraction:
        return abs(self.shares_fraction) if self.action == "BUY" else Fraction(0)

    @property
    def shares_to_sell_fraction(self) -> Fraction:
        return abs(self.shares_fraction) if self.action == "SELL" else Fraction(0)

    @property
    def executed_notional(self) -> Decimal:
        """Signed cash impact using exact fraction * price (buy < 0)."""
        notional = self.shares_fraction * Fraction(self.unit_price)
        return Decimal(notional.numerator) / Decimal(notional.denominator)
