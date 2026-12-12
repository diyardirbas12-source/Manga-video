# CryptoWatch (Android / USDT BEP-20)

CryptoWatch is an Android rewards-app project scaffold isolated under this directory and on the `cryptowatch` branch. The existing Manga-video default branch is not modified.

## Implemented foundation
- Arabic-first Android interface using Kotlin and Jetpack Compose.
- Fastify / TypeScript API with PostgreSQL and Prisma.
- Wallet ownership challenge using a server-issued nonce; no private key or seed phrase is requested.
- Task catalog and per-user task assignment endpoints.
- Generic signed callback verification using HMAC-SHA256.
- BitLabs offerwall launch endpoint and Android in-app WebView integration.
- BitLabs callback authentication using the provider's documented SHA-1 HMAC over the exact callback URL, duplicate-transaction protection and reconciliation accounting.
- Idempotent reward-event and ledger records committed in a serializable transaction.
- CI builds a debug APK and publishes it as a 14-day GitHub Actions artifact.

## Not yet active
- BitLabs integration code is present, but it is not live until you create/approve a BitLabs publisher placement and configure its App Token, App Secret, callback URL and exact currency conversion rate on the server. BitLabs inventory includes surveys, games and offers; video-only inventory is not guaranteed.
- No funded reward pool is connected. Do not activate rewards until publisher terms, regional availability and funding are confirmed.
- Android can host the BitLabs offerwall once the authenticated app flow obtains a launch URL from the API. A production login/API client is still required to launch it from the home screen.
- The Android wallet connection is still a prototype; WalletConnect is not yet integrated.
- Production authentication is not yet configured; development sessions are not suitable for production.
- Withdrawals remain disabled. No blockchain transaction is sent and no USDT payout is currently available.

Watching a video does not itself generate USDT. Real rewards require a funded pool and a provider agreement that explicitly permits incentivized views. Never promise fixed returns or show simulated balances as withdrawable.

## Security
The app must never request, collect, store, or transmit a wallet seed phrase or private key. Wallet ownership proof by signing a nonce is distinct from permission to transfer tokens. Callback rewards are credited only from server-side task values after signature and idempotency checks.

## Build and download
Open this directory in Android Studio or import it as a Gradle project. CI uses JDK 17 and Gradle 8.9. After a successful GitHub Actions run, download `cryptowatch-debug-apk` from that run's Artifacts section. The artifact expires after 14 days.

See `backend/README.md` for local API setup, BitLabs publisher configuration, callback signing and reconciliation.
