# CryptoWatch (Android / USDT BEP-20)

CryptoWatch is an Android rewards-app project scaffold isolated under this directory and on the `cryptowatch` branch. The existing Manga-video default branch is not modified.

## Product rule: video-only rewards
- The only earning activity permitted in the product is watching eligible video advertisements.
- Surveys, games, app installs, shortlinks, referrals, daily bonuses and other offer types are outside the product scope.
- A reward is credited only after the video provider confirms a completed eligible view through a signed server-to-server callback. Client timers or button taps never create a balance.
- The app displays rewards in USDT and plans withdrawals on BNB Smart Chain (BEP-20), subject to provider contract approval, available revenue, legal review and a funded payout pool.

## Implemented foundation
- Arabic-first Android interface using Kotlin and Jetpack Compose.
- Fastify / TypeScript API with PostgreSQL and Prisma.
- Wallet ownership challenge using a server-issued nonce; no private key or seed phrase is requested.
- Task catalog and per-user task assignment endpoints.
- Generic signed callback verification using HMAC-SHA256.
- Idempotent reward-event and ledger records committed in a serializable transaction.
- CI builds a debug APK and publishes it as a 14-day GitHub Actions artifact.

## Video-provider status
- BitLabs is not selected for this product because its offerwall includes surveys, games and other offers; its integration code is retained only as dormant development code and must not be exposed in the app or used to credit rewards.
- OfferwallAPI documents a dedicated Video API feed and a server-to-server callback carrying the task category. It is a candidate for evaluation, not an approved or live integration. Before implementation, obtain publisher approval and written confirmation of video-only inventory, permitted incentive mechanics, publisher payout terms, supported territories and the right to fund user rewards.
- The app currently shows a video-only placeholder. No provider credentials, live video inventory, funded reward pool or real payout is connected.
- The Android wallet connection is still a prototype; WalletConnect is not yet integrated.
- Production authentication is not yet configured; development sessions are not suitable for production.
- Withdrawals remain disabled. No blockchain transaction is sent and no USDT payout is currently available.

Do not promise fixed earnings. The availability and value of videos depend on advertiser demand, country, user eligibility and provider approval. Never show simulated balances as withdrawable.

## Security
The app must never request, collect, store, or transmit a wallet seed phrase or private key. Wallet ownership proof by signing a nonce is distinct from permission to transfer tokens. Callback rewards are credited only from server-side task values after signature, category validation and idempotency checks. The backend must reject every callback whose provider category is not exactly the approved video category.

## Build and download
Open this directory in Android Studio or import it as a Gradle project. CI uses JDK 17 and Gradle 8.9. After a successful GitHub Actions run, download `cryptowatch-debug-apk` from that run's Artifacts section. The artifact expires after 14 days.

See `backend/README.md` for local API setup and the video-only provider integration requirements.
