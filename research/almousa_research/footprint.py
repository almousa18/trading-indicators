"""Footprint statistics from actual bid/ask volume-at-price rows.

The module deliberately refuses OHLCV-only input. Supply rows that contain
separate bid_volume and ask_volume values from a genuine footprint export.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class FootprintRow:
    price_low: float
    price_high: float
    bid_volume: float
    ask_volume: float

    @property
    def total_volume(self) -> float:
        return self.bid_volume + self.ask_volume

    @property
    def delta(self) -> float:
        return self.ask_volume - self.bid_volume


@dataclass(frozen=True)
class FootprintBar:
    rows: Sequence[FootprintRow]


@dataclass(frozen=True)
class FootprintMetrics:
    total_volume: float
    bid_volume: float
    ask_volume: float
    delta: float
    delta_pct: float
    poc_low: float
    poc_high: float
    vah: float
    val: float
    buy_imbalance_rows: tuple[int, ...]
    sell_imbalance_rows: tuple[int, ...]
    max_stacked_buy: int
    max_stacked_sell: int
    absorption_candidate: str | None


def _validate_rows(rows: Sequence[FootprintRow]) -> list[FootprintRow]:
    if not rows:
        raise ValueError("footprint must contain at least one price row")
    ordered = sorted(rows, key=lambda r: (r.price_low, r.price_high))
    for row in ordered:
        values = (row.price_low, row.price_high, row.bid_volume, row.ask_volume)
        if any(v < 0 for v in values):
            raise ValueError("prices and volumes must be non-negative")
        if row.price_high <= row.price_low:
            raise ValueError("each row must have price_high > price_low")
    for left, right in zip(ordered, ordered[1:]):
        if right.price_low < left.price_high:
            raise ValueError("footprint rows must not overlap")
    if sum(r.total_volume for r in ordered) <= 0:
        raise ValueError("footprint total volume must be positive")
    return ordered


def _max_streak(indices: Sequence[int]) -> int:
    index_set = set(indices)
    best = current = 0
    for i in range(max(index_set, default=-1) + 1):
        current = current + 1 if i in index_set else 0
        best = max(best, current)
    return best


def analyze_footprint(
    bar: FootprintBar,
    *,
    imbalance_ratio: float = 3.0,
    value_area_fraction: float = 0.70,
) -> FootprintMetrics:
    """Analyze actual bid/ask rows sorted by price.

    A buy imbalance compares ask volume at row i with bid volume one row below.
    A sell imbalance compares bid volume at row i with ask volume one row above.
    Value area expands contiguously from the POC, selecting the larger adjacent
    row at each step. Exact bid/ask rows are required; this does not infer them.
    """
    if imbalance_ratio <= 1:
        raise ValueError("imbalance_ratio must be > 1")
    if not 0 < value_area_fraction <= 1:
        raise ValueError("value_area_fraction must be in (0, 1]")
    rows = _validate_rows(bar.rows)
    bid = sum(r.bid_volume for r in rows)
    ask = sum(r.ask_volume for r in rows)
    total = bid + ask
    delta = ask - bid
    poc_index = max(range(len(rows)), key=lambda i: (rows[i].total_volume, -i))

    target = total * value_area_fraction
    lo = hi = poc_index
    covered = rows[poc_index].total_volume
    while covered < target and (lo > 0 or hi < len(rows) - 1):
        below = rows[lo - 1].total_volume if lo > 0 else -1.0
        above = rows[hi + 1].total_volume if hi < len(rows) - 1 else -1.0
        if above > below:
            hi += 1
            covered += rows[hi].total_volume
        else:
            lo -= 1
            covered += rows[lo].total_volume

    buy_imbalance: list[int] = []
    sell_imbalance: list[int] = []
    for i, row in enumerate(rows):
        if i > 0:
            below_bid = rows[i - 1].bid_volume
            if below_bid == 0 and row.ask_volume > 0:
                buy_imbalance.append(i)
            elif below_bid > 0 and row.ask_volume >= below_bid * imbalance_ratio:
                buy_imbalance.append(i)
        if i < len(rows) - 1:
            above_ask = rows[i + 1].ask_volume
            if above_ask == 0 and row.bid_volume > 0:
                sell_imbalance.append(i)
            elif above_ask > 0 and row.bid_volume >= above_ask * imbalance_ratio:
                sell_imbalance.append(i)

    delta_fraction = delta / total
    # Absorption cannot be inferred reliably from footprint rows alone without
    # the candle's OHLC location and a separate definition of traded aggression.
    absorption = None

    return FootprintMetrics(
        total_volume=total,
        bid_volume=bid,
        ask_volume=ask,
        delta=delta,
        delta_pct=100.0 * delta_fraction,
        poc_low=rows[poc_index].price_low,
        poc_high=rows[poc_index].price_high,
        vah=rows[hi].price_high,
        val=rows[lo].price_low,
        buy_imbalance_rows=tuple(buy_imbalance),
        sell_imbalance_rows=tuple(sell_imbalance),
        max_stacked_buy=_max_streak(buy_imbalance),
        max_stacked_sell=_max_streak(sell_imbalance),
        absorption_candidate=absorption,
    )
