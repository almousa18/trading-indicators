# ALMOUSA Trading Indicators

مستودع بحث وتطوير لمكوّنات مؤشرات TradingView Pine Script v6، مع تركيز على الذهب XAUUSD والتحقق من ثبات الإشارات قبل إدخالها في مؤشر ALMOUSA.

> الملفات داخل references/ هي مصادر مرجعية خارجية مع حفظ تراخيصها. وملفات modules/ هي مكونات مستقلة للاختبار، وليست جزءاً من المؤشر الرئيسي حتى اجتياز اختبارات TradingView وBar Replay.

## Reference sources

- ICT Sweep → MSS → FVG: references/pine/ICT_Sweep_MSS_FVG_Reference.pine
- Quantum Algo SMC: references/pine/QuantumAlgo_SMC_Reference.pine

## ALMOUSA documentation

- docs/UPSTREAM_AUDIT.md
- docs/ALMOUSA_INTEGRATION_SPEC.md
- docs/VALIDATION_CHECKLIST.md
- docs/ALMOUSA_v1_2_CODE_AUDIT.md
- docs/ORDER_FLOW_AND_MODULES.md

## Advanced modules

- pine/ALMOUSA_FOOTPRINT_ORDERFLOW.pine — requires TradingView Premium or Ultimate and footprint data.
- pine/ALMOUSA_VOLUME_PRESSURE_PROXY.pine — OHLCV estimate only; not true bid/ask delta.
- pine/ALMOUSA_ORDER_BLOCK_ENGINE.pine — M15 reference zones based on confirmed swing breaks.
- pine/ALMOUSA_SESSION_LIQUIDITY.pine — completed Asia/London/New York session highs/lows.
- research/almousa_research/ — footprint calculations from actual bid/ask rows, risk sizing, and conservative backtesting.
- research/tests/test_research.py — local unit tests.

Run the research tests from the repository root:

```bash
PYTHONPATH=research python -m unittest discover -s research/tests -v
```

These tools do not connect to MT5, place orders, or prove profitability. Confirm the exact broker XAUUSD tick size, tick value, lot step, commission and spread before using risk calculations.
