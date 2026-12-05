"""Upload bundles to Play internal testing or promote tested version codes."""
import argparse
import json
import os
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/androidpublisher"


def service():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    info = json.loads(os.environ["PLAY_SERVICE_ACCOUNT_JSON"])
    creds = service_account.Credentials.from_service_account_info(info, scopes=[SCOPE])
    return build("androidpublisher", "v3", credentials=creds, cache_discovery=False)


def upload_bundle(edits, package, edit_id, bundle, mapping, expected):
    from googleapiclient.http import MediaFileUpload

    code = edits.bundles().upload(packageName=package, editId=edit_id,
                                  media_body=MediaFileUpload(bundle, mimetype="application/octet-stream", resumable=True)).execute()["versionCode"]
    if code != expected:
        raise ValueError(f"bundle version code {code} does not match expected {expected}")
    edits.deobfuscationfiles().upload(
        packageName=package, editId=edit_id, apkVersionCode=code, deobfuscationFileType="proguard",
        media_body=MediaFileUpload(mapping, mimetype="application/octet-stream", resumable=True),
    ).execute()
    return code


def release(track, code, name, status, notes):
    body = {"name": name, "versionCodes": [str(code)], "status": status}
    if notes:
        body["releaseNotes"] = [{"language": "en-US", "text": notes}]
    return {"track": track, "releases": [body]}


def track_has_code(track, code, status=None):
    return any((status is None or release.get("status") == status) and str(code) in release.get("versionCodes", [])
               for release in track.get("releases", []))


def publish(edits, args):
    targets = [("internal", "production", args.phone_bundle, args.phone_mapping, args.phone_code)]
    if args.wear:
        targets.append(("wear:internal", "wear:production", args.wear_bundle, args.wear_mapping, args.wear_code))

    if args.command == "upload":
        for _, _, bundle, mapping, _ in targets:
            if not bundle or not mapping or not Path(bundle).is_file() or not Path(mapping).is_file():
                raise ValueError("each selected bundle and its R8 mapping must exist")
    edit_id = edits.insert(packageName=args.package, body={}).execute()["id"]

    if args.command == "promote":
        for source, _, _, _, code in targets:
            track = edits.tracks().get(packageName=args.package, editId=edit_id, track=source).execute()
            if not track_has_code(track, code, "completed"):
                raise ValueError(f"version code {code} is not a completed release on {source}")
    else:
        tracks = edits.tracks().list(packageName=args.package, editId=edit_id).execute().get("tracks", [])
        by_name = {track["track"]: track for track in tracks}
        present = [track_has_code(by_name.get(source, {}), code) for source, _, _, _, code in targets]
        if all(present):
            if not all(track_has_code(by_name.get(source, {}), code, args.status) for source, _, _, _, code in targets):
                raise ValueError("the existing internal release has a different status")
            print("Selected version codes are already on the internal tracks")
            return
        if any(present):
            raise ValueError("only some selected version codes are already on internal tracks")

    for source, destination, bundle, mapping, code in targets:
        if args.command == "upload":
            upload_bundle(edits, args.package, edit_id, bundle, mapping, code)
            track = source
        else:
            track = destination
        edits.tracks().update(packageName=args.package, editId=edit_id, track=track,
                              body=release(track, code, args.name, args.status, args.notes)).execute()
        print(f"{track}: version code {code} ({args.status})")
    edits.commit(packageName=args.package, editId=edit_id).execute()
    print("Play edit committed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["upload", "promote"])
    parser.add_argument("--package", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--status", choices=["completed", "draft"], default="completed")
    parser.add_argument("--notes", default="")
    parser.add_argument("--phone-code", required=True, type=int)
    parser.add_argument("--phone-bundle")
    parser.add_argument("--phone-mapping")
    parser.add_argument("--wear", action="store_true")
    parser.add_argument("--wear-code", type=int)
    parser.add_argument("--wear-bundle")
    parser.add_argument("--wear-mapping")
    args = parser.parse_args()
    if args.phone_code <= 0 or (args.wear and (args.wear_code is None or args.wear_code <= 0)):
        parser.error("selected version codes must be positive")
    if len(args.notes) > 500:
        parser.error("release notes must be at most 500 characters")
    if args.command == "promote" and args.status != "completed":
        parser.error("production promotion requires completed status")
    publish(service().edits(), args)


if __name__ == "__main__":
    main()
