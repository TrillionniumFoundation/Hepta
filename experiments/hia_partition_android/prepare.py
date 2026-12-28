"""Generate the exact HIA v9 object and per-file x86-64 reference bytes."""
import argparse
import json
from pathlib import Path
from struct import pack
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "hia_v9_arm64"
sys.path.insert(0, str(BASE))
from qualify import cases, inputs, need, pin, RECORDS
from build import PART, emit

PIN = "2ba4b4d6367cf09e9c3a6cf77413849089ffed7ff81553e031221339c51cf6cb"


def batch(values):
    return pack(">I", len(values)) + b"".join(pack(">I", len(v)) + v for v in values)


def prepare(root, reference, out):
    evidence = (BASE / "results.json").read_bytes()
    need(pin(evidence) == PIN and not out.is_relative_to(root), "prior device evidence and external output")
    prior = json.loads(evidence)
    need(inputs(root) == prior["sources"], "unchanged v9 producer")
    rows = cases(root, reference)[:62]
    records = (PART / "records.json").read_bytes()
    need(pin(records) == RECORDS, "matched native records")
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        images, reports, _ = emit(Path(folder))
        need(reports == prior["build"]["images"], "unchanged v9 emission")
        code = images["planner"].object_bytes
    requests = batch([raw for _, raw, _ in rows])
    answers = batch([result for _, _, result in rows])
    files = {"records.json": records, "planner.o": code, "answers.bin": answers}
    for name, raw in files.items():
        (out / name).write_bytes(raw)
    binding = dict(prior_sha256=PIN, inputs_sha256=pin(requests), request_bytes=len(requests),
                   roster=[name for name, _, _ in rows], image=reports["planner"],
                   files={name: pin(raw) for name, raw in files.items()})
    raw = (json.dumps(binding, sort_keys=True, separators=(",", ":"))+"\n").encode()
    (out / "binding.json").write_bytes(raw)
    print("verified 62 request and answer pairs, binding.json", pin(raw))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "reference", "out"):
        p.add_argument("--"+key, required=True, type=Path)
    args = p.parse_args()
    prepare(args.root.resolve(), args.reference.resolve(), args.out.resolve())
