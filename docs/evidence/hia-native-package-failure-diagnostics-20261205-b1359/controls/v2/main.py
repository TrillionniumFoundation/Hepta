"""One unchanged owner encloses original and candidate diagnostic fixtures."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parent
STARTED = time.monotonic_ns()

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def physical(path):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path:
        raise ValueError("redirected fixed control source")
    before = path.lstat()
    identity = lambda value: [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                              value.st_uid, value.st_gid, value.st_size,
                              value.st_mtime_ns, value.st_ctime_ns]
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > (4 << 20):
        raise ValueError("not a single bounded regular control source")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if identity(os.fstat(fd)) != identity(before):
            raise ValueError("source changed before fd read")
        pieces = []
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            pieces.append(chunk)
        raw = b"".join(pieces)
        if len(raw) != before.st_size or identity(os.fstat(fd)) != identity(before):
            raise ValueError("source changed during fd read")
    finally:
        os.close(fd)
    if identity(path.lstat()) != identity(before):
        raise ValueError("source changed after fd read")
    return {**pin(raw), "physical": identity(before)}

input_raw = (ROOT / "input.json").read_bytes()
if hashlib.sha256(input_raw).hexdigest() != sys.argv[1]:
    raise ValueError("frozen input hash differs")
payload = json.loads(input_raw)
before = {name: physical(ROOT / name) for name in payload["files"]}
for name, item in before.items():
    if {key: item[key] for key in ("bytes", "sha256", "git_blob")} != payload["pins"][name]:
        raise ValueError("source pin differs: " + name)
owner_path = ROOT / "hia_selfhost_process_owner.py"
spec = importlib.util.spec_from_file_location("_original_owner", owner_path)
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
environment = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
               "TMPDIR": str(ROOT / "tmp"), "PYTHONDONTWRITEBYTECODE": "1"}
receipt = owner.run_owned(
    [sys.executable, "-I", "-B", str(ROOT / "controls.py")],
    cwd=ROOT, env=environment, stdout_path=ROOT / "owned.stdout", stderr_path=ROOT / "owned.stderr",
    receipt_path=ROOT / "owner.json", qualification_seconds=30, cleanup_seconds=3)
after = {name: physical(ROOT / name) for name in payload["files"]}
if before != after:
    raise ValueError("fixed sources or physical objects changed")
control_path = ROOT / "control-result.json"
control = json.loads(control_path.read_bytes()) if control_path.is_file() else None
accepted = (receipt.get("status") == "OWNED_PROCESS_COMPLETED"
            and receipt.get("returncode") == 0 and receipt.get("cleanup", {}).get("complete") is True
            and control is not None and control.get("status") == "PASS")
report = {
    "schema": "hepta.hia.source-entry-failure-relay-owned-controls.v1",
    "status": "PASS" if accepted else "FAIL", "input": pin(input_raw),
    "scope": "unchanged owner, real fixture child processes; no Git commands or native qualification",
    "native_build_qualified": False, "wheel_qualified": False,
    "python": {"executable": sys.executable, "version": sys.version},
    "source_before": before, "source_after": after,
    "owner": receipt, "control_result": None if control is None else pin(control_path.read_bytes()),
    "outputs": {name: pin((ROOT / name).read_bytes()) for name in (
        "owned.stdout", "owned.stderr", "candidate-v1.stderr", "candidate-v2.stderr") if (ROOT / name).is_file()},
    "wall_ns": time.monotonic_ns() - STARTED,
}
raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
(ROOT / "RESULT.json").write_bytes(raw)
sys.stdout.buffer.write(raw)
sys.stdout.buffer.flush()
raise SystemExit(0 if accepted else 1)
