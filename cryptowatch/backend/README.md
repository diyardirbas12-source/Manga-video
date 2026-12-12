# CryptoWatch API

Fastify + TypeScript + PostgreSQL + Prisma API foundation.

## Local development
1. Install Node.js 22 and PostgreSQL.
2. Copy `.env.example` to `.env`; set a database URL and a cryptographically random JWT secret of at least 32 characters.
3. Run `npm install`.
4. Run `npx prisma migrate deploy`.
5. Run `npx prisma generate`.
6. Run `npm run dev`.

In non-production mode only, `POST /v1/auth/dev-session` creates a disposable test user. It is not a production login system.

## Endpoints
- `GET /health`
- `POST /v1/auth/dev-session` (development only)
- `POST /v1/wallet/challenge` and `POST /v1/wallet/verify`
- `GET /v1/me`
- `GET /v1/tasks` (authenticated active tasks)
- `POST /v1/tasks/:taskId/start` (creates a unique provider reference)
- `POST /v1/webhooks/rewards` (provider callback; disabled until a secret is configured)
- `POST /v1/withdrawals` and `GET /v1/withdrawals` (creation disabled by default)

Protected app endpoints require `Authorization: Bearer <accessToken>`.

## Reward callback contract
The provider callback must send JSON with `eventId`, `providerReference`, `completionReference`, and `status: "completed"`, plus headers:
- `x-cw-provider`: provider identifier matching the task's configured `providerCode`
- `x-cw-timestamp`: Unix timestamp in seconds
- `x-cw-signature`: lowercase or uppercase hex HMAC-SHA256

Signature input is exactly `timestamp + "." + provider + "." + rawRequestBody`, using `AD_WEBHOOK_SECRET`. The timestamp is checked against `AD_WEBHOOK_MAX_SKEW_SECONDS`. The server retains exact JSON request bytes before parsing. Event IDs, task assignments and completion references are unique; ledger credit is committed in the same serializable database transaction as completion. Reward amounts come only from the server-side Task record; callback-supplied amounts are ignored.

Create and activate Task records only after a real provider contract is configured and the reward pool is funded. The current project does not include an ad SDK/provider agreement or production task catalog. No reward should be shown as withdrawable until a verified provider callback credits the ledger.

## Wallet and accounting
The wallet challenge proves control of an address by signing a server-issued nonce; it does not authorize token transfers. USDT is represented in integer micro-units (6 decimals). Client-supplied balances are never accepted.

## Production blockers
- Replace development sessions with a vetted OIDC/Firebase/Auth provider and validate issuer, audience, expiry and signing keys.
- Integrate and contract-test a real incentivized-ad provider; keep its webhook secret private and rotate it.
- Complete security review, including webhook provider-specific keys, abuse controls, fraud review and operational alerting.
- Add a dedicated payout service/HSM or qualified custody provider; never put signing keys in this API or Android app.
- Independently verify the official BEP-20 USDT contract, chain RPC, confirmations and monitoring.
- Complete privacy, AML/sanctions, tax, consumer and jurisdictional reviews.
- Add backups, observability, incident response and operational limits.

Withdrawals remain disabled by default. No blockchain transaction is sent by this project.
