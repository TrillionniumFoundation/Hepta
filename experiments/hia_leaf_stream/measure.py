"""Replay fixed binaries plus indexed and table lowering on three real streams."""
import argparse
from collections import Counter
import json
import lzma
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
FIRST = HERE.parent / "hia_leaf_opt"
sys.path[:0] = [str(FIRST), str(PROJECT)]
import measure_leaf as old
from cases import datasets, digest, markers, require
from hepta.hia_leaf_stream import build_stream
from hepta.hia_leaf_native import build_leaf
from hepta.hia_agent_assembly import assemble_program


ARMS = ("hia", "compact", "flow", "tables", "cpp", "rust")
LABELS = ("histogram", "json_marks", "ci_record")
RECORD = "review-evidence/hia-native-rewrite-20261111/first-ci-f174-qualification.json.xz"
PREVIOUS = "29f682e7f3c78e679816b030ab0aa3a23c75ba62da7bdaa7e5658e04ca1fb732"


def sources():
    return dict(old.sources(), **{p.name: digest(p.read_bytes()) for p in
                [PROJECT / "hepta" / filename for filename in
                 ("hia_leaf_flow.py", "hia_leaf_indexed.py", "hia_leaf_stream.py", "hia_leaf_table.py")]})


def order():
    rng = random.Random(11243)
    rows = []
    for _ in range(4):
        batch = [[ARMS[(n+shift) % 6] for n in (0, 1, 5, 2, 4, 3)] for shift in range(6)]
        rng.shuffle(batch)
        rows.extend(batch)
    return rows


def ci_record(root, manifest, folder):
    encoded = (root / RECORD).read_bytes()
    require(digest(encoded) == manifest[RECORD], "verified compressed input")
    with lzma.open(root / RECORD) as source:
        data = source.read(64 << 20)
    require(len(data) == 53015541 and digest(data) ==
            "bb2452d2d7f7c02841983ded3b899836d9ae4c620cc9bb89b137fb9a1bdd1c37", "complete archive")
    require(type(json.loads(data.decode("utf-8"))) is dict, "complete JSON document")
    marks, states = markers(data, 8191)
    symbols = {str(k): v for k, v in Counter(marks).items()}
    marks += struct.pack("<" + "Q"*len(states), *states)
    (folder / "json_marks.in").write_bytes(data)
    (folder / "json_marks.ref").write_bytes(marks)
    return dict(source=RECORD, compressed_sha256=digest(encoded), files=1, sha256=digest(data),
                bytes=len(data), chunk=8191, chunks=len(states), reference_bytes=len(marks),
                reference_sha256=digest(marks), symbols=symbols,
                boundary_states={str(k): v for k, v in Counter(states).items()})


def challenge(folder):
    # Change one independently known bin or mark, then the high byte
    # of the complete packed return. The observer must report that offset.
    (folder / "one").write_bytes(b"{")
    results = []
    for task, size, pos, value in (("histogram", 2048, 123*8, 1), ("json_marks", 1, 0, 123)):
        for damaged in (pos, size+7):
            oracle = bytearray(size+8)
            oracle[pos] = value
            oracle[damaged] ^= 1
            (folder / "damaged").write_bytes(oracle)
            for arm in ARMS:
                run = subprocess.run(["./observe", task, "./"+arm+".so", "one", "damaged"],
                                     cwd=folder, capture_output=True, timeout=30)
                results.append([task, arm, damaged, run.returncode, run.stderr.decode("ascii").strip()])
    return results


