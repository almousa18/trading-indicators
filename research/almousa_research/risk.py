"""Position sizing from stop distance and broker contract specifications."""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class PositionSize:
    risk_budget: float
    risk_per_lot: float
    raw_lots: float
    lots: float
    estimated_risk: float


def calculate_position_size(
    *,
    equity: float,
    risk_percent: float,
    entry_price: float,
    stop_price: float,
    tick_size: float,
    tick_value_per_lot: float,
    lot_step: float,
    min_lot: float,
    max_lot: float,
    spread_ticks: float = 0.0,
    slippage_ticks: float = 0.0,
    round_turn_commission_per_lot: float = 0.0,
) -> PositionSize:
    """Calculate a rounded-down lot size.

    tick_value_per_lot must be the account-currency value of one tick for one
    full lot, taken from the exact broker symbol specification (not guessed).
    Spread is charged once and slippage on entry and exit. The function does
    not submit orders or account for gaps or variable spread spikes.
    """
    numeric = (equity, risk_percent, entry_price, stop_price, tick_size,
               tick_value_per_lot, lot_step, min_lot, max_lot,
               spread_ticks, slippage_ticks, round_turn_commission_per_lot)
    if any(not math.isfinite(x) for x in numeric):
        raise ValueError("all inputs must be finite numbers")
    if equity <= 0 or not 0 < risk_percent <= 100:
        raise ValueError("equity must be positive and risk_percent in (0, 100]")
    if tick_size <= 0 or tick_value_per_lot <= 0 or lot_step <= 0:
        raise ValueError("tick_size, tick_value_per_lot and lot_step must be positive")
    if min_lot <= 0 or max_lot < min_lot:
        raise ValueError("invalid lot limits")
    if spread_ticks < 0 or slippage_ticks < 0 or round_turn_commission_per_lot < 0:
        raise ValueError("spread, slippage and commission cannot be negative")

    stop_ticks = abs(entry_price - stop_price) / tick_size
    if stop_ticks <= 0:
        raise ValueError("entry and stop must differ")

    risk_budget = equity * risk_percent / 100.0
    risk_per_lot = (stop_ticks + spread_ticks + 2.0 * slippage_ticks) * tick_value_per_lot + round_turn_commission_per_lot
    raw_lots = risk_budget / risk_per_lot
    capped = min(raw_lots, max_lot)
    lots = math.floor((capped + 1e-12) / lot_step) * lot_step
    lots = round(lots, 8)
    if lots < min_lot:
        lots = 0.0  # Do not silently round up and exceed the user's risk budget.
    return PositionSize(
        risk_budget=risk_budget,
        risk_per_lot=risk_per_lot,
        raw_lots=raw_lots,
        lots=lots,
        estimated_risk=lots * risk_per_lot,
    )
