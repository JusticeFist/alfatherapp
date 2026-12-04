---
name: project-ai-guardrails
description: Apply AllFather project guardrails for material technology, design, behavior, or protocol decisions in the Android and Wear OS app, and when recording durable user corrections.
---

# Project AI Guardrails

Use this skill for decisions that affect long-term maintainability, product behavior, compatibility with Hermes hosts, user experience, battery, or APK size. The always-on rules are in `.github/copilot-instructions.md`; this skill provides the procedure.

## Before making a material decision

1. Read the affected code, tests, `CONTRIBUTING.md`, and related skills before proposing a change.
2. Identify what must be preserved: the existing Compose components and themes, the host plugin protocol (`conduit_*`), JSON wire formats, persisted storage keys, notification channels, and the `app`/`wear` module boundaries.
3. Check whether the request explicitly authorizes the change. Ask for approval before you:
   - add a dependency, Gradle plugin, Google Play or Firebase service, native library, or new module;
   - change `compileSdk`, `targetSdk`, `minSdk`, the Java/Kotlin toolchain, or the Dev Container base;
   - change protocol, storage, or migration behavior that existing installs or hosts rely on.
   For each, present the need, alternatives, and APK-size, privacy, security, performance, and maintenance trade-offs.
4. If the change touches security-sensitive code or the platform surface, also follow `.github/skills/android-security-review/SKILL.md`.

## While implementing

- Keep changes narrow; do not refactor or restyle unrelated screens.
- Use coroutines off the main thread; reuse the existing `HermesClient`, WebSocket, and caches instead of adding parallel requests or polling.
- Put user-facing text in string resources and update `values`, `values-es`, and `values-de` together.
- Keep phone and Wear behavior consistent when a feature exists in both modules.
- Add focused JUnit or Robolectric tests for changed logic and run them in the Dev Container (`.github/skills/android-devcontainer/SKILL.md`).
- Update directly affected documentation in the same change.

## Recording user corrections

Follow a correction immediately. If the user says not to repeat an approach, record the general, verified lesson in the narrowest relevant instruction or skill in neutral English. Do not duplicate existing rules or store one-off preferences or personal details.

## Completion check

- The change follows existing patterns, or the approved deviation is explained.
- `python scripts/check_strings.py` passes when strings changed.
- The smallest relevant Gradle tests ran in the Dev Container, or validation is reported as blocked.
- Documentation and guidance are current; nothing was committed, pushed, or released without a request.
