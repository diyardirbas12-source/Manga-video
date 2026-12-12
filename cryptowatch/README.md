# CryptoWatch (Android / USDT BEP-20)

CryptoWatch is an Android rewards-app project scaffold isolated under this directory and on the `cryptowatch` branch. The existing Manga-video default branch is not modified.

## Implemented foundation
- Arabic-first Android interface using Kotlin and Jetpack Compose.
- Fastify / TypeScript API with PostgreSQL and Prisma.
- Wallet ownership challenge using a server-issued nonce; no private key or seed phrase is requested.
- Task catalog and per-user task assignment endpoints.
- Signed provider callback verification using HMAC-SHA256 over the exact raw request bytes, provider ID and timestamp.
- Idempotent reward-event and ledger records committed in a serializable transaction.
- CI builds a debug APK and publishes it as a 14-day GitHub Actions artifact.

## Not yet active
- No real advertising/reward provider or funded reward pool is connected. Task records must be created and activated only after a provider agreement and funding are in place.
- The Android wallet connection is still a prototype; WalletConnect is not yet integrated.
- Production authentication is not yet configured; development sessions are not suitable for production.
- Withdrawals remain disabled. No blockchain transaction is sent and no USDT payout is currently available.

Watching a video does not itself generate USDT. Real rewards require a funded pool and a provider agreement that explicitly permits incentivized views. Never promise fixed returns or show simulated balances as withdrawable.

## Security
The app must never request, collect, store, or transmit a wallet seed phrase or private key. Wallet ownership proof by signing a nonce is distinct from permission to transfer tokens. Callback rewards are credited only from server-side task values after signature and idempotency checks.

## Build and download
Open this directory in Android Studio or import it as a Gradle project. CI uses JDK 17 and Gradle 8.9. After a successful GitHub Actions run, download `cryptowatch-debug-apk` from that run's Artifacts section. The artifact expires after 14 days.

See `backend/README.md` for local API setup and the provider callback contract.
