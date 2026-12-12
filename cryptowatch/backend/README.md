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
- `GET /v1/integrations/bitlabs/launch` and `GET /v1/integrations/bitlabs/callback` (legacy development endpoints only; not approved for use in CryptoWatch and must not be exposed in the app)
- `POST /v1/withdrawals` and `GET /v1/withdrawals` (creation disabled by default)

Protected app endpoints require `Authorization: Bearer <accessToken>`.

## Reward callback contract
The provider callback must send JSON with `eventId`, `providerReference`, `completionReference`, and `status: "completed"`, plus headers:
- `x-cw-provider`: provider identifier matching the task's configured `providerCode`
- `x-cw-timestamp`: Unix timestamp in seconds
- `x-cw-signature`: lowercase or uppercase hex HMAC-SHA256

Signature input is exactly `timestamp + "." + provider + "." + rawRequestBody`, using `AD_WEBHOOK_SECRET`. The timestamp is checked against `AD_WEBHOOK_MAX_SKEW_SECONDS`. The server retains exact JSON request bytes before parsing. Event IDs, task assignments and completion references are unique; ledger credit is committed in the same serializable database transaction as completion. Reward amounts come only from the server-side Task record; callback-supplied amounts are ignored.

## Video-only provider requirements
The app must request and display only the provider's dedicated video feed (never a combined offerwall). For the current candidate, OfferwallAPI documents a dedicated `/video-api/{API_KEY}/{USER_ID}/{USER_IP}` feed and a hosted video view URL. Its documentation says YouTube video timers count actual playback time and pause when playback is paused. The provider also documents signed S2S callbacks with an `offer_type` field and a unique transaction ID.

Before writing the adapter or enabling rewards:
1. Obtain an approved publisher account and the API key, bearer token and callback secret. Keep all secrets on the server; never embed them in Android.
2. Obtain written confirmation that the provider permits this app's incentivized video-view model and that its publisher payout terms support the planned reward economics.
3. Restrict feed parsing to the dedicated Video API only. Do not query or display PTC, shortlink, survey, task, game or general offer feeds.
4. Verify the provider's HMAC-SHA256 callback signature, exact user ID, unique transaction ID, amount, status and chargebacks.
5. Reject callbacks unless `offer_type === "video"`. Do not trust a client-side timer or client-supplied completion.
6. Convert provider revenue to user USDT rewards using a server-configured, documented rate and a funded reward pool. Never guess a conversion rate or promise fixed earnings.
7. Test duplicate callbacks, invalid signatures, category mismatches, paused/incomplete playback, chargebacks and concurrent credit attempts before production.

BitLabs integration files and environment variables remain in the repository as dormant legacy development code only. BitLabs' general offerwall mixes surveys, games and offers and does not guarantee video-only inventory; do not enable its launch or callback flow for this product.

## Wallet and accounting
The wallet challenge proves control of an address by signing a server-issued nonce; it does not authorize token transfers. USDT is represented in integer micro-units (6 decimals). Client-supplied balances are never accepted.

## Production blockers
- Replace development sessions with a vetted OIDC/Firebase/Auth provider and validate issuer, audience, expiry and signing keys.
- Approve and contract-test a provider that explicitly supports incentivized video views; keep its webhook secret private and rotate it.
- Complete security review, including webhook provider-specific keys, abuse controls, fraud review and operational alerting.
- Add a dedicated payout service/HSM or qualified custody provider; never put signing keys in this API or Android app.
- Independently verify the official BEP-20 USDT contract, chain RPC, confirmations and monitoring.
- Complete privacy, AML/sanctions, tax, consumer and jurisdictional reviews.
- Add backups, observability, incident response and operational limits.

Withdrawals remain disabled by default. No blockchain transaction is sent by this project.
