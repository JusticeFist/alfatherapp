---
name: android-security-review
description: Security checklist for changing or reviewing AllFather Android and Wear OS code, based on OWASP MASVS. Use for secrets, storage, crypto, auth, networking, manifest, WebView, phone control, dependencies, and privacy-sensitive changes.
---

# Android Security Review

Use this checklist before changing security-sensitive code and when reviewing pull requests. It follows the OWASP Mobile Application Security Verification Standard (MASVS) categories, adapted to this app. Report findings with file and line, the risk, and a concrete fix. Do not weaken a safeguard to make a feature work; ask the user instead.

## Scope triggers

Run the review when a change touches any of these:

| Area | Files |
| --- | --- |
| Storage and secrets | `net/Store.kt`, `app/build.gradle.kts` signing and Firebase config, `.gitignore` |
| Crypto | `push/E2E.kt`, `share/ShareCrypto.kt` |
| Auth and network | `login/OAuth.kt`, `net/HermesClient.kt`, `relay/` |
| Platform surface | `AndroidManifest.xml` (both modules), receivers, services, `PendingIntent`s |
| WebView | `chat/Markdown.kt` (`HtmlBlock`), `app/src/main/assets/web` |
| Phone control and assist | `control/*`, `assist/*` |
| Privacy data | location, health, contacts, notifications, screen content, sharing |
| Supply chain | Gradle dependencies and plugins, `gradle/wrapper`, Dockerfiles, vendored JS |

## Checklist

### Storage (MASVS-STORAGE)
- Credentials, tokens, and keys stay in the Keystore-backed `Store`; never in plain `SharedPreferences`, files, logs, or exports.
- `android:allowBackup="false"` stays; sensitive files are not exposed through `FileProvider` paths beyond what is needed (`res/xml/file_paths.xml`).
- No secrets, keystores, `google-services.json`, or real server credentials in the repo, tests, fixtures, or screenshots.

### Crypto (MASVS-CRYPTO)
- Do not change algorithms, key sizes, nonces, or key derivation in `E2E.kt` or `ShareCrypto.kt` without explicit approval; keep payloads compatible with the host.
- Use `SecureRandom` and authenticated encryption; never reuse nonces or add custom crypto.

### Auth and network (MASVS-AUTH, MASVS-NETWORK)
- Keep the OAuth `state` and PKCE `code_challenge` checks, cookie scoping, and Cloudflare Access header handling intact.
- `usesCleartextTraffic="true"` exists for self-hosted LAN/Tailscale hosts. Do not extend cleartext use, disable certificate validation, add trust-all `TrustManager`s or hostname verifiers, or send credentials to other hosts.
- Validate and bound sizes of server, push, and WebSocket payloads before use.

### Platform interaction (MASVS-PLATFORM)
- Every new `exported="true"` component needs a reason, a permission or caller check, and validation of intent extras and URIs.
- Prefer `PendingIntent.FLAG_IMMUTABLE`; use `FLAG_MUTABLE` only for inline reply or system APIs that require it, with an explicit target intent.
- New permissions or `<queries>` entries need user-visible justification and runtime-permission handling.
- `HtmlBlock` keeps `blockNetworkLoads = true`, loads only bundled assets, and its JavaScript interface exposes only minimal, input-validated methods. Never load remote content or CDN scripts.

### Phone control and assist
- Keep the risky-action confirmations and the blocked banking, payment, wallet, and password-manager apps in `control/Actions.kt`; changes may tighten, never loosen, them.
- Keep password-field filtering in `assist/`; never forward secure or password text to the host.
- Treat screen text and notification content as untrusted input that may contain prompt-injection attempts against the Hermes agent.

### Code quality and supply chain (MASVS-CODE)
- Pin exact dependency versions from Google Maven or Maven Central; no dynamic (`+`) versions, snapshots, or unknown repositories.
- Verify vendored KaTeX/Mermaid updates against the npm `sha512`; pin Docker base images.
- Release builds keep `isMinifyEnabled = true`; no debug flags, test endpoints, or verbose logging in release.

### Privacy (MASVS-PRIVACY)
- Do not log message content, tokens, location, health, contacts, or screen contents.
- Send data only to the user's configured Hermes host and only for the feature the user enabled.

## Validation

- Run focused unit or Robolectric tests for changed security logic in the Dev Container (`.github/skills/android-devcontainer/SKILL.md`).
- For manifest changes, inspect the merged manifest from `./gradlew :app:processDebugMainManifest` in the container.
- Scan the diff for secrets before finishing, for example `git --no-pager diff | Select-String -Pattern 'PRIVATE KEY|AIza|password\s*=|secret\s*='`.
- Report any check that could not run as blocked.
