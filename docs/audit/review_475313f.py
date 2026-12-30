"""Audit an exact trusted Hepta checkout. Use CPython 3.12 without -O."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha1, sha256
import json
from pathlib import Path
import runpy
import stat
import subprocess
import sys

COMMIT = "475313f4cc9233484aae1505ae133b06d97f7b68"
TREE = "5944055151966c326beb3a1f316e03fc634990a4"


def audit(root: Path, repo: Path) -> dict:
    data = subprocess.check_output(["git", "-C", repo, "ls-tree", "-r", "-z", TREE])
    if not data.endswith(b"\x00"):
        raise ValueError("tree")
    ext, source, dirs, code = Counter(), Counter(), Counter(), Counter()
    hashes, python, modules = [], {}, {}
    for record in data[:-1].split(b"\x00"):
        meta, name = record.split(b"\t", 1)
        mode, kind, blob = meta.split()
        path = name.decode("utf-8")
        file = root / path
        bits = file.lstat().st_mode
        if (kind != b"blob" or not stat.S_ISREG(bits)
                or mode != (b"100755" if bits & stat.S_IXUSR else b"100644")
                or not file.resolve().is_relative_to(root)):
            raise ValueError(("type/mode", path))
        raw = file.read_bytes()
        actual = sha1(b"blob %d\0" % len(raw) + raw).hexdigest().encode()
        if actual != blob:
            raise ValueError(("blob", path))
        hashes.append([path, mode.decode(), len(raw), sha256(raw).hexdigest()])
        ext[file.suffix or "(none)"] += 1
        if file.suffix == ".py":
            python[path] = raw
        if file.suffix == ".hepta":
            dirs[path.split("/")[0]] += 1
            code[path] = raw
    tools = runpy.run_path(str(root / "tools/audit_hia_native_rewrite.py"))
    for raw in code.values():
        source[tools["source_format"](raw)] += 1
    rows = {}
    for path, raw in python.items():
        rows[path] = row = tools["python_record"](path, raw)
        modules[row["module"]] = path
    edges = defaultdict(set)
    for path, row in rows.items():
        for target in row["imports"]:
            while target and target not in modules:
                target = target.rpartition(".")[0]
            if target and modules[target] != path:
                edges[modules[target]].add(path)
    production = [p for p in rows if p.startswith("hepta/")]
    counts = Counter(p.split("/", 1)[0] for p in python)
    serial = json.dumps(hashes, separators=(",", ":"), ensure_ascii=True).encode()
    return dict(
        commit=COMMIT, tree=TREE,
        ordered_path_mode_size_sha256_ledger=sha256(serial).hexdigest(),
        tracked_files=len(hashes), tracked_bytes=sum(r[2] for r in hashes),
        distinct_bytes=len({r[3] for r in hashes}), extensions=dict(ext),
        python_ast=len(rows), python_by_directory=dict(counts),
        package_modules=len(production),
        hosted_imports_to_package=sum(len(edges[p]) for p in production),
        package_with_internal_importers=sum(bool(edges[p]) for p in production),
        package_with_external_directory_importers=sum(
            any(not c.startswith("hepta/") for c in edges[p]) for p in production),
        package_with_literal_hia_paths=sum(
            bool(rows[p]["literal_hia_paths"]) for p in production),
        hepta_by_directory=dict(dirs), hepta_formats=dict(source),
        distinct_hepta_bytes=len(set(code.values())),
        scope="Git tree only. Static Python imports and literal paths. No caller completeness claim.")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    repo = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else root
    print(json.dumps(audit(root, repo), sort_keys=True, indent=2))
