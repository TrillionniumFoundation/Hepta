"""Install only the SHA-pinned Lean checker and reviewed support files privately.

The complete official archive is authenticated before tar sees it. No system
directory, shell configuration or existing installation is modified. This is a
verification dependency, not a dependency of delivered HIA machine code.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024


def digest(path):
    result = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def install(destination, *, archive=None):
    lock = json.loads((ROOT / "formal/toolchain-lock.json").read_bytes())
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        with tempfile.TemporaryDirectory(prefix=".download-", dir=destination) as temporary:
            source = Path(temporary) / "lean.tar.zst"
            if archive is None:
                total = 0
                with urllib.request.urlopen(lock["url"], timeout=30) as response, source.open("xb") as output:
                    while chunk := response.read(1024 * 1024):
                        total += len(chunk)
                        if total > MAX_ARCHIVE_BYTES:
                            raise ValueError("Lean archive exceeds the installation byte budget")
                        output.write(chunk)
            else:
                # tar must never reopen the caller's mutable pathname after
                # authentication. Hash and extract only our private copy.
                total = 0
                descriptor = os.open(archive, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
                with os.fdopen(descriptor, "rb") as incoming, source.open("xb") as output:
                    info = os.fstat(incoming.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ARCHIVE_BYTES:
                        raise ValueError("expected a bounded regular Lean release archive")
                    while chunk := incoming.read(1024 * 1024):
                        total += len(chunk)
                        if total > MAX_ARCHIVE_BYTES:
                            raise ValueError("expected a bounded Lean release archive")
                        output.write(chunk)
            if digest(source) != lock["archive_sha256"]:
                raise ValueError("Lean release archive SHA-256 differs from the lock")
            prefix = "lean-" + lock["version"] + "-linux/"
            listing = subprocess.check_output(["tar", "--zstd", "-tf", str(source)], text=True).splitlines()
            members = {prefix + "bin/lean"}
            members.update(prefix + "lib/lean/" + name for name in
                           (ROOT / "formal/proof-dependencies.txt").read_text().splitlines()
                           if name and not name.startswith("#"))
            members.update(name for name in listing
                           if name.startswith(prefix + "lib/") and ".so" in Path(name).name)
            if not members <= set(listing) or any(".." in Path(name).parts for name in members):
                raise ValueError("pinned proof support is missing from the archive")
            subprocess.run(["tar", "--zstd", "-xf", str(source), "--no-same-owner",
                            "-C", str(destination), *sorted(members)], check=True)
            executable = destination / prefix / "bin/lean"
            if digest(executable) != lock["lean_binary_sha256"]:
                raise ValueError("installed Lean executable differs from the lock")
            result = {"schema": "hepta.hia.proof-checker-installation.v1",
                      "executable": str(executable), "lean_binary_sha256": digest(executable),
                      "archive_sha256": lock["archive_sha256"], "installed_files": len(members)}
            (destination / "installation.json").write_text(json.dumps(result, indent=2) + "\n")
            return result
    except BaseException:
        # This invocation created destination exclusively; no pre-existing
        # installation can enter this cleanup path.
        shutil.rmtree(destination)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--archive", help="reuse an existing complete release archive; still verify its SHA-256")
    args = parser.parse_args()
    print(json.dumps(install(args.destination, archive=args.archive), sort_keys=True))


if __name__ == "__main__":
    main()
