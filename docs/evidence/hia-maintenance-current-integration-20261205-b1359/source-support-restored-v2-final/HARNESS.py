import hashlib, importlib.util, json, os, stat, sys, time
from pathlib import Path

started = time.monotonic_ns()
raw = sys.stdin.buffer.read((1 << 20) + 1)
assert 0 < len(raw) <= 1 << 20
packet = json.loads(raw)
assert set(packet) == {"schema", "namespace", "files", "test", "legacy", "owner_sha256"}
assert packet["schema"] == "hepta.hia.maintenance-current-runner-neutral-controls.v1"
root = Path(packet["namespace"])
assert root.is_absolute() and str(root) == root.as_posix() and root.parent.resolve(strict=True) == root.parent
os.mkdir(root, 0o700)
(root / "INPUT.json").write_bytes(raw)
os.chmod(root / "INPUT.json", 0o400)
source = root / "source"
source.mkdir(mode=0o700)
rows = packet["files"]
assert isinstance(rows, list) and 1 <= len(rows) <= 64
names = set()
for row in rows:
    assert set(row) == {"path", "content", "bytes", "sha256", "git_blob", "mode"}
    name = row["path"]
    assert isinstance(name, str) and not name.startswith("/") and all(p not in {"", ".", ".."} for p in name.split("/"))
    assert name not in names
    names.add(name)
    data = row["content"].encode("utf-8")
    assert len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"]
    assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == row["git_blob"]
    assert row["mode"] == 0o644
    path = source / name
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    try:
        view = memoryview(data)
        while view:
            count = os.write(fd, view)
            assert count > 0
            view = view[count:]
        os.fsync(fd)
        os.fchmod(fd, row["mode"])
    finally:
        os.close(fd)

def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def capture():
    out = {}
    for row in rows:
        path = source / row["path"]
        before = path.lstat()
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
        assert stat.S_IMODE(before.st_mode) == 0o644
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            initial = os.fstat(fd)
            data = bytearray()
            while len(data) < before.st_size:
                chunk = os.read(fd, min(1 << 20, before.st_size - len(data)))
                assert chunk
                data.extend(chunk)
            assert not os.read(fd, 1)
            assert stamp(before) == stamp(initial) == stamp(os.fstat(fd)) == stamp(path.lstat())
        finally:
            os.close(fd)
        data = bytes(data)
        assert len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"]
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == row["git_blob"]
        out[row["path"]] = {"bytes": len(data), "sha256": row["sha256"],
            "git_blob": row["git_blob"], "mode": row["mode"], "physical": stamp(before)}
    return out

before = capture()
owner_path = source / "tools/hia_selfhost_process_owner.py"
assert hashlib.sha256(owner_path.read_bytes()).hexdigest() == packet["owner_sha256"]
spec = importlib.util.spec_from_file_location("_original_neutral_control_owner", owner_path)
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
command = [sys.executable, "-I", "-B", "-c", "import importlib.util,sys,unittest;from pathlib import Path;root=Path(sys.argv[1]);sys.path.insert(0,str(root));suite=unittest.TestSuite()\nfor name in (\"test_hia_maintenance_lifecycle_source\",\"test_hia_maintenance_current_support\"):\n p=root/\"tests\"/(name+\".py\");spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(m))\nresult=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(0 if result.wasSuccessful() else 1)", str(source), str(source / packet["test"])]
returned = owner.run_owned(command, cwd=source,
    env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"},
    stdout_path=root / "stdout", stderr_path=root / "stderr", receipt_path=root / "owner.json",
    qualification_seconds=60, cleanup_seconds=3)
after = capture()
assert before == after
originals = {}
for name in ("owner.json", "owner.json.request.json", "owner.json.stdout.log",
             "owner.json.stderr.log", "stdout", "stderr"):
    path = root / name
    initial = path.lstat()
    data = path.read_bytes()
    assert stamp(initial) == stamp(path.lstat())
    originals[name] = {"path": str(path), "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(), "physical": stamp(initial)}
owner_raw = (root / "owner.json").read_bytes()
request_raw = (root / "owner.json.request.json").read_bytes()
document, request = json.loads(owner_raw), json.loads(request_raw)
assert document["request_sha256"] == hashlib.sha256(request_raw).hexdigest()
assert request["qualification_seconds"] == 60 and request["cleanup_seconds"] == 3
assert request["deadline_ns"] - request["started_ns"] == 60000000000
closed = (document.get("cleanup", {}).get("complete") is True
          and document["cleanup"].get("observed_echild") is True
          and document["cleanup"].get("leader_reaped") is True
          and document["cleanup"].get("deadline_exceeded") is False
          and not document["cleanup"].get("errors"))
passed = (closed and document.get("returncode") == 0 and returned.get("supervisor_returncode") == 0
          and document.get("timed_out") is False
          and document.get("status") == "OWNED_PROCESS_COMPLETED")
result = {"schema": "hepta.hia.maintenance-current-runner-neutral-result.v1",
    "status": "PASS" if passed else "FAILED", "source_before": before, "source_after": after,
    "source_full_bytes_and_physical_unchanged": before == after,
    "input": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
    "original_owner_return": returned, "originals": originals, "command": command,
    "actual_outer_start_ns": started, "actual_outer_end_ns": time.monotonic_ns(),
    "native_product_calls": 0, "model_calls": 0, "created_tasks": 0,
    "parent_qualified": False, "whole_study_qualified": False,
    "finite_scope": "new source/schema/file/delegate controls; no live parent/provider/task admission"}
encoded = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
(root / "RESULT.json").write_bytes(encoded)
os.chmod(root / "RESULT.json", 0o400)
print(json.dumps({"status": result["status"], "result_path": str(root / "RESULT.json"),
    "result_bytes": len(encoded), "result_sha256": hashlib.sha256(encoded).hexdigest(),
    "source_count": len(before), "owner_closed": closed, "returncode": document.get("returncode"),
    "whole_study_qualified": False}), flush=True)
sys.exit(0 if passed else 1)
