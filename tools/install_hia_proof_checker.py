"""Install only the SHA-pinned Lean checker and reviewed support files privately.

The complete official archive is authenticated before tar sees it. No system
directory, shell configuration or existing installation is modified. This is a
verification dependency, not a dependency of delivered HIA machine code.

Transient acquisition errors get at most three attempts within 120 seconds total,
with the original 30-second socket timeout. A parent-owned download process is
killed and reaped on expiry; its cleanup allowance is three seconds. Authentication,
extraction, local --archive handling and proof/solver budgets are not retried.
"""
from __future__ import annotations

import argparse
import http.client
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024

# Dependency acquisition has its own bound; proof and solver budgets are unchanged.
DOWNLOAD_MAX_ATTEMPTS = 3
DOWNLOAD_WALL_SECONDS = 120
DOWNLOAD_SOCKET_SECONDS = 30
DOWNLOAD_RETRY_DELAYS = (1, 2)
DOWNLOAD_CLEANUP_SECONDS = 3
_TRANSIENT_HTTP = frozenset((408, 429, 500, 502, 503, 504))


def _transient_download_error(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code in _TRANSIENT_HTTP
    if isinstance(error, urllib.error.URLError):
        error = error.reason
    return isinstance(error, (TimeoutError, ConnectionError, http.client.IncompleteRead))


def _download_once(url, descriptor):
    total = 0
    with os.fdopen(descriptor, "wb") as output:
        with urllib.request.urlopen(url, timeout=DOWNLOAD_SOCKET_SECONDS) as response:
            declared = response.headers.get("Content-Length")
            expected = None if declared is None else int(declared)
            if expected is not None and not 0 <= expected <= MAX_ARCHIVE_BYTES:
                raise ValueError("Lean archive exceeds the installation byte budget")
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_ARCHIVE_BYTES:
                    raise ValueError("Lean archive exceeds the installation byte budget")
                output.write(chunk)
            if expected is not None and total < expected:
                raise http.client.IncompleteRead(b"", expected - total)


def _download_child(url, descriptor):
    # Only the parent-created descriptor is used, never a caller pathname.
    try:
        _download_once(url, descriptor)
        result = {"ok": True}
    except Exception as error:
        result = {"ok": False, "retryable": _transient_download_error(error),
                  "kind": type(error).__name__, "message": str(error)[:1024]}
    print(json.dumps(result, sort_keys=True), flush=True)


def _download_attempt(url, descriptor, deadline):
    # Enforce wall time during DNS and slow streams, independently of socket timeouts.
    child = subprocess.Popen(
        [sys.executable, "-I", "-B", str(Path(__file__).resolve()),
         "--download-child", url, str(descriptor)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        pass_fds=(descriptor,), start_new_session=True)
    try:
        stdout, stderr = child.communicate(timeout=max(0, deadline - time.monotonic()))
    except BaseException:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=DOWNLOAD_CLEANUP_SECONDS)
        raise
    finally:
        child.stdout.close()
        child.stderr.close()
    if time.monotonic() > deadline:
        raise subprocess.TimeoutExpired(child.args, DOWNLOAD_WALL_SECONDS)
    if child.returncode != 0 or len(stdout) > 16384 or len(stderr) > 16384:
        raise RuntimeError("Lean download child did not complete its bounded result")
    result = json.loads(stdout)
    if type(result) is dict and set(result) == {"ok"} and result["ok"] is True:
        return result
    if (type(result) is not dict
            or set(result) != {"ok", "retryable", "kind", "message"}
            or result["ok"] is not False or type(result["retryable"]) is not bool
            or type(result["kind"]) is not str or type(result["message"]) is not str):
        raise RuntimeError("Lean download child result is invalid")
    return result


def _discard_download_attempt(source, identity):
    try:
        current = source.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != identity:
        raise RuntimeError("private Lean download pathname changed; refusing to remove it")
    source.unlink()


def _download_archive(url, source):
    deadline = time.monotonic() + DOWNLOAD_WALL_SECONDS
    for attempt in range(1, DOWNLOAD_MAX_ATTEMPTS + 1):
        if deadline - time.monotonic() <= 0:
            raise TimeoutError("Lean archive exceeded its total download wall budget")
        descriptor = os.open(source, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
        info = os.fstat(descriptor)
        identity = (info.st_dev, info.st_ino)
        try:
            try:
                result = _download_attempt(url, descriptor, deadline)
            except subprocess.TimeoutExpired:
                raise TimeoutError("Lean archive exceeded its total download wall budget") from None
        except BaseException:
            _discard_download_attempt(source, identity)
            raise
        finally:
            os.close(descriptor)
        if result["ok"] is True:
            return
        _discard_download_attempt(source, identity)
        message = result["message"]
        if not result["retryable"]:
            if result["kind"] == "ValueError":
                raise ValueError(message)
            raise RuntimeError("Lean archive download refused: " + message)
        if attempt == DOWNLOAD_MAX_ATTEMPTS:
            raise RuntimeError(f"Lean archive download failed after {attempt} attempts: {message}")
        delay = DOWNLOAD_RETRY_DELAYS[attempt - 1]
        if deadline - time.monotonic() <= delay:
            raise TimeoutError("Lean archive exceeded its total download wall budget")
        print(f"Lean archive transient download failure; retry {attempt + 1}/"
              f"{DOWNLOAD_MAX_ATTEMPTS}: {message}", file=sys.stderr, flush=True)
        time.sleep(delay)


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
                _download_archive(lock["url"], source)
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
    if len(sys.argv) == 4 and sys.argv[1] == "--download-child":
        _download_child(sys.argv[2], int(sys.argv[3]))
    else:
        main()