def measure(root, out):
    source = old.PREVIOUS
    base = old.base
    require(digest((source / "results.json").read_bytes()) == old.PRIOR and
            digest((FIRST / "results.json").read_bytes()) == PREVIOUS, "earlier receipts")
    initial = json.loads((source / "results.json").read_bytes())
    prior = json.loads((FIRST / "results.json").read_bytes())
    old.verify_environment(initial, root)
    require(old.sources() == prior["sources"] and prior["driver_sha256"] ==
            digest((FIRST / "measure_leaf.py").read_bytes()), "previous lowering unchanged")
    program = assemble_program((source / "tasks.hepta").read_text(), source_name="tasks.hepta")
    require(not out.is_relative_to(root), "external outputs")
    out.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema="hepta.hia.leaf-stream.v1", previous=PREVIOUS, sources=sources(),
                  driver_sha256=digest(Path(__file__).read_bytes()), cpu=prior["cpu"], kernel=prior["kernel"],
                  affinity=prior["affinity"], nice=prior["nice"], arms=ARMS, fields=base.FIELDS, rounds=order(),
                  samples=[], failures=0, images={})

    def write():
        raw = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
        (out / "results.json").write_bytes(raw)
        return digest(raw)

    with tempfile.TemporaryDirectory(dir=out) as stage:
        tmp = Path(stage)
        require(base.build(PROJECT, tmp) == initial["build"] and
                base.artifacts(tmp) == initial["artifacts"], "three original libraries and observer")
        for mode, builder in (("compact", build_leaf), ("flow", build_stream), ("tables", build_stream)):
            receipt = builder(program, tmp / (mode+".so"), foreign_buffer_exports=old.EXPORTS, mode=mode)
            report["images"][mode] = receipt
        require(report["images"]["compact"] == prior["images"]["compact"], "compact binary")
        report["controls"] = {arm: base.controls(tmp, arm) for arm in ARMS}
        report["negative_controls"] = challenge(tmp)
        write()
        require(all(row == initial["controls"]["hia"] for row in report["controls"].values()), "ABI controls")
        for task, _, pos, code, diagnostic in report["negative_controls"]:
            value = 0 if pos in (2055, 8) else (1 if task == "histogram" else 123)
            require(code == 71 and diagnostic == f"MISMATCH {pos} {value ^ 1} {value}", "negative oracle")
        report["artifacts"] = {name: digest((tmp / name).read_bytes()) for name in
                               ["observe", *(arm+".so" for arm in ARMS)]}
        report["counts"] = {a: old.counts(tmp / (a+".so")) for a in ARMS[:4]}
        files = base.snapshot(root)
        data = datasets(root, files, tmp)
        require(data == initial["datasets"], "same full-corpus oracles")
        other = tmp / "archive"
        other.mkdir()
        data["ci_record"] = ci_record(root, files, other)
        report["datasets"] = data
        for name in ("observe", *(arm+".so" for arm in ARMS)):
            os.link(tmp / name, other / name)
        write()
        print("reproduced fixed binaries, inputs and all oracles", flush=True)
        for r, arms in enumerate([ARMS, *report["rounds"]], start=-1):
            for i in range(3):
                label = LABELS[(i+r)%3]
                for arm in arms:
                    observed = (base.sample(other, "json_marks", arm) if label == "ci_record" else
                                base.sample(tmp, label, arm))
                    report["samples"].append([r, label, arm, observed])
                    report["failures"] += int(isinstance(observed, dict))
                    write()
            if r in (-1, 5, 11, 17, 23):
                print("completed round", r, "failures", report["failures"], flush=True)
        for mode in ("flow", "tables"):
            second = build_stream(program, tmp / (mode+".repeat"), foreign_buffer_exports=old.EXPORTS, mode=mode)
            require(second == report["images"][mode] and
                    (tmp / (mode+".repeat")).read_bytes() == (tmp / (mode+".so")).read_bytes(),
                    "fresh post-timing linkage")
        for label in LABELS:
            folder, kernel = (other, "json_marks") if label == "ci_record" else (tmp, label)
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((folder / (kernel+suffix)).read_bytes()) == data[label][key], "input check")
        for name, value in report["artifacts"].items():
            require(value == digest((tmp / name).read_bytes()) == digest((other / name).read_bytes()),
                    "loaded library or observer changed")
        require(sources() == report["sources"] and old.base.sources() == initial["sources"] and
                old.base.snapshot(root) == files and digest(Path(__file__).read_bytes()) == report["driver_sha256"],
                "source recheck")
        report["post_run_verified"] = True
    print("results.json", write(), flush=True)
    require(report["failures"] == 0, "native failures retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    measure(args.source.resolve(), args.out.resolve())
