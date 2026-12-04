"""Qualify the explicit SHA stream component with the original finite controls.

This uses the retained original B3 as a development compiler. It neither
selects the profile for the cold build nor grants release qualification.
The three native case bodies are inherited unchanged from the pinned original
test. Both original and candidate are compared with both independent VMs.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time
import traceback
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tests import test_hia_sha256_stream_transition_equivalence as retained
from tools import hia_sha256_stream_inline_helpers as author
from tools.build_hia_source_build import _check_pack_output
from tools.qualify_hia_selfhost import compile_stage

ROOT = author.ROOT
COMPILER_BYTES = 641344
COMPILER_SHA256 = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
ORIGINAL_TEST = "tests/test_hia_sha256_stream_transition_equivalence.py"
ORIGINAL_TEST_SHA256 = "3ab7b83da5747eea37801c8dd5e543ebdbeb3c0ba00fef281298ab6cb5251782"
CANDIDATE_SOURCE = "examples/hia_bootstrap/sha256_stream_inline_helpers.hepta"
NATIVE_LIMITS = {"wall_seconds": 20, "cpu_seconds": 10,
                 "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20,
                 "cleanup_seconds": 3}


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_SHA_STREAM_COMPONENT: " + message)


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with path.open("xb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    require(path.read_bytes() == raw, "complete report readback differs")


def capture():
    paths = {p.relative_to(ROOT).as_posix() for folder in ("hepta", "tools", "tests")
             for p in (ROOT / folder).rglob("*.py")}
    paths.update(author.PINS)
    paths.add(CANDIDATE_SOURCE)
    result = {}
    for name in sorted(paths):
        path = ROOT / name
        mode = path.lstat().st_mode
        require(stat.S_ISREG(mode), "component input must be a regular file: " + name)
        raw = path.read_bytes()
        result[name] = (raw, stat.S_IMODE(mode))
    return result


def unchanged(before):
    require(capture() == before, "complete component input bytes, modes or inventory changed")


def public_vectors(folder, cases, aliases):
    inputs = folder / "inputs"
    inputs.mkdir(mode=0o700)
    rows = []
    for row in cases:
        path = inputs / (row["name"] + ".bin")
        with path.open("xb") as output:
            output.write(row["wire"])
        require(path.read_bytes() == row["wire"], "complete witness input readback differs")
        rows.append({"case": row["name"], "input": path.relative_to(folder).as_posix(),
                     "input_bytes": len(row["wire"]), "input_sha256": sha256(row["wire"]).hexdigest(),
                     "output_before_hex": row["output"].hex(), "state_before_hex": row["state"].hex(),
                     "result_u64": row["expected"][0], "output_after_hex": row["expected"][2].hex(),
                     "state_after_hex": row["expected"][3].hex(),
                     "rejected_before_writes": row["rejected_before_writes"]})
    write_json(folder / "independent-VM-before-native.json", rows)
    write_json(folder / "independent-alias-VM-before-native.json", [
        {"case": row["name"], "aliases": row["aliases"],
         "owner_bytes_before_hex": [raw.hex() for raw in row["buffers"]],
         "result_u64": row["expected"][0],
         "owner_bytes_after_hex": [raw.hex() for raw in row["expected"][1]],
         "rejected_before_writes": row["rejected_before_writes"],
         "scope": "foreign pointer stress; not affine Core ownership admission"}
        for row in aliases])


class NativeCases(retained.Sha256StreamTransitionNativeTests):
    # Only setup/teardown differ. The original three methods, compare and
    # native_frame remain the exact inherited original method bodies.
    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        pass


def native_child(folder, products, cases, aliases):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    NativeCases.cases, NativeCases.alias_cases = cases, aliases
    NativeCases.rows, NativeCases.alias_rows = [], []
    NativeCases.images = {name: NativeSha256Stream(raw, sha256(raw).hexdigest())
                          for name, raw in products.items()}
    with (folder / "native-tests.log").open("x") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(NativeCases))
        log.flush()
        os.fsync(log.fileno())
    complete = (result.wasSuccessful() and result.testsRun == 3 and not result.skipped
                and len(NativeCases.rows) == 108 and len(NativeCases.alias_rows) == 12)
    write_json(folder / "native-observations.json", {
        "scope": "retained B3 development component; finite original observations",
        "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
        "skips": len(result.skipped), "complete": complete,
        "observations": NativeCases.rows, "foreign_alias_observations": NativeCases.alias_rows,
        "all_input_refinement_proved": False, "cold_qualification_granted": False,
        "limits": NATIVE_LIMITS})
    return 0 if complete else 1


def bounded_native(folder, products, cases, aliases):
    started = time.monotonic_ns()
    pid = os.fork()
    if pid == 0:
        try:
            os.setsid()
            status = native_child(folder, products, cases, aliases)
        except BaseException:
            with (folder / "native-exception.log").open("xb") as output:
                output.write(traceback.format_exc().encode())
            status = 1
        os._exit(status)
    deadline = started + 20_000_000_000
    timed_out = False
    while True:
        actual, status = os.waitpid(pid, os.WNOHANG)
        if actual == pid:
            break
        if time.monotonic_ns() >= deadline:
            timed_out = True
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                os.kill(pid, signal.SIGKILL)
            cleanup_deadline = time.monotonic_ns() + 3_000_000_000
            while True:
                actual, status = os.waitpid(pid, os.WNOHANG)
                if actual == pid:
                    break
                require(time.monotonic_ns() < cleanup_deadline, "native child cleanup did not settle")
                time.sleep(0.001)
            break
        time.sleep(0.001)
    ended = time.monotonic_ns()
    try:
        os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        reaped = True
    else:
        reaped = False
    receipt = {"started_ns": started, "ended_ns": ended, "wall_ns": ended - started,
               "original_deadline_ns": deadline, "wait_status": status,
               "returncode": os.waitstatus_to_exitcode(status), "timed_out": timed_out,
               "direct_child_reaped": reaped, "limits": NATIVE_LIMITS}
    write_json(folder / "native-owner.json", receipt)
    require(not timed_out and receipt["returncode"] == 0 and reaped,
            "original native controls did not complete successfully")
    return receipt


def qualify(*, compiler, output, profile):
    author.checked_profile(profile)
    compiler = compiler.resolve(strict=True)
    require(stat.S_ISREG(compiler.lstat().st_mode), "compiler must be a regular file")
    compiler_raw = compiler.read_bytes()
    require(len(compiler_raw) == COMPILER_BYTES and sha256(compiler_raw).hexdigest() == COMPILER_SHA256,
            "only the explicitly retained original B3 compiler is selected")
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    before = capture()
    require(sha256(before[ORIGINAL_TEST][0]).hexdigest() == ORIGINAL_TEST_SHA256,
            "complete original native test changed")
    require(Path(retained.__file__).resolve(strict=True) == ROOT / ORIGINAL_TEST,
            "original controls imported from another source tree")
    source = author.original_source()
    original = before["examples/hia_bootstrap/sha256_stream.hepta"][0]
    candidate = before[CANDIDATE_SOURCE][0]
    require(candidate == render_assembly(author.document(profile=profile)).encode(),
            "candidate is not the exact explicit normal author output")
    require(author.inverse(author.expand(source, profile=profile), profile=profile) == source,
            "complete source relation changed")
    write_json(output / "source-before.json", {
        name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": mode}
        for name, (raw, mode) in before.items()})
    cases = retained.public_witnesses(assemble_program(original), assemble_program(candidate))
    aliases = retained.alias_witnesses(assemble_program(original), assemble_program(candidate))
    require(len(cases) == 54 and len(aliases) == 6, "original finite witness inventory changed")
    public_vectors(output, cases, aliases)
    products = {}
    for label, raw in (("original", original), ("candidate", candidate)):
        unchanged(before)
        require(compiler.read_bytes() == compiler_raw, "original compiler changed before construction")
        image, receipt = compile_stage(output, label, compiler, raw)
        full = (output / (label + ".output.bin")).read_bytes()
        checked = _check_pack_output(receipt, full, artifact=compiler_raw, source=raw)
        require(image.read_bytes() == checked, "full actual compiler output differs")
        products[label] = checked
    unchanged(before)
    require(compiler.read_bytes() == compiler_raw, "original compiler changed before native execution")
    owner = bounded_native(output, products, cases, aliases)
    unchanged(before)
    require(compiler.read_bytes() == compiler_raw, "original compiler changed at terminal readback")
    observations = json.loads((output / "native-observations.json").read_bytes())
    require(observations["complete"] is True, "native observations are incomplete")
    result = {"schema": "hepta.hia.sha-stream-inline-component.v1", "profile": profile,
              "passed": True, "source_unchanged": True, "compiler_unchanged": True,
              "original_test_sha256": ORIGINAL_TEST_SHA256, "compiler_sha256": COMPILER_SHA256,
              "original_source_sha256": sha256(original).hexdigest(),
              "candidate_source_sha256": sha256(candidate).hexdigest(),
              "source_files": len(before), "source_bytes": sum(len(raw) for raw, _ in before.values()),
              "products": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                           for name, raw in products.items()},
              "public_cases": 54, "foreign_alias_cases": 6, "native_calls": 120,
              "native_owner": owner, "all_input_refinement_proved": False,
              "cold_qualification_granted": False, "performance_claim": False}
    write_json(output / "RESULT.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=(author.PROFILE,))
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = qualify(compiler=args.compiler, output=args.output, profile=args.profile)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
