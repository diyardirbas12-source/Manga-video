# Security policy

- Never request, log, store, or transmit seed phrases or private keys.
- Do not place API secrets, payout keys, signing keys, or credentials in Android resources, source code, Gradle files, Git history, or build artifacts.
- Use HTTPS, short-lived access tokens, server-side authorization, nonce-based wallet ownership proofs, replay protection, rate limits and audit logs.
- Keep payout signing isolated from the public API and protect it with key management and operational controls.
- Treat all client events and ad completion claims as untrusted until independently verified.
- Report vulnerabilities privately to the repository owner; do not publish exploit details before remediation.
