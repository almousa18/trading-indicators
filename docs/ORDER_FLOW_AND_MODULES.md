# ALMOUSA Advanced Modules — Design, Requirements and Integration Status

## Important Footprint entitlement and data qualification

TradingView added Pine Script v6 request.footprint() in January 2026. Official documentation states that volume footprints are available only on TradingView Premium and Ultimate plans; lower-tier accounts cannot run scripts using this function. The function returns per-bar buy/sell volume, delta, POC, VAH/VAL, row-level volumes and adjacent-row imbalances. A script may make only one footprint request.

The footprint result classifies lower-timeframe volume as buy or sell based on intrabar price action. It is useful order-flow information, but it is not a full exchange order book, queue-position feed, or proof of passive liquidity. For spot XAUUSD/CFD symbols, results are feed-specific and should not be treated as consolidated global gold volume.

## Pine modules

| File | Purpose | Data/plan requirement | Status |
|---|---|---|---|
| pine/ALMOUSA_FOOTPRINT_ORDERFLOW.pine | Buy/sell delta, POC, Value Area, stacked imbalances and absorption candidates | TradingView Premium/Ultimate and available footprint data | Standalone module; TradingView compile/data validation required |
| pine/ALMOUSA_VOLUME_PRESSURE_PROXY.pine | Low-tier fallback using candle close location and bar volume | OHLCV only | Proxy only; not real bid/ask delta |
| pine/ALMOUSA_ORDER_BLOCK_ENGINE.pine | Confirmed M15 swing break and last opposing candle zone; invalidation on close beyond far edge | M15 chart | Standalone reference engine; TradingView compile/visual validation required |
| pine/ALMOUSA_SESSION_LIQUIDITY.pine | Asia/London/New York completed-session highs/lows; levels freeze on first touch | Intraday chart; configurable session timezone | Standalone reference engine; validate broker clock and chart timeframe |

## Python research modules

- research/almousa_research/footprint.py: requires explicit bid and ask volume at each price row. Computes delta, POC, contiguous value area and adjacent-row imbalance. It does not estimate hidden order flow from OHLCV.
- research/almousa_research/risk.py: computes position volume from account equity, risk %, stop distance, broker tick value, lot step, spread, slippage and commissions. It returns zero lots when the minimum lot would exceed the risk budget. Never guess the MEX XAUUSD tick value or contract size.
- research/almousa_research/backtest.py: signal on closed bar, entry on next bar open, explicit spread/slippage and optional per-trade commission in price units, single position, stop-first tie-break when SL and TP both trade inside one OHLC bar.

## Absorption interpretation

Absorption is not a raw delta condition. It needs aggressive traded volume and evidence that price did not progress through the level. The Pine module marks possible absorption only when delta and candle-close location diverge; the signal is a candidate and must align with ALMOUSA M15 liquidity/structure. The Python footprint module deliberately returns no absorption verdict because its row-level schema does not contain enough candle context.

## Integration order

1. Validate footprint availability on the exact XAUUSD TradingView symbol/feed and test the Pine module.
2. Evaluate stacked imbalances only near an already confirmed M15 sweep/MSS/FVG setup; do not make them a standalone trade signal.
3. Review OB zones and session levels as location/context filters, not independent entries.
4. Validate the risk calculator against the broker's current symbol properties and a manual calculation.
5. Run the Python tests, then a historical out-of-sample test including realistic spread, slippage, commissions and conservative intrabar tie-breaks.
6. Only after these tests, port chosen features into ALMOUSA v1.3 in a separate version. The existing main indicator is not overwritten by these modules.

## Known limits

The local unit tests validate arithmetic and deterministic behavior, not market profitability, the quality of TradingView's data classification, Pine compiler compatibility, or MT5 execution. Pine files need a TradingView Editor test and Bar Replay before inclusion in the main ALMOUSA script.
