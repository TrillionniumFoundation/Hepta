"""Replay the pinned pair8 encoder through a matching cold compiler and sealed ELF.

Run from a trusted Hepta source checkout on Linux x86-64. Only the completed
cold report and its independently recorded SHA-256 are supplied. The HIA
encoder, compiler and observer are fixed by this fixture. Generated leaves
are linked and proved, never loaded or published.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_pair8 import _standalone, request_for
from hepta.hia_program_selfhost import _decode, _read
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, PAIR8_ARTIFACT_PROFILE,
                                 _checker_source_identity, validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import PAIR8_LAYOUT, bind_pair8_artifact
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_native_observer import reference_image
from tools.hia_selfhost_native_observer import LIMIT, execute, frame
from tools.qualify_hia_pair8_matrix import (BASE, ENCODER, MODEL, PINS, RELATIONS,
                                             REPLAY, ROOT, digest, literals, require)
from tools.qualify_hia_pair_select import _link
from tools.qualify_hia_selfhost_cli import inspect_executable
from tools.qualify_hia_selfhost import QUALIFICATION_FAMILIES


COMPILER_SHA = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
COMPILER_SOURCE = "examples/hia_bootstrap/selfhost.hepta"
COMPILER_SOURCE_SHA = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
OBSERVER_SHA = "830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30"
ENCODER_SHA = "b563f4ebb167b2a5333791215a0b3f943295dc968e2a509953ae15896b4ae035"
SEED_SHA = "453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7"
MODIFIED_SOURCE_SHA = "558ac728cce3e3d076ceebe1b7417430bed0920c6804c546fdca16e2a625c912"
M1_SHA = "9dd1c61dd12aac2d36680839a70b4d9847de9db8eea87b68f0dc833acebe660a"
M2_SHA = "3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83"
CHECK_NAMES_SHA = "08eb10017714f5bc8732dbf0d17ad0cd9b3e1397ce0239a4e1ff2dcb3742437b"
INVALID = (b"", b"\0", b"\0\0\0", b"\x06\0", b"\x05\x02", b"\xff\0", b"\0\xff", b"\xff\xff")


def _pin(raw, expected, size, label):
    require(type(raw) is bytes and len(raw) == size and digest(raw) == expected,
            label + " differs from reviewed bytes")


def _outer(report, nested_path):
    owner = report["process_owner"]
    require(report["nested_report"] == str(nested_path)
            and report["qualification_wall_limit_seconds"] == owner["qualification_seconds"] == 180
            and report["cleanup_wall_limit_seconds"] == owner["cleanup_seconds"] == 3
            and owner["status"] == "OWNED_PROCESS_COMPLETED"
            and type(owner["returncode"]) is int and owner["returncode"] == 0
            and owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True
            and owner["cleanup"]["complete"] is owner["cleanup"]["observed_echild"] is True,
            "incomplete process ownership or moved cold report")


def _json_sha(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def _checks(checks):
    require(type(checks) is dict and len(checks) == 5157
            and _json_sha(sorted(checks)) == CHECK_NAMES_SHA
            and all(v is True for v in checks.values()), "unexpected cold check inventory")


def _inventory(scheduling):
    keys = {(f, label) for f in QUALIFICATION_FAMILIES for label in ("original", "modified")}
    phases = scheduling["phases"]
    require(len(phases) == len(keys) == 38
            and {(p["family"], p["compiler_label"]) for p in phases} == keys
            and sorted(scheduling["phase_inventory"]) == sorted(f + "-" + label for f, label in keys)
            and scheduling["fresh_seed_and_generation_chain_sequential"] is True
            and scheduling["independent_references_completed_before_B0"] is True
            and scheduling["native_child_processes_reused"] is False
            and scheduling["phase_completed_only_after_verified_archive"] is True,
            "missing phase or changed scheduling contract")
    for p in phases:
        require(p["schema"] == "hepta.hia.selfhost-phase-process.v1"
                and type(p["returncode"]) is int and p["returncode"] == 0
                and p["raw_artifacts"]["every_original_byte_verified_before_retirement"] is True,
                "missing completed phase or verified archive")
    return phases


def _phases(report, evidence):
    files, seen = [], set()
    for p in _inventory(report["qualification_scheduling"]):
        stem = p["family"] + "-" + p["compiler_label"]
        raw = p["raw_artifacts"]
        zipped = evidence / "phase-runs" / (stem + ".zip")
        require(raw["archive"] == str(zipped), "moved phase archive")
        archive = _read(zipped, 16 * LIMIT)
        phase = _read(evidence / ("phase-" + stem + ".json"), 16 * LIMIT)
        _pin(archive.raw, raw["archive_sha256"], raw["packed_bytes"], "phase archive")
        require(digest(phase.raw) == p["report_sha256"], "phase report identity differs")
        result = _decode(phase.raw)
        checks = result["checks"]
        require(result["schema"] == "hepta.hia.selfhost-phase.v1" and result["status"] == "PASS"
                and result["family"] == p["family"] and result["compiler_label"] == p["compiler_label"]
                and result["fresh_host_oracle_process"] is True and result["successor_process_reuse"] is False
                and type(checks) is dict and checks and not seen.intersection(checks)
                and all(v is True and report["checks"].get(k) is True for k, v in checks.items()),
                "independent phase result differs")
        seen.update(checks)
        files.extend([archive, phase])
    return files


def _genealogy(report, outer, evidence):
    images = {}
    for key, prefix, source, first, outputs in (
            ("generations", "B", COMPILER_SOURCE_SHA, SEED_SHA, [COMPILER_SHA] * 3),
            ("modified_generations", "M", MODIFIED_SOURCE_SHA, COMPILER_SHA, [M1_SHA, M2_SHA, M2_SHA])):
        stages = report[key]
        require(len(stages) == 3 and outer[key[:-1] + "_sha256"] == outputs, "cold generation pins differ")
        for i, row in enumerate(stages):
            name = prefix + str(i + 1)
            path = evidence / (name + ".image.bin")
            require(row["case"] == name and row["status"] == "returned"
                    and row["input_sha256"] == source and row["source_unchanged"] is True
                    and row["image_sha256"] == (first if i == 0 else outputs[i - 1])
                    and row["produced_bytes"] == 628108 and row["produced_sha256"] == outputs[i]
                    and row["produced_image"] == str(path), "cold compiler genealogy differs")
            images[name] = (path, outputs[i])
    return images


def _nested(report, outer, evidence):
    require(report["schema"] == "hepta.hia.selfhost-qualification.v6"
            and report["status"] == "SELF_HOSTED_FIXED_CORE_PASS"
            and report["profile"] == outer["profile"]
            and report["source_manifest"] == outer["source_manifest"]
            and report["source_sha256"] == COMPILER_SOURCE_SHA
            and report["modified_source_sha256"] == MODIFIED_SOURCE_SHA
            and report["source_manifest"][COMPILER_SOURCE] == COMPILER_SOURCE_SHA
            and report["source_manifest"][ENCODER] == PINS[ENCODER]
            and report["seed"]["artifact_sha256"] == outer["seed_sha256"] == SEED_SHA
            and report["checkout"]["kind"] == "source_export",
            "incomplete nested source qualification")
    _checks(report["checks"])
    build = report["native_observer_build"]
    require(build["compiler_sha256"] == COMPILER_SHA and build["executable_sha256"] == OBSERVER_SHA
            and build["independent_reference_before_B0"] is True,
            "cold observer differs")
    return _genealogy(report, outer, evidence)


def _capture(path, expected):
    path = Path(path).absolute()
    outer = _read(path, 8 * LIMIT)
    require(digest(outer.raw) == expected, "cold report pin differs")
    report = _decode(outer.raw)
    nested = path.with_suffix(".cold") / "qualification.json"
    evidence = nested.with_suffix(".evidence")
    _outer(report, nested)
    compiler = _read(evidence / "B3.image.bin", LIMIT)
    _pin(compiler.raw, COMPILER_SHA, 628108, "B3")
    sources = admit_cold_build(compiler.raw, outer.raw)
    qualification = _read(nested, 64 * LIMIT)
    require(digest(qualification.raw) == report["nested_report_sha256"], "nested report pin differs")
    receipt = _decode(qualification.raw)
    generations = _nested(receipt, report, evidence)
    images = []
    for name, (path, sha) in generations.items():
        image = compiler if name == "B3" else _read(path, LIMIT)
        _pin(image.raw, sha, 628108, name)
        images.append(image)
    phases = _phases(receipt, evidence)
    observer = _read(evidence / "native-observer.elf", LIMIT)
    _pin(observer.raw, OBSERVER_SHA, 1107, "observer")
    require(observer.raw == reference_image(), "independent observer template differs")
    inputs = {k: _read(ROOT / k, LIMIT) for k in PINS}
    require({k: digest(v.raw) for k, v in inputs.items()} == PINS, "unreviewed source fixture")
    captures = [outer, qualification, *images, *phases, observer, *inputs.values(), _read(Path(__file__), LIMIT)]
    return sources, captures, compiler.raw, observer.raw, {k: v.raw for k, v in inputs.items()}


def _build(work, compiler, observer, source, fill):
    """Only the fixed observer may load this exact B3 and the fixed source."""
    _pin(compiler, COMPILER_SHA, 628108, "B3")
    _pin(observer, OBSERVER_SHA, 1107, "observer")
    _pin(source, PINS[ENCODER], 3061, "encoder source")
    require(type(fill) is int and fill in (0, 0x5a), "unexpected scratch probe")
    request = frame(compiler, source, LIMIT, LIMIT, fill)
    child = execute(observer, request, cwd=work)
    return _checked_image(child, source)


def _checked_image(child, source):
    raw = child.stdout
    require(child.returncode == 0 and child.stderr == b"" and raw[:8] == b"HIAOBR02"
            and len(raw) == 24 + len(source) + 2 * LIMIT
            and raw[24:24 + len(source)] == source, "observer or compiler failed")
    size, = struct.unpack_from("<Q", raw, 8)
    output = raw[24 + len(source):24 + len(source) + LIMIT]
    require(size == 2291 and output[size:] == b"\xa5" * (LIMIT - size), "unexpected compiler extent")
    image = output[:size]
    _pin(image, ENCODER_SHA, 2291, "encoder ELF")
    inspect_executable(image)
    return image


def _encode(work, image, request, table):
    _pin(image, ENCODER_SHA, 2291, "encoder ELF")
    require(type(request) is bytes and (request in INVALID or (len(request) == 2 and tuple(request) in table)), "unlisted request")
    child = execute(image, request, cwd=work)
    if request in INVALID:
        require(child.returncode == 2 and child.stdout == child.stderr == b"", "missing encoder refusal")
    else:
        require(child.returncode == 0 and child.stderr == b"" and child.stdout == table[tuple(request)],
                "encoder does not match the selected Lean literal")
    return child.stdout


def _prove(directory, core, name, text, previous, checker):
    obj, path, final, linker = _link(directory, name, text)
    bound = bind_pair8_artifact(obj, final, name)
    subject = {"core_sha256": core.sha256, "entry_symbol": name,
               "object_sha256": digest(obj), "final_image_sha256": digest(final)}
    require(previous["subject"] == subject and previous["body"] == text.hex()
            and bound["text"] == text and path.read_bytes() == final
            and (directory / "pair.o").read_bytes() == obj, "linked artifact differs from replay")
    proof = validate_safe_core_artifact(core, obj, final, profile_version=3, artifact_layout=PAIR8_LAYOUT)
    require(proof["profile"] == PAIR8_ARTIFACT_PROFILE and proof["status"] == "smt_validated"
            and proof["complete"] is proof["ok"] is True
            and proof["validation_mode"] == "independent_supplied_bytes"
            and proof["checker"]["producer_reemission_used"] is False
            and proof["source_identity"] == checker and proof["image_binding"] == bound["binding"]
            and proof["subject"] == dict(subject, input_sha256=core.input_sha256,
                                          foreign_buffer_exports=[], artifact_layout=PAIR8_LAYOUT)
            and [(x["name"], x["result"]) for x in proof["obligations"]] == list(ARTIFACT_OBLIGATIONS),
            "missing or mismatched final-image proof")
    return {"subject": proof["subject"], "text": text.hex(),
            "query_sha256": [x["query_sha256"] for x in proof["obligations"]]}, linker, proof["solver"]


def run(path, expected):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    _standalone()
    sources, captures, compiler, observer, files = _capture(path, expected)
    checker = _checker_source_identity()
    table = literals(files[MODEL])
    fixture = json.loads(files[REPLAY])
    require(fixture["encoder_sha256"] == ENCODER_SHA and fixture["lean_source_sha256"] == PINS[MODEL]
            and fixture["status"] == "PASS" and len(fixture["bodies"]) == 12, "encoder record differs")
    replay = {row["request"]: row for row in fixture["bodies"]}
    rows, linker, solver = {}, None, None
    with TemporaryDirectory(prefix="hia-pair8-cold-") as base:
        work = Path(base)
        image = _build(work, compiler, observer, files[ENCODER], 0)
        require(image == _build(work, compiler, observer, files[ENCODER], 0x5a), "scratch dependence")
        for request in INVALID:
            _encode(work, image, request, table)
        for r, d in sorted(table):
            source = files[BASE].replace(b"compare.lt", b"compare." + RELATIONS[r].encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            core, name, request = request_for(assemble_program(source))
            require(name == "calculate" and request == bytes([r, d]), "unexpected Core request")
            text = _encode(work, image, request, table)
            directory = work / request.hex()
            directory.mkdir()
            row, ld, z3 = _prove(directory, core, name, text, replay[request.hex()], checker)
            row["assembly_sha256"] = digest(source)
            require((linker is None or ld == linker) and (solver is None or z3 == solver), "tool drift")
            rows[request.hex()] = row
            linker, solver = ld, z3
    require(len(rows) == 12, "incomplete pair8 inventory")
    _standalone()
    require(current_sources() == sources and _checker_source_identity() == checker
            and all(_read(x.path, len(x.raw)) == x for x in captures), "stale source or execution inputs")
    return {"schema": "hia.pair8.cold-native.v1", "status": "PASS", "cold_sha256": expected,
            "nested_sha256": digest(captures[1].raw), "script_sha256": digest(captures[-1].raw),
            "cold_profile": _decode(captures[0].raw)["profile"], "source_manifest_sha256": _json_sha(sources),
            "compiler_source_sha256": COMPILER_SOURCE_SHA, "checks_inventory_sha256": CHECK_NAMES_SHA,
            "phase_reports_and_archives": 38, "generation_images": [COMPILER_SHA] * 3 + [M1_SHA, M2_SHA, M2_SHA],
            "frontend": "hosted v2/v9", "encoder_source_profile": "v1/v8 selfhost_exec",
            "compiler_sha256": COMPILER_SHA, "observer_sha256": OBSERVER_SHA, "encoder_sha256": ENCODER_SHA,
            "fixture_sha256": PINS, "compiler_workspace_fills": [0, 90], "linker_sha256": linker,
            "solver": solver, "checker": checker, "obligations": list(ARTIFACT_OBLIGATIONS),
            "valid": rows, "refused": [x.hex() for x in INVALID], "sealed_encoder_execs": len(rows) + len(INVALID),
            "core_vm_encoder_used": False, "lean_rechecked": False, "object_writer": "hosted",
            "generated_leaf_executions": 0, "published": False, "deployment_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.cold, args.cold_sha256), sort_keys=True, indent=2))
