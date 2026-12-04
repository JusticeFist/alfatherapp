---
name: android-devcontainer
description: "Mandatory for Android Gradle builds, tests, lint, or SDK validation in this repository. Run these tasks only in the included Dev Container."
---

# Android Dev Container

Use this skill before running any Android Gradle build, test, lint, or SDK validation in this repository.

## Required environment

- Use the repository's `.devcontainer` through VS Code Dev Containers, GitHub Codespaces, or a compatible Dev Container client.
- The container supplies JDK 21 and Android SDK 37.
- Do not run `./gradlew` or `gradlew.bat` on the host, install host build dependencies, or replace the configured container.

## Workflow

1. Reopen or start the repository in its Dev Container.
2. From the repository root inside the container, run `./gradlew testDebugUnitTest` for unit tests.
3. For a requested build, run the relevant Gradle task in that same container, for example `./gradlew :app:assembleRelease`.
4. Report the exact commands and their results.

If the Dev Container cannot be started or is not available, stop and report validation as blocked. Do not fall back to a host JDK/SDK or claim tests passed without running them in the container.

Do not run `connectedAndroidTest` unless explicitly requested; it uninstalls the app and can remove local sign-in and sharing data.
