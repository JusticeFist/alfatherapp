"""Compute release version outputs from a bump or an existing vX.Y.Z tag."""
import argparse
import pathlib
import re
import subprocess

SEMVER = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def parse_tag(tag):
    match = SEMVER.fullmatch(tag)
    if not match:
        raise ValueError(f"invalid release tag: {tag!r}")
    return tuple(map(int, match.groups()))


def latest():
    tags = subprocess.run(["git", "tag", "--list", "v*"], capture_output=True, text=True, check=True).stdout.split()
    versions = [parse_tag(tag) for tag in tags if SEMVER.fullmatch(tag)]
    if versions:
        return max(versions)
    gradle = pathlib.Path(__file__).resolve().parent.parent.joinpath("app", "build.gradle.kts").read_text(encoding="utf-8")
    match = re.search(r'getOrElse\("(\d+)\.(\d+)\.(\d+)"\)', gradle)
    if not match:
        raise ValueError("no release tag and no default versionName in app/build.gradle.kts")
    return tuple(map(int, match.groups()))


def bump(version, part):
    major, minor, patch = version
    if part == "major":
        return major + 1, 0, 0
    if part == "minor":
        return major, minor + 1, 0
    if part == "patch":
        return major, minor, patch + 1
    raise ValueError(f"unknown bump: {part!r}")


def outputs(version):
    major, minor, patch = version
    if major > 2000 or minor > 99 or patch > 99:
        raise ValueError("version out of range for the Play version-code scheme")
    code = major * 1_000_000 + minor * 10_000 + patch * 100
    if code <= 0:
        raise ValueError("Play version codes must be positive")
    name = f"{major}.{minor}.{patch}"
    return {"version": name, "tag": f"v{name}", "version_code": code, "wear_version_code": code + 1}


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--bump", choices=["patch", "minor", "major"])
    group.add_argument("--tag")
    args = parser.parse_args()
    try:
        version = parse_tag(args.tag) if args.tag else bump(latest(), args.bump)
        for key, value in outputs(version).items():
            print(f"{key}={value}")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
