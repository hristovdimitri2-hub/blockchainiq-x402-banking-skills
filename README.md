# Blockchain IQ x402 — banking skills pack

Four skills for agent treasuries, each one a single paid call to
[Blockchain IQ](https://www.blockchainiq.co)'s x402 API. No account, no API key,
no signup: the agent's wallet is the identity, and the price is on every call.

| skill | price | what it answers |
|---|---|---|
| `stablecoin-reserves` | $0.02 | is USDC/EURC behaving normally today |
| `stablecoin-control-events` | $0.02 | did the issuer move it, and in which transaction |
| `macro-indicators` | $0.05 | the backdrop a treasury decision is made against |
| `event-risk` | $0.05 | what is scheduled that could move the market |

## Quick start

```bash
git clone https://github.com/hristovdimitri2-hub/blockchainiq-x402-banking-skills
cd blockchainiq-x402-banking-skills
python -m pip install -r requirements.txt

# a funded Base wallet with a little USDC — one cent buys the first call
export X402_PRIVATE_KEY=0x...

python x402_pay.py --list
python x402_pay.py stablecoin-reserves
```

That prints the issuer's snapshot **and** the settlement receipt. A real one,
made with this client on 2026-11-27:

```
skill    stablecoin-events
path     /api/x402/v1/stablecoins/events
price    $0.02
payer    0xE50c5212e8211639C49276dA190E248B83935763
receipt  {"success": true, "payer": "0xE50c5212...",
          "transaction": "0x6b56be902116fa4955de4ceeb86a2f4ec2b59b91f0394e0d86be0dd68a6d0f05",
          "network": "eip155:8453"}
```

The transaction is on Base and can be checked by anyone:
<https://basescan.org/tx/0x6b56be902116fa4955de4ceeb86a2f4ec2b59b91f0394e0d86be0dd68a6d0f05>

Note on the first call: Blockchain IQ marks one item **free for a week** and says
so in the response (`"featuredItem": true`). `stablecoin-reserves` was that item
when this pack was written, so it answered 200 without charging and without
submitting the authorization — nothing was skipped, the server simply waived it.
`market-brief` at $0.01 always charges, which makes it the cheapest way to see
the whole round trip including the settlement.

## How the payment works

x402 is HTTP's own answer to "this costs money": the server replies **402 Payment
Required** with the terms, the client signs them, and the retry succeeds. This
repository implements the client half, generically — it reads whatever challenge
the server sends rather than hardcoding one.

1. `GET` the route. It answers `402` and puts the challenge in the
   **`PAYMENT-REQUIRED`** response header, base64.
2. Sign an **EIP-3009 `TransferWithAuthorization`** for exactly that amount,
   receiver and asset. The signature is off-chain; no gas is spent here.
3. Retry the same `GET` with the signed payload in the **`PAYMENT-SIGNATURE`**
   header. The facilitator submits the transfer on Base and pays the gas.
4. The call answers `200` with the data, and the settlement arrives in the
   **`Payment-Response`** header.

Nothing in this repository holds funds. The key stays in the environment; the
authorization is bounded to one amount, one receiver and a validity window of the
server's own `maxTimeoutSeconds`.

## What it costs to try

The four skills together are **$0.14**, and the cheapest single call in the
catalogue is **$0.01**. Prices are Blockchain IQ's and are read from their public
catalogue at <https://www.blockchainiq.co/api/x402/v1> — this repository carries
no price of its own.

## Layout

```
x402_pay.py                                  the client: 402 → sign → retry → receipt
skills/stablecoin-reserves/SKILL.md
skills/stablecoin-control-events/SKILL.md
skills/macro-indicators/SKILL.md
skills/event-risk/SKILL.md
requirements.txt
```

Each `SKILL.md` says when to use the skill, what it costs, what it returns, and
what it cannot tell you — a skill that hides its own limits is worse than no
skill, because an agent will trust it.

## What this does not do

It does not cache, retry or deduplicate. Every call pays again, so a caller
looping on a failure pays every time — see the note on idempotency in
[x402-foundation/x402#4367](https://github.com/x402-foundation/x402/issues/4367),
where an EIP-3009 nonce is consumed exactly once and a retry after a timeout is a
second payment. Store the signed authorization before you send it.

## Licence

MIT — see [LICENSE](LICENSE).
