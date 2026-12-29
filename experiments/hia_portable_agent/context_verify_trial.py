"""Check every individual and grouped plan, plus actual SDK-style selections and CLI refusals."""
from __future__ import annotations

from base64 import b64encode
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import context_verify as cv
from context_artifact_trial import Builder, source, read, FRAMES, pin, wire, need, planner


def product(selection, builder):
    receipt, obj, image = builder.emit(wire(selection["request"]), selection["proof_key"],
                                       selection["timing_key"])
    return dict(receipt=receipt, object_b64=b64encode(obj).decode(), image_b64=b64encode(image).decode())


def compare(builder):
    need(builder.identity == FRAMES, "reviewed compiler")
    rows, obligations, relations = [], Counter(), Counter()
    distinct = set()
    examples = []

    def one(req, *, example=False):
        plan = planner.plan_context(req)
        need(plan["status"] == "candidates", "valid request")
        for item in plan["candidates"]:
            selection = dict(request=req, proof_key=item["proof_key"], timing_key=item["timing_key"])
            selection["product"] = product(selection, builder)
            raw = wire(selection)
            report = cv.verify(planner.read_request(raw))
            need(report["status"] == "checked_under_contract" and not report["execution_authorized"]
                 and not report["replacement_enabled"] and not report["product_executed"] and
                 report["product_sha256"] == pin(wire(selection["product"])), "authority")
            rows.append([pin(raw), pin(wire(report))])
            relations[report["relation"]] += 1
            for check in report["obligations"]:
                need(check["result"] == "unsat", "incomplete")
                obligations[check["name"]] += 1
                distinct.add(check["smt2_sha256"])
            if example:
                examples.append([selection, report])

    req = read("context-records.json")
    for expression, width, *_ in read("packed-static.json")["checked"]["records"]:
        req["terms"] = [dict(sign="+", offset=0, source=source(expression, width))]
        one(req)
    one(read("context-images.json"))
    need(len(rows) == 598, "individual")
    for group in read("wide-static.json")["checks"]["groups"]:
        req["terms"] = [dict(sign=s, offset=i, source=source(e, group["width"]))
                        for s, i, e, _ in group["inputs"]]
        one(req)
    need(len(rows) == 1158, "grouped")
    for label in ("records", "images"):
        one(read("context-"+label+".json"), example=True)
    need(len(rows) == 1165 and len(examples) == 7, "samples")

    def cli(raw, expected=None):
        proc = subprocess.run([sys.executable, "-IB", HERE/"context_verify.py"],
                              input=raw, capture_output=True, env={"PATH": ""}, timeout=100)
        need(proc.returncode == (2 if expected is None else 0) and not proc.stderr, "cli exit")
        data = json.loads(proc.stdout)
        if expected is not None:
            need(data == expected, "fresh checker process")
        else:
            need(data["status"] == "retain" and not data["execution_authorized"], "retain")

    refusals = 0
    for selection, report in examples:
        need(cv.check(wire(selection)) == report, "readback")
        cli(wire(selection), report)
        for name in ("proof_key", "timing_key", "object_b64", "image_b64", "receipt", "contract"):
            changed = deepcopy(selection)
            p = changed["product"]
            if name.endswith("_key"):
                changed[name] = "0"*64
            elif name.endswith("_b64"):
                p[name] = p[name][4:]
            elif name == "receipt":
                p["receipt"]["execution_authorized"] = True
            else:
                changed["request"]["contract"]["immutable"] = False
            need(cv.check(wire(changed))["status"] == "retain", "reject changed " + name)
            refusals += 1
    cli(b'{"request":null,"request":null}')
    cli(wire(dict(examples[0][0], product=examples[-1][0]["product"])))
    for req, expr, width in [(examples[0][0]["request"], "a+b+c-d+e-f", 64),
                             (examples[-1][0]["request"], "a-b", 64)]:
        try:
            cv.source_step(req, expr, width)
        except ValueError as exc:
            need(str(exc).startswith("counterexample supplied_core_to_row"), "specific violation")
        else:
            raise ValueError("missed source mismatch")
    return dict(schema="hepta.hia.context-verify-trial.v1", compiler=builder.identity,
                solver=cv.z.get_version_string(), checks=len(rows), individual=598, grouped=560,
                examples=7, fresh_processes=7, changed_refusals=refusals, cli_refusals=2,
                model_counterexamples=2, relations=relations, obligations=obligations,
                distinct_queries=len(distinct), limit_cache=cv.limits.cache_info()._asdict(),
                index=pin(wire(rows)), source=pin(Path(__file__).read_bytes()),
                checker=pin(Path(cv.__file__).read_bytes()), samples=[r for _, r in examples],
                candidate_execution=False, deployed=False)


if __name__ == "__main__":
    need(len(sys.argv) == 2, "usage: context_verify_trial.py FRAMES")
    with TemporaryDirectory(prefix="hia-verify-") as cwd:
        result = compare(Builder(Path(sys.argv[1]).resolve(strict=True), Path(cwd)))
    print(json.dumps(result, indent=2, sort_keys=True))
