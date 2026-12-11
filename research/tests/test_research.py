import unittest

from almousa_research import (
    Bar, FootprintBar, FootprintRow, Signal,
    analyze_footprint, calculate_position_size, run_backtest,
)


class FootprintTests(unittest.TestCase):
    def setUp(self):
        self.bar = FootprintBar(rows=[
            FootprintRow(100, 101, bid_volume=10, ask_volume=30),
            FootprintRow(101, 102, bid_volume=8, ask_volume=40),
            FootprintRow(102, 103, bid_volume=20, ask_volume=10),
            FootprintRow(103, 104, bid_volume=35, ask_volume=5),
        ])

    def test_totals_delta_and_poc(self):
        result = analyze_footprint(self.bar, imbalance_ratio=3)
        self.assertEqual(result.bid_volume, 73)
        self.assertEqual(result.ask_volume, 85)
        self.assertEqual(result.delta, 12)
        self.assertEqual((result.poc_low, result.poc_high), (101, 102))

    def test_stacked_imbalance_and_value_area(self):
        result = analyze_footprint(self.bar, imbalance_ratio=3, value_area_fraction=0.7)
        self.assertIn(1, result.buy_imbalance_rows)
        self.assertGreaterEqual(result.max_stacked_buy, 1)
        self.assertLessEqual(result.val, result.poc_low)
        self.assertGreaterEqual(result.vah, result.poc_high)

    def test_rejects_overlapping_rows(self):
        bad = FootprintBar(rows=[FootprintRow(1, 3, 1, 1), FootprintRow(2, 4, 1, 1)])
        with self.assertRaises(ValueError):
            analyze_footprint(bad)

    def test_does_not_invent_absorption(self):
        result = analyze_footprint(self.bar)
        self.assertIsNone(result.absorption_candidate)


class RiskTests(unittest.TestCase):
    def test_rounds_down_to_lot_step(self):
        result = calculate_position_size(
            equity=1000, risk_percent=1, entry_price=2000, stop_price=1990,
            tick_size=0.1, tick_value_per_lot=1, lot_step=0.01,
            min_lot=0.01, max_lot=10,
        )
        self.assertEqual(result.lots, 0.1)
        self.assertLessEqual(result.estimated_risk, result.risk_budget)

    def test_does_not_round_up_below_minimum(self):
        result = calculate_position_size(
            equity=100, risk_percent=0.1, entry_price=2000, stop_price=1990,
            tick_size=0.1, tick_value_per_lot=10, lot_step=0.01,
            min_lot=0.01, max_lot=10,
        )
        self.assertEqual(result.lots, 0.0)


class BacktestTests(unittest.TestCase):
    def test_entry_is_next_bar_and_target_hit(self):
        bars = [
            Bar(100, 102, 99, 101),
            Bar(101, 106, 100, 105),
        ]
        trades = run_backtest(bars, [Signal(0, "long", 98, 104)], tick_size=0.1)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].entry_index, 1)
        self.assertEqual(trades[0].outcome, "target")

    def test_stop_wins_when_both_touched(self):
        bars = [Bar(100, 102, 99, 101), Bar(100, 105, 95, 102)]
        trades = run_backtest(bars, [Signal(0, "long", 97, 104)], tick_size=0.1)
        self.assertEqual(trades[0].outcome, "stop")

    def test_costs_reduce_long_pnl(self):
        bars = [Bar(100, 101, 99, 100), Bar(100, 106, 99, 105)]
        signal = [Signal(0, "long", 98, 104)]
        no_cost = run_backtest(bars, signal, tick_size=0.1)[0]
        with_cost = run_backtest(bars, signal, tick_size=0.1, spread_ticks=2, slippage_ticks=1)[0]
        self.assertLess(with_cost.pnl_price_units, no_cost.pnl_price_units)


if __name__ == "__main__":
    unittest.main()
