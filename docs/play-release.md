# Google Play release automation

The manually dispatched **Play release** workflow builds the upstream `app.allfather` package. It depends on the
Dev Container/CI contribution and a string checker that handles non-translatable resources correctly. Do not merge
this workflow until both prerequisites are available on the default branch. The workflow never runs automatically
on a push.

## One-time setup

1. Create the phone app in Play Console and upload its first signed bundle manually. The Play API cannot create the
   app or accept its first upload. If using the watch app, enable its Wear OS form factor and use the same signing
   key for phone and watch.
2. Create GitHub environments `play-build`, `play-internal` and `play-production`. Configure **required reviewers**
   on `play-production`; the workflow refuses promotion if no reviewers are configured. Restrict its deployment
   branches to `main` and restrict who can dispatch workflows. GitHub plan and repository visibility determine
   whether environment protection is available. Administrators can change or bypass protections, so protect the
   repository settings as well.
3. Add these environment secrets using GitHub settings or `gh secret set --env <environment>`. Keep credential
   values and keystores outside the repository; never paste them into issues, logs, or chat.

   | Environment | Secret | Purpose |
   | --- | --- | --- |
   | `play-build` | `UPLOAD_KEYSTORE_BASE64` | Base64-encoded Play upload keystore |
   | `play-build` | `UPLOAD_KEYSTORE_PASSWORD`, `UPLOAD_KEY_ALIAS`, `UPLOAD_KEY_PASSWORD` | Signing credentials |
   | `play-build` | `GOOGLE_SERVICES_JSON` | Firebase configuration for `app.allfather`, required when Firebase is enabled |
   | `play-internal` | `PLAY_SERVICE_ACCOUNT_JSON` | Google Play API service-account key with test-track permissions |
   | `play-production` | `PLAY_SERVICE_ACCOUNT_JSON` | Google Play API service-account key with production release permissions |

   Use separate, least-privileged service accounts for testing and production where possible. Enable the Google Play
   Android Developer API in the appropriate Google Cloud project and grant each account only its necessary Play
   Console app permissions. Store keys securely and rotate them according to your security policy. The build uses
   temporary files on the hosted runner and removes them after the build; the public GitHub prerelease contains
   signed bundles, R8 mappings and checksums, but no signing material.
4. Verify that every next generated version code is greater than all codes already used on Play. The workflow
   derives the next `vX.Y.Z` tag from existing repository tags and calculates phone code
   `X * 1000000 + Y * 10000 + Z * 100`, with watch code one higher. Minor and patch are limited to 99. Tags alone
   cannot reveal versions previously uploaded manually. Never reuse a Play version code.

## Internal testing

Dispatch **Play release** on `main` with `operation=upload-internal` and the desired `bump`. Tests complete before
a tag is reserved, bundles are built, or Play is contacted. `publish_wear` defaults to false. Enable it explicitly
only when the Wear form factor and track are ready. `firebase=enabled` requires `GOOGLE_SERVICES_JSON`; choose
`disabled` deliberately only when a release without Firebase push is intended. Use `internal_status=draft` until
Play permits completed releases. Check the Actions run, Play Console, installed phone/watch behavior and the
prerelease artifacts before promoting.

An upload failure after tag reservation leaves the tag reserved. Rerun failed jobs on the same workflow run instead
of deleting tags or starting another version blindly. Upload retries recognize version codes already on the selected
internal tracks; an inconsistent partial selection fails rather than overwriting tracks. If a release was created
but Play upload failed, the prerelease does not imply a successful deployment.

## Production

Dispatch the workflow **again** with `operation=promote-production` and the exact `release_tag`. Select Wear only if
the corresponding watch version was tested. The job checks that the tag is reachable from `main`, has a GitHub
prerelease, and its selected version codes are present on completed internal releases. After the configured
`play-production` reviewer approves, Play promotes those existing codes; nothing is rebuilt or re-uploaded.
Draft internal releases cannot be promoted until they become completed. GitHub marks the prerelease as released
after Play accepts the promotion.

For a bad rollout, use the Play Console to halt it and follow Google's current recovery guidance. Android does not
install an older version code over a newer one; a corrective release generally needs a higher code. If Play succeeds
but updating the GitHub release fails, inspect both systems and rerun the failed job before making manual changes.
