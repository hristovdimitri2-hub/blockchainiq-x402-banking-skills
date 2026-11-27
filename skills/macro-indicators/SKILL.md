# macro-indicators

**Price:** $0.05 per call · **Route:** `GET /api/x402/v1/macro`

## When to use it

When a treasury decision has to be made against the macro backdrop rather than
against the last candle: rates, inflation and the other published US indicators,
in one call.

## Run it

```bash
python x402_pay.py macro-indicators
```

## What comes back

A JSON document of US macro indicators with their periods and source.

## Warning worth carrying into any skill

Macro data is revised. A figure that arrived here is the figure as published on
the day of the call, and a decision made on it should record that date — not the
date the decision was reviewed.
