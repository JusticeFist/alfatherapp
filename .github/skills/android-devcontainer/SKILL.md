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

When invoking Gradle through `devcontainer exec`, put the full Gradle command, including any `-P...` options, inside a shell command such as `sh -lc './gradlew :app:assembleDebug -PapplicationId=harrybin.allfather'`. Passing Gradle options as direct `devcontainer exec` arguments can cause the Dev Containers CLI to parse or alter them before Gradle receives them. From Windows PowerShell, the repository helper does this safely: `.\scripts\devcontainer-gradle.ps1 -GradleArgs @(':app:assembleDebug','-PapplicationId=harrybin.allfather')`. The matching Dev Container must already be running.

## Updating an installed app

- Check the installed app's public signing certificate against the built APK before installation. Use SDK
  certificate tools inside the Dev Container; host ADB may deploy the APK and inspect the connected device.
- Windows and Dev Container default debug keystores can differ. Preserve the original signing identity:
  a new container-generated debug key cannot update an app signed by the host's debug key.
- Keep signing material local and gitignored. Password-protected `.p12` and `.pfx` files still contain private
  keys and must not enter Git. Never expose key-file contents or signing passwords in agent output.
- A signature mismatch is not a reason to uninstall automatically. Stop and obtain explicit approval for
  local app-data loss before any uninstall; phone and watch updates must retain compatible signing keys.
- Before replacing the build machine, back up the original private key and certificate chain in
  password-protected PKCS12 format. Verify that the saved password reopens the backup and restores the
  identical private key and certificate. Secure the key file and password separately outside the old
  machine; do not rely on a Windows-DPAPI-only password backup.

If the Dev Container cannot be started or is not available, stop and report validation as blocked. Do not fall back to a host JDK/SDK or claim tests passed without running them in the container.

Do not run `connectedAndroidTest` unless explicitly requested; it uninstalls the app and can remove local sign-in and sharing data.
