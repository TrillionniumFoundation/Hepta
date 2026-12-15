"""Restore the exact retained Lean tool files; never invoke Lean or HIA."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import ssl
import stat
import tarfile
import time
import traceback
import urllib.request
import urllib.parse
import zstandard

ROOT = Path(__file__).resolve().parent
TARGET = Path("/dev/shm/hia-selected-ssa-proof-38b4")
URL = "https://github.com/leanprover/lean4/releases/download/v4.19.0/lean-4.19.0-linux.tar.zst"
ARCHIVE_BYTES = 343842845
ARCHIVE_SHA = "6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe"
MANIFEST_SHA = "2ed4983afe0027c0c87086c504ad091f63f6d9a95d83f3860620e754d5da463e"
RESERVE = 256 * 1024 * 1024

def digest(path):
    value = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
            size += len(chunk)
    return {"bytes": size, "sha256": value.hexdigest()}

result = {"schema": "hepta.audit.selected-main-lean-restore.v1", "ok": False,
          "url": URL, "target": str(TARGET), "lean_or_hia_executed": False}
start = time.monotonic_ns()
try:
    manifest = (ROOT / "TOOLCHAIN.json").read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == MANIFEST_SHA
    rows = json.loads(manifest)["files"]
    assert len(rows) == 781
    expected_bytes = sum(row["bytes"] for row in rows.values())
    assert expected_bytes == 789199536
    assert not TARGET.exists()
    assert shutil.disk_usage(ROOT).free >= ARCHIVE_BYTES + RESERVE
    assert shutil.disk_usage(TARGET.parent).free >= expected_bytes + RESERVE
    archive = ROOT / "lean-4.19.0-linux.tar.zst"
    ca = Path("/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem")
    context = ssl.create_default_context(cafile=str(ca) if ca.is_file() else None)
    request = urllib.request.Request(URL, headers={"User-Agent": "Hepta-formal-tool-restoration/1"})
    sha = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(request, context=context, timeout=60) as response:
        final = urllib.parse.urlsplit(response.url)
        result["download_final_origin"] = final._replace(query="", fragment="").geturl()
        with archive.open("xb") as output:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                assert size <= ARCHIVE_BYTES
                output.write(chunk)
                sha.update(chunk)
            output.flush()
            os.fsync(output.fileno())
    result["archive"] = {"bytes": size, "sha256": sha.hexdigest()}
    assert result["archive"] == {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA}
    TARGET.mkdir(mode=0o700, exist_ok=False)
    destination = TARGET / "toolchain"
    destination.mkdir(mode=0o700)
    restored = {}
    prefix = "lean-4.19.0-linux/"
    with archive.open("rb") as compressed:
        with zstandard.ZstdDecompressor().stream_reader(compressed) as decoded:
            with tarfile.open(fileobj=decoded, mode="r|") as container:
                for member in container:
                    if not member.name.startswith(prefix):
                        continue
                    relative = member.name[len(prefix):]
                    if relative not in rows:
                        continue
                    assert relative not in restored and member.isfile()
                    assert not Path(relative).is_absolute() and ".." not in Path(relative).parts
                    expected = rows[relative]
                    assert member.size == expected["bytes"]
                    path = destination / relative
                    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    value = hashlib.sha256()
                    count = 0
                    with container.extractfile(member) as source, path.open("xb") as output:
                        for chunk in iter(lambda: source.read(1024 * 1024), b""):
                            count += len(chunk)
                            assert count <= expected["bytes"]
                            output.write(chunk)
                            value.update(chunk)
                        output.flush()
                        os.fsync(output.fileno())
                        os.fchmod(output.fileno(), int(expected["mode"], 8))
                    assert count == expected["bytes"] and value.hexdigest() == expected["sha256"]
                    restored[relative] = {"bytes": count, "sha256": value.hexdigest()}
    assert set(restored) == set(rows)
    for relative, expected in rows.items():
        path = destination / relative
        observed = digest(path)
        mode = path.lstat()
        assert stat.S_ISREG(mode.st_mode) and mode.st_nlink == 1
        assert stat.S_IMODE(mode.st_mode) == int(expected["mode"], 8)
        assert observed == {"bytes": expected["bytes"], "sha256": expected["sha256"]}
    (TARGET / "TOOLCHAIN.json").write_bytes(manifest)
    result["restored_files"] = len(restored)
    result["restored_bytes"] = sum(row["bytes"] for row in restored.values())
    result["full_manifest_sha256"] = hashlib.sha256(manifest).hexdigest()
    result["all_files_reread_and_modes_matched"] = True
    result["ok"] = True
except BaseException as error:
    result["error"] = {"type": type(error).__name__, "message": str(error)}
    traceback.print_exc()
finally:
    result["elapsed_ns"] = str(time.monotonic_ns() - start)
    (ROOT / "RESTORE.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True), flush=True)
raise SystemExit(0 if result["ok"] else 1)
