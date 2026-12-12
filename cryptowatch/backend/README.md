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

## Active endpoints
- `GET /health`
- `POST /v1/auth/dev-session` (development only)
- `POST /v1/wallet/challenge` and `POST /v1/wallet/verify`
- `GET /v1/me`
- `GET /v1/integrations/offerwallapi/videos` (authenticated; fetches only the dedicated Video API feed)
- `POST /v1/integrations/offerwallapi/postback` (provider S2S callback; form-urlencoded)
- `POST /v1/withdrawals` and `GET /v1/withdrawals` (creation disabled by default)

There is no active generic task, offerwall or non-video reward route. Protected app endpoints require `Authorization: Bearer <accessToken>`.

## Video feed integration
The backend calls only:

```
GET https://offerwallapi.com/video-api/{API_KEY}/{USER_ID}/{USER_IP}
Authorization: Bearer {BEARER_TOKEN}
```

The user ID comes from the authenticated server session and is not accepted from the client. The IP comes from Fastify's connection address. OfferwallAPI documents an IPv4 path segment; if the API is behind a reverse proxy, set `TRUST_PROXY` to the exact trusted proxy IPs/CIDRs. Do not trust arbitrary forwarded headers.

The adapter filters the response before returning it to Android:
- HTTPS host must be exactly `offerwallapi.com`.
- Hosted view path must be under `/ptc-view/`.
- Query parameter `type` must be exactly `VIDEO`.
- The campaign ID in `cid` must match the feed item ID.
- Provider currency name must match `OFFERWALLAPI_CURRENCY_NAME`.
- No PTC, shortlink, surveys, games, microtasks, general offers or combined wall endpoint is queried or displayed.

The returned video URL is the provider's final hosted URL and must be opened as-is. The provider documentation states that embedded YouTube video campaigns count actual playback time and pause the timer when playback is paused. This is a provider claim and should be tested during publisher onboarding.

## OfferwallAPI publisher setup
1. Create a publisher account and register an Android app in the publisher dashboard. Wait for app approval and obtain the API Key, Bearer Token and Secret Key. The live integration is gated off by default; only set `OFFERWALLAPI_ENABLED=true` after written provider approval and all policy checks.
2. Ask the provider in writing to confirm that incentivized video viewing is permitted for this app, that the dedicated video feed is available in the target countries, and that publisher payment terms allow the intended user reward model. Its published publisher terms prohibit self-traffic: the app owner must not complete ads or generate payable views on their own integration. This candidate therefore cannot be used to earn by the sole owner watching their own personal app.
3. Configure the app currency as `USDT`, 6 decimal places, and exchange rate `1.0` only if the provider confirms this is the correct one-to-one USD-to-USDT display setting. If the provider account uses another reward currency, set `OFFERWALLAPI_CURRENCY_NAME` and `OFFERWALLAPI_USDT_PER_REWARD_UNIT` to the exact verified mapping.
4. Set server environment variables:
   - `OFFERWALLAPI_API_KEY`: public app identifier, server-side only.
   - `OFFERWALLAPI_BEARER_TOKEN`: private feed credential.
   - `OFFERWALLAPI_SECRET_KEY`: private postback HMAC secret.
   - `OFFERWALLAPI_CURRENCY_NAME`: exact currency name returned by the provider (default `USDT`).
   - `OFFERWALLAPI_USDT_PER_REWARD_UNIT`: exact USDT amount represented by one provider reward unit; do not guess.
5. Set the provider postback URL to `https://YOUR_API_HOST/v1/integrations/offerwallapi/postback`.
6. Test the postback from the provider dashboard. Test callbacks with `debug=1` are signature-checked but never credited.

## Postback verification and ledger rules
The provider documents `signature2` as HMAC-SHA256 of the exact concatenation `subId + transId + reward`, using the app Secret Key. CryptoWatch verifies this signature using a constant-time comparison.

The server accepts a live postback only when:
- Signature is valid.
- `offer_type` is exactly `video`.
- `reward_name` exactly matches configured currency.
- `subId` exactly matches an existing user ID (no trimming, truncation or normalization).
- `status` is `1` (credit) or `2` (chargeback).
- Reward amount is a positive decimal with at most six fractional digits.
- The transaction has not already been credited or reversed.

Credits and chargebacks are idempotent and committed with ledger events in a serializable database transaction. A chargeback is linked to the original video credit and cumulative reversals cannot exceed that original amount. The endpoint responds with exactly `ok` after successful or duplicate processing, and requests a retry on transient serialization conflicts.

## Production blockers
- OfferwallAPI publisher approval and written permission for incentivized video viewing are not confirmed. Its terms prohibit self-traffic, so the owner-only personal-use model is not eligible to generate paid views.
- Android production login/API client and in-app video playback flow are not implemented yet; the video feed endpoint is backend-only at this stage.
- Replace development sessions with a vetted OIDC/Firebase/Auth provider and validate issuer, audience, expiry and signing keys.
- Configure a public HTTPS API host and trusted reverse proxy addresses.
- Confirm the provider's actual publisher payout method and settlement currency. Its published terms say publisher payouts are primarily via FaucetPay; do not assume this is a direct BEP-20 transfer. Separately fund and reconcile CryptoWatch's user reward pool before displaying withdrawable funds.
- Complete security review, fraud monitoring, chargeback handling and operational alerting.
- Add a dedicated payout service/HSM or qualified custody provider; never put signing keys in this API or Android app.
- Independently verify the official BEP-20 USDT contract, chain RPC, confirmations and monitoring.
- Complete privacy, AML/sanctions, tax, consumer and jurisdictional reviews.

Withdrawals remain disabled by default. No blockchain transaction is sent by this project.
