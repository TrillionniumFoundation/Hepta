"""Physical terminal-reader controls; no tasks, provider or native execution.

Two optional externally pinned historical observation directories exercise
the byte-only reader on previously observed real ELF/mapping/call records.
They are observer-component evidence, never a qualified parent or four-arm
study. Internal capability fixtures only test refusal and full-file custody.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_audit_readback as reader
from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_submissions as submissions
from tools import hia_maintenance_audit as producer
from tools import hia_maintenance_audit_runner as audit_runner
from tools.hia_selfhost_process_owner import run_owned
from tools.hia_maintenance_evidence import Evidence


RECORDED = os.environ.get("HIA_MAINTENANCE_READBACK_RECORDED_INPUTS")
RECORDED_SHA = os.environ.get("HIA_MAINTENANCE_READBACK_RECORDED_INPUTS_SHA256")
BATCH_RECORDED = os.environ.get("HIA_MAINTENANCE_READBACK_BATCH_INPUTS")
BATCH_RECORDED_SHA = os.environ.get("HIA_MAINTENANCE_READBACK_BATCH_INPUTS_SHA256")
PINS = {"program.json": (427, "18e87ce97ca8473508ccf95b8554aec10c04ebd2f8df2b3a77af627a1595ee8a"),
        "candidate.o": (992, "59f74cdcf2ffe1690c5b61913c6521b1e8d1e37178a3298cdfe532b999037158"),
        "candidate.so": (13720, "9f18eeff48339f49d4699513966e5b354a4a478725f2f7c84eda4f0bff584686")}


class PhysicalFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-audit-readback-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.deadline = time.monotonic_ns() + 30_000_000_000

    def file(self, name, raw, mode=0o400):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw); path.chmod(mode)
        return {"path": str(path), **runner.pin(raw), "mode": mode}

    def mutation(self, path, raw):
        path = Path(path); mode = path.stat().st_mode & 0o777
        path.chmod(mode | 0o200)
        try: path.write_bytes(raw)
        finally: path.chmod(mode)


class ClockAndAdmissionControls(PhysicalFixture):
    def test_separate_existing_readonly_interval_has_no_business_restart(self):
        now = time.monotonic_ns()
        original = {"origin_ns": now - 181_000_000_001, "deadline_ns": now - 1_000_000_001,
                    "boot_id": runner.boot_id()}
        observed = {"origin_ns": now, "deadline_ns": now + 1_000_000_000, "boot_id": runner.boot_id()}
        self.assertEqual(reader.observation_interval(observed), observed)
        self.assertLess(original["deadline_ns"], observed["origin_ns"])
        with self.assertRaises(ValueError): producer.original_interval(original)

    def test_readonly_deadline_clock_type_and_boot_refuse(self):
        now = time.monotonic_ns()
        value = {"origin_ns": now, "deadline_ns": now + 100_000_000, "boot_id": runner.boot_id()}
        for key, alternate in (("origin_ns", True), ("deadline_ns", float(value["deadline_ns"])),
                               ("deadline_ns", now - 1), ("deadline_ns", now + reader.MAX_OBSERVER_NS + 1),
                               ("boot_id", "another-boot")):
            current = {**value, key: alternate}
            with self.subTest(key=key, alternate=alternate), self.assertRaises(ValueError):
                reader.observation_interval(current)

    def test_parent_dict_never_grants_terminal_or_private_authority(self):
        now = time.monotonic_ns()
        with self.assertRaisesRegex(reader.UnsettledAudit, "actual same-interval") as caught:
            reader.read_audit(self.root / "absent-plan", "a" * 64, "not-a-task", "b" * 64,
                admission={"status": "PASS"}, support=object(), observer_interval={
                    "origin_ns": now, "deadline_ns": now + 1_000_000_000, "boot_id": runner.boot_id()})
        self.assertIs(caught.exception.partial["readonly_observation"]["new_business_work"], False)
        self.assertFalse((self.root / "absent-plan").exists())

    def test_terminal_submission_capability_cannot_open_private_inputs(self):
        rb = submissions.Readback(self.deadline)
        terminal = reader.TerminalSubmissionReadback(reader._TERMINAL, public={}, phase="heldout", arms={},
            original_binding={"physical_readback": rb.binding()}, readback=rb, recheck=lambda: None)
        self.assertNotIsInstance(terminal, submissions.ClosedSubmissionSet)
        with self.assertRaisesRegex(ValueError, "actual four-submission"):
            producer.read_private(terminal, {}, {}, {}, interval={}, evidence=None)
        self.assertEqual(terminal.check_files(), {"physical_readback": rb.binding()})

    def test_exact_original_phase_origin_rejects_integer_boolean_and_learner_scope(self):
        interval = {"origin_ns": 10, "deadline_ns": 180_000_000_010, "boot_id": "test-original-boot"}
        launch = {"audit_id": "audit.test", "task_id": "test"}
        origin = {"schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": "audit.test", "arm": None,
            "scope": "independent_audit", "cohort": None, "task_id": "test", **interval,
            "budget": {"wall_ns": reader.BUSINESS_NS, "model_tokens": 0}}
        reader.original_origin(origin, launch, interval)
        for mutate in (lambda row: row["budget"].update(model_tokens=False),
                       lambda row: row.update(scope="learner", cohort="heldout"),
                       lambda row: row.update(origin_ns=10.0)):
            bad = deepcopy(origin); mutate(bad)
            with self.assertRaises(ValueError): reader.original_origin(bad, launch, interval)


class TerminalCustodyControls(PhysicalFixture):
    def capability(self):
        reference = self.file("object", b"complete original bytes")
        rb = submissions.Readback(self.deadline); rb.read(reference); rb.directory(self.root)
        document = {"binding": {"physical_readback": rb.binding()}, "public": {}, "phase": "heldout",
            "submissions": {"arms": {}}, "audit": {"status": "failed"}, "costs": {"audit": {"wall_ns": 7}},
            "physical_receipts_complete": False}
        cap = reader.TerminalAuditReadback(reader._TERMINAL, document=document,
            original_objects={reference["sha256"]: reference}, original_refs={reference["path"]: reference},
            readback=rb, recheck=lambda: None,
            observer={"origin_ns": time.monotonic_ns(), "deadline_ns": self.deadline, "boot_id": runner.boot_id()}, measurements=[])
        return cap, reference

    def test_complete_bytes_and_costed_reread_do_not_grant_a_label(self):
        cap, reference = self.capability()
        self.assertEqual(cap.object_bytes(reference["sha256"]), b"complete original bytes")
        before = cap.binding
        self.assertEqual(cap.check_files(), before)
        self.assertIs(cap.physical_receipts_complete, False)
        self.assertFalse(cap.costs["post_run_readonly_observation"]["new_business_work"])
        self.assertEqual(len(cap.costs["post_run_readonly_observation"]["operations"]), 2)
        self.assertEqual(cap.audit, {"status": "failed"})

    def test_same_bytes_replaced_inode_refuses_and_stays_unsettled(self):
        cap, reference = self.capability()
        replacement = self.file("replacement", b"complete original bytes")
        os.replace(replacement["path"], reference["path"])
        with self.assertRaises(ValueError): cap.check_files()
        with self.assertRaisesRegex(ValueError, "already became unsettled"): cap.check_files()
        self.assertIs(cap.costs["post_run_readonly_observation"]["operations"][-1]["complete"], False)

    def test_arbitrary_reference_digest_and_mutable_properties_are_not_capabilities(self):
        cap, reference = self.capability()
        other = {**reference, "path": str(self.root / "another")}
        with self.assertRaises(ValueError): cap.ref_bytes(other)
        with self.assertRaises(ValueError): cap.object_bytes("f" * 64)
        copy = cap.binding; copy["physical_readback"] = {}
        self.assertNotEqual(copy, cap.binding)
        public = cap.public; public["fake"] = "PASS"
        self.assertEqual(cap.public, {})

    def test_empty_original_stream_retains_real_identity(self):
        reference = self.file("empty", b"", 0o600)
        rb = submissions.Readback(self.deadline)
        result, raw = reader.original_file(Path(reference["path"]), rb)
        self.assertEqual(raw, b""); self.assertTrue(result["present"]); self.assertEqual(result["bytes"], 0)
        Path(reference["path"]).write_bytes(b"late output")
        with self.assertRaises(ValueError): rb.terminal()

    def test_missing_original_owner_is_not_terminal(self):
        rb = submissions.Readback(self.deadline)
        with self.assertRaises(reader.UnsettledAudit): reader.original_file(self.root / "owner.json", rb)
        row, raw = reader.original_file(self.root / "owner.json", rb, required=False)
        self.assertEqual(row, {"path": str(self.root / "owner.json"), "present": False})
        self.assertIsNone(raw)

    def test_actual_original_owner_closes_harmless_python_without_new_native_work(self):
        # This is a real original owner process over a harmless Python print.
        # It does not execute an ELF under study, provider, MCP or task.
        import sys
        command = [sys.executable, "-I", "-S", "-B", "-c", "print('original terminal control')"]
        value = run_owned(command, cwd=self.root, env=runner.ENVIRONMENT,
            stdout_path=self.root / "stdout", stderr_path=self.root / "stderr", receipt_path=self.root / "owner.json",
            qualification_seconds=180, cleanup_seconds=3)
        self.assertEqual(value["status"], "OWNED_PROCESS_COMPLETED")
        raw = (self.root / "owner.json.request.json").read_bytes()
        owner = runner.strict_json((self.root / "owner.json").read_bytes())
        request = runner.strict_json(raw)
        interval = {"origin_ns": request["started_ns"], "deadline_ns": request["deadline_ns"], "boot_id": runner.boot_id()}
        actual, endpoint = reader.complete_original_owner(owner, raw, maximum_ns=reader.BUSINESS_NS,
            expected_command=command, expected_cwd=self.root, expected_env=runner.ENVIRONMENT,
            directory=self.root, original_interval=interval)
        self.assertEqual(actual, request); self.assertLessEqual(endpoint, time.monotonic_ns())
        for mutate in (lambda row: row["cleanup"].update(observed_echild=False),
                       lambda row: row.update(returncode=False),
                       lambda row: row.update(status="OWNER_UNCONFIRMED_HOLD"),
                       lambda row: row["cleanup"].update(elapsed_ns=3_000_000_001)):
            bad = deepcopy(owner); mutate(bad)
            with self.assertRaises(ValueError):
                reader.complete_original_owner(bad, raw, maximum_ns=reader.BUSINESS_NS,
                    expected_command=command, expected_cwd=self.root, expected_env=runner.ENVIRONMENT,
                    directory=self.root, original_interval=interval)

    def test_retained_complete_native_bundle_includes_empty_streams(self):
        # This fixture is a bundle of ordinary files only, never a native run.
        evidence = Evidence(self.root / "audit")
        directory = evidence.root / "independent-loaded"; directory.mkdir(mode=0o700)
        stream = directory / "stdout"; stream.write_bytes(b""); stream.chmod(0o600)
        key = evidence.put(b"", binary=True)
        evidence.named("AUDIT-NATIVE-OUTPUTS.json", [{"path": str(stream), "bytes": 0,
            "sha256": key, "object_sha256": key}])
        rb = submissions.Readback(self.deadline)
        objects = submissions.Objects(evidence.root, rb)
        inventory = submissions._ordinary_output_tree(directory, rb)
        native = [{"directory": "independent-loaded", "complete_physical_files": inventory}]
        result = reader.retained_native_files({}, objects, native)
        self.assertEqual(result[0]["bytes"], 0)
        stream.write_bytes(b"later")
        with self.assertRaises(ValueError): reader.retained_native_files({}, objects, native)

    def test_original_learner_byte_capability_keeps_its_separate_physical_binding(self):
        reference = self.file("learner/observation/RESULT.json", b"original learner component bytes")
        learner = submissions.Readback(self.deadline); learner.read(reference)
        audit = submissions.Readback(self.deadline)
        before = learner.binding()
        document = {"binding": {"physical_readback": audit.binding()}, "public": {}, "phase": "heldout",
            "submissions": {"arms": {}}, "audit": {}, "costs": {}, "physical_receipts_complete": False}
        cap = reader.TerminalAuditReadback(reader._TERMINAL, document=document,
            original_objects={reference["sha256"]: reference}, original_refs={reference["path"]: reference},
            readback=audit, recheck=learner.terminal, submission_readback=learner,
            observer={"origin_ns": time.monotonic_ns(), "deadline_ns": self.deadline, "boot_id": runner.boot_id()}, measurements=[])
        self.assertEqual(cap.ref_bytes(reference), b"original learner component bytes")
        self.assertEqual(learner.binding(), before)
        self.assertEqual(audit.binding(), {"files": {}, "directories": {}})
        cap.check_files()
        self.mutation(reference["path"], b"changed learner component bytes!")
        with self.assertRaises(ValueError): cap.check_files()

    def test_shared_preparation_keeps_every_original_receipt_and_unknown_cost(self):
        first = self.file("preparation/receipt.1", b"actual finite control preparation receipt")
        second = self.file("preparation/receipt.2", b"another actual finite control receipt")
        value = {"schema": "hepta.hia.maintenance-shared-preparation.v3", "receipts": [first, second],
            "scope": "outside-each-cell-separately-charged", "costs": {"measured_wall_ns": 123,
                "known_model_tokens": None, "model_usage_complete": False, "billed_cost": None}}
        reference = self.file("preparation/LEDGER.json", runner.encoded(value))
        rb = submissions.Readback(self.deadline)
        actual = runner.preparation({"shared_preparation": reference}, rb)
        self.assertIsNone(actual["document"]["costs"]["known_model_tokens"])
        self.assertIs(actual["independent_cost_reconciliation_required"], True)
        self.assertEqual(set(rb.rows), {reference["path"], first["path"], second["path"]})
        self.mutation(second["path"], b"modified original preparation receipt")
        with self.assertRaises(ValueError): rb.terminal()


class PublicationClosureControls(PhysicalFixture):
    def test_missing_publication_owner_result_cannot_be_replaced_by_worker_result(self):
        self.file("PUBLISHER-RESULT.json", runner.encoded({"status": "completed"}))
        with self.assertRaises(FileNotFoundError):
            reader.publication_terminal(self.root, {}, {}, None, submissions.Readback(self.deadline), {}, {})

    def test_serialized_unknown_owner_terminal_is_not_completed(self):
        self.file("PUBLISHER-OWNER-RESULT.json", runner.encoded({"schema": audit_runner.SCHEMA, "status": "unknown"}))
        with self.assertRaisesRegex(reader.UnsettledAudit, "remains unknown"):
            reader.publication_terminal(self.root, {}, {}, None, submissions.Readback(self.deadline), {}, {})

    def test_absolute_publication_deadline_uses_integer_not_float_round_trip(self):
        # Boundary fixture deliberately chooses an integer interval whose
        # decimal-seconds round trip loses one ns. It cannot create a process.
        start, remaining = 100, 129_000_000_001
        interval = {"origin_ns": start - (reader.BUSINESS_NS - remaining),
                    "deadline_ns": start + remaining, "boot_id": "fixture-original-boot"}
        request = {"schema": "hepta.hia.selfhost-process-owner.v1", "command": ["fixture-only"], "cwd": "/fixture",
            "env": {}, "stdout_path": "/fixture/stdout", "stderr_path": "/fixture/stderr", "receipt_path": "/fixture/owner",
            "parent_pid": 1, "started_ns": start, "deadline_ns": interval["deadline_ns"],
            "qualification_seconds": remaining / 1e9, "cleanup_seconds": 3, "implementation_sha256": runner.OWNER_SHA256}
        observed = reader.publication_owner.request_interval(request, interval)
        self.assertEqual(observed["deadline_ns"], interval["deadline_ns"])
        for mutate in (lambda row: row.update(deadline_ns=interval["deadline_ns"] + 1),
                       lambda row: row.update(cleanup_seconds=True),
                       lambda row: row.update(qualification_seconds=180.0)):
            bad = deepcopy(request); mutate(bad)
            with self.assertRaises(ValueError): reader.publication_owner.request_interval(bad, interval)

    def test_publication_cost_is_intersection_not_allowed_budget_or_double_charge(self):
        interval = {"origin_ns": 100, "deadline_ns": reader.BUSINESS_NS + 100}
        row = audit_runner.publication_timing(50, reader.BUSINESS_NS + 200, interval)
        fields = ("before_allowed_work_window_ns", "within_allowed_work_window_ns",
                  "within_allowed_cleanup_window_ns", "after_allowed_cleanup_window_ns")
        self.assertEqual(sum(row[name] for name in fields), row["end_ns"] - row["start_ns"])
        self.assertTrue(row["requires_actual_owner_end_for_complete_cost_union"])
        self.assertTrue(row["final_receipt_serialization_is_outside_endpoint"])


def cases():
    return [{"function": "calculate", "arguments": [i, 1],
             "expected": {"status": "returned", "values": [i + 1]}} for i in range(2)]


def call_record():
    checksum = sha256(b"\x01\0\0\0\x02\0\0\0").hexdigest()
    return {"status": "passed", "start_ns": 100, "end_ns": 200, "wall_ns": 100, "native_calls": 2,
        "completed_cases": 2, "repetitions": 1, "expected_native_calls": 2, "full_workload_completed": True,
        "hashed_results": 2, "inflight_call_outcome_unknown": False,
        "output_sequence_sha256": checksum, "mismatch_examples": [],
        "timing_scope": "complete ctypes calls, scalar comparisons and result hashing"}


class WorkloadBoundaryControls(unittest.TestCase):
    def read(self, value, complete=True):
        return reader.workload_receipt(value, cases(), 1, first_ns=99, deadline_ns=250, complete_required=complete)

    def test_complete_exact_typed_receipt(self):
        value = self.read(call_record())
        self.assertEqual(value["actual_returned_calls"], 2)
        self.assertEqual(value["semantic_outcome"], "passed")

    def test_late_complete_call_is_preserved_but_never_a_success(self):
        value = call_record(); value.update(status="timed_out", end_ns=251, wall_ns=151)
        self.assertEqual(self.read(value, False)["actual_returned_calls"], 2)
        self.assertIsNone(self.read(value, False)["semantic_outcome"])
        with self.assertRaises(ValueError): self.read(value)
        value["status"] = "passed"
        with self.assertRaises(ValueError): self.read(value)

    def test_unknown_partial_count_is_preserved_and_not_a_semantic_refusal(self):
        value = call_record(); value.update(status="unknown", native_calls=1, hashed_results=1, completed_cases=1,
            full_workload_completed=False, output_sequence_sha256=sha256(b"\x01\0\0\0").hexdigest())
        self.assertEqual(self.read(value, False)["actual_returned_calls"], 1)
        self.assertIsNone(self.read(value, False)["semantic_outcome"])
        with self.assertRaises(ValueError): self.read(value)
        value["status"] = "refused"
        with self.assertRaises(ValueError): self.read(value, False)

    def test_bool_or_float_counts_clocks_and_flags_refuse(self):
        for key, alternate in (("native_calls", True), ("hashed_results", 2.0), ("start_ns", 100.0),
                               ("repetitions", True), ("full_workload_completed", 1),
                               ("inflight_call_outcome_unknown", 0)):
            value = call_record(); value[key] = alternate
            with self.subTest(key=key), self.assertRaises(ValueError): self.read(value)

    def test_wrong_complete_output_digest_or_missing_call_refuses(self):
        value = call_record(); value["output_sequence_sha256"] = "a" * 64
        with self.assertRaises(ValueError): self.read(value)
        value = call_record(); value["native_calls"] = 1
        with self.assertRaises(ValueError): self.read(value)

    def test_only_actual_completed_mismatch_can_be_a_refusal(self):
        value = call_record(); value.update(status="refused", output_sequence_sha256=sha256(b"actual-mismatch-fixture").hexdigest(),
            mismatch_examples=[{"repetition": 0, "case": 1, "observed": 3, "expected": 2}])
        self.assertEqual(self.read(value)["semantic_outcome"], "refused")
        value["mismatch_examples"][0]["observed"] = 2
        with self.assertRaises(ValueError): self.read(value)


@unittest.skipUnless(RECORDED and RECORDED_SHA, "explicit complete historical component inputs required")
class HistoricalByteOnlyControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = Path(RECORDED).read_bytes()
        assert sha256(raw).hexdigest() == RECORDED_SHA
        manifest = runner.canonical(raw, RECORDED_SHA, "original historical component input manifest")
        assert manifest["scope"] == "previously-executed-observer-components-only"
        for name, row in manifest["files"].items():
            actual, physical = runner.read_reference(row)
            assert sha256(actual).hexdigest() == row["sha256"]
        cls.manifest = manifest
        cls.scalar = Path(manifest["scalar_directory"])
        cls.report = runner.strict_json((cls.scalar / "RESULT.json").read_bytes())
        cls.validation = runner.strict_json((cls.scalar / "VALIDATION.json").read_bytes())
        cls.request = runner.strict_json((cls.scalar / "REQUEST.json").read_bytes())
        cls.program, cls.obj, cls.final = [(cls.scalar / name).read_bytes() for name in PINS]
        for name, expected in PINS.items():
            actual = (cls.scalar / name).read_bytes()
            assert (len(actual), sha256(actual).hexdigest()) == expected

    def mapped(self, mapping=None, validation=None, final=None):
        return reader.recorded_mapping(self.report["loaded_before"] if mapping is None else mapping,
            self.validation if validation is None else validation, self.program, self.obj,
            self.final if final is None else final, self.request["export_abi"])

    def test_actual_previously_observed_full_elf_and_rx_read_as_data(self):
        value = self.mapped()
        self.assertEqual(value["complete_final"], runner.pin(self.final))
        self.assertEqual(value["executable"]["sha256"], self.report["loaded_before"]["loaded_executable_sha256"])
        self.assertFalse(value["readback_executes_code_or_observes_new_live_memory"])

    def test_same_extent_actual_elf_byte_change_refuses(self):
        raw = bytearray(self.final)
        raw[self.report["loaded_before"]["image_binding"]["linked_text_file_offset"]] ^= 1
        with self.assertRaises(ValueError): self.mapped(final=bytes(raw))

    def test_actual_rx_permissions_gap_and_loaded_hash_change_refuse(self):
        for mutate in (lambda row: row["executable_ranges"][0].update(permissions="rwxp"),
                       lambda row: row["executable_ranges"][0].update(start_offset=1),
                       lambda row: row.update(loaded_executable_sha256="a" * 64),
                       lambda row: row["loaded_mapping"].update(seals=7),
                       lambda row: row.update(entry_file_offset=1)):
            value = deepcopy(self.report["loaded_before"]); mutate(value)
            with self.assertRaises(ValueError): self.mapped(mapping=value)

    def test_checker_unknown_refuted_integer_flags_never_qualify(self):
        for key, value in (("status", "unknown"), ("status", "refuted"), ("ok", 1),
                           ("complete", 1), ("complete", False), ("core_sha256", "f" * 64),
                           ("unproved_obligations", [])):
            original = deepcopy(self.validation); original[key] = value
            with self.assertRaises(ValueError): self.mapped(validation=original)

    def test_complete_original_queries_match_recorded_formula_hashes(self):
        rb = submissions.Readback(time.monotonic_ns() + 10_000_000_000)
        package = SimpleNamespace(package_root=Path(self.manifest["checker_package_root"]))
        queries = reader.validation_sources(self.validation, self.scalar / "queries", rb, package)
        self.assertEqual(len(queries), len(self.validation["obligations"]))
        rb.terminal()

    def test_actual_late_or_partial_call_records_keep_all_returned_counts(self):
        for directory in self.manifest["partial_batch_directories"]:
            root = Path(directory)
            request = runner.strict_json((root.parent / "request.json").read_bytes())
            result = runner.strict_json((root / "RESULT.json").read_bytes())
            self.assertEqual(result["status"], "failed")
            actual = 0
            for variant in result["variants"]:
                if "oracle_sha256" not in variant: continue
                receipt = runner.strict_json((root / "objects" / variant["oracle_sha256"]).read_bytes())
                got = reader.workload_receipt(receipt, request["oracle_cases"], 1,
                    first_ns=variant["load_start_ns"], deadline_ns=request["native_deadline_ns"], complete_required=False)
                actual += got["actual_returned_calls"]
            for block in result["blocks"]:
                for event in block["events"]:
                    receipt = runner.strict_json((root / "objects" / event["original_call_receipt_sha256"]).read_bytes())
                    got = reader.workload_receipt(receipt, request["workload_cases"], request["repetitions"],
                        first_ns=result["started_ns"], deadline_ns=request["native_deadline_ns"], complete_required=False)
                    actual += got["actual_returned_calls"]
                    with self.assertRaises(ValueError):
                        reader.workload_receipt(receipt, request["workload_cases"], request["repetitions"],
                            first_ns=result["started_ns"], deadline_ns=request["native_deadline_ns"], complete_required=True)
            self.assertEqual(actual, result["native_calls"])
            self.assertEqual(actual, 320)


@unittest.skipUnless(BATCH_RECORDED and BATCH_RECORDED_SHA,
                     "explicit complete original current batch component inputs required")
class RecordedBatchByteControls(PhysicalFixture):
    @classmethod
    def setUpClass(cls):
        raw = Path(BATCH_RECORDED).read_bytes()
        manifest = runner.canonical(raw, BATCH_RECORDED_SHA, "original current batch component input manifest")
        assert manifest["scope"] == "one-original-observer-component-no-parent-or-task-qualification"
        for row in manifest["files"].values():
            actual, unused = runner.read_reference(row) if row["bytes"] else runner.read_regular(
                row["path"], 1, row["mode"])
            assert (len(actual), sha256(actual).hexdigest()) == (row["bytes"], row["sha256"])
        cls.manifest = manifest
        cls.case = Path(manifest["case_directory"])
        cls.request = runner.strict_json((cls.case / "request.json").read_bytes())
        cls.report = runner.strict_json((cls.case / "observed" / "RESULT.json").read_bytes())
        cls.owner_raw = (cls.case / "OWNER.json.request.json").read_bytes()
        cls.owner_request = runner.strict_json(cls.owner_raw)
        cls.owner = runner.strict_json((cls.case / "OWNER.json").read_bytes())
        assert cls.owner["status"] == "OWNED_PROCESS_COMPLETED"
        assert cls.report["status"] == "completed"

    def read(self, result=None, root=None):
        # This creates a neutral byte-source store only. It does not assert an
        # actual MCP/audit provenance or manufacture a parent/submission gate.
        evidence = Evidence(self.root / ("component-bytes-" + str(time.monotonic_ns())))
        for row in self.request["variants"]:
            for field, filename in reader.batch_observer.FILES.items():
                raw = (self.case / "inputs" / row["id"] / filename).read_bytes()
                self.assertEqual(evidence.put(raw, binary=True), row[field])
        rb = submissions.Readback(self.deadline)
        objects = submissions.Objects(evidence.root, rb)
        outcome = {"request": deepcopy(self.request),
            "observation": deepcopy(self.report) if result is None else result,
            "owner_request": deepcopy(self.owner_request),
            "owner_cleanup_end_ns": self.owner["cleanup"]["started_ns"] + self.owner["cleanup"]["elapsed_ns"],
            "owner_reference": self.manifest["files"]["case/OWNER.json"]}
        builds = {row["id"]: {"built": {key: row[key] for key in reader.batch_observer.FILES},
            "final": {"sha256": row["final_sha256"]}} for row in self.request["variants"]}
        public = {"export_abi": deepcopy(self.request["export_abi"]),
            "public_workload": {"cases": deepcopy(self.request["workload_cases"]),
                                "repetitions": self.request["repetitions"]},
            "objective": {"future_workload_batches": 1}}
        private = {"oracle_cases": deepcopy(self.request["oracle_cases"])}
        audit = {"status": "completed", **{key: self.request[key] for key in
            ("registration_sha256", "submissions_sha256")}}
        environment = {key: deepcopy(self.report[key]) for key in ("affinity", "input_sha256", "layout_sha256")}
        environment["isa"] = self.report["machine"]
        support = SimpleNamespace(package_root=Path(self.manifest["checker_package_root"]))
        got = reader._batch_observation(outcome, objects, audit, builds, public, private,
            environment, support, self.case / "observed" if root is None else root)
        rb.terminal()
        return got

    def test_complete_original_52_workloads_all_queries_and_live_byte_records(self):
        request = self.owner_request
        # The original component test uses OWNER.json/stdout.log, distinct
        # from the production audit's fixed names. Preserve those original
        # bytes and verify their own exact linkage without rewriting them.
        self.assertEqual(self.owner["request_sha256"], sha256(self.owner_raw).hexdigest())
        self.assertEqual(request["receipt_path"], str(self.case / "OWNER.json"))
        self.assertEqual(request["stdout_path"], str(self.case / "stdout.log"))
        self.assertEqual(request["stderr_path"], str(self.case / "stderr.log"))
        self.assertEqual(request["implementation_sha256"], runner.OWNER_SHA256)
        self.assertEqual(request["qualification_seconds"], 10)
        self.assertEqual(request["deadline_ns"] - request["started_ns"], 10_000_000_000)
        self.assertEqual(request["cleanup_seconds"], 3)
        self.assertIs(self.owner["cleanup"]["observed_echild"], True)
        self.assertIs(self.owner["cleanup"]["complete"], True)
        self.assertEqual(self.owner["cleanup"]["remaining_direct_children"], [])
        result = self.read()
        self.assertEqual(result["actual_returned_calls"], 3328)
        self.assertEqual(len(result["variants"]), 4)
        self.assertEqual(len(result["blocks"]), 12)
        self.assertEqual(sum(len(row["calls"]) for row in result["blocks"]), 48)
        for row in result["variants"]:
            self.assertEqual(row["loaded_before"], row["loaded_after"])
            self.assertEqual(len(row["queries"]), len(row["validation"]["obligations"]))
        self.assertIs(result["result"]["parent_and_submissions_authenticated_by_this_child"], False)
        self.assertEqual(result["result"]["qualified_task_label"], "UNSETTLED")

    def test_missing_or_reordered_original_abba_cannot_complete(self):
        for change in (lambda row: row["blocks"].pop(),
                       lambda row: row["blocks"].reverse(),
                       lambda row: row["blocks"][0]["events"].pop(),
                       lambda row: row["blocks"][0]["events"].reverse(),
                       lambda row: row["variants"].pop()):
            result = deepcopy(self.report); change(result)
            with self.assertRaises(ValueError): self.read(result)

    def test_wrong_clock_machine_layout_identity_or_unknown_is_not_success(self):
        for change in (lambda row: row.update(machine="aarch64"),
                       lambda row: row.update(layout_sha256="e" * 64),
                       lambda row: row.update(affinity=[True]),
                       lambda row: row.update(registration_sha256="d" * 64),
                       lambda row: row.update(boot_id="another-boot"),
                       lambda row: row.update(ended_ns=self.request["native_deadline_ns"] + 1),
                       lambda row: row.update(status="failed"),
                       lambda row: row.update(native_calls=True)):
            result = deepcopy(self.report); change(result)
            with self.assertRaises(ValueError): self.read(result)

    def test_original_complete_call_object_mutation_is_rejected(self):
        # Preserve the original run intact; mutate an explicit ordinary-byte
        # copy to exercise the real digest reader, without executing anything.
        replica = self.root / "replica"; replica.mkdir(mode=0o700)
        for name in ("inputs", "observed"):
            shutil.copytree(self.case / name, replica / name)
        key = self.report["blocks"][0]["events"][0]["original_call_receipt_sha256"]
        target = replica / "observed" / "objects" / key
        raw = target.read_bytes()
        self.mutation(target, raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(ValueError): self.read(root=replica / "observed")


class CostOnlyReadbackControls(PhysicalFixture):
    def cost_capability(self, rows=None, snapshots=None, rb=None):
        rb = submissions.Readback(self.deadline) if rb is None else rb
        document = {"binding": {"physical_readbacks": [rb.binding()]}, "public": {},
            "phase": "heldout", "arms": rows or {}, "preparation": None,
            "costs": {"learners": {}, "all_original_arms_closed": False}}
        return reader.TaskCostReadback(reader._COSTS, document=document, readbacks=[rb],
            recheck=lambda: None, observer={"origin_ns": time.monotonic_ns(),
                "deadline_ns": self.deadline, "boot_id": runner.boot_id()},
            snapshots={} if snapshots is None else snapshots, measurements=[])

    def test_cost_only_type_never_opens_private_inputs_or_authenticates_audit(self):
        cap = self.cost_capability()
        self.assertNotIsInstance(cap, submissions.ClosedSubmissionSet)
        self.assertNotIsInstance(cap, reader.TerminalAuditReadback)
        with self.assertRaisesRegex(ValueError, "actual four-submission"):
            producer.read_private(cap, {}, {}, {}, interval={}, evidence=None)
        now = time.monotonic_ns()
        with self.assertRaisesRegex(ValueError, "actual same-interval"):
            reader.read_task_costs(self.root / "not-read", "a" * 64, "fixture", admission={"PASS": True},
                support=object(), observer_interval={"origin_ns": now, "deadline_ns": self.deadline,
                                                    "boot_id": runner.boot_id()})
        self.assertFalse((self.root / "not-read").exists())

    def test_three_closed_cost_rows_survive_fourth_growing_unknown_snapshot(self):
        # Internal capability fixture only, never a real four-arm closure.
        rb = submissions.Readback(self.deadline)
        rows = {}
        for index, name in enumerate(("fixed", "greedy", "ordinary"), 1):
            ref = self.file(name + "/settled", ("neutral original receipt " + name).encode())
            rb.read(ref)
            rows[name] = {"cell_id": "finite." + name, "closed": True,
                          "known_model_tokens": index, "model_usage_complete": True, "reference": ref}
        active = self.file("ndu/stdout.raw", b"nonterminal original prefix", 0o600)
        snapshots = {}; sampled = reader._cost_snapshot(Path(active["path"]), snapshots)
        rows["ndu"] = {"cell_id": "finite.ndu", "closed": False, "known_model_tokens": None,
                       "model_usage_complete": False, "snapshot": sampled}
        cap = self.cost_capability(rows, snapshots, rb)
        Path(active["path"]).write_bytes(b"nonterminal original prefix with newly appended bytes")
        cap.check_files()
        self.assertEqual([cap.arms[name]["known_model_tokens"] for name in ("fixed", "greedy", "ordinary")], [1, 2, 3])
        self.assertIsNone(cap.arms["ndu"]["known_model_tokens"])
        self.assertEqual(cap.snapshot_bytes(sampled["reference"]), b"nonterminal original prefix")
        self.assertIs(sampled["process_eof_or_settlement_established"], False)
        with self.assertRaises(ValueError): cap.ref_bytes(sampled["reference"])
        self.mutation(rows["fixed"]["reference"]["path"], b"modified settled original receipt")
        with self.assertRaises(ValueError): cap.check_files()
        with self.assertRaisesRegex(ValueError, "already became unsettled"): cap.check_files()

    def test_absent_original_request_stays_unknown_without_zero_usage(self):
        row = {"id": "finite.missing", "arm": "fixed", "phase": "heldout"}
        rb = submissions.Readback(self.deadline)
        value = reader._cost_prefix(row, {"output_root": str(self.root)}, {}, None,
            {"id": "finite"}, rb, {}, ValueError("original arm remains unknown"))
        self.assertIs(value["closed"], False)
        self.assertIsNone(value["original_request_sha256"])
        self.assertIsNone(value["known_model_tokens"])
        self.assertIsNone(value["costs"]["complete_original_runner_wall_ns"])
        self.assertFalse(value["model_usage_complete"])
        self.assertTrue(value["missing_obligations"])

    def test_pending_phase_keeps_exact_original_intent_without_completed_cost(self):
        evidence = Evidence(self.root / "phase")
        origin = {"origin_ns": time.monotonic_ns(), "deadline_ns": time.monotonic_ns() + reader.BUSINESS_NS}
        intent = {"schema": "hepta.hia.maintenance-phase-intent.v3", "cell_id": "finite.phase",
            "id": "event.0000", "phase": "model", "label": "finite pending provider",
            "start_offset_ns": 0, "operation_start_offset_ns": 1, "original_deadline_ns": origin["deadline_ns"]}
        key = evidence.put(intent); evidence.named("event.0000.intent.json", {"intent_sha256": key})
        rb = submissions.Readback(self.deadline); objects = reader._PrefixObjects(evidence.root, rb)
        observed = reader._prefix_phase(evidence.root, 0, "finite.phase", origin, 0, objects)
        self.assertIsNone(observed["result"])
        self.assertEqual(observed["intent_sha256"], key)
        rb.terminal()
        for change in (lambda v: v.update(start_offset_ns=False),
                       lambda v: v.update(original_deadline_ns=float(origin["deadline_ns"])),
                       lambda v: v.update(cell_id="foreign.phase")):
            current = deepcopy(intent); change(current)
            with patch.object(objects, "document", return_value=current), self.assertRaises(ValueError):
                reader._prefix_phase(evidence.root, 0, "finite.phase", origin, 0, objects)

    def provider_fixture(self, *, missing_usage=False, wrong_stdin=False, wall_overrun=False):
        # Reuse the existing finite PROCESS/raw-file fixture; no provider runs.
        from tests.test_hia_maintenance_runner import Controls
        fixture = Controls(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        root, turn, public, grammar, plan, module, put = fixture.calibration_provider_fixture(
            missing_usage=missing_usage, wrong_stdin=wrong_stdin, tokens=32768)
        actual = turn["receipt"]
        remaining = 1 if wall_overrun else 1000
        sampled = reader.BUSINESS_NS - remaining
        costs = {"original": {"wall_ns": reader.BUSINESS_NS, "model_tokens": 32768},
            "observed_known_model_tokens": 0, "model_usage_complete": True, "remaining_tokens": 32768,
            "observed_wall_ns": sampled, "remaining_wall_ns": remaining}
        request = module.request_document(public, [], costs, grammar)
        actual["request_sha256"] = put(module.encoded(request))
        actual["remaining_wall_ns"] = remaining
        stdin = b"foreign private fixture" if wrong_stdin else module.prompt_bytes(request)
        path = root / "provider.1/transport/stdin.raw"; path.write_bytes(stdin)
        actual["raw"]["stdin.raw"] = {**runner.pin(stdin), "chunks": [put(stdin)]}
        actual["process"]["files"]["stdin.raw"] = {"path": str(path), **runner.pin(stdin)}
        (root / "provider.1/transport/PROCESS.json").write_bytes(runner.encoded(actual["process"]) + b"\n")
        # Codex's cache-write and reasoning counters are subsets. Preserve all
        # five originals, while the normative charge is input10 + output7.
        actual["charged_model_tokens"] = 17
        actual["within_original_remaining_allowance"] = not wall_overrun
        actual["status"] = "failed" if wall_overrun else "completed"
        turn["receipt_sha256"] = put(runner.encoded(actual))
        origin = {"origin_ns": 1000, "deadline_ns": 1000 + reader.BUSINESS_NS}
        event = {"output": actual, "error": None, "status": "failed" if wall_overrun else "completed",
            "model_tokens": 17, "start_offset_ns": sampled - 1, "operation_start_offset_ns": sampled,
            "end_offset_ns": sampled + 50}
        return root, turn, public, grammar, plan, origin, event

    def prefix_provider(self, fixture):
        root, turn, public, grammar, plan, origin, event = fixture
        rb = submissions.Readback(self.deadline)
        objects = reader._PrefixObjects(root, rb)
        result = reader._prefix_provider(root, {"phase": "calibration"}, plan, public, grammar,
            origin, event, 1, 0, objects, [])
        rb.terminal()
        return result, rb

    def test_only_full_original_process_prompt_stream_and_five_counters_grant_known_prefix(self):
        result, rb = self.prefix_provider(self.provider_fixture())
        self.assertEqual(result["charged_model_tokens"], 17)
        self.assertEqual(result["receipt"]["usage"]["cache_write_input_tokens"], 3)
        self.assertEqual(result["receipt"]["usage"]["reasoning_output_tokens"], 2)
        self.assertTrue(any(name.endswith("PROCESS.json") for name in rb.rows))
        self.assertTrue(any(name.endswith("stdin.raw") for name in rb.rows))
        self.assertTrue(any(name.endswith("stderr.raw") for name in rb.rows))

    def test_known_failed_wall_overrun_keeps_complete_original_bill(self):
        result, _ = self.prefix_provider(self.provider_fixture(wall_overrun=True))
        self.assertEqual(result["charged_model_tokens"], 17)
        self.assertEqual(result["receipt"]["status"], "failed")
        self.assertIs(result["receipt"]["within_original_remaining_allowance"], False)

    def test_missing_usage_foreign_prompt_or_unsettled_process_cannot_grant_known_tokens(self):
        for fixture in (self.provider_fixture(missing_usage=True), self.provider_fixture(wrong_stdin=True)):
            with self.assertRaises(ValueError): self.prefix_provider(fixture)
        fixture = self.provider_fixture()
        fixture[-1]["output"]["provider_process_and_usage_settled"] = False
        with self.assertRaisesRegex(ValueError, "in-flight"): self.prefix_provider(fixture)

    def test_false_settled_flag_cannot_replace_original_process_cleanup(self):
        fixture = self.provider_fixture()
        path = fixture[0] / "provider.1/transport/PROCESS.json"
        value = runner.strict_json(path.read_bytes()); value["cleanup_confirmed"] = False
        path.write_bytes(runner.encoded(value) + b"\n")
        with self.assertRaisesRegex(ValueError, "actual original provider process"):
            self.prefix_provider(fixture)


if __name__ == "__main__":
    unittest.main()
