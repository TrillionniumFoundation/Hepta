"""Finite physical-reader controls, never a qualified four-arm submission.

These tests use ordinary temporary files, the original Evidence/CellJournal
writer, the real MCP transition validator and the existing raw provider-file
fixture/parser. No provider, MCP service, native image or task is executed.
Internal capability fixtures test byte custody only and confer no parent or
hidden-audit qualification. The public API must refuse all fake admissions.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_submissions as submissions
from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_mcp as mcp
from tools.hia_maintenance_evidence import CellJournal, Evidence
from tests.test_hia_maintenance_cell import task
from tests import test_hia_maintenance_runner as runner_fixtures


class FixtureBase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-submissions-physical-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.number = 0

    def file(self, raw=b"ordinary complete fixture", mode=0o400):
        self.number += 1
        path = self.root / ("original-" + str(self.number))
        path.write_bytes(raw)
        path.chmod(mode)
        return {"path": str(path), **runner.pin(raw), "mode": mode}

    def reader(self):
        return submissions.Readback(time.monotonic_ns() + 30_000_000_000)

    def mutate_fixture_file(self, path, raw):
        # Only owned finite-test inputs: allow the deliberate adversarial write,
        # then restore the exact original mode before invoking the real reader.
        path = Path(path); mode = path.stat().st_mode & 0o777
        path.chmod(mode | 0o200)
        try:
            path.write_bytes(raw)
        finally:
            path.chmod(mode)


class PhysicalControls(FixtureBase):
    def test_complete_original_read_and_terminal_reread(self):
        reference = self.file(b"prefix\0middle\xffsuffix")
        reader = self.reader()
        self.assertEqual(reader.read(reference), Path(reference["path"]).read_bytes())
        first = reader.binding()
        reader.terminal()
        self.assertEqual(reader.binding(), first)

    def test_same_extent_changed_byte_is_not_a_cache_hit(self):
        reference = self.file(b"original")
        reader = self.reader(); reader.read(reference)
        self.mutate_fixture_file(reference["path"], b"altered!")
        with self.assertRaises(ValueError):
            reader.terminal()

    def test_identical_bytes_new_inode_is_not_the_original_file(self):
        reference = self.file()
        reader = self.reader(); reader.read(reference)
        replacement = Path(self.file(Path(reference["path"]).read_bytes())["path"])
        os.replace(replacement, reference["path"])
        with self.assertRaisesRegex(ValueError, "rebound"):
            reader.terminal()

    def test_empty_original_stream_cannot_gain_bytes_later(self):
        reference = self.file(b"", 0o600)
        reader = self.reader()
        raw, unused = reader.observed(reference["path"], maximum=0, mode=0o600)
        self.assertEqual(raw, b"")
        reader.terminal()
        Path(reference["path"]).write_bytes(b"late")
        with self.assertRaises(ValueError):
            reader.terminal()

    def test_symlink_and_hardlink_are_refused(self):
        reference = self.file()
        target = Path(reference["path"])
        link = self.root / "symlink"; link.symlink_to(target)
        with self.assertRaises((ValueError, OSError)):
            self.reader().observed(link)
        hard = self.root / "hardlink"; os.link(target, hard)
        with self.assertRaises(ValueError):
            self.reader().observed(hard)

    def test_directory_added_member_and_mode_change_are_detected(self):
        directory = self.root / "closed"; directory.mkdir(mode=0o700)
        reader = self.reader(); self.assertEqual(reader.directory(directory), [])
        (directory / "late").write_bytes(b"not an original member")
        with self.assertRaises(ValueError):
            reader.terminal()
        second = self.reader(); second.directory(directory)
        directory.chmod(0o770)
        with self.assertRaisesRegex(ValueError, "ordinary owned"):
            second.terminal()

    def test_original_absolute_deadline_cannot_be_renewed_or_coerced(self):
        for value in (True, False, 1.0, None, time.monotonic_ns() - 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                submissions.Readback(value)
        reader = self.reader()
        with patch.object(submissions.time, "monotonic_ns", return_value=reader.deadline_ns):
            with self.assertRaisesRegex(ValueError, "original audit deadline"):
                reader.observed(self.file()["path"])

    def test_full_object_inventory_includes_unreferenced_rejected_work(self):
        evidence = Evidence(self.root / "cell")
        selected = evidence.put({"selected": "finite fixture"})
        rejected = evidence.put(b"complete rejected work\0\xff", binary=True)
        evidence.put(b"", binary=True)
        reader = self.reader(); objects = submissions.Objects(evidence.root, reader)
        self.assertEqual(len(objects.inventory), 3)
        self.assertEqual(objects.document(selected), {"selected": "finite fixture"})
        self.assertEqual(objects.raw(rejected), b"complete rejected work\0\xff")
        reader.terminal()
        self.mutate_fixture_file(evidence.root / "objects" / rejected, b"concealed rejected work")
        with self.assertRaises(ValueError):
            reader.terminal()

    def test_content_address_not_recomputed_to_excuse_a_wrong_name(self):
        evidence = Evidence(self.root / "cell")
        key = evidence.put({"original": 1})
        self.mutate_fixture_file(evidence.root / "objects" / key, runner.encoded({"original": 2}))
        with self.assertRaisesRegex(ValueError, "object digest"):
            submissions.Objects(evidence.root, self.reader())

    def test_observer_nested_outputs_are_all_read_without_provider_state(self):
        root = self.root / "observation"; root.mkdir(mode=0o700)
        (root / "queries").mkdir(mode=0o700)
        (root / "RESULT.json").write_bytes(b'{"fixture":true}')
        (root / "queries/a.smt2").write_bytes(b"; finite file only")
        reader = self.reader()
        rows = submissions._ordinary_output_tree(root, reader)
        self.assertEqual(set(rows), {"RESULT.json", "queries/a.smt2"})
        (root / "queries/a.smt2").write_bytes(b"; changed query")
        with self.assertRaises(ValueError):
            reader.terminal()


class PhaseControls(FixtureBase):
    def ledger(self):
        evidence = Evidence(self.root / "cell")
        now = [100]
        journal = CellJournal(evidence, cell_id="finite.cell", arm="ordinary", task_id="finite.task",
            budget={"wall_ns": 180_000_000_000, "model_tokens": 32768},
            origin_ns=100, deadline_ns=180_000_000_100,
            boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(), clock=lambda: now[0])
        def finite_model_outcome():
            now[0] += 1
            return {"status": "completed", "charged_model_tokens": 1,
                    "usage": {"input_tokens": 1, "output_tokens": 0, "cached_input_tokens": 0,
                              "cache_write_input_tokens": 0, "reasoning_output_tokens": 0},
                    "provider_process_and_usage_settled": True,
                    "fixture_only_not_a_provider_result": True}
        journal.run("model", "finite ledger component fixture", finite_model_outcome, model=True)
        journal.close()
        cell = {"cell_id": "finite.cell", "status": "failed", "costs": journal.result()}
        origin = json.loads((evidence.root / "CELL-ORIGIN.json").read_bytes())
        return evidence, cell, origin

    def verify(self, fixture):
        evidence, cell, origin = fixture
        reader = self.reader()
        objects = submissions.Objects(evidence.root, reader)
        result = submissions._phase_ledger(cell, objects, origin)
        reader.terminal()
        return result

    def rebind_event(self, fixture, *, mutate_intent=None, mutate_event=None):
        # Explicit adversarial file fixture: rewrite both addressed objects and
        # named pointers so the control reaches semantics beyond simple SHA.
        evidence, cell, unused = fixture
        row = cell["costs"]["entries"][0]
        event = json.loads(evidence.get(row["receipt_sha256"]))
        if mutate_intent:
            intent = json.loads(evidence.get(event["intent_sha256"]))
            mutate_intent(intent)
            event["intent_sha256"] = evidence.put(intent)
            self.mutate_fixture_file(evidence.root / "event.0000.intent.json",
                runner.encoded({"intent_sha256": event["intent_sha256"]}) + b"\n")
        if mutate_event:
            mutate_event(event)
        row["receipt_sha256"] = evidence.put(event)
        self.mutate_fixture_file(evidence.root / "event.0000.result.json",
            runner.encoded({"receipt_sha256": row["receipt_sha256"]}) + b"\n")

    def test_original_writer_full_ledger_is_read_without_granting_cell_success(self):
        fixture = self.ledger()
        result = self.verify(fixture)
        self.assertEqual([row["phase"] for row in result], ["model", "cleanup"])
        self.assertEqual(sum(row["model_tokens"] for row in result), 1)
        self.assertEqual(fixture[1]["status"], "failed")

    def test_summary_boolean_cannot_substitute_for_integer_one(self):
        fixture = self.ledger()
        row = fixture[1]["costs"]["entries"][0]
        row["model_tokens"] = True
        with self.assertRaisesRegex(ValueError, "exact nonnegative"):
            self.verify(fixture)
        row["model_tokens"] = 1; row["wall_ns"] = True
        with self.assertRaisesRegex(ValueError, "exact nonnegative"):
            self.verify(fixture)

    def test_intent_float_cannot_equal_original_integer_zero(self):
        fixture = self.ledger()
        self.rebind_event(fixture, mutate_intent=lambda value: value.update(start_offset_ns=0.0))
        with self.assertRaises(ValueError):
            self.verify(fixture)

    def test_event_and_intent_coercion_together_still_refused(self):
        fixture = self.ledger()
        self.rebind_event(fixture,
            mutate_intent=lambda value: value.update(operation_start_offset_ns=False),
            mutate_event=lambda value: value.update(operation_start_offset_ns=False))
        with self.assertRaises(ValueError):
            self.verify(fixture)

    def test_named_pointer_missing_or_rebound_does_not_get_synthesized(self):
        fixture = self.ledger()
        path = fixture[0].root / "event.0000.result.json"
        saved = path.read_bytes(); path.unlink()
        with self.assertRaises((ValueError, OSError)):
            self.verify(fixture)
        path.write_bytes(saved); path.chmod(0o400)
        self.mutate_fixture_file(path, runner.encoded({"receipt_sha256": "a" * 64}) + b"\n")
        with self.assertRaisesRegex(ValueError, "named phase"):
            self.verify(fixture)

    def test_nested_charge_gap_and_unknown_usage_cannot_close(self):
        fixture = self.ledger()
        self.rebind_event(fixture, mutate_event=lambda value: value.update(nested_timings_charged_separately=True))
        with self.assertRaisesRegex(ValueError, "nested duration"):
            self.verify(fixture)
        fixture[1]["costs"]["model_usage_complete"] = False
        with self.assertRaisesRegex(ValueError, "unsettled"):
            self.verify(fixture)

    def test_total_underreport_and_unknown_status_are_refused(self):
        fixture = self.ledger()
        fixture[1]["costs"]["known_model_tokens"] = 0
        with self.assertRaisesRegex(ValueError, "complete cost total"):
            self.verify(fixture)
        fixture[1]["costs"]["known_model_tokens"] = 1
        self.rebind_event(fixture, mutate_event=lambda value: value.update(status="assumed_complete"))
        fixture[1]["costs"]["entries"][0]["status"] = "assumed_complete"
        with self.assertRaisesRegex(ValueError, "outcome"):
            self.verify(fixture)


class MCPJournalControls(FixtureBase):
    def fixture(self, *, failed=False):
        self.evidence = Evidence(self.root / "cell")
        self.origin = {"origin_ns": 100, "deadline_ns": 180_000_000_100, "boot_id": "finite-fixture-boot"}
        inputs = {"type": "object", "properties": {"request_key": {"type": "string"}, "value": {"type": "integer"}},
                  "required": ["request_key", "value"], "additionalProperties": False}
        outputs = {"type": "object", "properties": {"status": {"enum": ["accepted", "completed", "rejected"]}},
                   "required": ["status"], "additionalProperties": False}
        tools = [{"name": name, "inputSchema": deepcopy(inputs), "outputSchema": deepcopy(outputs)}
                 for name in sorted(mcp.TOOLS)]
        auxiliary = [{"name": "finite_read", "description": "fixture auxiliary", "inputSchema": {"type": "object"}}]
        self.combined = SimpleNamespace(catalog_raw=runner.encoded({"tools": tools}),
            binding={"auxiliary_inventory": auxiliary, "fixture_only": True},
            command=["NO_PROCESS_IS_EXECUTED"], cwd=str(self.root), environment={})
        header = {"schema": mcp.SCHEMA, "kind": "header", **self.origin,
            "command": self.combined.command, "cwd": self.combined.cwd, "environment": {},
            "catalog_sha256": sha256(self.combined.catalog_raw).hexdigest(), "parent_binding": self.combined.binding}
        request = {"tool": "hia_describe", "arguments": {"request_key": "original.fixture.key", "value": 1}}
        terminal = {"kind": "terminal", "request": request, "response": {"status": "completed"}, "monotonic_ns": 104}
        self.evidence.put({"tool": request["tool"], "arguments": request["arguments"], "response": terminal["response"]})
        self.events = [header,
            {"kind": "connected", "tools": tools + auxiliary, "monotonic_ns": 101},
            {"kind": "intent", "request": request, "monotonic_ns": 102},
            {"kind": "dispatch", "request": request, "monotonic_ns": 103}, terminal,
            {"kind": "closed", "server_returncode": 0, "pending_original_request": None,
             "remote_jobs_termination_inferred": False, "monotonic_ns": 105}]
        self.cell = {"status": "failed" if failed else "completed", "original_mcp_wire_calls": 1}

    def write_chain(self, mutate_envelope=None):
        lines, previous = [], "0" * 64
        for number, event in enumerate(self.events):
            envelope = {"sequence": number, "previous_sha256": previous, "event": event}
            if mutate_envelope: mutate_envelope(number, envelope)
            raw = runner.encoded(envelope); lines.append(raw); previous = sha256(raw).hexdigest()
        path = self.evidence.root / "MCP.jsonl"
        path.write_bytes(b"\n".join(lines) + b"\n"); path.chmod(0o600)

    def verify(self):
        self.write_chain()
        reader = self.reader()
        submissions.Objects(self.evidence.root, reader)
        result = submissions._mcp_journal(self.evidence.root, self.cell, self.origin, self.combined, reader)
        reader.terminal()
        return result

    def test_original_pure_transition_validator_reads_one_closed_request(self):
        self.fixture()
        result = self.verify()
        self.assertEqual((result["wire_calls"], result["request_count"]), (1, 1))
        self.assertEqual(result["terminal_requests"][0]["response"], {"status": "completed"})

    def test_pending_request_cannot_be_closed_by_a_server_exit(self):
        self.fixture(failed=True)
        request = self.events[2]["request"]
        self.events.pop(4)
        self.events[-1]["pending_original_request"] = request
        with self.assertRaisesRegex(ValueError, "unsettled"):
            self.verify()

    def test_unknown_observation_is_not_a_terminal_response(self):
        self.fixture(failed=True)
        self.events[4] = {"kind": "unknown", "request": self.events[2]["request"], "monotonic_ns": 104}
        self.events[-1]["pending_original_request"] = self.events[2]["request"]
        with self.assertRaisesRegex(ValueError, "unsettled"):
            self.verify()

    def test_same_key_changed_body_is_refused_even_after_first_completion(self):
        self.fixture(failed=True)
        request = deepcopy(self.events[2]["request"]); request["arguments"]["value"] = 2
        self.events.insert(-1, {"kind": "intent", "request": request, "monotonic_ns": 105})
        self.events[-1]["monotonic_ns"] = 106
        with self.assertRaisesRegex(ValueError, "request key changed body"):
            self.verify()

    def test_schema_auxiliary_and_unknown_hia_inventory_changes_are_refused(self):
        self.fixture()
        self.events[1]["tools"] = deepcopy(self.events[1]["tools"])
        self.events[1]["tools"][0]["inputSchema"]["properties"]["value"] = {"type": "boolean"}
        with self.assertRaisesRegex(ValueError, "business schema"):
            self.verify()
        self.events[1]["tools"][0] = json.loads(self.combined.catalog_raw)["tools"][0]
        self.events[1]["tools"][-1]["description"] = "changed complete auxiliary"
        with self.assertRaisesRegex(ValueError, "auxiliary inventory"):
            self.verify()

    def test_changed_boot_and_numeric_header_coercion_are_refused(self):
        self.fixture()
        self.events[0]["origin_ns"] = 100.0
        with self.assertRaisesRegex(ValueError, "source, task clock or boot"):
            self.verify()
        self.events[0]["origin_ns"] = 100; self.events[0]["boot_id"] = "another-boot"
        with self.assertRaisesRegex(ValueError, "source, task clock or boot"):
            self.verify()

    def test_boolean_sequence_and_broken_chain_are_refused(self):
        self.fixture()
        self.write_chain(lambda number, env: env.update(sequence=False) if number == 0 else None)
        with self.assertRaisesRegex(ValueError, "journal chain"):
            submissions._mcp_journal(self.evidence.root, self.cell, self.origin, self.combined, self.reader())
        self.write_chain(lambda number, env: env.update(previous_sha256="f" * 64) if number == 2 else None)
        with self.assertRaisesRegex(ValueError, "journal chain"):
            submissions._mcp_journal(self.evidence.root, self.cell, self.origin, self.combined, self.reader())

    def test_missing_journal_only_known_zero_call_failure_without_bool(self):
        self.fixture(failed=True)
        self.cell["original_mcp_wire_calls"] = 0
        result = submissions._mcp_journal(self.evidence.root, self.cell, self.origin, self.combined, self.reader())
        self.assertFalse(result["present"])
        for change in ({"original_mcp_wire_calls": False}, {"original_mcp_wire_calls": 1}, {"status": "unknown"}, {"status": "completed"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                submissions._mcp_journal(self.evidence.root, {**self.cell, **change}, self.origin, self.combined, self.reader())


class ProviderReadbackControls(FixtureBase):
    def fixture(self, *, missing_usage=False, wrong_stdin=False):
        helper = runner_fixtures.Controls("runTest")
        helper.setUp(); self.addCleanup(helper.doCleanups)
        value = helper.calibration_provider_fixture(missing_usage=missing_usage, wrong_stdin=wrong_stdin, tokens=32768)
        root, turn, public, grammar, plan, provider, put = value
        plan["grammar"] = helper.file(grammar.encode())
        public_reference = helper.document(public)
        origin = {"origin_ns": 100, "deadline_ns": 180_000_000_100}
        costs = {"original": {"wall_ns": 180_000_000_000, "model_tokens": 32768},
            "observed_wall_ns": 20, "observed_known_model_tokens": 0, "model_usage_complete": True,
            "remaining_wall_ns": 180_000_000_000 - 20, "remaining_tokens": 32768}
        request = provider.request_document(public, [], costs, grammar)
        actual = turn["receipt"]
        actual["request_sha256"] = put(provider.encoded(request))
        actual["remaining_wall_ns"] = 180_000_000_000 - 25
        if not wrong_stdin:
            stdin = provider.prompt_bytes(request)
            path = root / "provider.1/transport/stdin.raw"; path.write_bytes(stdin)
            actual["process"]["files"]["stdin.raw"] = {"path": str(path), **runner.pin(stdin)}
            actual["raw"]["stdin.raw"] = {**runner.pin(stdin), "chunks": [put(stdin)]}
        (root / "provider.1/transport/PROCESS.json").write_bytes(runner.encoded(actual["process"]) + b"\n")
        turn["receipt_sha256"] = put(runner.encoded(actual)); turn["timing_host_observed_end_ns"] = 201
        event = {"phase": "model", "start_offset_ns": 0, "operation_start_offset_ns": 30,
            "end_offset_ns": 100, "model_tokens": 17, "output": actual, "error": None, "status": "completed"}
        cell = {"status": "failed", "provider_turns": [turn], "costs": {"known_model_tokens": 17}}
        row = {"phase": "calibration", "arm": "ordinary", "calibration": [], "public": public_reference}
        return root, row, plan, cell, [event], origin, put

    def verify(self, fixture):
        root, row, plan, cell, events, origin, unused = fixture
        reader = self.reader(); objects = submissions.Objects(root, reader)
        result = submissions._provider_turns(row, plan, cell, events, objects, origin, 300)
        reader.terminal()
        return result, reader.binding()

    def test_known_failed_cell_retains_complete_real_parser_five_counter_cost(self):
        fixture = self.fixture()
        (turns, calibration), binding = self.verify(fixture)
        self.assertEqual([row["charged_model_tokens"] for row in turns], [17])
        self.assertEqual(calibration, [])
        self.assertEqual(fixture[3]["status"], "failed")
        self.assertTrue(any(path.endswith("PROCESS.json") for path in binding["files"]))
        self.assertTrue(any(path.endswith("stderr.raw") for path in binding["files"]))

    def test_raw_unknown_usage_cannot_become_known_from_serialized_receipt(self):
        with self.assertRaisesRegex(ValueError, "usage cannot be inferred"):
            self.verify(self.fixture(missing_usage=True))

    def test_full_actual_stdin_must_equal_only_the_frozen_public_prompt(self):
        with self.assertRaisesRegex(ValueError, "stdin differs"):
            self.verify(self.fixture(wrong_stdin=True))

    def test_delivery_clock_and_renewed_remaining_allowance_are_refused(self):
        fixture = self.fixture()
        turn = fixture[3]["provider_turns"][0]
        for value in (True, 201.0, 199, 301):
            turn["timing_host_observed_end_ns"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.verify(fixture)
        turn["timing_host_observed_end_ns"] = 201
        turn["receipt"]["remaining_wall_ns"] = 180_000_000_000
        turn["receipt_sha256"] = fixture[-1](runner.encoded(turn["receipt"]))
        with self.assertRaisesRegex(ValueError, "renewed allowance"):
            self.verify(fixture)


class VariantCapabilityControls(FixtureBase):
    def variant(self, evidence, public, ident="retain", *, final=b"FIXTURE_NOT_AN_ELF"):
        core = runner.encoded(next(row["ast"] for row in public["admissible_edit_domain"]["variants"] if row["id"] == ident))
        def artifact(raw):
            return {"sha256": evidence.put(raw, binary=True), "bytes": str(len(raw)), "kind": "finite fixture"}
        candidate = artifact(core); obj = artifact(b"FIXTURE_NOT_AN_OBJECT:" + ident.encode()); image = artifact(final)
        receipt = {"core_sha256": candidate["sha256"], "object_sha256": obj["sha256"],
                   "object_artifact": obj, "native_artifact": image}
        receipt_ref = artifact(runner.encoded(receipt))
        built = {"variant_id": ident, "candidate": candidate,
            "emitted": {"candidate": candidate, "codegen_backend": "hia-direct", "llvm_codegen_used": False,
                        "external_assembler_used": False, "build_receipt": receipt_ref, "native_artifact": image},
            "program_sha256": candidate["sha256"], "object_sha256": obj["sha256"],
            "final_sha256": image["sha256"], "final_bytes": len(final),
            "build_receipt_sha256": receipt_ref["sha256"], "verification_receipts": []}
        key = evidence.put(built)
        return key, built

    def capability(self, *, mismatch=False):
        public, reader, arms = task(), self.reader(), {}
        for arm in runner.ARMS:
            evidence = Evidence(self.root / arm)
            key, built = self.variant(evidence, public,
                final=b"FIXTURE_DIFFERENT" if mismatch and arm == "ndu" else b"FIXTURE_NOT_AN_ELF")
            objects = submissions.Objects(evidence.root, reader)
            value = submissions._build(key, objects, public)
            arms[arm] = {"cell_id": "finite." + arm, "variant_receipts": {"retain": value},
                         "complete_objects": objects.inventory, "costs": {"finite_only": True}}
        binding = {"physical_readback": reader.binding(), "finite_fixture_not_a_submission": True}
        return submissions.ClosedSubmissionSet(submissions._CLOSED, public=public, phase="heldout",
            arms=arms, binding=binding, readback=reader, recheck=lambda: None)

    def test_complete_variant_bytes_and_absent_member_grant_no_qualification(self):
        closed = self.capability()
        result = closed.closed_variant("retain")
        self.assertEqual(result["final"], b"FIXTURE_NOT_AN_ELF")
        self.assertEqual(len(result["origins"]), 4)
        self.assertFalse(result["independent_hidden_or_loaded_qualification_granted"])
        self.assertIsNone(closed.closed_variant("candidate.1"))
        self.assertTrue(closed.check_files()["finite_fixture_not_a_submission"])

    def test_cross_arm_different_machine_bytes_refuse_instead_of_selecting_a_copy(self):
        closed = self.capability(mismatch=True)
        with self.assertRaisesRegex(ValueError, "different original cross-arm"):
            closed.closed_variant("retain")
        with self.assertRaisesRegex(ValueError, "already unsettled"):
            closed.check_files()

    def test_capability_is_sticky_after_same_content_inode_rebinding(self):
        closed = self.capability()
        reference = closed.variant_receipts["retain"][0]["physical_references"]["final"]
        replacement = Path(self.file(Path(reference["path"]).read_bytes())["path"])
        os.replace(replacement, reference["path"])
        with self.assertRaises(ValueError): closed.closed_variant("retain")
        with self.assertRaisesRegex(ValueError, "already unsettled"): closed.closed_variant("candidate.1")

    def test_mutable_properties_cannot_change_internal_bytes_or_decision(self):
        closed = self.capability()
        exposed = closed.variant_receipts; exposed["retain"].clear()
        exposed = closed.public; exposed["id"] = "changed"
        self.assertEqual(len(closed.closed_variant("retain")["origins"]), 4)
        self.assertEqual(closed.public["id"], "cell_fixture.0")

    def test_wrong_selected_artifact_and_noncanonical_decimal_extent_are_refused(self):
        evidence = Evidence(self.root / "cell"); public = task()
        key, built = self.variant(evidence, public)
        objects = submissions.Objects(evidence.root, self.reader())
        cell = {"status": "completed", "selected_variant_id": "retain", "selected_artifact": {"bytes": 1, "sha256": "a" * 64}}
        with self.assertRaisesRegex(ValueError, "exact recorded variant artifact"):
            submissions._variant_receipts(cell, objects, public, None)
        for extent in (True, 1, "01", "+1", "1.0", "-1"):
            with self.subTest(extent=extent), self.assertRaises(ValueError):
                submissions._artifact({**built["candidate"], "bytes": extent}, objects)

    def test_actual_api_rejects_serialized_pass_or_fake_reader_before_plan_io(self):
        path = self.root / "does-not-exist"
        for admission in ({"passed": True}, SimpleNamespace(check_parent=lambda: {"passed": True}), None):
            with self.subTest(admission=type(admission).__name__), self.assertRaisesRegex(ValueError, "actual ParentAdmission"):
                submissions.read_submissions(path, "a" * 64, "finite.task", admission=admission,
                    support=SimpleNamespace(), deadline_ns=time.monotonic_ns() + 180_000_000_000)
        self.assertFalse(path.exists())
        with self.assertRaisesRegex(ValueError, "real four-submission"):
            submissions.ClosedSubmissionSet(object(), public={}, phase="heldout", arms={},
                binding={}, readback=None, recheck=lambda: None)


class CohortAndNativeBoundaryControls(FixtureBase):
    def public_plan(self):
        helper = runner_fixtures.Controls("runTest")
        helper.setUp(); self.addCleanup(helper.doCleanups)
        plan = helper.plan()
        for number in range(10):
            public = task(); public["id"] = "finite.task." + str(number)
            reference = helper.document(public)
            for row in plan["cells"][4 * number:4 * number + 4]:
                row["public"] = deepcopy(reference)
        raw = runner.encoded(plan)
        self.assertEqual(runner.validate_plan(raw, sha256(raw).hexdigest()), plan)
        return plan

    def test_full_registered_public_cohort_identifies_exact_four_arms_without_private_input(self):
        plan = self.public_plan(); reader = self.reader()
        public, rows = submissions._public_rows(plan, "finite.task.2", reader)
        self.assertEqual(set(rows), set(runner.ARMS))
        self.assertEqual({row["phase"] for row in rows.values()}, {"heldout"})
        self.assertEqual(len(reader.rows), 10)
        self.assertEqual(public["id"], "finite.task.2")
        reader.terminal()

    def test_missing_arm_or_changed_cohort_never_shrinks_the_denominator(self):
        plan = self.public_plan(); changed = deepcopy(plan); changed["cells"].pop(8)
        with self.assertRaisesRegex(ValueError, "all four same-task"):
            submissions._public_rows(changed, "finite.task.2", self.reader())
        changed = deepcopy(plan); changed["cells"][8]["phase"] = "calibration"
        with self.assertRaisesRegex(ValueError, "all four same-task"):
            submissions._public_rows(changed, "finite.task.2", self.reader())

    def test_incomplete_domain_or_full_ast_hash_mismatch_is_not_an_unbuilt_variant(self):
        plan = self.public_plan()
        public = task(); public["id"] = "finite.task.2"
        public["admissible_edit_domain"]["variants"].pop()
        reference = self.file(runner.encoded(public))
        for row in plan["cells"][8:12]: row["public"] = deepcopy(reference)
        with self.assertRaisesRegex(ValueError, "finite domain"):
            submissions._public_rows(plan, "finite.task.2", self.reader())
        public = task(); public["id"] = "finite.task.2"
        public["admissible_edit_domain"]["variants"][1]["ast"]["module"] = "unbound mutation"
        reference = self.file(runner.encoded(public))
        for row in plan["cells"][8:12]: row["public"] = deepcopy(reference)
        with self.assertRaisesRegex(ValueError, "Core AST identity"):
            submissions._public_rows(plan, "finite.task.2", self.reader())

    def test_known_pre_owner_input_failure_remains_failure_without_native_success(self):
        evidence = Evidence(self.root / "cell")
        (evidence.root / "selection").mkdir(mode=0o700)
        (evidence.root / "selection/stdout").write_bytes(b"")
        reader = self.reader(); objects = submissions.Objects(evidence.root, reader)
        result, selected = submissions._native_outputs(evidence.root, ["selection"], objects,
            {}, SimpleNamespace(), {"status": "failed"}, self.root, task())
        self.assertIsNone(selected)
        self.assertEqual(result[0]["status"], "input_preparation_refused_before_owner_request")
        self.assertFalse(result[0]["native_code_completion_claimed"])
        for status in ("completed", "unknown"):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "outcome is missing"):
                submissions._native_outputs(evidence.root, ["selection"], objects,
                    {}, SimpleNamespace(), {"status": status}, self.root, task())

    def test_actual_output_or_owner_request_prevents_pre_launch_failure_assumption(self):
        evidence = Evidence(self.root / "cell")
        directory = evidence.root / "loaded.1"; directory.mkdir(mode=0o700)
        (directory / "stdout").write_bytes(b"partial execution output")
        reader = self.reader(); objects = submissions.Objects(evidence.root, reader)
        with self.assertRaises(ValueError):
            submissions._native_outputs(evidence.root, ["loaded.1"], objects,
                {}, SimpleNamespace(), {"status": "failed"}, self.root, task())
        (directory / "stdout").write_bytes(b"")
        (directory / "owner.json.request.json").write_bytes(b"{}")
        objects = submissions.Objects(evidence.root, self.reader())
        with self.assertRaisesRegex(ValueError, "owner receipt is absent"):
            submissions._native_outputs(evidence.root, ["loaded.1"], objects,
                {}, SimpleNamespace(), {"status": "failed"}, self.root, task())


if __name__ == "__main__":
    unittest.main()
