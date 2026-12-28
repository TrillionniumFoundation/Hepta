#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Pack or review a deterministic Pair8 proof bundle on Linux x86-64.

The reviewer takes a separately trusted package SHA-256, immutable subjects and
a pinned checker snapshot. It regenerates and solves the proof without loading
the supplied image, running a producer or consulting any private Worker store.
"""
from __future__ import annotations

import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


SCHEMA = "hepta.hia.pair8-reviewed-package.v1"
PUBLIC_CANONICAL_SHA = "b0612e47204c3d2c6c4dce210e3a2aae41a06b673b80af7e81f91c21ee28dd7d"
TARGET = "x86_64-unknown-linux-gnu"
REVISION = "93bea8ccc50e7114404e6299920811e754cd39bd"
PYTHON_SHA = "3641fc9500a9ec93bfb73a23eceace99ab80115d7d11d8c03853153f1f086750"
MATRIX = "docs/evidence/hia-pair8/matrix.json"
MATRIX_SHA = "3fe289200f5374193692af41b502ec31c51ffacdd88c99d59d6e8e0f954132da"
LEAN = "experiments/hia_pair_select8/PairSelect8.lean"
LEAN_SHA = "20687a884a522a3ac3489f57423534a287deaa1411af82ee22002338863b465a"
REVERSED_MIN_BASE = "6ce05c83380a9ab5325e51edceb888c5fe716c6538683631da687d52e4f7f540"
SUBJECTS = {"base": "base.hepta", "candidate": "candidate.hepta", "object": "pair.o", "image": "pair.so"}
LIMIT = 256 << 10
MACHINE = ("caller_contract_nonvacuous", "machine_memory_access_bounds",
           "sysv_stack_alignment_and_preservation", "all_inputs_reach_a_terminal_model_outcome",
           "core_to_final_image_return_abort_and_caller_bytes")
SCOPE = dict(fresh_core_equivalence_checked=True, fresh_final_image_checked=True,
             producer_reemission_used=False, artifact_executed=False, loaded_bytes_bound=False,
             deployment_authority=False, lean_kernel_invoked=False, whole_language_soundness_proved=False,
             performance_qualified=False, installation_changed=False)


class Refused(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Refused(reason)


def sha(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate_member")
        return result

    def reject(value):
        raise Refused("unknown_number")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject)


def same(actual, expected, reason):
    require(wire(actual) == wire(expected), reason)


def read(path, limit=LIMIT):
    file = Path(path).absolute()
    require(file.resolve(strict=True) == Path(os.path.abspath(file)), "redirected_input")
    fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size <= limit, "file_kind_or_size")
        raw = f.read(before.st_size + 1)
        for after in (os.fstat(fd), file.lstat()):
            require(before[:7] == after[:7] and before.st_size == len(raw)
                    and before.st_ctime_ns == after.st_ctime_ns and before.st_mtime_ns == after.st_mtime_ns,
                    "input_changed")
        return raw


def publish(path, raw):
    target = Path(path).absolute()
    require(target.parent.resolve(strict=True) == Path(os.path.abspath(target.parent)), "redirected_output")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".pair8-") as name:
        staged = Path(name) / "bundle"
        with staged.open("xb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        require(read(staged) == raw, "publication")
        os.link(staged, target)
    require(read(target) == raw, "publication")


def checker_snapshot(root, private):
    """Pin the complete flat import package before importing any Hepta code."""
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
            and os.uname().machine == "x86_64", "require_linux_x64_python_IB")
    require(not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "ambient_profile")
    require(not any(k == "hepta" or k.startswith("hepta.") for k in sys.modules), "preloaded_checker")
    package = root / "hepta"
    files = sorted(package.glob("*.py"))
    require(len(files) == 314 and all(re.fullmatch(r"[A-Za-z0-9_]+\.py", f.name) for f in files),
            "checker_inventory")
    entries = {}
    total = 0
    for file in files:
        entries[file.name] = read(file, 1 << 20)
        total += len(entries[file.name])
        require(total <= 8 << 20, "checker_budget")
    require(sha(wire({k: sha(v) for k, v in entries.items()})) == PYTHON_SHA, "checker_identity")
    matrix, lean = read(root / MATRIX), read(root / LEAN)
    require(sha(matrix) == MATRIX_SHA and sha(lean) == LEAN_SHA, "reference_identity")
    destination = private / "hepta"
    destination.mkdir(mode=0o700)
    for name, data in entries.items():
        (destination / name).write_bytes(data)
    sys.path.insert(0, str(private))
    from hepta.hia_pair8_checked import recheck_pair8
    return recheck_pair8, decode(matrix), lean


def subjects(directory):
    return {key: read(directory / name, 32 << 10) for key, name in SUBJECTS.items()}


def selected(blobs, matrix, lean):
    """Allow only reviewed fixture identities. Equivalence still needs a fresh proof."""
    require(set(blobs) == set(SUBJECTS), "subject_names")
    hashes = {k: sha(v) for k, v in blobs.items()}
    entries = matrix["subjects"]
    candidates = [k for k, row in entries.items() if hashes["candidate"] == row["core_sha256"]]
    require(len(candidates) == 1, "candidate")
    request = candidates[0]
    row = entries[request]
    require(hashes["base"] in {r["core_sha256"] for r in entries.values()}
            or (request == "0200" and hashes["base"] == REVERSED_MIN_BASE), "base")
    require(row["object_sha256"] == hashes["object"] and row["final_image_sha256"] == hashes["image"], "elf_identity")
    a, b = bytes.fromhex(request)
    match = re.findall(rb"^def body_%d_%d : List UInt8 := \[((?:0x[0-9a-f]{2}, ){7}0x[0-9a-f]{2})\]$" % (a, b),
                       lean, re.MULTILINE)
    require(len(match) == 1, "lean_literal")
    literal = bytes(int(token, 16) for token in match[0].split(b", "))
    require(literal.hex() == row["body"] and sha(literal) == row["text_sha256"], "text_table")
    for key, offset in (("object", 64), ("image", 4096)):
        require(blobs[key][offset:offset+8] == literal and blobs[key].count(literal) == 1, "text_location")
    return request, hashes, literal


def query(raw, name, answer, pin):
    require(sha(raw) == pin, "query_identity")
    return dict(name=name, result=answer, query_sha256=pin, smt2=raw.decode("ascii"))


def render(blobs, checker):
    recheck, matrix, lean = checker
    selector, hashes, literal = selected(blobs, matrix, lean)
    with tempfile.TemporaryDirectory(prefix="pair8-proof-") as work:
        directory = Path(work) / "queries"
        try:
            report = recheck(blobs["base"], blobs["candidate"], blobs["object"], blobs["image"],
                             timeout_ms=15000, query_directory=directory)
        except ValueError as error:
            if str(error) == "E_HIA_OPT_NOT_VERIFIED: rejected: a scalar/effect/trap counterexample exists":
                raise Refused("core_counterexample") from None
            raise Refused("fresh_proof") from None
        binding, core, machine = (report[k] for k in ("binding", "verification", "machine_validation"))
        require(report["schema"] == "hepta.hia.pair8-recheck.v1" and report["status"] == "verified",
                "recheck")
        same(report["claims"], {k: SCOPE[k] for k in ("fresh_core_equivalence_checked", "fresh_final_image_checked",
             "producer_reemission_used", "artifact_executed", "loaded_bytes_bound", "deployment_authority")}, "claims")
        require(binding["target"] == TARGET and binding["instruction_profile"] == "u32-pair-select8.v1"
                and binding["text_sha256"] == sha(literal) and binding["object_sha256"] == hashes["object"]
                and binding["artifact_sha256"] == hashes["image"], "binding")
        same(binding["request"], list(bytes.fromhex(selector)), "selector")
        require(core["status"] == "verified" and core["preconditions"] == [] and core["model_obligations"] == [],
                "core")
        for name in ("base", "candidate"):
            require(hashes[name] == core[name+"_input_sha256"] == core[name+"_sha256"] ==
                    binding[name+"_core_sha256"] == binding[name+"_input_sha256"], "core_inputs")
        same({k: v for k, v in core["solver"].items() if k != "library_path"}, matrix["solver"], "core_solver")
        same(machine["solver"], matrix["solver"], "machine_solver")
        same(machine["source_identity"], matrix["checker"], "checker")
        require(machine["status"] == "smt_validated" and machine["profile"] == matrix["profile"]
                and machine["ok"] is True and machine["complete"] is True
                and machine["checker"]["producer_reemission_used"] is False
                and machine["validation_mode"] == "independent_supplied_bytes", "machine")
        core_obligation, = core["obligations"]
        require(core_obligation["result"] == "unsat", "core_equivalence")
        queries = [query(core_obligation["smt2"].encode(), "core_equivalence", "unsat", core_obligation["smt2_sha256"])]
        for i, (name, obligation) in enumerate(zip(MACHINE, machine["obligations"], strict=True)):
            answer = "sat" if i == 0 else "unsat"
            file = f"{i:02}-{name}.smt2"
            require(obligation["name"] == name and obligation["expected"] == obligation["result"] == answer
                    and obligation["reason_unknown"] is None and obligation["query_file"] == file, "machine_query")
            same(decode(read(directory / (file + ".result.json"))), obligation, "solver_result")
            queries.append(query(read(directory / file), name, answer, obligation["query_sha256"]))
        witness, = (cell for cell in matrix["rows"] if cell["source"] == cell["image"] == selector)
        require(witness["status"] == "smt_validated" and witness["final_query_sha256"] == queries[-1]["query_sha256"],
                "matrix_query")
    # Exclude paths, nonces and time-dependent solver budgets from portable bytes.
    return dict(schema=SCHEMA, target=TARGET, instruction_profile=binding["instruction_profile"],
                entry_symbol="calculate", selector=selector, text_hex=literal.hex(), scope=SCOPE,
                inputs={k: dict(sha256=hashes[k], size=len(v), data_base64=base64.b64encode(v).decode("ascii"))
                        for k, v in blobs.items()},
                review=dict(reference_commit=REVISION, checker_sources_sha256=PYTHON_SHA,
                            matrix_sha256=MATRIX_SHA, lean_literal_source_sha256=LEAN_SHA,
                            core_checker_sha256=core["checker_sha256"], rechecker_sha256=binding["rechecker_sha256"],
                            solver=machine["solver"], core_profile=core["profile"], machine_profile=machine["profile"],
                            model_counts=machine["model_counts"], assumptions=machine["assumptions"],
                            unproved_obligations=machine["unproved_obligations"], queries=queries))


def encode(package):
    data = wire(package) + b"\n"
    require(len(data) <= LIMIT, "package_size")
    return data


def verify(raw, expected, checker):
    require(type(raw) is bytes and len(raw) <= LIMIT and sha(raw) == expected, "package_pin")
    package = decode(raw)
    require(raw == encode(package) and package["schema"] == SCHEMA, "canonical_package")
    same(package["scope"], SCOPE, "authority")
    require(set(package["inputs"]) == set(SUBJECTS), "subject_names")
    blobs = {}
    for name in SUBJECTS:
        row = package["inputs"][name]
        data = base64.b64decode(row["data_base64"], validate=True)
        require(0 < len(data) <= 32 << 10 and type(row["size"]) is int
                and row["size"] == len(data) and row["sha256"] == sha(data), "subject_binding")
        blobs[name] = data
    # Only recomputed queries are solved. Never send package strings to an SMT parser.
    fresh = render(blobs, checker)
    require(encode(fresh) == raw, "fresh_proof_mismatch")
    return fresh


def match_receipt(package, raw, expected):
    """Optional externally trusted redacted receipt. It is never shipped inside the package."""
    require(sha(raw) == expected, "receipt_pin")
    public = decode(raw)
    require(sha(wire(public)) == PUBLIC_CANONICAL_SHA, "unreviewed_receipt")
    require(public["schema"] == "hepta.hia.pair8-offline-receipt.v1" and public["status"] == "PASS"
            and public["sources"]["hepta"]["commit"] == REVISION
            and public["sources"]["runtime"]["commit"] == "307a80fbe5daf7090cdd1d656255973f863c90c6"
            and public["ssh"]["recorded_cleanup"] is True and public["transport"]["original_jobs"] == 14
            and public["transport"]["matching_replayed_responses"] == 14
            and public["transport"]["matching_terminals"] == 14
            and public["transport"]["complete_inventories"] == 16
            and public["scope"]["worker_pair8_emission"] is False and public["scope"]["image_executed"] is False
            and public["scope"]["local_cli"] is True and public["scope"]["deployment_authority"] is False,
            "receipt_scope")
    local = public["local"]
    same(local["artifacts"], {k: dict(bytes=r["size"], sha256=r["sha256"]) for k, r in package["inputs"].items()},
         "receipt_subjects")
    require(package["text_hex"] == local["text_hex"] and local["fresh_solver_checks"] == 6, "receipt_proof")
    core, *machine = package["review"]["queries"]
    same(local["core_query"], dict(sha256=core["query_sha256"], result=core["result"]), "receipt_core")
    same(local["machine_queries"], [{k: v for k, v in r.items() if k != "smt2"} for r in machine], "receipt_machine")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--expected-receipt-sha256")
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack", allow_abbrev=False)
    pack.add_argument("--local", type=Path, required=True)
    pack.add_argument("--output", type=Path, required=True)
    verify_cmd = commands.add_parser("verify", allow_abbrev=False)
    verify_cmd.add_argument("--package", type=Path, required=True)
    verify_cmd.add_argument("--expected-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        require((args.receipt is None) == (args.expected_receipt_sha256 is None), "receipt_selection")
        os.umask(0o077)
        with tempfile.TemporaryDirectory(prefix="pair8-checker-") as source:
            private = Path(source)
            os.environ["PATH"] = str(private)
            checker = checker_snapshot(args.hepta, private)
            if args.command == "pack":
                package = render(subjects(args.local), checker)
                raw = encode(package)
            else:
                raw = read(args.package)
                package = verify(raw, args.expected_sha256, checker)
            if args.receipt:
                match_receipt(package, read(args.receipt, 9000), args.expected_receipt_sha256)
            if args.command == "pack":
                publish(args.output, raw)
        result = dict(status="PASS", action=args.command, package_sha256=sha(raw), package_bytes=len(raw),
                      schema=SCHEMA, selector=package["selector"], text_hex=package["text_hex"],
                      subject_sha256={k: v["sha256"] for k, v in package["inputs"].items()},
                      matched_public_receipt_sha256=args.expected_receipt_sha256,
                      fresh_solver_checks=6, scope=SCOPE)
    except Refused as error:
        result = dict(status="HOLD", reason=str(error))
    except Exception:
        result = dict(status="HOLD", reason="invalid_or_unavailable_input")
    print(wire(result).decode())
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
