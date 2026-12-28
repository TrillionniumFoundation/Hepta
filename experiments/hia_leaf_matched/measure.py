"""Compare table and unroll specializations with the same choices in C++ and Rust."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PREVIOUS = HERE.parent / "hia_leaf_stream"
PIN = "284f5e2024758307befb81f34e6b1fe19e748a2cc76586d73b9339c019784aad"
spec = importlib.util.spec_from_file_location("stream_measure", PREVIOUS / "measure.py")
stream = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stream)
old, base, require, digest = stream.old, stream.old.base, stream.require, stream.digest
ARMS = ("compact", "tables", "cpp", "rust", "cpp_matched", "rust_matched")
LABELS = stream.LABELS


def sources():
    return {name: digest((HERE / name).read_bytes()) for name in ("matched.cpp", "matched.rs", "measure.py")}


def matched(tmp):
    commands = {}
    for lang, ext in (("cpp", "cpp"), ("rust", "rs")):
        file = "matched." + ext
        arm = lang + "_matched"
        (tmp / file).write_bytes((HERE / file).read_bytes())
        commands[arm] = [file if a == "tasks."+ext else arm+".so" if a == lang+".so" else a
                         for a in base.COMMANDS[lang]]
        subprocess.run(commands[arm], cwd=tmp, check=True, timeout=90)
    return commands


def order():
    rng = random.Random(128731)
    rows = []
    for _ in range(4):
        batch = [[ARMS[(n+shift) % 6] for n in (0, 1, 5, 2, 4, 3)] for shift in range(6)]
        rng.shuffle(batch)
        rows.extend(batch)
    return rows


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
    require(digest((PREVIOUS / "results.json").read_bytes()) == PIN, "record")
    prior = json.loads((PREVIOUS / "results.json").read_bytes())
    initial = json.loads((source / "results.json").read_bytes())
    old.verify_environment(initial, root)
    require(stream.sources() == prior["sources"] and prior["driver_sha256"] ==
            digest((PREVIOUS / "measure.py").read_bytes()), "stream lowering and driver")
    program = stream.assemble_program((source / "tasks.hepta").read_text(), source_name="tasks.hepta")
    require(not out.is_relative_to(root), "external outputs")
    out.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema="hepta.hia.leaf-matched.v1", previous=PIN, sources=sources(),
                  cpu=prior["cpu"], kernel=prior["kernel"], affinity=prior["affinity"], nice=prior["nice"],
                  arms=ARMS, fields=base.FIELDS, rounds=order(), samples=[], failures=0)

    def write():
        raw = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
        (out / "results.json").write_bytes(raw)
        return digest(raw)

    with tempfile.TemporaryDirectory(dir=out) as stage:
        tmp = Path(stage)
        require(base.build(PROJECT, tmp) == initial["build"] and
                base.artifacts(tmp) == initial["artifacts"], "three original libraries and observer")
        for mode, builder in (("compact", stream.build_leaf), ("tables", stream.build_stream)):
            receipt = builder(program, tmp / (mode+".so"), foreign_buffer_exports=old.EXPORTS, mode=mode)
            require(receipt == prior["images"][mode], "fixed HIA image")
        report["commands"] = matched(tmp)
        report["controls"] = {arm: base.controls(tmp, arm) for arm in ARMS}
        report["negative_controls"] = challenge(tmp)
        write()
        require(all(row == initial["controls"]["hia"] for row in report["controls"].values()), "ABI controls")
        for task, _, pos, code, diagnostic in report["negative_controls"]:
            value = 0 if pos in (2055, 8) else (1 if task == "histogram" else 123)
            require(code == 71 and diagnostic == f"MISMATCH {pos} {value ^ 1} {value}", "negative oracle")
        report["artifacts"] = {name: digest((tmp / name).read_bytes()) for name in
                               ["observe", *(arm+".so" for arm in ARMS)]}
        for name, value in report["artifacts"].items():
            if name in prior["artifacts"]:
                require(prior["artifacts"][name] == value, "binary identity")
        files = base.snapshot(root)
        data = stream.datasets(root, files, tmp)
        require(data == initial["datasets"], "same full-corpus oracles")
        other = tmp / "archive"
        other.mkdir()
        data["ci_record"] = stream.ci_record(root, files, other)
        require(data == prior["datasets"], "full input and output identity")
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
        again = tmp / "repeat"
        again.mkdir()
        require(matched(again) == report["commands"], "build settings")
        for arm in ARMS[-2:]:
            require((again / (arm+".so")).read_bytes() == (tmp / (arm+".so")).read_bytes(), "rebuilt control")
        for label in LABELS:
            folder, kernel = (other, "json_marks") if label == "ci_record" else (tmp, label)
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((folder / (kernel+suffix)).read_bytes()) == data[label][key], "input check")
        for name, value in report["artifacts"].items():
            require(value == digest((tmp / name).read_bytes()) == digest((other / name).read_bytes()),
                    "loaded library or observer changed")
        require(sources() == report["sources"] and old.base.sources() == initial["sources"] and
                old.base.snapshot(root) == files and stream.sources() == prior["sources"],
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
