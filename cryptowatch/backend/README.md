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
- `POST /v1/webhooks/rewards` (generic signed callback scaffold)
- `GET /v1/integrations/bitlabs/launch` (authenticated BitLabs offerwall URL)
- `GET /v1/integrations/bitlabs/callback` (BitLabs SHA-1 HMAC callback and reconciliation endpoint)
- `POST /v1/withdrawals` and `GET /v1/withdrawals` (creation disabled by default)

Protected app endpoints require `Authorization: Bearer <accessToken>`.

## Reward callback contract
The provider callback must send JSON with `eventId`, `providerReference`, `completionReference`, and `status: "completed"`, plus headers:
- `x-cw-provider`: provider identifier matching the task's configured `providerCode`
- `x-cw-timestamp`: Unix timestamp in seconds
- `x-cw-signature`: lowercase or uppercase hex HMAC-SHA256

Signature input is exactly `timestamp + "." + provider + "." + rawRequestBody`, using `AD_WEBHOOK_SECRET`. The timestamp is checked against `AD_WEBHOOK_MAX_SKEW_SECONDS`. The server retains exact JSON request bytes before parsing. Event IDs, task assignments and completion references are unique; ledger credit is committed in the same serializable database transaction as completion. Reward amounts come only from the server-side Task record; callback-supplied amounts are ignored.

Create and activate Task records only after a real provider contract is configured and the reward pool is funded. ## BitLabs publisher integration

CryptoWatch includes a BitLabs web offerwall integration using the official documented web-link flow. The Android app hosts the official offerwall in an internal WebView with `in_app=true`; the launch URL is issued by the authenticated backend so the UID is never chosen by the client. The provider offers surveys, games and offers; it does not guarantee video-only inventory. Availability depends on publisher approval, user region and the provider's demand.

1. Apply for a BitLabs publisher account and create an Android app placement in the BitLabs dashboard. Obtain the App/API Token and App Secret. Do not commit the App Secret.
2. Configure the placement's app currency in the BitLabs dashboard. Set `BITLABS_USDT_PER_CURRENCY_UNIT` to the exact USDT value represented by one unit of that configured currency. The conversion is deliberately not guessed by the app.
3. Set these server environment variables:
   - `BITLABS_APP_TOKEN`: placement App/API Token (public identifier; returned only from the authenticated launch endpoint).
   - `BITLABS_APP_SECRET`: private App Secret used to verify callbacks.
   - `BITLABS_CALLBACK_URL`: exact public HTTPS callback URL, e.g. `https://api.example.com/v1/integrations/bitlabs/callback` (no query string).
   - `BITLABS_USDT_PER_CURRENCY_UNIT`: positive decimal with up to six fractional digits.
4. In Dashboard -> Apps -> placement -> Integration -> Reward Callback, set the callback URL to the configured endpoint and add these parameters in this order:
   `uid=%USER:UID%&tx=%TX%&val=%VALUE:CURRENCY%&raw=%VALUE:USD%&ref=%REF%&activity_type=%ACTIVITY:TYPE%`
   BitLabs appends `hash` automatically. Enable reconciliation callbacks and include `REF`.
5. Use the callback tester in the BitLabs dashboard. The server verifies the documented SHA-1 HMAC over the exact callback URL before reading reward fields. It deduplicates by provider transaction ID and records reconciliation adjustments against the original transaction.
6. Obtain the offerwall URL through `GET /v1/integrations/bitlabs/launch` with a valid bearer token, then pass the returned URL to the internal Android `BitLabsOfferwallActivity`.

BitLabs callbacks are HTTP GET requests. The callback hash is HMAC-SHA1 over the complete callback URL excluding the final `&hash=...` parameter; the implementation uses the configured canonical HTTPS URL and the raw request target to avoid trusting the incoming Host header. Callback rewards use server-side currency conversion and integer micro-USDT accounting. Reconciliation entries are capped so total reversals cannot exceed the original credited amount.

Do not create or activate a task reward pool until the publisher contract, payment terms, app currency conversion, regional availability and funding are confirmed. BitLabs can send $0 and reconciliation callbacks; $0 callbacks are recorded for deduplication but do not credit a balance.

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
