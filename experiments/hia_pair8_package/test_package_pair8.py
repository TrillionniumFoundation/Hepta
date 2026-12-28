# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Exercise reviewed inputs and optional fresh 12-by-12 packaging matrix."""
import argparse
import base64
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_pair8 as p

MINIMUM_SHA = "e8112284964bd2424d9ed768f7ad254a5160e0012ca7428b78be0ba3b46c323c"


def controls(blobs, checker, scratch):
    good = p.render(blobs, checker)
    raw = p.encode(good)
    p.require(p.sha(raw) == MINIMUM_SHA, "unexpected_fixture")
    p.same(p.verify(raw, MINIMUM_SHA, checker), good, "replay")
    path = scratch/"package.json"
    p.publish(path, raw)
    p.require(p.read(path) == raw, "saved_bytes")
    refused = Counter()

    def reject(what, action):
        try:
            action()
        except (ValueError, OSError):
            refused[what] += 1
        else:
            raise AssertionError(what)

    def changed(package):
        data = p.encode(package)
        # Re-pin the changed package in this negative test. Deeper checks must still reject it.
        p.verify(data, p.sha(data), checker)

    reject("already_exists", lambda: p.publish(path, raw))
    p.require(p.read(path) == raw, "overwrote_existing")
    alias = scratch/"alias"
    alias.symlink_to(path)
    reject("symlink", lambda: p.read(alias))
    reject("missing_pin", lambda: p.verify(raw, None, checker))
    reject("wrong_pin", lambda: p.verify(raw, "a"*64, checker))
    reject("untrusted_receipt", lambda: p.match_receipt(good, b"{}", "0"*64))
    for altered in (raw[:-1], raw + b"\n", b'{"scope":0,' + raw[1:], raw.replace(b'false', b'NaN', 1),
                    b"x"*(p.LIMIT+1)):
        reject("framing", lambda: p.verify(altered, p.sha(altered), checker))
    for name, blob in blobs.items():
        bad = deepcopy(good)
        new = blob[:-1] + bytes([blob[-1] ^ 1])
        bad["inputs"][name].update(data_base64=base64.b64encode(new).decode(), sha256=p.sha(new))
        reject("rehash_"+name, lambda: changed(bad))
    for key in ("artifact_executed", "loaded_bytes_bound", "deployment_authority", "lean_kernel_invoked"):
        bad = deepcopy(good)
        bad["scope"][key] = True
        reject("excess_authority", lambda: changed(bad))
    for field in ("smt2", "result", "query_sha256"):
        bad = deepcopy(good)
        bad["review"]["queries"][-1][field] = "unreviewed"
        reject("submitted_proof", lambda: changed(bad))
    bad = deepcopy(good)
    bad["review"]["queries"].pop(0)
    reject("lost_core_proof", lambda: changed(bad))
    bad = deepcopy(good)
    bad["review"]["assumptions"] = []
    reject("lost_assumptions", lambda: changed(bad))
    bad = deepcopy(good)
    bad["extra"] = "unknown"
    reject("extra_member", lambda: changed(bad))
    return dict(package_sha256=MINIMUM_SHA, package_bytes=len(raw), negative_controls=sum(refused.values()),
                accepted_mutations=0, rejections=dict(refused))


def prepare_fixture(root, checker, scratch):
    reference = checker[1]
    encoder = "examples/hia_bootstrap/pair_select8.hepta"
    encoder_bytes = p.read(root/encoder)
    p.require(p.sha(encoder_bytes) == reference["inputs"][encoder], "encoder")
    resources = scratch/"hepta"/"_data"/encoder
    resources.parent.mkdir(parents=True)
    resources.write_bytes(encoder_bytes)
    os.environ["PATH"] = "/usr/bin:/bin"
    source_path = "benchmarks/hia_checked_plan/minimum.hepta"
    src = p.read(root/source_path)
    p.require(p.sha(src) == reference["inputs"][source_path], "fixture")
    return src


def minimum(src):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_pair8 import build_pair8

    before = assemble_program(src.replace(b"compare.lt(x,y)", b"compare.gt(y,x)"))
    after = assemble_program(src)
    built = build_pair8(after)
    return dict(base=before.canonical_bytes, candidate=after.canonical_bytes,
                object=built.object_bytes, image=built.final_bytes)


def matrix_cases(checker, src):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_pair8 import build_pair8

    reference = checker[1]
    fixtures = {}
    for key, row in reference["subjects"].items():
        code = src.replace(b"compare.lt", b"compare."+row["relation"].encode())
        if row["reverse"]:
            code = code.replace(b"select(lt,x,y)", b"select(lt,y,x)")
        core = assemble_program(code)
        build = build_pair8(core)
        p.require(p.sha(core.canonical_bytes) == row["core_sha256"], "fixture_core")
        fixtures[key] = dict(candidate=core.canonical_bytes, object=build.object_bytes, image=build.final_bytes)
    accepted, refused = {}, []
    for row in reference["rows"]:
        base, image = row["source"], row["image"]
        inputs = dict(fixtures[image], base=fixtures[base]["candidate"])
        expected = row["status"] == "smt_validated"
        try:
            result = p.render(inputs, checker)
        except p.Refused as exc:
            if expected or str(exc) != "core_counterexample":
                raise
            refused.append((base, image))
        else:
            p.require(expected, "accepted_counterexample")
            payload = p.encode(result)
            p.verify(payload, p.sha(payload), checker)
            accepted[base+"-"+image] = p.sha(payload)
    p.require(len(accepted) == 40 and len(refused) == 104, "matrix_counts")
    return dict(freshly_built_fixtures=len(fixtures), accepted_and_verified=len(accepted), rejected=len(refused),
                package_inventory_sha256=p.sha(p.wire(accepted)), native_target_executions=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--expected-receipt-sha256")
    parser.add_argument("--matrix", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        checker = p.checker_snapshot(args.hepta, folder)
        if args.matrix or not args.local:
            src = prepare_fixture(args.hepta, checker, folder)
        blobs = p.subjects(args.local) if args.local else minimum(src)
        result = dict(status="PASS", controls=controls(blobs, checker, folder))
        p.require((args.receipt is None) == (args.expected_receipt_sha256 is None), "receipt_selection")
        if args.receipt:
            package = p.render(blobs, checker)
            receipt = p.read(args.receipt, 9000)
            p.match_receipt(package, receipt, args.expected_receipt_sha256)
            result["matched_public_receipt_sha256"] = args.expected_receipt_sha256
            for field in ("record", "query"):
                public = p.decode(receipt)
                if field == "record":
                    public["transport"]["matching_terminals"] = 13
                else:
                    public["local"]["machine_queries"][-1]["result"] = "sat"
                raw = p.wire(public)
                try:
                    p.match_receipt(package, raw, p.sha(raw))
                except p.Refused:
                    continue
                raise AssertionError("substituted receipt")
            result["receipt_mutations_rejected"] = 2
        if args.matrix:
            result["matrix"] = matrix_cases(checker, src)
        print(json.dumps(result, sort_keys=True))
