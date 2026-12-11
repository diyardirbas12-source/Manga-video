# CryptoWatch (Android / USDT BEP-20)

CryptoWatch is an Android rewards-app project scaffold. It is intentionally isolated under this directory and on the `cryptowatch` branch so the existing Manga-video pipeline on `main` is not modified.

## Current scope
- Android app foundation using Kotlin and Jetpack Compose.
- Arabic-first interface for video tasks, points, balance and withdrawal history.
- USDT on BNB Smart Chain (BEP-20) as the planned payout asset.
- External-wallet connection is a planned integration; the current UI is a non-functional prototype.
- Backend contract and security requirements are documented in `backend/README.md`.

## Important financial limitations
Watching a video does not itself generate USDT. Real rewards require a funded rewards pool and a legitimate advertising/reward-provider agreement that explicitly permits incentivized views. Never promise a fixed return or display simulated balances as withdrawable funds.

## Security
The app must never request, collect, store, or transmit a wallet seed phrase or private key. Wallet ownership should be verified by signing a short, server-issued nonce through a supported wallet connection flow. Withdrawal authorization must be explicit and auditable.

## Build
Open this `cryptowatch/` directory in Android Studio (or import it as a Gradle project), then build the `app` module. Android SDK 35 and JDK 17 are targeted.

## Status
Initial scaffold only. No real ad network, reward ledger, wallet connection, smart contract, or USDT payout is active yet.
