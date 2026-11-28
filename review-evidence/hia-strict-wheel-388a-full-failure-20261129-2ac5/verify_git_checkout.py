"""Verify exact original evidence from Git's explicit regular-file mode domain."""
from pathlib import Path
import argparse, hashlib, json, os, stat, subprocess, sys, tempfile, time

MANIFEST_SHA256 = "91b0e9c009b8a52316847cccb5469018809264cee58ffbb216cf9371d1cbd68b"
READER_SHA256 = "b6f9381e0a2e466390375ad490c29a04a8e7e31b25af4ee73f4129e57837d778"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--packet", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    repository = args.repository.resolve(strict=True)
    packet = args.packet.resolve(strict=True)
    relative = packet.relative_to(repository).as_posix()
    environment = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(repository), *arguments], env=environment)
    head = git("rev-parse", "HEAD").decode().strip()
    entries = {}
    for row in git("ls-tree", "-rz", "--full-tree", head, "--", relative).split(b"\0"):
        if not row:
            continue
        header, name = row.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        if mode != "100644" or kind != "blob":
            raise ValueError("evidence Git object is not an ordinary regular file")
        key = Path(name.decode()).relative_to(relative).as_posix()
        entries[key] = oid
    initial = {}
    def take(name):
        path = packet / name
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_mode & 0o111:
            raise ValueError("evidence is not a single physical non-executable file")
        raw = path.read_bytes()
        if identity(path.lstat()) != identity(before) or len(raw) != before.st_size:
            raise ValueError("evidence changed while being read")
        oid = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if entries.get(name) != oid:
            raise ValueError("evidence differs from its exact committed Git blob: " + name)
        pin = (identity(before), len(raw), sha(raw))
        if name in initial and initial[name] != pin:
            raise ValueError("evidence changed during independent verification")
        initial[name] = pin
        return raw
    manifest_raw = take("manifest.json")
    reader_raw = take("verify_complete_originals.py")
    take(Path(__file__).name)
    if sha(manifest_raw) != MANIFEST_SHA256 or sha(reader_raw) != READER_SHA256:
        raise ValueError("original manifest or immutable complete reader changed")
    manifest = json.loads(manifest_raw)
    if set(path.name for path in (packet / "cas").iterdir()) != set(manifest["cas"]):
        raise ValueError("complete CAS inventory differs")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="hia-original-evidence-") as temporary:
        view = Path(temporary)
        (view / "cas").mkdir(mode=0o700)
        for name, raw in (("manifest.json", manifest_raw), ("verify_complete_originals.py", reader_raw)):
            path = view / name
            with path.open("xb") as target:
                target.write(raw)
            path.chmod(0o400)
        for key, expected in manifest["cas"].items():
            raw = take("cas/" + key)
            if (len(raw) != expected["bytes"] or sha(raw) != key
                    or expected["sha256"] != key or expected["mode"] != 0o400):
                raise ValueError("complete CAS original identity differs")
            path = view / "cas" / key
            with path.open("xb") as target:
                target.write(raw)
            path.chmod(0o400)
        argv = [sys.executable, "-I", "-B", str(view / "verify_complete_originals.py"),
                "--packet", str(view), "--repository", str(repository),
                "--report", str(view / "readback.json")]
        result = subprocess.run(argv, capture_output=True, timeout=1800, env=environment)
        for suffix, raw in ((".stdout", result.stdout), (".stderr", result.stderr)):
            with Path(str(args.report) + suffix).open("xb") as target:
                target.write(raw)
        result.check_returncode()
        original = json.loads((view / "readback.json").read_bytes())
    for name in tuple(initial):
        take(name)
    if git("rev-parse", "HEAD").decode().strip() != head:
        raise ValueError("selected evidence repository changed during verification")
    report = {
        "status": "COMPLETE_GIT_REPRESENTATION_AND_ORIGINAL_READER_PASS",
        "packet_commit": head,
        "original_source_head": "388ab2a578e7ed3be00bd3849ca22705edc9bfab",
        "git_regular_mode": "100644",
        "original_cas_mode_reconstructed": "0400",
        "original_reader_unchanged": True,
        "original_reader_sha256": READER_SHA256,
        "original_manifest_sha256": MANIFEST_SHA256,
        "captured_files": len(initial), "original_result": original,
        "whole_wheel_qualified": False, "machine112_qualified": False,
        "seconds": time.monotonic() - started,
    }
    with args.report.open("x") as target:
        json.dump(report, target, sort_keys=True, indent=2)
        target.write("\n")
    print(json.dumps(report))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
