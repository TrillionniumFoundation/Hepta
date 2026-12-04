"""Preserve completed Source71 streams as a lossless data-only content archive."""
from pathlib import Path
import hashlib, json, os, stat, time, zipfile

BASE = Path("/home/qian-qi/HeptaRuntimeTasks/hia-independent-vm-blocks-a0c846c577cc-v2")
SOURCE = BASE / "source71-complete-v2"
OUTPUT = BASE / "source71-archive-v2"
BLOCK = 1048576

def identity(p):
    s = p.lstat()
    if not stat.S_ISREG(s.st_mode):
        raise ValueError("nonregular original evidence: " + str(p))
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, stat.S_IMODE(s.st_mode))

def pins(p):
    before = identity(p)
    h = hashlib.sha256()
    g = hashlib.sha1(b"blob " + str(before[2]).encode() + b"\0")
    count = 0
    with p.open("rb") as stream:
        while True:
            chunk = stream.read(BLOCK)
            if not chunk:
                break
            h.update(chunk); g.update(chunk); count += len(chunk)
    if identity(p) != before or count != before[2]:
        raise ValueError("original evidence changed during capture")
    return {"bytes": count, "sha256": h.hexdigest(), "git_blob": g.hexdigest()}, before

def write_json(p, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with p.open("xb") as stream:
        stream.write(raw)
    if p.read_bytes() != raw:
        raise ValueError("data record readback differs")
    return raw

def same_bytes(a, b):
    with a.open("rb") as left, b.open("rb") as right:
        while True:
            x, y = left.read(BLOCK), right.read(BLOCK)
            if x != y:
                raise ValueError("same-pin original streams differ")
            if not x:
                return

def main():
    started = time.monotonic()
    os.nice(10)
    paths = sorted(p for p in SOURCE.rglob("*") if not p.is_dir())
    if SOURCE.is_symlink() or len(paths) != 157 or sum(identity(p)[2] for p in paths) != 3283190103:
        raise ValueError("completed Source71 file set changed")
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    logical = []
    canonical = {}
    originals = {}
    for index, p in enumerate(paths):
        value, before = pins(p)
        name = p.relative_to(SOURCE).as_posix()
        object_name = "objects/" + value["sha256"]
        previous = canonical.get(object_name)
        if previous is not None:
            if previous[1] != value:
                raise ValueError("ambiguous content identity")
            same_bytes(p, previous[0])
            if identity(previous[0]) != originals[previous[0]]:
                raise ValueError("canonical original changed")
        else:
            canonical[object_name] = (p, value)
        if identity(p) != before:
            raise ValueError("original evidence changed during duplicate readback")
        originals[p] = before
        logical.append({"path": name, "object": object_name, "mode": before[5], **value})
        if index % 16 == 0:
            print(json.dumps({"phase": "capture-originals", "files": index + 1, "total": len(paths)}), flush=True)
    manifest = {
        "schema": "hepta.hia.source71-complete-original-streams.v2",
        "source_directory": str(SOURCE),
        "logical_files": logical,
        "logical_file_count": len(logical),
        "logical_bytes": sum(x["bytes"] for x in logical),
        "unique_objects": [{"path": name, **value} for name, (_, value) in sorted(canonical.items())],
        "duplicate_originals_compared_byte_for_byte": True,
        "artifact_executed": False,
        "original_gate_reexecuted": False,
        "source_tree_modified": False,
    }
    manifest_raw = write_json(OUTPUT / "original-inventory.json", manifest)
    archive = OUTPUT / "source71-complete-v2.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        for index, (name, (p, value)) in enumerate(sorted(canonical.items())):
            item = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = (stat.S_IFREG | 0o600) << 16
            item.file_size = value["bytes"]
            h = hashlib.sha256(); g = hashlib.sha1(b"blob " + str(value["bytes"]).encode() + b"\0"); count = 0
            with p.open("rb") as source, z.open(item, "w", force_zip64=True) as target:
                while True:
                    chunk = source.read(BLOCK)
                    if not chunk:
                        break
                    target.write(chunk); h.update(chunk); g.update(chunk); count += len(chunk)
            if {"bytes": count, "sha256": h.hexdigest(), "git_blob": g.hexdigest()} != value or identity(p) != originals[p]:
                raise ValueError("compressed original changed")
            if index % 16 == 0:
                print(json.dumps({"phase": "archive-unique-bytes", "objects": index + 1, "total": len(canonical)}), flush=True)
        z.writestr("original-inventory.json", manifest_raw)
    objects = {}
    with zipfile.ZipFile(archive) as z:
        expected = set(canonical) | {"original-inventory.json"}
        if set(z.namelist()) != expected or len(z.namelist()) != len(expected):
            raise ValueError("archive member set differs")
        if z.read("original-inventory.json") != manifest_raw:
            raise ValueError("archived inventory differs")
        for name, (_, value) in sorted(canonical.items()):
            h = hashlib.sha256(); g = hashlib.sha1(b"blob " + str(value["bytes"]).encode() + b"\0"); count = 0
            with z.open(name) as stream:
                while True:
                    chunk = stream.read(BLOCK)
                    if not chunk:
                        break
                    h.update(chunk); g.update(chunk); count += len(chunk)
            actual = {"bytes": count, "sha256": h.hexdigest(), "git_blob": g.hexdigest()}
            if actual != value:
                raise ValueError("archive object full readback differs")
            objects[name] = {**actual, "crc32": z.getinfo(name).CRC}
        for index, row in enumerate(logical):
            p = SOURCE / row["path"]
            with p.open("rb") as original, z.open(row["object"]) as restored:
                while True:
                    left, right = original.read(BLOCK), restored.read(BLOCK)
                    if left != right:
                        raise ValueError("complete logical reconstruction differs")
                    if not left:
                        break
            if identity(p) != originals[p]:
                raise ValueError("logical original changed")
            if index % 16 == 0:
                print(json.dumps({"phase": "full-logical-byte-readback", "files": index + 1, "total": len(logical)}), flush=True)
    if sorted(p for p in SOURCE.rglob("*") if not p.is_dir()) != paths or any(identity(p) != before for p, before in originals.items()):
        raise ValueError("original tree changed at final readback")
    archive_pin, _ = pins(archive)
    inventory_pin, _ = pins(OUTPUT / "original-inventory.json")
    readback = {
        "schema": "hepta.hia.source71-complete-stream-preservation-readback.v2",
        "passed": True, "logical_file_count": len(logical),
        "logical_bytes": sum(x["bytes"] for x in logical),
        "unique_object_count": len(objects), "unique_bytes": sum(x["bytes"] for x in objects.values()),
        "archive": archive_pin, "inventory": inventory_pin,
        "all_objects_complete_crc_sha256_git_readback": True,
        "all_157_logical_streams_reconstructed_and_compared_byte_for_byte": True,
        "original_tree_stable": True,
        "artifact_executed": False, "original_gate_reexecuted": False,
        "source_tree_modified": False, "wall_seconds": time.monotonic() - started,
        "objects": objects,
    }
    write_json(OUTPUT / "readback.json", readback)
    print(json.dumps({k:v for k,v in readback.items() if k != "objects"},sort_keys=True),flush=True)

if __name__ == "__main__":
    main()
