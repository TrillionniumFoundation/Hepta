"""Preserve this data-only observation; never execute the retained programs."""
import base64
import hashlib
import json
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def physical(path):
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def main():
    out = ROOT / "checkpoint001"
    out.mkdir(exist_ok=False)
    actual = json.loads((ROOT / "attempt001/RESULT.json").read_text())
    controls = json.loads((ROOT / "controls001/RESULT.json").read_text())
    assert actual["status"] == controls["status"] == "PASS"
    assert controls["tests"] == 12 and controls["skips"] == controls["errors"] == controls["failures"] == 0
    files = sorted(set(actual["before"]) | {
        "run_data_controls.py", "PRIVATE_OFFSET_SCOPE.md", "make_checkpoint.py",
        "attempt001/RESULT.json", "attempt001-command.json", "controls001/RESULT.json",
        "controls001/unittest.log", "RECOVERY.json", "EXTRA_RECOVERY.json"})
    rows, before, after = [], {}, {}
    with zipfile.ZipFile(out / "ORIGINALS.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in files:
            path = ROOT / name
            before[name] = physical(path)
            raw = path.read_bytes()
            assert before[name] == physical(path)
            p = pin(raw)
            for old in (actual["before"], actual["after"], controls["before"], controls["after"]):
                if name in old:
                    assert all(old[name][k] == p[k] for k in p)
                    assert old[name]["physical"] == before[name]
            mode = stat.S_IMODE(before[name][2])
            rows.append({"path": name, "mode": mode, **p})
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | mode) << 16
            item.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(item, raw)
    rawzip = (out / "ORIGINALS.zip").read_bytes()
    with zipfile.ZipFile(out / "ORIGINALS.zip") as z:
        assert z.testzip() is None and z.namelist() == files
        for row in rows:
            raw = z.read(row["path"])
            assert pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
            assert raw == (ROOT / row["path"]).read_bytes()
    for name in files:
        after[name] = physical(ROOT / name)
    assert before == after
    encoded = base64.b64encode(rawzip)
    parts = []
    for i, offset in enumerate(range(0, len(encoded), 1024 * 1024)):
        name = f"ORIGINALS.part{i:02d}.b64"
        raw = encoded[offset:offset + 1024 * 1024]
        (out / name).write_bytes(raw)
        parts.append({"path": name, **pin(raw)})
    assert base64.b64decode(b"".join((out / r["path"]).read_bytes() for r in parts), validate=True) == rawzip
    manifest = {"schema": "private-offset-originals.v1", "files": rows,
                "members": len(rows), "expanded_bytes": sum(r["bytes"] for r in rows),
                "zip": pin(rawzip), "parts": parts, "zip_time_is_transport_metadata": True}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    result = {"schema": "private-offset-checkpoint-readback.v1", "status": "PASS",
              "members": len(rows), "expanded_bytes": manifest["expanded_bytes"],
              "zip": pin(rawzip), "before": before, "after": after,
              "data_reader_pass": True, "controls_pass": True, "tests": 12,
              "new_hia_calls": 0, "new_native_calls": 0, "new_lean_calls": 0,
              "target_executed": False, "old_proofs_reexecuted": False}
    (out / "READBACK.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("status", "members", "expanded_bytes", "zip")}, sort_keys=True))

if __name__ == "__main__":
    main()
