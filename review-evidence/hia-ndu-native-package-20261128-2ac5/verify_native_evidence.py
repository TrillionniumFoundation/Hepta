"""Verify every archived byte and mode, including Git-backed source snapshots.

This checks evidence integrity. It does not turn component qualification into
matching-current-cold or complete-delivery qualification.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import stat
import subprocess
import tarfile


def digest_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for raw in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(raw)
    return h.hexdigest()


def identity(path):
    value = path.lstat()
    if not stat.S_ISREG(value.st_mode):
        raise ValueError("evidence part is not a regular file")
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


class PartStream:
    def __init__(self, paths):
        self.paths = iter(paths)
        self.current = None

    def read(self, size):
        if size < 0:
            raise ValueError("bounded reads are required")
        chunks = []
        remaining = size
        while remaining:
            if self.current is None:
                try:
                    self.current = next(self.paths).open("rb")
                except StopIteration:
                    break
            raw = self.current.read(remaining)
            if raw:
                chunks.append(raw)
                remaining -= len(raw)
            else:
                self.current.close()
                self.current = None
        return b"".join(chunks)

    def close(self):
        if self.current is not None:
            self.current.close()
            self.current = None


def tree(repository, revision):
    raw = subprocess.check_output(
        ["git", "-C", str(repository), "ls-tree", "-r", "-z", revision])
    result = {}
    for row in raw.split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        if kind != "blob":
            raise ValueError("unexpected Git tree object")
        result[name.decode("utf-8")] = (mode, oid)
    return result


def verify(directory, repository):
    index_path = directory / "native-index.json"
    index_raw = index_path.read_bytes()
    index = json.loads(index_raw)
    if index["schema"] != "hepta.hia.complete-component-evidence-index.v1":
        raise ValueError("wrong native evidence index")
    if index["final_source_commit"] != "e671746ad7b0c8c40532bb2bf43c4d7538532e0f":
        raise ValueError("wrong qualified source")
    if index["git_base"] != "20a188f8981f90a25e70fb611029dfb3229bf3b0":
        raise ValueError("wrong original source base")
    parts = []
    captured = {}
    full = hashlib.sha256()
    total = 0
    for ordinal, row in enumerate(index["parts"], 1):
        expected_name = f"complete-native-package-evidence.part-{ordinal:03d}"
        if row["name"] != expected_name:
            raise ValueError("noncanonical part order")
        path = directory / row["name"]
        captured[path] = identity(path)
        if path.stat().st_size != row["bytes"] or digest_file(path) != row["sha256"]:
            raise ValueError("part differs from its complete pin")
        with path.open("rb") as stream:
            for raw in iter(lambda: stream.read(1024 * 1024), b""):
                total += len(raw)
                full.update(raw)
        parts.append(path)
    if total != index["archive"]["bytes"] or full.hexdigest() != index["archive"]["sha256"]:
        raise ValueError("whole compressed archive differs")
    stream = PartStream(parts)
    cas_seen = set()
    cas_git = {}
    selected = {}
    try:
        with tarfile.open(fileobj=stream, mode="r|gz") as archive:
            member = archive.next()
            if member is None or member.name != "manifest.json" or not member.isfile():
                raise ValueError("missing first complete manifest")
            if not 0 < member.size < 64 * 1024 * 1024:
                raise ValueError("manifest exceeds its explicit domain")
            manifest_raw = archive.extractfile(member).read()
            expected = index["manifest"]
            if (len(manifest_raw) != expected["bytes"] or
                    hashlib.sha256(manifest_raw).hexdigest() != expected["sha256"] or
                    member.mode != expected["mode"]):
                raise ValueError("manifest bytes or mode differ")
            first_member = member
            manifest = json.loads(manifest_raw)
            if manifest["schema"] != "hepta.hia.complete-component-evidence-cas.v1":
                raise ValueError("wrong complete evidence manifest")
            if manifest["final_source_commit"] != index["final_source_commit"]:
                raise ValueError("manifest source differs")
            rows = manifest["files"]
            if len(rows) != index["physical_files"] or sum(r["bytes"] for r in rows) != index["raw_bytes"]:
                raise ValueError("physical evidence inventory differs")
            wanted_names = {
                "native-wheel-installed-v4/result.json",
                "wheel-inputs-v4/materialization.json",
                "refusal-controls-v2/report.json",
                "wheel-window-original-v1/report.json",
                "wheel-window-fixed-v1/report.json",
            }
            wanted = {r["content"]["member"].split("/", 1)[1]: r["path"]
                      for r in rows if r["path"] in wanted_names and r["content"]["kind"] == "cas"}
            for member in archive:
                if member is first_member:
                    continue
                if not member.isfile() or not member.name.startswith("cas/"):
                    raise ValueError("unexpected archive member")
                key = member.name[4:]
                if key not in manifest["cas_objects"] or key in cas_seen:
                    raise ValueError("unknown or repeated content object")
                expected = manifest["cas_objects"][key]
                if member.size != expected["bytes"] or member.mode != expected["mode"]:
                    raise ValueError("content object size or mode differs")
                source = archive.extractfile(member)
                h = hashlib.sha256()
                git = hashlib.sha1(b"blob " + str(member.size).encode("ascii") + b"\0")
                saved = [] if key in wanted else None
                count = 0
                while True:
                    raw = source.read(1024 * 1024)
                    if not raw:
                        break
                    h.update(raw)
                    git.update(raw)
                    count += len(raw)
                    if saved is not None:
                        saved.append(raw)
                if count != expected["bytes"] or h.hexdigest() != key or key != expected["sha256"]:
                    raise ValueError("content object complete bytes differ")
                cas_seen.add(key)
                cas_git[key] = git.hexdigest()
                if saved is not None:
                    selected[wanted[key]] = json.loads(b"".join(saved))
            if cas_seen != set(manifest["cas_objects"]) or len(cas_seen) + 1 != index["tar_members"]:
                raise ValueError("incomplete archive content objects")
    finally:
        stream.close()
    if set(selected) != wanted_names:
        raise ValueError("missing selected original terminal report")
    original_tree = tree(repository, index["git_base"])
    original_objects = {oid for _, oid in original_tree.values()}
    if not set(manifest["git_objects"]).issubset(original_objects):
        raise ValueError("a source object is outside the original tree")
    env = os.environ.copy()
    env["GIT_NO_LAZY_FETCH"] = "1"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    process = subprocess.Popen(["git", "-C", str(repository), "cat-file", "--batch"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
    checked_git = 0
    git_bytes = 0
    try:
        for oid, expected in sorted(manifest["git_objects"].items()):
            process.stdin.write(oid.encode("ascii") + b"\n")
            process.stdin.flush()
            header = process.stdout.readline().decode("ascii").strip().split()
            if header != [oid, "blob", str(expected["bytes"])]:
                raise ValueError("source Git blob missing or wrong size")
            left = expected["bytes"]
            h = hashlib.sha256()
            git = hashlib.sha1(b"blob " + str(left).encode("ascii") + b"\0")
            while left:
                raw = process.stdout.read(min(left, 1024 * 1024))
                if not raw:
                    raise ValueError("short Git source bytes")
                left -= len(raw)
                h.update(raw)
                git.update(raw)
            if process.stdout.read(1) != b"\n" or h.hexdigest() != expected["sha256"] or git.hexdigest() != oid:
                raise ValueError("Git source complete bytes differ")
            checked_git += 1
            git_bytes += expected["bytes"]
        process.stdin.close()
        if process.wait(timeout=30) != 0:
            raise ValueError("Git source reader failed")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=30)
        process.stdout.close()
    final_tree = tree(repository, index["final_source_commit"])
    paths = set()
    final_paths = set()
    for row in rows:
        name = row["path"]
        if (type(name) is not str or name.startswith("/") or
                any(part in ("", ".", "..") for part in name.split("/")) or name in paths):
            raise ValueError("invalid or repeated physical evidence path")
        paths.add(name)
        content = row["content"]
        if content["kind"] == "git_blob":
            oid = content["oid"]
            expected = manifest["git_objects"][oid]
            if content["commit"] != index["git_base"]:
                raise ValueError("wrong source-object authority")
        elif content["kind"] == "cas":
            key = content["member"].removeprefix("cas/")
            if content["member"] != "cas/" + key:
                raise ValueError("noncanonical content reference")
            expected = manifest["cas_objects"][key]
            oid = cas_git[key]
        else:
            raise ValueError("unknown evidence content kind")
        if row["bytes"] != expected["bytes"] or row["sha256"] != expected["sha256"]:
            raise ValueError("physical member refers to different bytes")
        if not 0 <= row["mode"] <= 0o7777:
            raise ValueError("invalid captured source mode")
        if name.startswith("source-wheel-v4/"):
            rel = name[len("source-wheel-v4/"):]
            if rel not in final_tree or final_tree[rel][1] != oid:
                raise ValueError("final physical source differs from committed source")
            final_paths.add(rel)
    missing = sorted(set(final_tree) - final_paths)
    if not all(p.startswith(("docs/evidence/", "review-evidence/")) for p in missing):
        raise ValueError("unmaterialized current production source")
    if index_path.read_bytes() != index_raw:
        raise ValueError("index changed during readback")
    for path, expected_identity in captured.items():
        if identity(path) != expected_identity:
            raise ValueError("part identity changed during readback")
    for row, path in zip(index["parts"], parts):
        if digest_file(path) != row["sha256"]:
            raise ValueError("part bytes changed during readback")
    return {
        "status": "PASS", "scope": "COMPLETE_EVIDENCE_BYTES_AND_MODES",
        "physical_files": len(rows), "physical_raw_bytes": index["raw_bytes"],
        "archive_members": len(cas_seen) + 1, "cas_objects": len(cas_seen),
        "source_git_objects": checked_git, "source_git_bytes": git_bytes,
        "all_original_member_modes_preserved": True,
        "qualified_source_commit": index["final_source_commit"],
        "final_physical_sources_equal_git": len(final_paths),
        "unmaterialized_historical_evidence_paths": missing,
        "selected_original_reports": selected,
        "matching_current_cold": False, "whole_native_delivery_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify(args.directory.resolve(strict=True), args.repository.resolve(strict=True))
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        with args.output.open("x") as target:
            target.write(raw)
    print(raw, end="")


if __name__ == "__main__":
    main()
