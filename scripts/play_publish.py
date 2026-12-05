"""Publishes AllFather to Google Play with the Play Developer API.

  upload:  uploads the phone (and optional watch) bundles plus R8 mappings and releases them on test tracks.
  promote: assigns the already uploaded version codes to the production tracks, so production gets the exact
           artifact that was tested; nothing is rebuilt or re-uploaded.

Credentials come from the PLAY_SERVICE_ACCOUNT_JSON environment variable (the service account key's JSON text);
the key is never written to disk or printed. Used by .github/workflows/release.yml."""
import argparse
import json
import os

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPE = "https://www.googleapis.com/auth/androidpublisher"


def service():
    info = json.loads(os.environ["PLAY_SERVICE_ACCOUNT_JSON"])
    creds = service_account.Credentials.from_service_account_info(info, scopes=[SCOPE])
    return build("androidpublisher", "v3", credentials=creds, cache_discovery=False)


def release(track, code, name, status, notes):
    body = {"name": name, "versionCodes": [str(code)], "status": status}
    if notes:
        body["releaseNotes"] = [{"language": "en-US", "text": notes[:500]}]
    return {"track": track, "releases": [body]}


def upload_bundle(edits, package, edit_id, bundle, mapping):
    media = MediaFileUpload(bundle, mimetype="application/octet-stream", resumable=True)
    code = edits.bundles().upload(packageName=package, editId=edit_id, media_body=media).execute()["versionCode"]
    if mapping and os.path.exists(mapping):
        edits.deobfuscationfiles().upload(
            packageName=package, editId=edit_id, apkVersionCode=code, deobfuscationFileType="proguard",
            media_body=MediaFileUpload(mapping, mimetype="application/octet-stream", resumable=True),
        ).execute()
    print(f"uploaded {os.path.basename(bundle)} as version code {code}")
    return code


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["upload", "promote"])
    p.add_argument("--package", required=True)
    p.add_argument("--name", required=True, help="release name shown in Play Console")
    p.add_argument("--status", default="completed", choices=["completed", "draft"])
    p.add_argument("--notes", default="")
    p.add_argument("--phone-track", required=True)
    p.add_argument("--phone-bundle")
    p.add_argument("--phone-mapping")
    p.add_argument("--phone-code", type=int)
    p.add_argument("--wear-track")
    p.add_argument("--wear-bundle")
    p.add_argument("--wear-mapping")
    p.add_argument("--wear-code", type=int)
    a = p.parse_args()

    edits = service().edits()
    edit_id = edits.insert(packageName=a.package, body={}).execute()["id"]
    targets = [(a.phone_track, a.phone_bundle, a.phone_mapping, a.phone_code)]
    if a.wear_track:
        targets.append((a.wear_track, a.wear_bundle, a.wear_mapping, a.wear_code))
    for track, bundle, mapping, code in targets:
        if a.command == "upload":
            if not bundle:
                p.error(f"upload needs a bundle for {track}")
            code = upload_bundle(edits, a.package, edit_id, bundle, mapping)
        elif code is None:
            p.error(f"promote needs a version code for {track}")
        edits.tracks().update(
            packageName=a.package, editId=edit_id, track=track, body=release(track, code, a.name, a.status, a.notes)
        ).execute()
        print(f"{track}: version code {code} ({a.status})")
    edits.commit(packageName=a.package, editId=edit_id).execute()
    print("edit committed")


if __name__ == "__main__":
    main()
