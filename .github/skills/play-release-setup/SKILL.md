---
name: play-release-setup
description: "Set up or repair the GitHub secrets, environments, variables, and Google Play service account that the CI/CD release workflow needs, for example on a new machine or after a key rotation."
---

# Play release setup

Use this skill when `.github/workflows/release.yml` fails for missing credentials, or when you prepare a new machine
or repository fork for releases. The human-readable guide is `docs/release-setup.md`; keep both in sync. Never print, log, commit, or paste secret values; pipe them straight into `gh`.

## Fixed facts

- Play package: `harrybin.allfather` (phone and Wear OS share it and the signing key).
- Play developer account ID: `5249098369448623364`.
- Google Cloud project for the Play API: `rising-field-516422-s3` (display name "Hermes").
- Upload key: `G:\My Drive\AllFatherPlayTest\upload-key.jks`, alias `allfather-upload`. The store password and the key
  password are the same. `upload-password.dpapi` next to it is a `ConvertFrom-SecureString` string that only the
  creating Windows user can decrypt. On another machine, get the password from the password manager instead.
  `upload-key-portable.p12` uses a separate, user-chosen password.

## What the workflow expects

| Kind | Name | Value |
| --- | --- | --- |
| Secret | `UPLOAD_KEYSTORE_BASE64` | Base64 of `upload-key.jks` |
| Secret | `UPLOAD_KEYSTORE_PASSWORD`, `UPLOAD_KEY_PASSWORD` | Upload key password |
| Secret | `UPLOAD_KEY_ALIAS` | `allfather-upload` |
| Secret | `PLAY_SERVICE_ACCOUNT_JSON` | Service-account JSON key with Play release rights |
| Secret (optional) | `GOOGLE_SERVICES_JSON` | Firebase config with a client for `harrybin.allfather` |
| Environment | `play-internal` | No protection rules |
| Environment | `play-production` | Required reviewer `harrybin`, self-review allowed, branch `main` only |
| Variable | `PLAY_INTERNAL_TEST_URL` | `https://play.google.com/apps/internaltest/4701115171671631569` |
| Variable (optional) | `PLAY_PUBLISH_WEAR` | `false` until Wear OS is enabled in Play Console |

## Pitfalls

- **gh returns HTTP 401:** a stale `GH_TOKEN` environment variable overrides the keyring login. Run
  `Remove-Item Env:\GH_TOKEN,Env:\GITHUB_TOKEN -ErrorAction SilentlyContinue` in the same command, or remove the
  variable permanently.
- **Google rejects the sign-in ("This browser or app may not be secure"):** Google blocks sign-in in browsers driven
  over the Chrome DevTools protocol. An agent must not type credentials anyway. Open the page in the Playwright MCP
  browser and let the user sign in there manually, or use the Google Cloud CLI (`gcloud auth login` opens the
  normal browser).
- **Self-review:** with a single maintainer, `prevent_self_review` must stay `false`, or no one can approve a
  production release.
- **First upload:** the Play API cannot create an app. The first bundle of a new package must be uploaded manually in
  Play Console.

## 1. Signing secrets (Windows PowerShell)

```powershell
Remove-Item Env:\GH_TOKEN,Env:\GITHUB_TOKEN -ErrorAction SilentlyContinue
$repo = 'harrybin/alfatherapp'; $dir = 'G:\My Drive\AllFatherPlayTest'; $b = [IntPtr]::Zero
try {
  [Convert]::ToBase64String([IO.File]::ReadAllBytes("$dir\upload-key.jks")) | gh secret set UPLOAD_KEYSTORE_BASE64 -R $repo
  $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR((Get-Content -LiteralPath "$dir\upload-password.dpapi" | ConvertTo-SecureString))
  [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) | gh secret set UPLOAD_KEYSTORE_PASSWORD -R $repo
  [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) | gh secret set UPLOAD_KEY_PASSWORD -R $repo
  'allfather-upload' | gh secret set UPLOAD_KEY_ALIAS -R $repo
} finally { if ($b -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) } }
gh secret list -R $repo
```

If the DPAPI file cannot be decrypted (new machine or user), run
`gh secret set UPLOAD_KEYSTORE_PASSWORD -R harrybin/alfatherapp` without input; it prompts for the value.

## 2. Environments and variables

```powershell
$repo = 'harrybin/alfatherapp'; $uid = gh api users/harrybin --jq .id
gh api -X PUT "repos/$repo/environments/play-internal" --silent
@{ reviewers = @(@{ type = 'User'; id = [int]$uid }); prevent_self_review = $false;
   deployment_branch_policy = @{ protected_branches = $false; custom_branch_policies = $true } } |
  ConvertTo-Json -Depth 5 | gh api -X PUT "repos/$repo/environments/play-production" --input - --silent
gh api -X POST "repos/$repo/environments/play-production/deployment-branch-policies" -f name=main -f type=branch --silent
gh variable set PLAY_INTERNAL_TEST_URL -R $repo -b 'https://play.google.com/apps/internaltest/4701115171671631569'
```

## 3. Play service account

With the Google Cloud CLI (`winget install --id Google.CloudSDK -e`, then a new terminal):

```powershell
gcloud auth login                       # sign in with the Play Console owner account
$project = 'rising-field-516422-s3'
gcloud config set project $project
gcloud services enable androidpublisher.googleapis.com
gcloud iam service-accounts create play-publisher --display-name 'Play publisher (GitHub Actions)'
$sa = "play-publisher@$project.iam.gserviceaccount.com"
$key = Join-Path $env:TEMP 'play-sa.json'
gcloud iam service-accounts keys create $key --iam-account $sa
try { Get-Content -Raw $key | gh secret set PLAY_SERVICE_ACCOUNT_JSON -R harrybin/alfatherapp }
finally { Remove-Item $key -Force }
```

Without the CLI, do the same in Cloud Console: enable "Google Play Android Developer API", create the service account
under **IAM & Admin → Service accounts**, add a JSON key under **Keys**, pipe the downloaded file into
`gh secret set`, and delete the file.

Then grant Play access. In Play Console, open **Users and permissions**, choose **Invite new users**, and enter the
service-account e-mail. Under **App permissions**, add `harrybin.allfather` and check only "Release to production,
exclude devices, and use Play App Signing" and "Release apps to testing tracks" (German UI: "Produktionsversionen
veröffentlichen …" and "Apps in Test-Tracks veröffentlichen"); no admin or financial rights. Click **Apply**, then
**Invite user** and confirm **Send invitation**. Service-account invitations take effect immediately (status
"Active").

In automated browsers, a programmatically filled e-mail field can leave **Invite user** disabled; click into the
field and press Tab to trigger validation. Checkbox clicks may not register; click the label text instead.

Keep one active key per service account (`gcloud iam service-accounts keys list --iam-account $sa`). Deleting old
keys needs explicit approval.

## 4. Verify

- `gh secret list -R harrybin/alfatherapp` shows all secrets above.
- Run **Release** (`release.yml`) via workflow dispatch; `deploy-test` must upload to the internal track.
