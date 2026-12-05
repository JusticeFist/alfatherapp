"""Computes the next release version from the latest vX.Y.Z git tag (or app/build.gradle.kts when there is none).
Usage: python scripts/next_version.py patch|minor|major
Prints GitHub Actions outputs: version, tag, version_code (phone), wear_version_code.
Version codes are major*1_000_000 + minor*10_000 + patch*100 (+1 for the watch), so they always grow with the
version and the phone and watch builds never collide on Play."""
import pathlib
import re
import subprocess
import sys

SEMVER = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def latest():
    tags = subprocess.run(["git", "tag", "--list", "v*"], capture_output=True, text=True, check=True).stdout.split()
    found = sorted(tuple(map(int, m.groups())) for t in tags if (m := SEMVER.match(t)))
    if found:
        return found[-1]
    gradle = pathlib.Path(__file__).resolve().parent.parent.joinpath("app", "build.gradle.kts").read_text(encoding="utf-8")
    m = re.search(r'getOrElse\("(\d+)\.(\d+)\.(\d+)"\)', gradle)
    if not m:
        raise SystemExit("no vX.Y.Z tag and no default versionName in app/build.gradle.kts")
    return tuple(map(int, m.groups()))


def bump(v, part):
    major, minor, patch = v
    if part == "major":
        return major + 1, 0, 0
    if part == "minor":
        return major, minor + 1, 0
    if part == "patch":
        return major, minor, patch + 1
    raise SystemExit(f"unknown bump {part!r}: use patch, minor or major")


def main():
    major, minor, patch = bump(latest(), sys.argv[1] if len(sys.argv) > 1 else "patch")
    if minor > 99 or patch > 99 or major > 2000:
        raise SystemExit("version out of range for the version code scheme")
    code = major * 1_000_000 + minor * 10_000 + patch * 100
    version = f"{major}.{minor}.{patch}"
    print(f"version={version}")
    print(f"tag=v{version}")
    print(f"version_code={code}")
    print(f"wear_version_code={code + 1}")


if __name__ == "__main__":
    main()
