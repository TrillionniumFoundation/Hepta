"""Mechanical adversarial input tests only; never a fabricated Agent or native run."""
from __future__ import annotations

import base64
import copy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import loaded_agent_artifacts as a
from loaded_agent_child import NoCandidateProducer, OBLIGATIONS, verify_validation
from loaded_agent_io import Capture, read_file, require_owned_success
from loaded_agent_parents import command_succeeded, witnessed_exit


def ref(raw, name="input"):
    return {"id": "a-" + name, "sha256": a.pin(raw)["sha256"], "uri": "hia://artifacts/u-" + name}


class CheckedFixture:
    """Structural input to the relationship checker; deliberately not verified Core."""
    def __init__(self):
        self.value = {"functions": [{"name": "transform", "params": [{"name": "x", "type": "u8"}],
                      "returns": ["u8"], "effects": []}]}
        self.canonical_bytes = a.canonical(self.value)
        self.sha256 = self.input_sha256 = a.pin(self.canonical_bytes)["sha256"]
    def as_dict(self):
        return self.value


def relationships():
    checked = CheckedFixture()
    core, obj, final = checked.canonical_bytes, b"relationship-test-object-not-ELF", b"relationship-test-final-not-ELF"
    candidate, object_ref, final_ref = ref(core, "core"), ref(obj, "object"), ref(final, "final")
    installation = {name: sha256(name.encode()).hexdigest() for name in
                    ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
    context = {"id": "context", "sha256": "b" * 64}
    backend = {"id": "backend", "sha256": "c" * 64}
    target = {"id": "target", "sha256": "d" * 64}
    receipt = {"schema": "hepta.hia.agent.build.v1", "context": context, "candidate": candidate,
        "native_artifact": final_ref, "object_artifact": object_ref, "object_sha256": object_ref["sha256"],
        "core_sha256": checked.sha256, "backend_profile": backend, "target_profile": target,
        "output_kind": "shared", "foreign_buffer_exports": [], "signatures": a.EXPECTED_SIGNATURE,
        "installation": installation,
        "native_build": {"object_artifact": object_ref, "object_sha256": object_ref["sha256"],
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "implementation_sha256": installation["backend_sha256"], "kind": "shared",
            "foreign_buffer_exports": [], "artifact_sha256": final_ref["sha256"]}}
    scenario = {"candidate": candidate, "build": {"candidate": candidate, "native_artifact": final_ref,
        "build_receipt": ref(a.canonical(receipt), "receipt"), "backend_profile": backend, "target_profile": target,
        "llvm_codegen_used": False, "external_assembler_used": False, "codegen_backend": "hia-direct"}}
    return scenario, {"context": context}, receipt, core, obj, final, checked, copy.deepcopy(installation)


def valid_links(parts):
    return a.validate_build_links(*parts[:-1], installation=parts[-1])


class ArtifactInputControls(unittest.TestCase):
    def test_complete_two_pages_use_only_original_cursor(self):
        raw = b"first-page\0second-page"
        reference = ref(raw)
        seen = []
        def call(tool, arguments):
            seen.append((tool, copy.deepcopy(arguments)))
            index = len(seen)
            self.assertEqual(arguments.get("cursor"), None if index == 1 else "issued.cursor.1")
            part = raw[:8] if index == 1 else raw[8:]
            return {"status": "completed", "result": {"artifact": reference, "content": base64.b64encode(part).decode(),
                    "encoding": "base64", "next_cursor": "issued.cursor.1" if index == 1 else None}}
        self.assertEqual(a.read_artifact(call, reference, "e" * 64), raw)
        self.assertEqual(len(seen), 2)
        self.assertTrue(all(tool == "hia_read" for tool, _ in seen))
        self.assertNotEqual(reference["id"], reference["uri"].rsplit("/", 1)[1])

    def bad_read(self, response, reference=None):
        with self.assertRaises((ValueError, KeyError)):
            a.read_artifact(lambda *_: response, reference or ref(b"ok"), "e" * 64)

    def test_unknown_does_not_restart_or_invent_an_operation(self):
        calls = []
        def call(*args):
            calls.append(args)
            return {"status": "unknown", "operation": {"job_id": "original"}}
        with self.assertRaisesRegex(ValueError, "no completed"):
            a.read_artifact(call, ref(b"ok"), "e" * 64)
        self.assertEqual(len(calls), 1)

    def test_page_retarget_is_rejected(self):
        self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok", "another"),
            "content": "ok", "encoding": "utf8", "next_cursor": None}})

    def test_complete_digest_is_recomputed(self):
        self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok"),
            "content": "bad", "encoding": "utf8", "next_cursor": None}})

    def test_repeated_cursor_fails(self):
        self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok"),
            "content": "x", "encoding": "utf8", "next_cursor": "same"}})

    def test_empty_nonterminal_page_fails(self):
        self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok"),
            "content": "", "encoding": "utf8", "next_cursor": "later"}})

    def test_cursor_bool_is_not_a_string(self):
        self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok"),
            "content": "o", "encoding": "utf8", "next_cursor": True}})

    def test_oversized_single_page_is_rejected(self):
        raw = b"x" * 65537
        self.bad_read({"status": "completed", "result": {"artifact": ref(raw),
            "content": raw.decode(), "encoding": "utf8", "next_cursor": None}}, ref(raw))

    def test_noncanonical_base64_and_unknown_encoding_fail(self):
        for encoding, value in (("base64", "b2s=\n"), ("gzip", "ok")):
            with self.subTest(encoding=encoding):
                self.bad_read({"status": "completed", "result": {"artifact": ref(b"ok"),
                    "content": value, "encoding": encoding, "next_cursor": None}})

    def test_duplicate_and_nonfinite_json_are_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    a.strict(raw)

    def test_true_is_not_numeric_workload_one(self):
        task = {"schema": "hepta.runtime.fresh-agent-functional-task.v1", "workload": {
            "schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0, "repetitions": 1,
            "cases": [{"function": "transform", "arguments": [x],
                       "expected": {"status": "returned", "values": [(x + 17) & 255]}} for x in range(256)]}}
        self.assertEqual(len(a.workload_cases(task)), 256)
        task["workload"]["cases"][1]["arguments"] = [True]
        with self.assertRaises(ValueError):
            a.workload_cases(task)

    def test_full_structural_identity_chain(self):
        links = valid_links(relationships())
        self.assertFalse(links["producer_reemission_used"])

    def test_rehashed_self_consistent_backend_is_not_external_installation(self):
        parts = list(relationships())
        parts[2] = copy.deepcopy(parts[2])
        parts[2]["installation"]["backend_sha256"] = "f" * 64
        parts[2]["native_build"]["implementation_sha256"] = "f" * 64
        parts[0] = copy.deepcopy(parts[0])
        parts[0]["build"]["build_receipt"] = ref(a.canonical(parts[2]), "new-receipt")
        with self.assertRaisesRegex(ValueError, "independently admitted actual Worker"):
            valid_links(parts)

    def test_each_external_installation_identity_is_required(self):
        for field in relationships()[-1]:
            with self.subTest(field=field):
                parts = list(relationships())
                parts[2] = copy.deepcopy(parts[2])
                parts[2]["installation"][field] = "f" * 64
                with self.assertRaises(ValueError):
                    valid_links(parts)

    def test_object_and_final_byte_changes_are_rejected(self):
        for index in (4, 5):
            with self.subTest(index=index):
                parts = list(relationships())
                parts[index] += b"tampered"
                with self.assertRaises(ValueError):
                    valid_links(parts)

    def test_loader_cannot_import_a_producer(self):
        blocker = NoCandidateProducer()
        for module in ("hepta.hia_program_native", "hepta.hia_machine_x64", "tools.build_hia_core_json_cli"):
            with self.subTest(module=module):
                with self.assertRaises(ValueError):
                    blocker.find_spec(module)
        self.assertIsNone(blocker.find_spec("hepta.hia_safe_core_loaded"))

    def test_owned_success_refuses_bool_exit_or_missing_cleanup(self):
        row = {"status": "exited", "returncode": 0, "cleanup_confirmed": True,
               "leader_reaped": True, "streams_complete": True, "ownership_uncertain": False}
        require_owned_success(row)
        for field, value in (("returncode", False), ("cleanup_confirmed", False), ("streams_complete", False)):
            changed = dict(row, **{field: value})
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    require_owned_success(changed)

    def test_original_c2_exit_witness_and_complete_logs(self):
        identity = {"job_id": "mechanical-only", "launch_nonce": "not-a-real-operation"}
        raw = a.canonical({**identity, "terminal_publication_protocol": 1, "exit_code": 0,
            "cancelled": False, "timed_out": False, "output_complete": True, "output_durable": True,
            "log_bytes": {"stdout": {"seen": 2, "stored": 2}, "stderr": {"seen": 0, "stored": 0}},
            "log_errors": {"stdout": None, "stderr": None}, "log_synced": {"stdout": True, "stderr": True},
            "log_truncated": {"stdout": False, "stderr": False}})
        witness = {**identity, "terminal_publication_protocol": 1, "exit_sha256": a.pin(raw)["sha256"]}
        witnessed_exit(raw, witness, identity, b"ok", b"")
        with self.assertRaises(ValueError):
            witnessed_exit(raw, witness, identity, b"o", b"")
        changed = a.strict(raw)
        changed["exit_code"] = False
        changed_raw = a.canonical(changed)
        changed_witness = dict(witness, exit_sha256=a.pin(changed_raw)["sha256"])
        with self.assertRaises(ValueError):
            witnessed_exit(changed_raw, changed_witness, identity, b"ok", b"")

    def test_input_alias_and_hardlink_refused(self):
        with tempfile.TemporaryDirectory(prefix="loaded-input-control-", dir=HERE) as name:
            root = Path(name)
            path = root / "input"
            path.write_bytes(b"original")
            alias = root / "alias"
            alias.symlink_to(path)
            with self.assertRaises((ValueError, OSError)):
                read_file(alias)
            alias.unlink()
            os.link(path, alias)
            with self.assertRaises(ValueError):
                read_file(path)

    def test_named_input_replacement_is_retained_as_failure(self):
        with tempfile.TemporaryDirectory(prefix="loaded-input-control-", dir=HERE) as name:
            root = Path(name)
            path = root / "input"
            path.write_bytes(b"original")
            capture = Capture()
            capture.keep(path)
            new = root / "new"
            new.write_bytes(b"original")
            new.replace(path)
            with self.assertRaisesRegex(ValueError, "captured input changed"):
                capture.unchanged()


def main():
    started = time.monotonic_ns()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ArtifactInputControls)
    count = suite.countTestCases()
    names = [test.id() for test in suite]
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    raw = stream.getvalue().encode()
    output = HERE / "mechanical-controls-v1"
    output.mkdir(mode=0o700)
    (output / "unittest.log").write_bytes(raw)
    report = {"schema": "hepta.audit.loaded-agent-input-controls.v1", "scope": "MECHANICAL_INPUT_CUSTODY_ONLY",
        "passed": result.wasSuccessful() and result.testsRun == count and not result.skipped,
        "tests": names, "planned": count, "run": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "skipped": len(result.skipped), "elapsed_ns": time.monotonic_ns() - started,
        "actual_Agent_executed": False, "actual_ELF_loaded": False, "native_checker_executed": False,
        "log": a.pin(raw), "source": {p.name: a.pin(p.read_bytes()) for p in sorted(HERE.glob("*.py"))}}
    (output / "REPORT.json").write_bytes(a.canonical(report) + b"\n")
    print(stream.getvalue(), end="")
    print(json.dumps({key: report[key] for key in ("passed", "planned", "run", "failures", "errors", "skipped", "scope")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
