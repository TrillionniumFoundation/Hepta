"""Explicit source-bound HCL2 native P/L build and finite self-emission after cold.

No prototype selector, inherited seed, host instruction emission, default
route, installation, production or absolute safety claim. The original cold
and isolated post-cold owner deadlines remain 180/3 seconds.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_core_loan_modules import MINIMUM_ORIGINAL_CHECKS, PROTOTYPE_SELECTORS
from tools.qualify_hia_selfhost import compile_stage

LAB = "experiments/hia_hcl2_explicit_v9_20261224"
FINITE = "experiments/hia_hcl2_finite_self_emission_20261224"
SOURCE = {
    "producer": LAB + "/core_loan_module_v9_object_layout_fixed.hepta",
    "linker": LAB + "/core_loan_module_v9_linker.hepta",
}
DEFINITION = {
    "producer": ("core_loan_module_object",
       "2fb24395bf7442e300dcc69ac8722e4d358898d67437badac7bff8b5bd75c448",
       "0910ffb6679be74217593d9b2e13e0987e7d177db27ea9661b67576a4f75f35d",
       "89f61d4c6fdf1987b8d9951d9c3da4cd87f011a2063502ad9526ddfd89eb621c",
       "c41bb83f879a1e238cff7816050fdce1379a4225e7d025225f7edcd29eefb346",
       "1a80b6d812945c5de7ea5464fbeeb0c9620583d86fdf1b9b8aa06b61c0164f99"),
    "linker": ("core_loan_module_linker",
       "5d04e8f67ea784dae5d667aec920a3a8f71d5faa5de3a0087927faf27d41c427",
       "097382f4ee07cd8444c290c58a6fdf0600970d5e06a3339a7421587c8f574a35",
       "7b241e5d3f3b37917d84e6659bc2decd5b77711a7a3ff805ae9eb1d49e8759a2",
       "513dc03518aa8bbb8d1f509b3e10d01dfbfccedf2aa3e1caa7b8f8a67c0ea141",
       "305261d918dfc5990f471fc062984ca4c0a77a84bc373734007d8bf010e6e7e6"),
}
SOURCE_MEMBERS = (
    *SOURCE.values(), LAB + "/linker-derivation.json", FINITE + "/self_emit.py",
    "tools/qualify_hia_hcl2_experimental.py", "tests/test_hia_hcl2_experimental_cold.py",
)
HCL2_PROFILE = "hepta.hia.experimental.native-hcl2-v9-post-cold.v1"


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def capture(compiler, cold_report):
    """Original full-source gate and independent complete nested evidence.

    No output path is created until all inputs pass. Capture literal original
    nested report/source/image bytes, not a reduced/sanitized receipt.
    """
    require(not any(key in os.environ for key in PROTOTYPE_SELECTORS),
            "Prototype selection is outside the experimental cold gate")
    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold_raw)
    require(set(SOURCE_MEMBERS) <= sources.keys(),
            "HCL2 sources and qualification implementation must belong to the cold contract")
    owners = {role: (ROOT / path).read_bytes() for role, path in SOURCE.items()}
    for role, raw in owners.items():
        require(digest(raw) == sources[SOURCE[role]] == DEFINITION[role][1],
                "Exact selected HCL2 source changed after admission")
    cold = json.loads(cold_raw)
    nested_path = Path(cold["nested_report"])
    nested_raw = nested_path.read_bytes()
    nested = json.loads(nested_raw)
    checks = nested.get("checks")
    require(digest(nested_raw) == cold.get("nested_report_sha256")
            and nested.get("status") == "SELF_HOSTED_FIXED_CORE_PASS"
            and nested.get("source_manifest") == sources
            and type(checks) is dict and len(checks) >= MINIMUM_ORIGINAL_CHECKS
            and all(value is True for value in checks.values())
            and cold.get("qualification_wall_limit_seconds") == 180
            and cold.get("cleanup_wall_limit_seconds") == 3,
            "Complete unchanged-budget nested cold evidence is required")
    generations = nested.get("generations")
    require(type(generations) is list and len(generations) == 3
            and all(type(row) is dict and row.get("produced_sha256") == digest(compiler_raw)
                    for row in generations),
            "Exact B1/B2/B3 generation identities are required")
    nested_compiler = Path(generations[-1]["produced_image"])
    require(nested_compiler.read_bytes() == compiler_raw,
            "Explicit compiler must select exact nested compiler bytes")
    return (compiler_raw, cold_raw, sources, owners, nested_path, nested_raw, nested_compiler)


def preserved(selection, compiler, cold_report):
    compiler_raw, cold_raw, sources, owners, nested_path, nested_raw, nested_compiler = selection
    require(compiler.read_bytes() == compiler_raw
            and cold_report.read_bytes() == cold_raw
            and nested_path.read_bytes() == nested_raw
            and nested_compiler.read_bytes() == compiler_raw
            and current_sources() == sources
            and all((ROOT / SOURCE[role]).read_bytes() == raw for role, raw in owners.items()),
            "Complete HCL2 cold/build input custody changed")


def packet(role, raw):
    """Only transport source bytes; no parser, optimizer or code generator."""
    from hepta.hia_core_loan_module_object_native import module_packet, typed_symbol
    module, source_sha, v9_sha, packet_sha, _, _ = DEFINITION[role]
    old = ("hia-asm.v1 hepta.hia.program.v8 " + module + "\n").encode("ascii")
    new = ("hia-asm.v1 hepta.hia.program.v9 " + module + "\n").encode("ascii")
    require(digest(raw) == source_sha and raw.startswith(old),
            "Exact admitted original v8 source required")
    converted = new + raw[len(old):]
    require(digest(converted) == v9_sha, "Version-only exact source identity mismatch")
    prior = module_packet(module, converted, (), (("f0", "f0"),))
    wire = b"HIACOLN2" + struct.pack("<Q", 2) + prior[16:]
    require(digest(wire) == packet_sha and len(wire) <= 1 << 20,
            "Exact canonical selected HCL2 packet mismatch")
    entry = typed_symbol(module, "f0", [6, 7, 7], 3, 14)
    require(entry.startswith(b".hia_core_loan_v1."), "Expected exact typed entry namespace")
    return wire, entry.replace(b".hia_core_loan_v1.", b".hia_core_loan_v2.", 1)


@contextmanager
def cold_target(image, expected):
    """Map the B3-produced exact flat byte-ABI image, never a host-built object."""
    import ctypes
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    owner = NativeHiaJsonImage(image, expected)
    try:
        require(ctypes.string_at(owner._image_address, len(image)) == image,
                "Cold selected RX image bytes mismatch")
        yield owner._entry
        require(ctypes.string_at(owner._image_address, len(image)) == image,
                "Cold selected RX image bytes changed")
    finally:
        owner._mapping.close()


def _write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def build_and_replay(output, compiler, cold_report):
    from experiments.hia_hcl2_finite_self_emission_20261224.self_emit import (
        invoke, link_packet, payload_descriptor, native_target, LIMIT,
        LINK_LIMIT, LINK_WORK, INVALID, SHORT, object_rows,
    )
    selection = capture(compiler, cold_report)
    compiler_raw, cold_raw, sources, owners, _, nested_raw, _ = selection
    output.mkdir(mode=0o700)
    images = {}
    receipts = {}
    for role, raw in owners.items():
        image, receipt = compile_stage(output, "hcl2-" + role, compiler, raw)
        data = image.read_bytes()
        require(receipt["produced_sha256"] == digest(data)
                and receipt["artifact_sha256"] == digest(compiler_raw)
                and receipt["input_sha256"] == digest(raw),
                "Native B3 predecessor receipt mismatch")
        images[role] = (data, digest(data))
        receipts[role] = receipt
    preserved(selection, compiler, cold_report)
    packets = {role: packet(role, raw) for role, raw in owners.items()}
    derivation_path = LAB + "/linker-derivation.json"
    derivation_raw = (ROOT / derivation_path).read_bytes()
    require(digest(derivation_raw) == sources[derivation_path], "Linker definition custody")
    derivation = json.loads(derivation_raw)
    observations = []
    def record(phase, role, row):
        observations.append({"phase": phase, "role": role, **row})
        _write(output / "progress.json", observations)
    emitted = {}
    linked = {}
    successor = {}
    with cold_target(*images["producer"]) as p0, cold_target(*images["linker"]) as l0:
        for role, (wire, entry) in packets.items():
            row, obj = invoke(p0, wire, LIMIT, LIMIT, c_abi=True)
            record("B3_P0_emit", role, row)
            require(obj is not None and digest(obj) == DEFINITION[role][4],
                    "B3-built P0 did not produce exact selected native object")
            _, symbols, _ = object_rows(obj)
            require([s["name"] for s in symbols if s["section"] == 1 and s["info"] == 18] == [entry]
                    and not [s for s in symbols if s["section"] == 0 and s["info"] == 18],
                    "Exact closed typed object symbol boundary")
            emitted[role] = obj
            (output / (role + ".P0.o")).write_bytes(obj)
        for role, (_, entry) in packets.items():
            raw = link_packet([emitted[role]], entry, derivation)
            row, payload = invoke(l0, raw, LINK_LIMIT, LINK_WORK, c_abi=True)
            record("B3_L0_link", role, row)
            require(payload is not None and digest(payload) == DEFINITION[role][5],
                    "B3-built L0 did not produce exact selected native payload")
            linked[role] = (payload, payload_descriptor(payload, derivation))
            (output / (role + ".L0.payload")).write_bytes(payload)
        with native_target(*linked["producer"]) as p1, native_target(*linked["linker"]) as l1:
            for role, (wire, entry) in packets.items():
                row, obj = invoke(p1, wire, LIMIT, LIMIT, flat=True)
                record("P1_emit", role, row)
                require(obj == emitted[role] and row["scratch_sha256"] ==
                    next(r["scratch_sha256"] for r in observations
                         if r["phase"] == "B3_P0_emit" and r["role"] == role),
                    "P1 emitted object or scratch not byte exact")
                row, payload = invoke(l1, link_packet([obj], entry, derivation), LINK_LIMIT, LINK_WORK, flat=True)
                record("L1_link", role, row)
                require(payload == linked[role][0] and row["scratch_sha256"] ==
                    next(r["scratch_sha256"] for r in observations
                         if r["phase"] == "B3_L0_link" and r["role"] == role),
                    "L1 linked payload or scratch not byte exact")
                successor[role] = (payload, payload_descriptor(payload, derivation))
                (output / (role + ".L1.payload")).write_bytes(payload)
            wire, entry = packets["producer"]
            old = b"HIACOLN1" + struct.pack("<Q", 1) + wire[16:]
            wrong = wire[:8] + struct.pack("<Q", 3) + wire[16:]
            for name, malformed, capacity in (("old-object", old, LIMIT),
                    ("wrong-object-version", wrong, LIMIT), ("short-object", wire, 64)):
                a, x = invoke(p0, malformed, capacity, LIMIT, c_abi=True)
                b, y = invoke(p1, malformed, capacity, LIMIT, flat=True)
                record("B3_P0_refusal", name, a); record("P1_refusal", name, b)
                require(x is None and y is None and a["status"] == b["status"]
                        and a["status"] in (INVALID, SHORT), "Producer refusal mismatch")
            good = link_packet([emitted["producer"]], entry, derivation)
            old = link_packet([emitted["producer"]], entry, derivation,
                              magic=derivation["old_magic"], version=1)
            wrong = good[:24] + struct.pack("<Q", 1) + good[32:]
            bad_entry = link_packet([emitted["producer"]], packets["linker"][1], derivation)
            for name, malformed, capacity in (("old-link", old, LINK_LIMIT),
                    ("wrong-link-version", wrong, LINK_LIMIT),
                    ("wrong-entry", bad_entry, LINK_LIMIT), ("short-link", good, 64)):
                a, x = invoke(l0, malformed, capacity, LINK_WORK, c_abi=True)
                b, y = invoke(l1, malformed, capacity, LINK_WORK, flat=True)
                record("B3_L0_refusal", name, a); record("L1_refusal", name, b)
                require(x is None and y is None and a["status"] == b["status"]
                        and a["status"] in (INVALID, SHORT), "Linker refusal mismatch")
    # Reload independently returned successor bytes, not a cached mapping.
    with native_target(*successor["producer"]) as p2, native_target(*successor["linker"]) as l2:
        wire, entry = packets["producer"]
        row, obj = invoke(p2, wire, LIMIT, LIMIT, flat=True)
        record("P2_reload", "producer", row)
        require(obj == emitted["producer"], "P2 producer fixed point")
        row, payload = invoke(l2, link_packet([obj], entry, derivation), LINK_LIMIT, LINK_WORK, flat=True)
        record("L2_reload", "producer", row)
        require(payload == linked["producer"][0], "L2 linker fixed point")
    preserved(selection, compiler, cold_report)
    require(all((output / ("hcl2-" + role + ".image.bin")).read_bytes() == data
                for role, (data, _) in images.items()), "Cold-built images changed")
    require(all((output / (role + ".L1.payload")).read_bytes() == data[0]
                for role, data in successor.items()), "Actual successor payload custody changed")
    report = {
        "schema": HCL2_PROFILE, "authority": "DENY_ALL",
        "status": "NATIVE_FINITE_HCL2_CHILD_PASS",
        "source_manifest": sources, "compiler_sha256": digest(compiler_raw),
        "cold_report_sha256": digest(cold_raw), "nested_report_sha256": digest(nested_raw),
        "native_compile_receipts": receipts, "observations": observations,
        "native_calls": len(observations), "native_refusals": sum(row["status"] in (INVALID, SHORT) for row in observations),
        "exact_selected_object_sha256": {role: digest(data) for role, data in emitted.items()},
        "exact_selected_payload_sha256": {role: digest(data[0]) for role, data in linked.items()},
        "host_codegen_used": False, "compiler_limits_changed": False,
        "production_activated": False, "all_input_refinement_proved": False,
        "scope": "two exact closed native producer/linker self-source packets; no full response, ordinary route or production qualification"
    }
    require(len(observations) == 24 and report["native_refusals"] == 14,
            "Expected exact actual 24-call/14-refusal finite coverage")
    _write(output / "report.json", report)


def qualify(output, compiler, cold_report):
    from tools.hia_selfhost_process_owner import run_owned
    selection = capture(compiler, cold_report)
    output.mkdir(mode=0o700)
    temporary = output / "tmp"
    temporary.mkdir(mode=0o700)
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(temporary), "TMPDIR": str(temporary),
                   "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
                   "PYTHONDONTWRITEBYTECODE": "1"}
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
               "--child", "--output", str(output / "candidate"), "--compiler", str(compiler),
               "--cold-report", str(cold_report)]
    owner = run_owned(command, cwd=output, env=environment,
        stdout_path=output / "stdout.log", stderr_path=output / "stderr.log",
        receipt_path=output / "process-owner.json", qualification_seconds=180, cleanup_seconds=3)
    complete = (owner.get("status") == "OWNED_PROCESS_COMPLETED"
                and owner.get("returncode") == 0 and owner.get("exit_observed_before_deadline") is True
                and owner.get("timed_out") is False and owner.get("cleanup", {}).get("complete") is True)
    candidate_path = output / "candidate/report.json"
    candidate_raw = candidate_path.read_bytes() if complete and candidate_path.is_file() else b""
    candidate = json.loads(candidate_raw) if candidate_raw else {}
    preserved(selection, compiler, cold_report)
    require(complete and candidate.get("schema") == HCL2_PROFILE
            and candidate.get("status") == "NATIVE_FINITE_HCL2_CHILD_PASS"
            and candidate.get("source_manifest") == selection[2]
            and candidate.get("compiler_sha256") == digest(selection[0])
            and candidate.get("cold_report_sha256") == digest(selection[1])
            and candidate.get("nested_report_sha256") == digest(selection[5])
            and candidate.get("native_calls") == 24 and candidate.get("native_refusals") == 14
            and candidate.get("authority") == "DENY_ALL"
            and candidate.get("host_codegen_used") is False
            and candidate.get("production_activated") is False,
            "Finite matching-cold native HCL2 candidate did not complete")
    _write(output / "qualification.json", {
        "schema": HCL2_PROFILE + ".qualification", "authority": "DENY_ALL",
        "status": "NATIVE_FINITE_HCL2_POST_COLD_PASS",
        "matching_source_manifest": selection[2], "native_calls": 24,
        "candidate_report_sha256": digest(candidate_raw), "process_owner": owner,
        "production_activated": False,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = parser.parse_args()
    args = a.output.resolve(), a.compiler.resolve(), a.cold_report.resolve()
    (build_and_replay if a.child else qualify)(*args)


if __name__ == "__main__":
    main()
