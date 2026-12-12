# CryptoWatch (Android / USDT BEP-20)

CryptoWatch is an Android rewards-app project scaffold isolated under this directory and on the `cryptowatch` branch. The existing Manga-video default branch is not modified.

## Product rule: video-only rewards
- The only earning activity permitted in the product is watching eligible video advertisements.
- Surveys, games, app installs, shortlinks, referrals, daily bonuses and every other offer type are excluded.
- A reward is credited only after the video provider confirms a completed eligible view through a signed server-to-server callback. Client timers, WebView messages or button taps never create a balance.
- The app displays rewards in USDT and plans withdrawals on BNB Smart Chain (BEP-20), subject to publisher approval, provider terms, a funded reward pool and compliance review.

## Implemented foundation
- Arabic-first Android interface using Kotlin and Jetpack Compose.
- Fastify / TypeScript API with PostgreSQL and Prisma.
- Wallet ownership challenge using a server-issued nonce; no private key or seed phrase is requested.
- Dedicated OfferwallAPI Video API adapter; the backend calls only the `/video-api/` feed, never a combined offerwall.
- Hosted video URLs are accepted only from HTTPS `offerwallapi.com` and only when their URL identifies `type=VIDEO`.
- Signed OfferwallAPI HMAC-SHA256 postback verification, exact user-ID matching, unique transaction handling and chargeback reversals.
- Integer micro-USDT ledger accounting and serializable reward transactions.
- CI builds a debug APK and publishes it as a 14-day GitHub Actions artifact.

## Video-provider status
OfferwallAPI is implemented as a candidate integration, not yet live. Its documentation describes a dedicated video feed and says embedded YouTube campaigns count actual playback time, pausing the timer when playback is paused. It also documents signed S2S postbacks and chargeback notifications. These are provider-documented behaviours, not independent guarantees of publisher approval, inventory, payment or incentive-policy acceptance.

To activate:
1. Apply for and obtain approval for an OfferwallAPI publisher app.
2. Configure its app currency as `USDT`, 6 decimal places, and exchange rate `1.0` only if the provider confirms that this means one USDT unit per USD of publisher reward.
3. Set `OFFERWALLAPI_API_KEY`, `OFFERWALLAPI_BEARER_TOKEN`, `OFFERWALLAPI_SECRET_KEY` and `OFFERWALLAPI_USDT_PER_REWARD_UNIT` on the server. Keep all secrets server-side.
4. Configure the provider postback URL as `https://YOUR_API_HOST/v1/integrations/offerwallapi/postback`.
5. Configure the exact currency conversion. If the provider sends rewards in USDT units, set the conversion factor to `1.000000`; otherwise use a verified conversion rate, never a guessed one.
6. Replace development authentication with production authentication and connect the Android app to the authenticated `GET /v1/integrations/offerwallapi/videos` endpoint.

The integration is disabled by default (`OFFERWALLAPI_ENABLED=false`). No publisher credentials, approved placement, live video inventory, funded reward pool, production login or real USDT payout are connected yet. The Android screen remains a placeholder until the authenticated API client and playback flow are completed. Important for a personal-only app: OfferwallAPI's published publisher terms prohibit completing offers or generating payable events on your own integration. The owner must not watch their own app's ads to earn. OfferwallAPI's published terms also say publisher payouts are primarily processed via FaucetPay; that is separate from CryptoWatch paying its own users on BNB Smart Chain, and direct BEP-20 publisher settlement has not been confirmed. Withdrawals remain disabled and no blockchain transaction is sent.

Do not promise fixed earnings. Video availability and reward amounts depend on advertiser demand, country, user eligibility and provider approval.

## Security
The app must never request, collect, store, or transmit a wallet seed phrase or private key. Wallet ownership proof by signing a nonce is distinct from permission to transfer tokens. The video postback is credited only when the HMAC-SHA256 signature is valid, `offer_type` is exactly `video`, the provider reward currency matches configuration, the exact user ID exists, and the transaction has not already been processed. Chargebacks create negative ledger entries and cannot reverse more than the original credit.

## Build and download
Open this directory in Android Studio or import it as a Gradle project. CI uses JDK 17 and Gradle 8.9. After a successful GitHub Actions run, download `cryptowatch-debug-apk` from that run's Artifacts section. The artifact expires after 14 days.

See `backend/README.md` for API setup and the video-only provider integration requirements.
