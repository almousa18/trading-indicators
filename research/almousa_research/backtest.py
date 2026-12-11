"""Conservative OHLC signal backtest with next-bar fills and trading costs."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

Side = Literal["long", "short"]


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float

    def __post_init__(self) -> None:
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("bar high is inconsistent")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("bar low is inconsistent")


@dataclass(frozen=True)
class Signal:
    bar_index: int
    side: Side
    stop: float
    target: float


@dataclass(frozen=True)
class TradeResult:
    signal_index: int
    entry_index: int
    exit_index: int
    side: Side
    entry: float
    exit: float
    stop: float
    target: float
    outcome: str
    pnl_price_units: float
    bars_held: int


def run_backtest(
    bars: Sequence[Bar],
    signals: Sequence[Signal],
    *,
    tick_size: float,
    spread_ticks: float = 0.0,
    slippage_ticks: float = 0.0,
    max_hold_bars: int = 100,
    commission_price_units_per_trade: float = 0.0,
) -> list[TradeResult]:
    """Backtest one trade at a time, entering on the bar after the signal.

    Stop is checked before target when both are touched in one OHLC bar. This
    deliberately pessimistic ordering avoids optimistic intrabar assumptions.
    Spread is charged as half-spread on entry and exit; slippage is adverse on
    both. An optional round-turn commission can be supplied in price units per
    one-unit position. Gaps through stops fill at the worse opening price. No pyramiding.
    """
    if (tick_size <= 0 or spread_ticks < 0 or slippage_ticks < 0
            or max_hold_bars < 1 or commission_price_units_per_trade < 0):
        raise ValueError("invalid execution-cost or holding parameters")
    indexed = sorted(signals, key=lambda s: s.bar_index)
    if any(s.bar_index < 0 or s.bar_index >= len(bars) - 1 for s in indexed):
        raise ValueError("every signal must have a following entry bar")
    if any(s.side not in ("long", "short") for s in indexed):
        raise ValueError("signal side must be long or short")

    spread = spread_ticks * tick_size
    slippage = slippage_ticks * tick_size
    results: list[TradeResult] = []
    next_available_signal_index = 0

    for signal in indexed:
        if signal.bar_index < next_available_signal_index:
            continue
        entry_index = signal.bar_index + 1
        entry_bar = bars[entry_index]
        direction = 1 if signal.side == "long" else -1
        entry = entry_bar.open + direction * (spread / 2.0 + slippage)
        if (signal.side == "long" and not signal.stop < entry < signal.target) or (
            signal.side == "short" and not signal.target < entry < signal.stop
        ):
            continue

        outcome = "time_exit"
        exit_index = min(len(bars) - 1, entry_index + max_hold_bars - 1)
        exit_raw = bars[exit_index].close
        for i in range(entry_index, exit_index + 1):
            bar = bars[i]
            if signal.side == "long":
                if bar.open <= signal.stop:
                    outcome, exit_index, exit_raw = "stop", i, bar.open
                    break
                if bar.open >= signal.target:
                    outcome, exit_index, exit_raw = "target", i, signal.target
                    break
                stop_hit = bar.low <= signal.stop
                target_hit = bar.high >= signal.target
                if stop_hit:  # conservative tie-break if both were touched
                    outcome, exit_index, exit_raw = "stop", i, signal.stop
                    break
                if target_hit:
                    outcome, exit_index, exit_raw = "target", i, signal.target
                    break
            else:
                if bar.open >= signal.stop:
                    outcome, exit_index, exit_raw = "stop", i, bar.open
                    break
                if bar.open <= signal.target:
                    outcome, exit_index, exit_raw = "target", i, signal.target
                    break
                stop_hit = bar.high >= signal.stop
                target_hit = bar.low <= signal.target
                if stop_hit:
                    outcome, exit_index, exit_raw = "stop", i, signal.stop
                    break
                if target_hit:
                    outcome, exit_index, exit_raw = "target", i, signal.target
                    break

        exit_price = exit_raw - direction * (spread / 2.0 + slippage)
        pnl = direction * (exit_price - entry) - commission_price_units_per_trade
        results.append(TradeResult(
            signal_index=signal.bar_index,
            entry_index=entry_index,
            exit_index=exit_index,
            side=signal.side,
            entry=entry,
            exit=exit_price,
            stop=signal.stop,
            target=signal.target,
            outcome=outcome,
            pnl_price_units=pnl,
            bars_held=exit_index - entry_index + 1,
        ))
        next_available_signal_index = exit_index + 1

    return results
