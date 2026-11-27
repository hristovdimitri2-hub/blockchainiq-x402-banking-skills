# stablecoin-control-events

**Price:** $0.02 per call · **Route:** `GET /api/x402/v1/stablecoins/events`

## When to use it

When a stablecoin moved and you need to know whether the issuer did it. Mints,
burns, blacklist additions and pauses arrive here as discrete events, which is
what a counterparty check needs rather than a supply number alone.

## Run it

```bash
python x402_pay.py stablecoin-events
```

## What comes back

A JSON list of control events with their transaction references, so each one can
be checked on chain independently.

## Pairs with

`stablecoin-reserves` answers *how much*; this one answers *who moved it*.
