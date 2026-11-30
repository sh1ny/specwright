"""Attach the checked sw binaries and SHA256SUMS to a GitHub release (standard library only; needs `gh`).

  python cli/tool/attach_release.py --tag vX.Y.Z --version-file VERSION --dist <dir> [--repo owner/name]

Asset contract (C1, ADR 0032): a release carries five binaries named sw-linux-x64, sw-linux-arm64, sw-windows-x64.exe,
sw-macos-arm64 and sw-macos-x64, and one SHA256SUMS file with a line `<sha256>  <name>` for each, sorted by name.
From 0.30.0, THIRD_PARTY_NOTICES.txt is a sixth required asset. --dist holds every required asset and its <name>.sha256 sidecar.

Seal rule (C9): SHA256SUMS is uploaded last and seals the release. A sealed release never changes. On a rerun,
the script verifies the manifest lists exactly the required assets and each hash matches the bytes downloaded
from GitHub, or fails without uploading. Before the seal the assets may be replaced (uploaded with --clobber).
Each asset is downloaded back and compared with the local file before the seal is written.

The VERSION file (read at the tag) must equal the tag without its `v`, else nothing is uploaded.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BINARIES = ["sw-linux-arm64", "sw-linux-x64", "sw-macos-arm64", "sw-macos-x64", "sw-windows-x64.exe"]
NOTICE = "THIRD_PARTY_NOTICES.txt"
SUMS = "SHA256SUMS"
TIMEOUT = 300  # seconds per gh call, so a hung call fails


class Failure(Exception):
    pass


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as data:
        for chunk in iter(lambda: data.read(64 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


class Gh:
    def __init__(self, repo):
        self.exe = shutil.which("gh")
        if not self.exe:
            raise Failure("gh was not found on PATH")
        self.repo = ["--repo", repo] if repo else []

    def run(self, *args):
        try:
            result = subprocess.run([self.exe, *args, *self.repo], capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise Failure("gh %s timed out after %d s" % (" ".join(args[:2]), TIMEOUT))
        if result.returncode:
            raise Failure("gh %s failed (exit %d): %s" % (" ".join(args[:2]), result.returncode, result.stderr.strip()))
        return result.stdout


def download(gh, tag, name, scratch):
    try:
        gh.run("release", "download", tag, "--pattern", name, "--dir", scratch)
    except (Failure, OSError) as error:
        raise Failure("could not download %s from release %s: %s" % (name, tag, error)) from error
    path = Path(scratch) / name
    if not path.is_file():
        raise Failure("%s was not downloaded back from release %s" % (name, tag))
    return path


def download_digest(gh, tag, name, scratch):
    path = download(gh, tag, name, scratch)
    try:
        checksum = digest(path)
        path.unlink()
        return checksum
    except OSError as error:
        raise Failure("could not verify downloaded %s: %s" % (name, error)) from error


def seal_checksums(path, required):
    # One line per required name: 64 hex digits, two spaces, name, one LF.
    max_bytes = sum(67 + len(name) for name in required)
    try:
        with path.open("rb") as manifest:
            raw = manifest.read(max_bytes + 1)
    except OSError as error:
        raise Failure("could not read %s: %s" % (SUMS, error)) from error
    if len(raw) > max_bytes:
        raise Failure("%s is larger than the required asset list" % SUMS)
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    checksums = {}
    known = set(required)
    for line in lines:
        match = re.fullmatch(rb"([0-9a-f]{64})  ([!-~]+)", line)
        if not match:
            raise Failure("%s contains a malformed checksum line" % SUMS)
        name = match[2].decode("ascii")
        if name not in known:
            raise Failure("%s lists unexpected asset %s" % (SUMS, name))
        if name in checksums:
            raise Failure("%s lists %s more than once" % (SUMS, name))
        checksums[name] = match[1].decode("ascii")
    missing = [name for name in required if name not in checksums]
    if missing:
        raise Failure("%s lacks %s" % (SUMS, ", ".join(missing)))
    return checksums


def attach(args):
    version = Path(args.version_file).read_text(encoding="utf-8").strip()
    wanted = args.tag[1:] if args.tag.startswith("v") else args.tag
    if version != wanted:
        raise Failure("tag %s says version %s but VERSION says %s" % (args.tag, wanted, version))

    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise Failure("VERSION must be MAJOR.MINOR.PATCH")
    required = BINARIES + ([NOTICE] if tuple(map(int, version.split("."))) >= (0, 30, 0) else [])

    gh = Gh(args.repo)
    try:
        view = gh.run("release", "view", args.tag, "--json", "assets")
    except Failure as error:
        raise Failure("no release for tag %s: %s" % (args.tag, error))
    present = {asset["name"] for asset in json.loads(view)["assets"]}

    if SUMS in present:
        missing = [name for name in required if name not in present]
        if missing:
            raise Failure("release %s is sealed but lacks %s; notify the release owner"
                          % (args.tag, ", ".join(missing)))
        with tempfile.TemporaryDirectory(prefix="attach-release-") as scratch:
            checksums = seal_checksums(download(gh, args.tag, SUMS, scratch), required)
            for name in required:
                got = download_digest(gh, args.tag, name, scratch)
                if got != checksums[name]:
                    raise Failure("release %s is sealed but %s lists %s for %s, downloaded %s"
                                  % (args.tag, SUMS, checksums[name], name, got))
        print("release %s is sealed and complete; nothing to do" % args.tag)
        return

    dist = Path(args.dist)
    local = {}
    for name in required:
        binary, sidecar = dist / name, dist / (name + ".sha256")
        if not binary.is_file() or not sidecar.is_file():
            raise Failure("%s or %s.sha256 is missing from %s" % (name, name, dist))
        tokens = sidecar.read_text(encoding="utf-8").split()
        actual = digest(binary)
        if not tokens or tokens[0].lower() != actual:
            raise Failure("%s does not match its .sha256 file: file %s, listed %s" % (name, actual, tokens[:1]))
        local[name] = actual

    gh.run("release", "upload", args.tag, *[str(dist / name) for name in required], "--clobber")

    with tempfile.TemporaryDirectory(prefix="attach-release-") as scratch:
        for name in required:
            got = download_digest(gh, args.tag, name, scratch)
            if got != local[name]:
                raise Failure("read-back mismatch for %s: local %s, release %s" % (name, local[name], got))
        sums = Path(scratch) / SUMS
        with open(sums, "w", encoding="utf-8", newline="\n") as handle:
            for name in sorted(required):
                handle.write("%s  %s\n" % (local[name], name))
        gh.run("release", "upload", args.tag, str(sums))
    print("release %s sealed with %d assets" % (args.tag, len(required)))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="attach_release.py")
    parser.add_argument("--tag", required=True)
    parser.add_argument("--version-file", required=True)
    parser.add_argument("--dist", required=True)
    parser.add_argument("--repo")
    args = parser.parse_args(argv)
    try:
        attach(args)
    except Failure as error:
        print("attach_release: %s" % error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
