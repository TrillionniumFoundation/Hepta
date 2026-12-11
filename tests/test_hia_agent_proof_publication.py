"""Publication custody for actual independently proved selfhost shared bytes.

The compiler/journal fixture is development-only unless built under a matching
cold report. Faults affect the hosted transaction/acknowledgement boundary; no
mocked SMT result or synthetic machine image establishes a proof.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from hepta import hia_agent_service as service_module
from hepta.hia_agent_journal_native import JournalSession, SCHEMA, SELECTOR, SOURCE, NONE, COST_WRITE
from hepta.hia_agent_store import AgentRejected, digest, wire
from tests import test_hia_agent_selfhost_shared as shared


class ProofPublicationNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shared.AgentSelfhostSharedTests.setUpClass.__func__(cls)
        if cls.fixture.cold_report is not None:
            from tools.build_hia_json_preflight import build
            cls.journal_manifest = build(cls.fixture.folder / "proof-journal",
                cls.fixture.compiler, cls.fixture.cold_report, candidate="agent-journal")
        else:
            from tools.qualify_hia_selfhost import compile_stage
            image, _ = compile_stage(cls.fixture.folder, "proof-journal-development",
                cls.fixture.compiler, SOURCE.read_bytes())
            cls.journal_manifest = cls.fixture.folder / "proof-journal-development.json"
            cls.journal_manifest.write_bytes(wire({"schema": SCHEMA,
                "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
                "image_path": image.name, "image_sha256": sha256(image.read_bytes()).hexdigest(),
                "compiler_sha256": sha256(cls.fixture.compiler.read_bytes()).hexdigest()}))

    setUp = shared.AgentSelfhostSharedTests.setUp
    prepare = shared.AgentSelfhostSharedTests.prepare
    proof_arguments = shared.AgentSelfhostSharedTests.proof_arguments

    def selected(self, native):
        stack = ExitStack()
        stack.enter_context(patch.dict(os.environ))
        os.environ.pop(SELECTOR, None)
        if native:
            os.environ[SELECTOR] = str(self.journal_manifest)
            stack.enter_context(patch.object(self.service, "_reference_call",
                side_effect=AssertionError("retained journal owner entered")))
        return stack

    def inputs(self):
        candidate, receipt = self.prepare()
        emitted = self.session.emit(candidate, receipts=[receipt])
        return candidate, emitted

    def publication_rows(self):
        return [tuple(row) for row in self.service.store.db.execute(
            "SELECT * FROM selfhost_proof_bindings ORDER BY verification_id")]

    def request_row(self, arguments):
        key = digest({"tool": "hia_verify", "key": arguments["request_key"]})
        return self.service.store.db.execute("SELECT * FROM requests WHERE key=?", (key,)).fetchone()

    def costs(self, arguments):
        identity = "r-" + digest({"tool": "hia_verify", "arguments": arguments})
        return list(self.service.store.db.execute("SELECT * FROM costs WHERE request_id=?", (identity,)))

    def test_actual_proof_retains_exact_origin_entry_and_success_witness(self):
        candidate, emitted = self.inputs()
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args = self.proof_arguments(candidate, emitted)
                response = self.client.call("hia_verify", args)
                ref = response["result"]["verification_receipt"]
                binding_ref, binding = self.service._retained_selfhost_proof_binding(
                    ref, self.session.context, candidate)
                material, witness = binding["material"], binding["publication"]
                image = material["image_binding"]
                self.assertEqual(material["expected_symbol_file_offsets"],
                    {image["entry_symbol"]: image["linked_text_file_offset"] + image["entry_offset"]})
                self.assertEqual(material["origin_context"]["reference"], self.session.context)
                self.assertEqual(material["artifact_binding"]["native_artifact"], emitted["native_artifact"])
                self.assertEqual(len(material["proof_evidence"]["queries"]), 5)
                self.assertFalse(material["execution_authority_granted"])
                self.assertFalse(material["live_execution_bytes_observed"])
                self.assertFalse(material["global_safety_proved"])
                self.assertEqual(witness["request_id"], response["request_id"])
                self.assertEqual(witness["response_sha256"], sha256(wire(response)).hexdigest())
                self.assertEqual(self.request_row(args)["response"].encode(), wire(response))
                self.assertEqual(len(self.costs(args)), 1)
                before = self.publication_rows()
                with patch("hepta.hia_safe_core.validate_selfhost_scalar_artifact",
                           side_effect=AssertionError("replay must not run the solver")):
                    self.assertEqual(self.client.call("hia_verify", args), response)
                self.assertEqual(self.publication_rows(), before)
                self.assertEqual(self.service.store.get(binding_ref, kind="selfhost-proof-binding")[0],
                                 wire(binding))
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 0)
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM leases").fetchone()[0], 0)

    def test_old_success_without_association_replays_without_backfill(self):
        candidate, emitted = self.inputs()
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args = self.proof_arguments(candidate, emitted)
                response = self.client.call("hia_verify", args)
                ref = response["result"]["verification_receipt"]
                self.service.store.db.execute("DELETE FROM selfhost_proof_bindings WHERE verification_id=?",
                                              (ref["id"],))
                before = self.publication_rows()
                files_before = sorted(p.name for p in self.service.store.artifacts.iterdir())
                costs_before = len(self.costs(args))
                with patch.object(self.service, "_retain_proof_publication",
                                  side_effect=AssertionError("replay must not register")):
                    self.assertEqual(self.client.call("hia_verify", args), response)
                self.assertEqual(self.publication_rows(), before)
                self.assertEqual(sorted(p.name for p in self.service.store.artifacts.iterdir()), files_before)
                self.assertEqual(len(self.costs(args)), costs_before)
                with self.assertRaises(AgentRejected) as caught:
                    self.service._retained_selfhost_proof_binding(ref, self.session.context, candidate)
                self.assertEqual(caught.exception.code, "E_HIA_PROOF_BINDING")

    def test_context_and_request_aliases_cannot_change_frozen_publication(self):
        candidate, emitted = self.inputs()
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args = deepcopy(self.proof_arguments(candidate, emitted))
                original = deepcopy(args)
                retain = self.service._retain_proof_publication
                def changed(prepared, response):
                    self.assertIs(type(prepared), bytes)
                    args["context"]["sha256"] = "0" * 64
                    args["request_key"] = "mutated-after-admission"
                    return retain(prepared, response)
                with patch.object(self.service, "_retain_proof_publication", side_effect=changed):
                    response = self.client.call("hia_verify", args)
                ref = response["result"]["verification_receipt"]
                _, binding = self.service._retained_selfhost_proof_binding(ref, original["context"], candidate)
                self.assertEqual(binding["material"]["origin_context"]["reference"], original["context"])
                self.assertEqual(binding["publication"]["request_key"], original["request_key"])
                self.assertEqual(self.client.call("hia_verify", original), response)

    def test_association_file_retention_is_charged_before_terminal_finish(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args = self.proof_arguments(candidate, emitted)
                expired, retained, finishes = [False], [], []
                put = self.service.store.json
                def delayed(value, kind, *rest, **kwargs):
                    ref = put(value, kind, *rest, **kwargs)
                    if kind == "selfhost-proof-binding":
                        retained.append(ref)
                        expired[0] = True
                    return ref
                def finish(session, response):
                    finishes.append(response["status"] if response is not None else None)
                    return original_finish(session, response)
                with (patch.object(self.service.store, "json", side_effect=delayed),
                      patch.object(self.service, "_remaining_ms", side_effect=lambda _: 0 if expired[0] else 60000),
                      patch.object(JournalSession, "finish", finish)):
                    response = self.client.call("hia_verify", args, expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
                self.assertEqual(len(retained), 1)
                self.assertEqual(finishes, ["rejected"] if native else [])
                self.assertEqual(self.publication_rows(), [])
                with self.assertRaises(AgentRejected):
                    self.service.store.get(retained[0], kind="selfhost-proof-binding")
                self.assertEqual(len(self.costs(args)), 1)
                self.assertEqual(self.client.call("hia_verify", args, expected_status="rejected"), response)

    def test_output_schema_failure_never_stages_an_association(self):
        candidate, emitted = self.inputs()
        original = service_module.validate
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args = self.proof_arguments(candidate, emitted)
                def refuse(value, schema, label="arguments"):
                    original(value, schema, label)
                    if label == "result":
                        raise AgentRejected("E_HIA_PROOF_SCOPE", "injected output validation rejection")
                with (patch.object(service_module, "validate", side_effect=refuse),
                      patch.object(self.service, "_retain_proof_publication",
                                   side_effect=AssertionError("invalid output registered"))):
                    response = self.client.call("hia_verify", args, expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_PROOF_SCOPE")
                self.assertEqual(self.publication_rows(), [])

    def test_fresh_receipt_deduplication_preserves_the_original_publisher(self):
        candidate, emitted = self.inputs()
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                first_args = self.proof_arguments(candidate, emitted)
                first = self.client.call("hia_verify", first_args)
                ref = first["result"]["verification_receipt"]
                before = self.publication_rows()
                new_args = self.proof_arguments(candidate, emitted)
                # Deterministic receipt-deduplication control using the actual
                # retained proof. Full consumer/binder checks still run; this
                # does not claim a second SMT invocation.
                with patch.object(self.service, "_hia_verify", return_value=deepcopy(first["result"])):
                    second = self.client.call("hia_verify", new_args)
                self.assertNotEqual(second["request_id"], first["request_id"])
                self.assertEqual(self.publication_rows(), before)
                self.assertEqual(self.request_row(new_args)["response"].encode(), wire(second))
                self.assertEqual(len(self.costs(first_args)), 1)
                self.assertEqual(len(self.costs(new_args)), 1)
                _, binding = self.service._retained_selfhost_proof_binding(ref, self.session.context, candidate)
                self.assertEqual(binding["publication"]["request_id"], first["request_id"])
                self.assertEqual(self.client.call("hia_verify", new_args), second)

    def test_sql_and_commit_faults_preserve_atomic_witness_and_single_finish(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        class FaultDB:
            def __init__(self, actual, fault):
                self.actual, self.fault, self.armed = actual, fault, False
            def __getattr__(self, name):
                return getattr(self.actual, name)
            def execute(self, sql, *rest):
                if sql.startswith("INSERT INTO selfhost_proof_bindings"):
                    self.armed = True
                if self.armed and (
                    self.fault == "cost" and sql.startswith("INSERT INTO costs")
                    or self.fault == "terminal" and sql.startswith("UPDATE requests SET state='completed'")
                    or self.fault in {"commit-before", "commit-after"} and sql == "COMMIT"):
                    self.armed = False
                    if self.fault == "commit-after":
                        self.actual.execute("COMMIT")
                    raise sqlite3.OperationalError("injected publication acknowledgement failure")
                return self.actual.execute(sql, *rest)
        for native in (False, True):
            for fault in ("cost", "terminal", "commit-before", "commit-after"):
                with self.subTest(native=native, fault=fault), self.selected(native):
                    args = self.proof_arguments(candidate, emitted)
                    before = self.publication_rows()
                    actual, finishes = self.service.store.db, []
                    def finish(session, response):
                        finishes.append(response["status"])
                        return original_finish(session, response)
                    self.service.store.db = FaultDB(actual, fault)
                    try:
                        with patch.object(JournalSession, "finish", finish), self.assertRaises(sqlite3.OperationalError):
                            self.service.call("hia_verify", args)
                    finally:
                        self.service.store.db = actual
                    self.assertEqual(finishes, ["completed"] if native else [])
                    self.assertFalse(actual.in_transaction)
                    request = self.request_row(args)
                    if fault == "commit-after":
                        self.assertEqual(request["state"], "completed")
                        self.assertEqual(len(self.costs(args)), 1)
                        response = json.loads(request["response"])
                        replay_payloads = []
                        def replay_finish(session, value):
                            replay_payloads.append(value)
                            return original_finish(session, value)
                        with patch.object(JournalSession, "finish", replay_finish):
                            self.assertEqual(self.client.call("hia_verify", args), response)
                        # A new native replay session finishes its observation
                        # with None, never a second success/publication payload.
                        self.assertEqual(replay_payloads, [None] if native else [])
                        self.assertEqual(len(self.costs(args)), 1)
                        self.service._retained_selfhost_proof_binding(
                            response["result"]["verification_receipt"], self.session.context, candidate)
                        self.assertEqual(len(self.publication_rows()), len(before) + 1)
                    else:
                        self.assertEqual((request["state"], request["response"]), ("running", None))
                        self.assertEqual(self.costs(args), [])
                        self.assertEqual(self.publication_rows(), before)
                        retry = self.client.call("hia_verify", args, expected_status="rejected")
                        self.assertEqual(retry["error"]["code"], "E_HIA_REQUEST_UNKNOWN")

    def test_native_finish_domain_fault_never_finishes_again(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        for after in (False, True):
            with self.subTest(after=after), self.selected(True):
                args = self.proof_arguments(candidate, emitted)
                calls = []
                def broken(session, response):
                    calls.append(response["status"])
                    if after:
                        original_finish(session, response)
                    raise sqlite3.OperationalError("injected native finish failure")
                with patch.object(JournalSession, "finish", broken), self.assertRaises(sqlite3.OperationalError):
                    self.service.call("hia_verify", args)
                self.assertEqual(calls, ["completed"])
                self.assertEqual(self.publication_rows(), [])
                self.assertEqual(self.costs(args), [])
                self.assertEqual(self.request_row(args)["state"], "running")
                retry = self.client.call("hia_verify", args, expected_status="rejected")
                self.assertEqual(retry["error"]["code"], "E_HIA_REQUEST_UNKNOWN")

    def test_interrupted_output_validation_and_preparation_leave_running_intent(self):
        candidate, emitted = self.inputs()
        original_validate = service_module.validate
        original_prepare = self.service._prepare_proof_publication
        for native in (False, True):
            for phase in ("output", "prepare-before", "prepare-after"):
                with self.subTest(native=native, phase=phase), self.selected(native):
                    args = self.proof_arguments(candidate, emitted)
                    def validate(value, schema, label="arguments"):
                        original_validate(value, schema, label)
                        if phase == "output" and label == "result":
                            raise KeyboardInterrupt("injected output interval interruption")
                    def prepare(arguments, response):
                        if phase == "prepare-after":
                            original_prepare(arguments, response)
                        raise KeyboardInterrupt("injected preparation interruption")
                    with (patch.object(service_module, "validate", side_effect=validate),
                          patch.object(self.service, "_prepare_proof_publication", side_effect=prepare),
                          self.assertRaises(KeyboardInterrupt)):
                        self.service.call("hia_verify", args)
                    self.assertFalse(self.service.store.db.in_transaction)
                    self.assertEqual(self.publication_rows(), [])
                    self.assertEqual(self.costs(args), [])
                    self.assertEqual(self.request_row(args)["state"], "running")

    def test_begin_acknowledgement_failure_rolls_back_only_its_own_transaction(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        class BeginFault:
            def __init__(self, actual):
                self.actual, self.begins = actual, 0
            def __getattr__(self, name):
                return getattr(self.actual, name)
            def execute(self, sql, *rest):
                if sql == "BEGIN IMMEDIATE":
                    self.begins += 1
                    if self.begins == 2:
                        self.actual.execute(sql)
                        raise sqlite3.OperationalError("injected BEGIN acknowledgement failure")
                return self.actual.execute(sql, *rest)
        for native in (False, True):
            with self.subTest(native=native), self.selected(native):
                args, finishes = self.proof_arguments(candidate, emitted), []
                actual = self.service.store.db
                def finish(session, response):
                    finishes.append(response["status"])
                    return original_finish(session, response)
                self.service.store.db = BeginFault(actual)
                try:
                    with patch.object(JournalSession, "finish", finish):
                        response = self.client.call("hia_verify", args, expected_status="rejected")
                finally:
                    self.service.store.db = actual
                self.assertFalse(actual.in_transaction)
                self.assertEqual(self.publication_rows(), [])
                self.assertEqual(finishes, ["rejected"] if native else [])
                self.assertEqual(len(self.costs(args)), 1)
                self.assertEqual(self.request_row(args)["response"].encode(), wire(response))
        with self.service.store.transaction():
            with self.assertRaisesRegex(RuntimeError, "existing transaction"):
                with self.service.store.proof_publication_transaction():
                    self.fail("nested publication was admitted")
            self.assertTrue(self.service.store.db.in_transaction)

    def test_invalid_native_terminal_instructions_never_publish_or_finish_again(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        for change in ({"action": NONE}, {"flags": COST_WRITE},
                       {"status": "rejected"}, {"response": b"{}"}):
            with self.subTest(change=change), self.selected(True):
                args, calls = self.proof_arguments(candidate, emitted), []
                def wrong(session, response):
                    calls.append(response["status"])
                    # Observe the real transition before injecting a malformed
                    # bridge instruction; no replacement machine code runs.
                    return replace(original_finish(session, response), **change)
                with patch.object(JournalSession, "finish", wrong), self.assertRaises(RuntimeError):
                    self.service.call("hia_verify", args)
                self.assertEqual(calls, ["completed"])
                self.assertFalse(self.service.store.db.in_transaction)
                self.assertEqual(self.publication_rows(), [])
                self.assertEqual(self.costs(args), [])
                self.assertEqual(self.request_row(args)["state"], "running")

    def test_association_lookup_rejects_changed_scope_types_and_original_witness(self):
        candidate, emitted = self.inputs()
        args = self.proof_arguments(candidate, emitted)
        response = self.client.call("hia_verify", args)
        ref = response["result"]["verification_receipt"]
        original_ref, original = self.service._retained_selfhost_proof_binding(
            ref, self.session.context, candidate)
        entry = next(iter(original["material"]["expected_symbol_file_offsets"]))
        mutations = [
            lambda value: value["material"]["expected_symbol_file_offsets"].update({entry: 4096}),
            lambda value: value["material"].update(execution_authority_granted=0),
            lambda value: value["material"]["origin_context"].update(created_ns="0"),
            lambda value: value["material"]["proof_evidence"]["queries"].pop(),
            lambda value: value["publication"].update(request_key="different-request"),
            lambda value: value["publication"].update(response_sha256="0" * 64),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index):
                changed = deepcopy(original)
                mutate(changed)
                substituted = self.service.store.json(changed, "selfhost-proof-binding",
                                                       {"verification_receipt": ref})
                self.service.store.db.execute("UPDATE selfhost_proof_bindings SET binding=? WHERE verification_id=?",
                                              (wire(substituted).decode(), ref["id"]))
                try:
                    with self.assertRaises(AgentRejected) as caught:
                        self.service._retained_selfhost_proof_binding(ref, self.session.context, candidate)
                    self.assertEqual(caught.exception.code, "E_HIA_PROOF_BINDING")
                finally:
                    self.service.store.db.execute("UPDATE selfhost_proof_bindings SET binding=? WHERE verification_id=?",
                                                  (wire(original_ref).decode(), ref["id"]))

    def test_rollback_acknowledgement_failure_cannot_publish_a_rejection(self):
        candidate, emitted = self.inputs()
        original_finish = JournalSession.finish
        class RollbackFault:
            def __init__(self, actual, after):
                self.actual, self.after = actual, after
            def __getattr__(self, name):
                return getattr(self.actual, name)
            def execute(self, sql, *rest):
                if sql == "ROLLBACK":
                    if self.after:
                        self.actual.execute(sql)
                    raise sqlite3.OperationalError("injected rollback acknowledgement failure")
                return self.actual.execute(sql, *rest)
        for native in (False, True):
            for after in (False, True):
                with self.subTest(native=native, rollback_applied=after), self.selected(native):
                    args, expired, finishes = self.proof_arguments(candidate, emitted), [False], []
                    actual, retain = self.service.store.db, self.service.store.json
                    def delayed(value, kind, *rest, **kwargs):
                        result = retain(value, kind, *rest, **kwargs)
                        if kind == "selfhost-proof-binding":
                            expired[0] = True
                        return result
                    def finish(session, response):
                        finishes.append(response)
                        return original_finish(session, response)
                    self.service.store.db = RollbackFault(actual, after)
                    try:
                        with (patch.object(self.service.store, "json", side_effect=delayed),
                              patch.object(self.service, "_remaining_ms", side_effect=lambda _: 0 if expired[0] else 60000),
                              patch.object(JournalSession, "finish", finish),
                              self.assertRaisesRegex(RuntimeError, "rollback is unconfirmed")):
                            self.service.call("hia_verify", args)
                        self.assertEqual(actual.in_transaction, not after)
                        self.assertEqual(finishes, [])
                        # Independent connection sees only the durable intent,
                        # even if cleanup left this connection's transaction open.
                        with sqlite3.connect(self.service.store.database) as observer:
                            key = digest({"tool": "hia_verify", "key": args["request_key"]})
                            request = observer.execute("SELECT state,response FROM requests WHERE key=?", (key,)).fetchone()
                            self.assertEqual(request, ("running", None))
                            self.assertEqual(observer.execute("SELECT COUNT(*) FROM selfhost_proof_bindings").fetchone()[0], 0)
                    finally:
                        self.service.store.db = actual
                        if actual.in_transaction:
                            # Test cleanup cannot qualify the failed production
                            # acknowledgement or publish a terminal response.
                            actual.execute("ROLLBACK")
                    self.assertEqual(self.costs(args), [])


if __name__ == "__main__":
    unittest.main()
