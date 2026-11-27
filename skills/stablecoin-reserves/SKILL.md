# stablecoin-reserves

**Price:** $0.02 per call · **Route:** `GET /api/x402/v1/stablecoins`

## When to use it

Before moving size into a stablecoin, or when a user asks whether USDC or EURC is
behaving normally today: circulating supply, the peg, and the latest on-chain
events read from the contracts rather than from a news feed.

## Run it

```bash
python x402_pay.py stablecoin-reserves
```

## What comes back

A JSON document with the issuer's supply figures for USDC and EURC, the peg
reading, and any recent control events. The response is the issuer's own
snapshot, not a derived score.

## Why it is paid

It is read from Circle's contracts on demand. A caller who pays per call does not
need an account, and the seller does not need to meter a subscription.
