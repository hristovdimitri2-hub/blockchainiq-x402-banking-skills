# event-risk

**Price:** $0.05 per call · **Route:** `GET /api/x402/v1/event-risk`

## When to use it

Before settling a large transfer, or before an automated treasury job runs on a
schedule: what is scheduled that could move the market in the next window. An
agent that pays for this can defer its own action instead of discovering the
event in the price afterwards.

## Run it

```bash
python x402_pay.py event-risk
```

## What comes back

A JSON document of upcoming events and their risk flags.

## Designed to be called by a machine

Nothing here needs a human in the loop, which is the point of a pay-per-call
price: a scheduled job pays five cents for a risk read rather than subscribing to
a feed it uses once a day.
