"""Reconcile both source revisions and two real worker receipts without executing any target."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
FIX = "0785eef9cebb818efdf88cfb31617acaeb839466"
TARGET = "tools/hia_plan_text.py"
MANIFEST = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
old, new = (Path(p).resolve(strict=True) for p in sys.argv[1:])


def git(path, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(path), *args]).strip()


def inspect(path, head, file):
    assert git(path, "rev-parse", "HEAD").decode() == head
    assert git(path, "status", "--porcelain") == b""
    receipt = (HERE / file).read_bytes()
    info = json.loads(receipt)
    assert info["hepta_source_sha"] == head
    assert info["source_bytes_checked"] and info["default_worker_observed"]
    assert not info["production_activated"] and not info["native_or_mcp_qualified"]
    raw = (path / MANIFEST).read_bytes()
    support = json.loads(raw)
    files = support["source_identity"]["files"]
    for name, digest in files.items():
        assert sha256((path / name).read_bytes()).hexdigest() == digest
    p = subprocess.run([sys.executable, "-I", "-B", "-S", "tools/generate_hia_selfhost_contract.py", "--check"],
                       cwd=path, capture_output=True, timeout=60)
    if head == OLD:
        assert p.returncode and b"support contract differs from the current source closure" in p.stderr
        assert TARGET not in files
    else:
        assert p.returncode == 0 and json.loads(p.stdout)["source_files"] == len(files)
        assert TARGET in files
    return support, info, dict(hepta=head, members=len(files), contract=sha256(raw).hexdigest(),
                               pair_receipt=sha256(receipt).hexdigest(), support_check=p.returncode)


a, before, left = inspect(old, OLD, "before.json")
b, after, right = inspect(new, FIX, "after.json")
tool = (old / TARGET).read_bytes()
assert tool == (new / TARGET).read_bytes()
a["source_identity"]["files"][TARGET] = sha256(tool).hexdigest()
assert a == b
first = before["default_worker_installation"].pop("worker_sha256")
second = after["default_worker_installation"].pop("worker_sha256")
assert first != second
assert before.pop("hepta_source_sha") == OLD and after.pop("hepta_source_sha") == FIX
assert before == after
observed = (HERE / "session.json").read_bytes()
reference = (HERE.parent / "general-stdio" / "observed.json").read_bytes()
assert reference.replace(OLD.encode(), FIX.encode()) == observed
print(json.dumps(dict(old=left, new=right, unchanged_reader=sha256(tool).hexdigest(),
                      sessions_equal_except_revision=True, worker=[first, second]),
                 indent=2, sort_keys=True))
