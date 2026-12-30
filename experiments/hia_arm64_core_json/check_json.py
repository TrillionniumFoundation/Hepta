# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare raw ARM64 filter output against Core, never run input code."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compile_filters import arm, pin, digest, limits, need

MATRIX = "b1a4f6fad62b1fc290845f86de3e40c2c22d986cf0544370ca6b5eacda3ee077"
IMAGES = "10e6f46ebf6f5444e5effad9be754dc2c89089b33b08393c8c89bc0fdcbeaa56"


def read_files(root, matrix, folder):
    images = json.loads(pin(HERE/"images.json", IMAGES))
    for tool, spec in images["tools"].items():
        pin(folder/tool, spec["image"])
    all_rows = [json.loads(line) for line in pin(matrix, MATRIX).splitlines()]
    data = {r["path"]: pin(root/r["path"], r["source"]) for r in all_rows if r["group"] == "core_json"}
    need(len(all_rows) == 113 and len(data) == 56, "inventory")
    return data


def mode(document):
    if document["schema"].startswith("hepta.hia.composite."):
        return "task" if any(t["kind"] == "task" for t in document["types"]) else "enum"
    return "exports" if "exports" in document else "private"


def route(folder, raw, protocol, stage, status=0):
    proc = subprocess.run(["bash", HERE/"json.sh", folder, protocol, stage], input=raw, capture_output=True,
                          preexec_fn=limits, timeout=25, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    need(proc.returncode == status and not proc.stderr and bool(proc.stdout) == (status == 0),
         (stage.name, protocol, len(raw), status, proc.returncode, proc.stderr[:96]))
    return proc.stdout


def compare_one(folder, raw, stage):
    from hepta.hia_agent_assembly import verify_program, render_assembly, assemble_program
    document = json.loads(raw)
    protocol = mode(document)
    text = route(folder, raw, protocol, stage)
    checked = verify_program(document)
    source = (stage/"core").read_bytes()
    if protocol in ("enum", "task"):
        need(source == checked.canonical_bytes, "nominal Core")
    else:
        need(source == raw, "source spelling")
    need(not (stage/"first").read_bytes() and not (stage/"second").read_bytes(), "admissions")
    before = checked.as_dict()
    old = before["schema"]
    new = old if old == "hepta.hia.program.v9" else "hepta.hia.program.v8"
    changed = (stage/"promoted").read_bytes()
    spelling = json.dumps(old).encode()
    need(source.count(spelling) == 1 and changed == source.replace(spelling, json.dumps(new).encode()),
         "only schema digit may change")
    promoted = verify_program(dict(before, schema=new))
    need(verify_program(json.loads(changed)).canonical_bytes == promoted.canonical_bytes,
         "promoted Core")
    need(text == render_assembly(promoted.as_dict()).encode(), "canonical text")
    need(assemble_program(text).canonical_bytes == promoted.canonical_bytes, "reread text")
    return text, dict(protocol=protocol, original=old[-1], promoted=new[-1], input=digest(raw),
                      source_core=checked.sha256, promoted_core=promoted.sha256, text=digest(text),
                      text_bytes=len(text), pure=all(not f["effects"] for f in before["functions"]))


def controls(folder, data, work):
    src = data["examples/hia_ndu_root_coin/baseline_k0.core.hepta"]
    rejects = {
        "short": src[:-2],
        "extra": src + b"{}",
        "width": src.replace(b'"u8"', b'"u64"', 1),
        "unknown": src.replace(b'"draw"', b'"miss"', 1),
        "predicate": src.replace(b'compare.lt', b'int.add.wrap'),
        "missing": b"{}",
        "too-big": b" " * (1048577 - len(src)) + src,
    }
    results = {}
    for label, raw in rejects.items():
        need(raw != src, "mutation")
        stage = work/label
        status = 74 if label == "too-big" else 75
        route(folder, raw, "private", stage, status)
        need((stage/"first").exists() and not (stage/"promoted").exists(), "first gate")
        results[label] = ["first", status]
    for label, kernel, raw in [
        ("two-tags", "version", src + src),
        ("escape", "version", src.replace(b"draw", br"dr\u0061w")),
        ("bad-version", "version", src.replace(b"program.v8", b"program.v0")),
        ("missing-export", "render", src),
        ("unexpected-export", "render-flat", data["examples/hia_safe_core/scalar_calls_depth4.core.hepta"]),
        ("task-as-record", "enum", data["examples/hia_program/cooperative_task.hepta"]),
        ("base-as-task", "lower", src),
        ("mutated-second", "admit", arm(folder/"version", src).replace(b"compare.lt", b"int.add.wrap")),
    ]:
        arm(folder/kernel, raw, 75)
        results[label] = [kernel, 75]
    return results


def run(root, matrix, folder):
    sys.path.insert(0, str(root))
    data = read_files(root, matrix, folder)
    with TemporaryDirectory() as d:
        work = Path(d)
        rows = {name: compare_one(folder, raw, work/str(i))[1] for i, (name, raw) in enumerate(data.items())}
        negative = controls(folder, data, work)
    counts = {mode: sum(r["protocol"] == mode for r in rows.values())
              for mode in ("private", "exports", "enum", "task")}
    return dict(images=IMAGES, manifest=MATRIX, passed=len(rows), counts=counts,
                promoted=sum(v["original"] != v["promoted"] for v in rows.values()),
                pure=sum(v["pure"] for v in rows.values()),
                text_bytes=sum(v["text_bytes"] for v in rows.values()), controls=negative, cases=rows)


if __name__ == "__main__":
    print(json.dumps(run(*(Path(s).resolve(strict=True) for s in sys.argv[1:])), indent=2, sort_keys=True))
