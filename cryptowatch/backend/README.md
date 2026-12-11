# CryptoWatch API

Fastify + TypeScript + PostgreSQL + Prisma API foundation.

## Local development
1. Install Node.js 22 and PostgreSQL.
2. Copy `.env.example` to `.env` and set a local database URL and a random JWT secret of at least 32 characters.
3. Run `npm install`.
4. Run `npx prisma migrate deploy`.
5. Run `npx prisma generate`.
6. Run `npm run dev`.

In non-production mode only, `POST /v1/auth/dev-session` creates a disposable test user and returns a development token. This endpoint is disabled in production. It is not a production login system.

## Endpoints
- `GET /health`
- `POST /v1/auth/dev-session` (development only)
- `POST /v1/wallet/challenge`
- `POST /v1/wallet/verify`
- `GET /v1/me`
- `POST /v1/withdrawals` (disabled unless explicitly enabled by server configuration)
- `GET /v1/withdrawals`

Protected endpoints require `Authorization: Bearer <accessToken>`.

## Wallet verification
The server creates a short-lived nonce tied to the authenticated user and BNB Smart Chain chain ID. The user signs the exact message in their wallet. The server recovers the signer, compares it with the supplied address, and consumes the challenge once. The signature proves address control only; it does not authorize token transfers.

## Accounting
USDT amounts use integer micro-units (6 decimal places) in `BigInt`/PostgreSQL `BIGINT`. The client cannot set balances. Ledger references are unique to prevent duplicate accounting events.

## Production blockers
- Replace development sessions with a vetted OIDC/Firebase/Auth provider and validate issuer, audience, expiry and signing keys.
- Add an audited ad/task provider integration with authenticated server-to-server callbacks and idempotent event processing.
- Add serializable transactions or explicit row locking plus tested concurrent-withdrawal reservation before enabling withdrawals.
- Add a dedicated payout service/HSM or qualified custody provider; never put signing keys in this API or Android app.
- Configure and independently verify the official BEP-20 USDT token contract, chain RPC, confirmations and monitoring.
- Complete security, privacy, AML/sanctions, tax, consumer and jurisdictional reviews.
- Add backups, observability, incident response and operational limits.

Withdrawals are disabled by default. No blockchain transaction is sent by this project.
