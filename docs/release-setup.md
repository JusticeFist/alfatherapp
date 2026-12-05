# Release setup (CI/CD and Google Play)

This guide sets up everything the workflows in `.github/workflows/` need, from an empty repository to a published
release. You need it for a new repository or fork, a new maintainer machine, or a rotated key. The pipeline itself
is described in [`CONTRIBUTING.md`](../CONTRIBUTING.md#ci-and-releases). Agents follow the same procedure in
[`.github/skills/play-release-setup/SKILL.md`](../.github/skills/play-release-setup/SKILL.md).

Never commit, print, or paste secret values. Pipe files and passwords straight into `gh secret set`, and delete
downloaded keys afterwards.

## Overview

```mermaid
flowchart LR
  ci[ci.yml: build → tests] --> main
  main -->|Run workflow| version[version + tag]
  version --> build[signed bundles]
  build --> test[tests]
  build --> internal[Play internal + GitHub pre-release]
  test --> gate{approval<br/>play-production}
  internal --> gate
  gate --> prod[Play production + GitHub release]
```

| Kind | Name | Purpose |
| --- | --- | --- |
| Secret | `UPLOAD_KEYSTORE_BASE64` | Base64 of the upload keystore (`.jks`) |
| Secret | `UPLOAD_KEYSTORE_PASSWORD`, `UPLOAD_KEY_PASSWORD` | Keystore and key passwords |
| Secret | `UPLOAD_KEY_ALIAS` | Key alias in the keystore |
| Secret | `PLAY_SERVICE_ACCOUNT_JSON` | JSON key of the Play publishing service account |
| Secret (optional) | `GOOGLE_SERVICES_JSON` | Firebase config with a client for `harrybin.allfather` (enables FCM) |
| Environment | `play-internal` | Internal-test deployment, no protection rules |
| Environment | `play-production` | Production deployment, required reviewer, `main` only |
| Variable (optional) | `PLAY_INTERNAL_TEST_URL` | Tester opt-in link shown in the GitHub release |
| Variable (optional) | `PLAY_PUBLISH_WEAR` | Set to `false` to skip the Wear OS tracks |

## Prerequisites

- GitHub CLI signed in with `repo` and `workflow` scopes (`gh auth login`). If `gh` answers HTTP 401, a stale
  `GH_TOKEN` or `GITHUB_TOKEN` environment variable overrides the login; remove it.
- Owner access to the Play Console developer account and to the Google Cloud project used for the Play API.
- The upload keystore and its password. Keep both outside the repository, in a password manager or private storage.
- Optional: the Google Cloud CLI (`winget install --id Google.CloudSDK -e`). Everything also works in the web
  consoles.

## 1. Create the app in Play Console (once per package)

The Play API cannot create an app or accept its very first bundle.

1. In Play Console, create the app with package `harrybin.allfather`, opt in to Play App Signing, and add the
   Wear OS form factor if the watch app should ship.
2. Build a signed bundle locally in the Dev Container and upload it manually to **Internal testing**.
3. Copy the tester opt-in link from **Internal testing → Testers** for `PLAY_INTERNAL_TEST_URL`.

## 2. Signing secrets

On Windows PowerShell, from any directory:

```powershell
$repo = 'harrybin/alfatherapp'
$jks  = 'C:\path\to\upload-key.jks'   # outside the repository
[Convert]::ToBase64String([IO.File]::ReadAllBytes($jks)) | gh secret set UPLOAD_KEYSTORE_BASE64 -R $repo
gh secret set UPLOAD_KEYSTORE_PASSWORD -R $repo   # prompts for the value
gh secret set UPLOAD_KEY_PASSWORD -R $repo        # prompts for the value
gh secret set UPLOAD_KEY_ALIAS -R $repo           # prompts for the value
```

On Linux or macOS, use `base64 -w0 upload-key.jks | gh secret set UPLOAD_KEYSTORE_BASE64 -R harrybin/alfatherapp`
(`base64 -i upload-key.jks` on macOS).

## 3. Environments and variables

```powershell
$repo = 'harrybin/alfatherapp'
$uid  = gh api users/harrybin --jq .id
gh api -X PUT "repos/$repo/environments/play-internal" --silent
@{ reviewers = @(@{ type = 'User'; id = [int]$uid }); prevent_self_review = $false;
   deployment_branch_policy = @{ protected_branches = $false; custom_branch_policies = $true } } |
  ConvertTo-Json -Depth 5 | gh api -X PUT "repos/$repo/environments/play-production" --input - --silent
gh api -X POST "repos/$repo/environments/play-production/deployment-branch-policies" -f name=main -f type=branch --silent
gh variable set PLAY_INTERNAL_TEST_URL -R $repo -b 'https://play.google.com/apps/internaltest/<id>'
```

With a single maintainer, keep `prevent_self_review` at `false`; otherwise nobody can approve a production release.
With several maintainers, add them as reviewers and enable it.

## 4. Play service account

### Create the account and key

With the Google Cloud CLI:

```powershell
gcloud auth login
$project = '<cloud-project-id>'
gcloud config set project $project
gcloud services enable androidpublisher.googleapis.com
gcloud iam service-accounts create play-publisher --display-name 'Play publisher (GitHub Actions)'
$sa  = "play-publisher@$project.iam.gserviceaccount.com"
$key = Join-Path $env:TEMP 'play-sa.json'
gcloud iam service-accounts keys create $key --iam-account $sa
try { Get-Content -Raw $key | gh secret set PLAY_SERVICE_ACCOUNT_JSON -R harrybin/alfatherapp }
finally { Remove-Item $key -Force }
```

In the Cloud Console instead:

1. **APIs & Services → Library**: enable **Google Play Android Developer API**.
2. **IAM & Admin → Service accounts → Create service account**: name it `play-publisher`. It needs no Cloud roles.
3. Open the account, then **Keys → Add key → Create new key → JSON**.
4. Pipe the downloaded file into `gh secret set PLAY_SERVICE_ACCOUNT_JSON -R harrybin/alfatherapp` and delete it.

Google may block sign-in in browsers controlled by automation tools ("This browser or app may not be secure"). Sign in
in a normal browser, or with `gcloud auth login`.

### Grant Play access

1. Play Console → **Users and permissions → Invite new users**.
2. Enter the service-account e-mail address.
3. **App permissions → Add app**: select `harrybin.allfather`, then check only:
   - **Release to production, exclude devices, and use Play App Signing**
   - **Release apps to testing tracks**

   Leave admin, financial, and store-listing rights unchecked.
4. **Apply → Invite user → Send invitation**. Service accounts become **Active** immediately.

Keep one active key per service account, and delete old keys after a rotation.

## 5. Wear OS

The release workflow publishes the watch bundle to `wear:internal` and `wear:production`. If the Wear OS form factor
is not enabled in Play Console, set `gh variable set PLAY_PUBLISH_WEAR -R harrybin/alfatherapp -b false` until it is.

## 6. Verify

1. `gh secret list -R harrybin/alfatherapp` and `gh variable list -R harrybin/alfatherapp` show the entries above.
2. **Actions → Release → Run workflow** on `main`. Use `play_status: draft` until the app has passed its first
   review.
3. `deploy-test` uploads to the internal track and creates a GitHub pre-release with the bundles.
4. Approve `deploy-production`. The same version codes are promoted to production, and the GitHub release becomes
   the latest release.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `gh` returns HTTP 401 | Remove the `GH_TOKEN` and `GITHUB_TOKEN` environment variables |
| Play API: `The caller does not have permission` | Check the service-account invitation and its app permissions |
| Play API: `Package not found` | Upload the first bundle manually (step 1) |
| `APK specifies a version code that has already been used` | Version codes come from tags; delete stray `vX.Y.Z` tags only after checking Play |
| Wear upload fails | Enable the Wear OS form factor, or set `PLAY_PUBLISH_WEAR=false` |
| Build fails on `google-services.json` | `GOOGLE_SERVICES_JSON` needs a client for `harrybin.allfather` |
