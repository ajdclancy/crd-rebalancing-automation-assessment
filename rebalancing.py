"""Pure rebalancing helpers — application under test (AUT).

Formula (from CRD assessment brief):
    dollar_delta = (target_variance / 100) * total_assets
    shares_signed = dollar_delta / unit_price

Negative shares => buy; positive shares => sell; zero => hold.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Literal, Sequence


RoundingMode = Literal["none", "nearest"]


@dataclass(frozen=True)
class SecurityPosition:
    security: str
    target_pct: float
    current_pct: float
    target_variance: float
    unit_price: float


@dataclass(frozen=True)
class TradeInstruction:
    security: str
    dollar_delta: float
    shares: float
    action: Literal["BUY", "SELL", "HOLD"]

    @property
    def shares_to_buy(self) -> float:
        return abs(self.shares) if self.action == "BUY" else 0.0

    @property
    def shares_to_sell(self) -> float:
        return abs(self.shares) if self.action == "SELL" else 0.0


def _require_finite(name: str, value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")


def shares_for_variance(
    target_variance: float,
    unit_price: float,
    total_assets: float,
    *,
    rounding: RoundingMode = "none",
) -> float:
    """Return signed share count for one security."""
    _require_finite("target_variance", target_variance)
    _require_finite("unit_price", unit_price)
    _require_finite("total_assets", total_assets)

    if total_assets <= 0:
        raise ValueError("total_assets must be > 0")
    if unit_price <= 0:
        raise ValueError("unit_price must be > 0")

    dollar_delta = (target_variance / 100.0) * total_assets
    shares = dollar_delta / unit_price

    if rounding == "none":
        return shares
    if rounding == "nearest":
        # Round half away from zero on the signed quantity.
        if shares >= 0:
            return math.floor(shares + 0.5)
        return math.ceil(shares - 0.5)
    raise ValueError(f"unsupported rounding mode: {rounding!r}")


def trade_for_position(
    position: SecurityPosition,
    total_assets: float,
    *,
    rounding: RoundingMode = "none",
) -> TradeInstruction:
    if not position.security or not str(position.security).strip():
        raise ValueError("security id must be non-empty")

    _require_finite("target_pct", position.target_pct)
    _require_finite("current_pct", position.current_pct)

    shares = shares_for_variance(
        position.target_variance,
        position.unit_price,
        total_assets,
        rounding=rounding,
    )
    dollar_delta = (position.target_variance / 100.0) * total_assets

    if shares < 0:
        action: Literal["BUY", "SELL", "HOLD"] = "BUY"
    elif shares > 0:
        action = "SELL"
    else:
        action = "HOLD"

    return TradeInstruction(
        security=position.security,
        dollar_delta=dollar_delta,
        shares=shares,
        action=action,
    )


def rebalance_portfolio(
    positions: Sequence[SecurityPosition] | Iterable[SecurityPosition],
    total_assets: float,
    *,
    rounding: RoundingMode = "none",
) -> list[TradeInstruction]:
    """Compute buy/sell share instructions for every security."""
    return [
        trade_for_position(position, total_assets, rounding=rounding)
        for position in positions
    ]


def net_trade_notional(trades: Sequence[TradeInstruction]) -> float:
    """Sum of dollar_delta values (should be ~0 when buys fund sells)."""
    return sum(t.dollar_delta for t in trades)


# Canonical sample from the assessment brief.
SAMPLE_TOTAL_ASSETS = 100_000.0

SAMPLE_POSITIONS: tuple[SecurityPosition, ...] = (
    SecurityPosition("IBM", 20, 10, -10, 150),
    SecurityPosition("MSFT", 20, 20, 0, 90),
    SecurityPosition("ORCL", 20, 30, 10, 220),
    SecurityPosition("AAPL", 20, 20, 0, 450),
    SecurityPosition("HD", 20, 20, 0, 70),
)
