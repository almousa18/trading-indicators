# ALMOUSA Research Toolkit

Python 3 standard-library toolkit for validation and analysis. It is not a broker connector or an automated order execution system.

## Run tests

From this directory:

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
```

## Modules

- almousa_research.footprint: calculates delta, POC, contiguous value area, and adjacent-row buy/sell imbalance from real bid/ask volume-at-price rows. It intentionally rejects OHLCV-only inputs and does not invent absorption signals without the required price context.
- almousa_research.risk: position sizing using the exact broker tick value, tick size, lot step, commissions, spread and slippage assumptions supplied by the user.
- almousa_research.backtest: one-position-at-a-time OHLC backtest. A signal enters at the next bar open; when stop and target both fall within a bar, stop is assumed first.

The backtest commission parameter is per trade in price units for a one-unit position; scale it to match the modeled position. No default XAUUSD contract size or tick value is hard-coded. Read these from the user's exact broker symbol specification before using the risk calculator.
