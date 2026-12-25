"""Check every tracked .hepta file with its own checkout's public admission and emitters."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args])


def observe(item):
    root, name, blob = item
    sys.path.insert(0, str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    sys.path.pop(0)
    data = (root / name).read_bytes()
    if sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != blob:
        raise ValueError(name + " changed")
    asm = data.lstrip().startswith(b"hia-asm.")
    row = {"path": name, "blob": blob,
           "format": data.split()[0].decode() if asm else json.loads(data)["schema"]}
    try:
        checked = assemble_program(data, source_name=name) if asm else verify_program(data)
    except Exception as error:
        row["admission_error"] = [type(error).__name__, str(error)[:160]]
        return row
    row["core"] = checked.sha256
    for label, producer in (("x64", emit_program_machine), ("a64", emit_program_aarch64_direct),
                            ("android", emit_android_arm64_scalar_object), ("mac", emit_macos_arm64_scalar_object)):
        try:
            image = producer(checked)
        except Exception as error:
            row[label] = [type(error).__name__, str(error)[:160]]
            continue
        raw = image.object_bytes
        if (sha256(raw).hexdigest() != getattr(image, "sha256", sha256(raw).hexdigest())
                or checked.sha256 != image.core_sha256
                or not raw.startswith(b"\xcf\xfa\xed\xfe" if label == "mac" else b"\x7fELF")):
            raise ValueError("unexpected object " + name)
        row[label] = sha256(raw).hexdigest()
    return row


def run(root, workers):
    if any(k.startswith("HEPTA_HIA_") for k in os.environ):
        raise RuntimeError("clean environment required")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise RuntimeError("use the clean source checkout")
    jobs = []
    for entry in git(root, "ls-tree", "-rz", "HEAD").split(b"\0"):
        if not entry.endswith(b".hepta"):
            continue
        meta, path = entry.split(b"\t", 1)
        jobs.append((root, path.decode(), meta.split()[2].decode()))
    with ProcessPoolExecutor(max_workers=workers) as executor:
        rows = []
        for row in executor.map(observe, jobs):
            rows.append(row)
            if len(rows) % 25 == 0:
                print("completed", len(rows), file=sys.stderr, flush=True)
    if git(root, "rev-parse", "HEAD").decode().strip() != head or git(root, "status", "--porcelain"):
        raise RuntimeError("checkout drift")
    return {"source": head, "tracked": len(rows), "admitted": sum("core" in r for r in rows),
            "distinct_cores": len({r["core"] for r in rows if "core" in r}),
            "formats": Counter(r["format"] for r in rows),
            "objects": {k: sum(isinstance(r.get(k), str) for r in rows)
                        for k in ("x64", "a64", "android", "mac")},
            "execution_observed": False, "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(run(args.source.resolve(), args.workers), separators=(",", ":"), sort_keys=True))
