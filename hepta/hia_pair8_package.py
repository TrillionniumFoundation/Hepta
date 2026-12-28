"""Opt-in u32 Pair8 supplied-artifact packaging and independent offline review.

A package is a deterministic snapshot and proof transcript. It neither runs
the native program nor authorizes loading, deployment or Worker adoption.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import re
import sys
import tempfile

PACKAGE_ACTIONS = ("package-pair8", "recheck-pair8-package")
SCHEMA = "hepta.hia.pair8-supplied-package.v1"
PROFILE = "u32-pair-select8.supplied-package.v1"
LIMIT = 1 << 20
SUBJECTS = ("base", "candidate", "object", "image")
CLAIMS = dict(fresh_core_equivalence_checked=True, fresh_final_image_checked=True,
              producer_reemission_used=False, artifact_executed=False,
              loaded_bytes_bound=False, deployment_authority=False)


def _require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_PAIR8_PACKAGE: " + reason)


def _sha(raw):
    return sha256(raw).hexdigest()


def _wire(value):
    from .hia_program_tools import bounded_json_wire
    return bounded_json_wire(value, LIMIT - 1, ensure_ascii=False, sort_keys=True) + b"\n"


def _exclusive():
    from .hia_native_helpers import native_helpers_scope_active
    from .hia_producer_scope_state import (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
        MODULE_CORE_JSON_INTAKE, MODULE_CORE_JSON_OWNER)
    from .hia_typed_workspace_producer import selected_typed_workspace_producer
    from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
    from .hia_scalar_call_execution_scope import selected_scalar_call_execution
    from .hia_scalar_leaf import _hosted_producer
    _require(sys.platform == "linux" and os.uname().machine == "x86_64", "Linux x86-64 required")
    _require(not any(k.startswith(("HEPTA_HIA_", "HIA_")) for k in os.environ)
             and not native_helpers_scope_active()
             and all(v.get() is None for v in (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
                                              MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE))
             and selected_typed_workspace_producer() is selected_complete_pipeline_producer() is None
             and selected_scalar_call_execution() is None, "cannot inherit another operator or Worker selection")
    _hosted_producer()


def _unhex(value, limit):
    _require(type(value) is str and 0 < len(value) <= 2 * limit and len(value) % 2 == 0
             and re.fullmatch("[0-9a-f]+", value), "bounded canonical lowercase hex required")
    return bytes.fromhex(value)


def _query(raw, name, digest, result):
    _require(_sha(raw) == digest, "proof query bytes changed")
    return dict(name=name, query_sha256=digest, result=result, smt2=raw.decode("utf-8"))


def _proof(report, directory, hashes):
    from .hia_pair8_checked import PROFILE as instruction_profile
    from .hia_program_native import TARGET
    from .hia_program_selfhost import _read
    from .hia_safe_core import ARTIFACT_OBLIGATIONS, PAIR8_ARTIFACT_PROFILE

    core, machine, binding = (report[k] for k in ("verification", "machine_validation", "binding"))
    _require(report["schema"] == "hepta.hia.pair8-recheck.v1" and report["status"] == "verified"
             and _wire(report["claims"]) == _wire(CLAIMS)
             and binding["instruction_profile"] == instruction_profile and binding["target"] == TARGET
             and binding["artifact_sha256"] == hashes["image"] and binding["object_sha256"] == hashes["object"],
             "unexpected supplied-artifact claim")
    for key in ("base", "candidate"):
        _require(hashes[key] == binding[key+"_input_sha256"] == binding[key+"_core_sha256"]
                 == core[key+"_input_sha256"] == core[key+"_sha256"], "Core subject changed")
    _require(core["status"] == "verified" and core["preconditions"] == [] and core["obligations"]
             and not core["model_obligations"] and machine["status"] == "smt_validated"
             and machine["ok"] is True and machine["complete"] is True
             and machine["validation_mode"] == "independent_supplied_bytes"
             and machine["checker"]["producer_reemission_used"] is False
             and machine["profile"] == PAIR8_ARTIFACT_PROFILE, "missing or conditional proof")
    solver = {k: v for k, v in core["solver"].items() if k != "library_path"}
    _require(_wire(solver) == _wire(machine["solver"]), "solver identity changed")
    core_queries, machine_queries = [], []
    for index, row in enumerate(core["obligations"]):
        _require(row["result"] == "unsat", "Core obligation failed")
        core_queries.append(_query(row["smt2"].encode(), f"core_{index}", row["smt2_sha256"], "unsat"))
    for index, ((name, answer), row) in enumerate(zip(ARTIFACT_OBLIGATIONS, machine["obligations"], strict=True)):
        filename = f"{index:02}-{name}.smt2"
        _require(row["name"] == name and row["query_file"] == filename
                 and row["expected"] == row["result"] == answer and row["reason_unknown"] is None,
                 "unexpected machine obligation")
        raw = _read(directory / filename, LIMIT).raw
        machine_queries.append(_query(raw, name, row["query_sha256"], answer))
    # Times, temporary paths and remaining solver budgets are outside the portable contract.
    return dict(target=TARGET, instruction_profile=instruction_profile, request=binding["request"],
                entry_symbol=machine["subject"]["entry_symbol"], text_sha256=binding["text_sha256"],
                core_profile=core["profile"], machine_profile=machine["profile"], policy_sha256=core["policy_sha256"],
                rechecker_sha256=binding["rechecker_sha256"], core_checker_sha256=core["checker_sha256"],
                machine_sources_sha256=_sha(_wire(machine["source_identity"])), solver=solver,
                core_queries=core_queries, machine_queries=machine_queries,
                assumptions=machine["assumptions"], unproved_obligations=machine["unproved_obligations"])


def package_pair8(base, candidate, object_bytes, image_bytes, *, timeout_ms=15000):
    """Admit both programs and prove the supplied object and shared image. Return bytes and receipt."""
    _exclusive()
    from .hia_program import verify_program
    from .hia_pair8_checked import recheck_pair8
    _require(all(type(x) is bytes and 0 < len(x) <= 65536 for x in (object_bytes, image_bytes)),
             "bounded immutable ET_REL and ET_DYN required")
    a, b = verify_program(base), verify_program(candidate)
    _require(a.structured_bytes is b.structured_bytes is None, "explicit primitive Core required")
    inputs = dict(base=a.canonical_bytes, candidate=b.canonical_bytes, object=object_bytes, image=image_bytes)
    _require(sum(map(len, inputs.values())) <= LIMIT // 2, "subject byte limit")
    hashes = {k: _sha(v) for k, v in inputs.items()}
    with tempfile.TemporaryDirectory(prefix="hia-pair8-review-") as work:
        directory = Path(work) / "queries"
        checked = recheck_pair8(a, b, object_bytes, image_bytes, timeout_ms=timeout_ms, query_directory=directory)
        proof = _proof(checked, directory, hashes)
    _exclusive()
    document = dict(schema=SCHEMA, profile=PROFILE, subject_sha256=hashes, proof=proof, claims=dict(CLAIMS),
                    subjects={k: v.hex() for k, v in inputs.items()})
    payload = _wire(document)
    receipt = dict(schema="hepta.hia.pair8-package-review.v1", ok=True, status="verified",
                   profile=PROFILE, package_sha256=_sha(payload), package_bytes=len(payload), subject_sha256=hashes,
                   target=proof["target"], entry_symbol=proof["entry_symbol"], request=proof["request"],
                   text_sha256=proof["text_sha256"], core_queries=len(proof["core_queries"]),
                   machine_queries=len(proof["machine_queries"]), claims=dict(CLAIMS),
                   execution_authority=False, release_qualified=False)
    return payload, receipt


def recheck_pair8_package(payload, *, expected_sha256, timeout_ms=15000):
    """Regenerate every proof from immutable subjects. Never solve package-supplied query text."""
    _exclusive()
    from .hia_program_tools import decode_json
    _require(type(payload) is bytes and 0 < len(payload) <= LIMIT and type(expected_sha256) is str
             and _sha(payload) == expected_sha256, "package does not match the external SHA-256")
    doc = decode_json(payload)
    _require(type(doc) is dict and doc.get("schema") == SCHEMA and doc.get("profile") == PROFILE
             and type(doc.get("subjects")) is dict and set(doc["subjects"]) == set(SUBJECTS)
             and _wire(doc.get("claims")) == _wire(CLAIMS) and _wire(doc) == payload,
             "noncanonical package, wrong profile or excessive authority")
    inputs = [_unhex(doc["subjects"][name], 65536 if name in ("object", "image") else LIMIT // 2)
              for name in SUBJECTS]
    _require(_wire(doc.get("subject_sha256")) == _wire(dict(zip(SUBJECTS, map(_sha, inputs)))),
             "subject digest mismatch")
    fresh, receipt = package_pair8(*inputs, timeout_ms=timeout_ms)
    _require(fresh == payload, "fresh checked package differs")
    return receipt


def add_package_commands(actions):
    pack = actions.add_parser("package-pair8", allow_abbrev=False,
        help="Verify and package a supplied Pair8 Core pair, ET_REL and ET_DYN")
    pack.add_argument("input", type=Path, help="Original program")
    pack.add_argument("--candidate", type=Path, required=True)
    pack.add_argument("--route", required=True, choices=("agent-assembly", "standalone-hia"))
    source = pack.add_mutually_exclusive_group(required=True)
    source.add_argument("--object", type=Path, help="Supplied ET_REL object")
    source.add_argument("--object-from", type=Path, help="Read only native.object_bytes_hex from a build report")
    pack.add_argument("--image", type=Path, required=True, help="Supplied ET_DYN image")
    pack.add_argument("--output", "-o", type=Path, required=True, help="New package file")
    review = actions.add_parser("recheck-pair8-package", allow_abbrev=False,
        help="Reprove every subject of an externally pinned package without executing it")
    review.add_argument("input", type=Path, help="Pair8 package")
    review.add_argument("--expected-sha256", required=True, help="Independently trusted package SHA-256")
    from .hia_pair8_release import add_arguments
    for parser in (pack, review):
        add_arguments(parser, native=parser is review)
        parser.add_argument("--timeout-ms", type=int, default=15000, help="Final ELF proof budget (100..60000)")


def _publish(payload, output, unchanged):
    from .artifact_publication import publish_verified, verify_published, withdraw_own_link
    from .hia_program_selfhost import _OutputDirectory
    directory = _OutputDirectory(output.parent)
    try:
        with tempfile.TemporaryDirectory(prefix=".hia-pair8-package-", dir=directory.anchor) as work:
            stage = Path(work) / "payload"
            with stage.open("xb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            stage.chmod(0o400)
            unchanged()
            directory.check()
            anchored = directory.anchor / output.name
            receipt = publish_verified(stage, anchored, payload)
            try:
                unchanged()
                directory.check()
                verified = verify_published(stage, output, payload)
                _require(receipt == verified and stage.stat().st_nlink == 2, "publication changed")
            except BaseException:
                withdraw_own_link(stage, anchored)
                raise
        return receipt
    finally:
        directory.close()


def package_command(args):
    """Retain the original path identities through fresh proof and publication."""
    _exclusive()
    from .hia_program_selfhost import _read
    from .hia_routes import admit_route
    from .hia_pair8_release import guard, selected
    require_worker = selected(args)
    retained = []
    check_evidence = None

    def capture(path, limit):
        observed = _read(path, limit)
        retained.append(observed)
        return observed.raw

    def unchanged():
        _exclusive()
        if check_evidence is not None:
            check_evidence()
        for original in retained:
            _require(_read(original.path, len(original.raw)) == original, "original input changed")

    if args.hia_action == "recheck-pair8-package":
        from .hia_pair8_build import select_native_build, verify_build
        native = select_native_build(args, require_worker)
        payload = capture(args.input, LIMIT)
        result = recheck_pair8_package(payload, expected_sha256=args.expected_sha256, timeout_ms=args.timeout_ms)
        if require_worker:
            result["worker_release_evidence"], check_evidence = guard(args, payload, result, capture)
        unchanged()
        if native:
            result["native_build_refinement"] = verify_build(args, payload, result["worker_release_evidence"])
            unchanged()
        return result
    _require(args.hia_action == "package-pair8", "unknown package action")
    output = args.output.absolute()
    _require(not output.exists() and not output.is_symlink() and output.parent.is_dir()
             and output.parent.resolve(strict=True) == output.parent, "new output in an existing ordinary directory required")
    base = admit_route(args.route, capture(args.input, LIMIT))
    candidate = admit_route(args.route, capture(args.candidate, LIMIT))
    if args.object_from is None:
        obj = capture(args.object, 65536)
    else:
        from .hia_agent_store import decode_data
        old = decode_data(capture(args.object_from, 8 << 20))
        native = old.get("native") if type(old) is dict else None
        obj = _unhex(native.get("object_bytes_hex") if type(native) is dict else None, 65536)
    image = capture(args.image, 65536)
    payload, receipt = package_pair8(base, candidate, obj, image, timeout_ms=args.timeout_ms)
    if require_worker:
        receipt["worker_release_evidence"], check_evidence = guard(args, payload, receipt, capture)
    receipt["publication"] = _publish(payload, output, unchanged)
    return receipt
