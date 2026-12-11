# Backend contract and implementation requirements

This document defines the minimum server responsibilities before any real reward or withdrawal is enabled.

## Trust boundaries
- The Android client is untrusted. It must never calculate or authorize a reward amount.
- The backend owns task eligibility, ad-provider callbacks, reward ledger entries, balances, withdrawal limits and transaction status.
- Use an append-only ledger. Do not let clients submit arbitrary balance updates.
- Store wallet addresses as public data only. Never accept seed phrases or private keys.

## Suggested API
- `GET /v1/me` — account profile and server-calculated available balance.
- `GET /v1/tasks` — currently eligible tasks from approved providers.
- `POST /v1/tasks/{taskId}/claim` — validate a signed/provider-supplied completion event; enforce idempotency.
- `POST /v1/wallet/challenge` — issue a short-lived, single-use nonce.
- `POST /v1/wallet/verify` — verify a wallet signature over the nonce and bind the public address.
- `POST /v1/withdrawals` — create a withdrawal request after server-side eligibility, balance, risk and minimum checks.
- `GET /v1/withdrawals` — return the authenticated user's withdrawal history.

## Wallet and chain rules
- Network: BNB Smart Chain (chain ID 56) only for the initial BEP-20 release.
- Verify wallet ownership with a nonce signature; reject replayed, expired or cross-account challenges.
- Validate address format and token contract against a trusted server-side configuration.
- Never ask users to paste a private key or recovery phrase.
- A withdrawal must require explicit user confirmation and produce an auditable transaction record.
- Keep transaction signing in a controlled payout service or use a properly audited provider; do not embed a hot-wallet secret in the Android app or repository.

## Reward integrity and compliance
- Only reward ad/task completions when the provider's terms explicitly permit incentivized traffic.
- Verify callbacks server-to-server, authenticate signatures, reject duplicates and apply rate limits and fraud checks.
- Make the reward pool's funding source and payout rules transparent. Video views alone do not create USDT.
- Add jurisdiction, age, privacy, tax, AML/sanctions and consumer-protection review before public launch.
- Keep balances in integer token base units (USDT has 6 decimals on BNB Smart Chain); avoid floating-point arithmetic.

## Not implemented yet
No backend server, authentication, ad-provider integration, wallet signature verification, token contract verification, payout signer, database, or live USDT transfer is included in this initial scaffold.
