"""Request identity consistency; these controls never execute a candidate.

Default journal bytes remain unchanged. Explicit execution selection binds the
current backend while preserving the tool/key owner and historical records.
Native controls use only the actual HIA journal prepare/lookup protocol; they
are not a configuration-switch execution experiment or an authorization proof.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_compiler_producer import (
    SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION,
)


def _independent_wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def _service(*, backend="a" * 64, delivery=None, execution=None, hosted=False, borrowed=None):
    service = object.__new__(HIAAgentService)
    service.scalar_call_execution = None
    service.borrowed_execution = borrowed
    service.producer = (None if delivery is None and execution is None else
                        SimpleNamespace(delivery_profile=delivery, execution_profile=execution))
    service.hosted_scalar = SimpleNamespace(proof_profile=None) if hosted else None
    service.typed_workspace = None
    service.complete_pipeline_source = None
    service.identities = {"backend_sha256": backend, "worker_sha256": "c" * 64,
                          "catalog_sha256": "d" * 64}
    return service


class ExecutionRequestBindingSourceTests(unittest.TestCase):
    def test_default_and_delivery_only_keep_original_two_field_wire(self):
        arguments = {"request_key": "retained", "nested": [1, "雪"]}
        original = {"tool": "hia_describe", "arguments": arguments}
        for service in (_service(), _service(delivery=SELFHOST_SCALAR_SHARED_DELIVERY)):
            with self.subTest(delivery=getattr(service.producer, "delivery_profile", None)):
                binding = service._journal_request_binding("hia_describe", arguments)
                self.assertEqual(binding, original)
                self.assertEqual(wire(binding), _independent_wire(original))

    def test_explicit_execution_changes_digest_but_not_tool_key_owner(self):
        arguments = {"request_key": "same-owner", "value": 7}
        values = []
        for backend in ("a" * 64, "b" * 64):
            service = _service(backend=backend, delivery=SELFHOST_SCALAR_SHARED_DELIVERY,
                               execution=SELFHOST_SCALAR_SHARED_EXECUTION)
            binding = service._journal_request_binding("hia_evaluate", arguments)
            self.assertEqual(binding, {"tool": "hia_evaluate", "arguments": arguments,
                                       "selfhost_execution_backend": backend})
            values.append(sha256(_independent_wire(binding)).hexdigest())
            self.assertEqual(arguments["request_key"], "same-owner")
        self.assertNotEqual(*values)
        self.assertEqual(sha256(_independent_wire({"tool": "hia_evaluate", "key": "same-owner"})).hexdigest(),
                         sha256(b'{"key":"same-owner","tool":"hia_evaluate"}').hexdigest())

    def test_borrowed_execution_binds_selected_backend_and_keeps_key(self):
        from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES

        arguments = {"request_key": "borrowed"}
        original = deepcopy(arguments)
        for profile in BORROWED_PROFILES:
            with self.subTest(profile=profile):
                digests = []
                for backend in ("a" * 64, "b" * 64):
                    service = _service(backend=backend, borrowed=profile)
                    binding = service._journal_request_binding("hia_emit", arguments)
                    expected = {"tool": "hia_emit", "arguments": original,
                                "borrowed_word_execution_backend": backend}
                    self.assertEqual(wire(binding), _independent_wire(expected))
                    digests.append(sha256(wire(binding)).hexdigest())
                    self.assertEqual(arguments, original)
                self.assertNotEqual(*digests)

    def test_existing_hosted_binding_is_preserved(self):
        arguments = {"request_key": "hosted", "nested": []}
        service = _service(hosted=True)
        self.assertEqual(service._journal_request_binding("hia_verify", arguments),
                         {"tool": "hia_verify", "arguments": arguments,
                          "hosted_scalar_backend": "a" * 64})

    def test_binding_does_not_mutate_caller_arguments(self):
        arguments = {"request_key": "unchanged", "nested": {"values": [1, 2]}}
        original = deepcopy(arguments)
        for service in (_service(), _service(hosted=True),
                        _service(delivery=SELFHOST_SCALAR_SHARED_DELIVERY,
                                 execution=SELFHOST_SCALAR_SHARED_EXECUTION)):
            binding = service._journal_request_binding("hia_emit", arguments)
            self.assertEqual(arguments, original)
            self.assertEqual(binding["arguments"], original)
            self.assertNotIn("selfhost_execution_backend", arguments)
            self.assertNotIn("hosted_scalar_backend", arguments)

    def test_retained_replay_identity_check_is_selected_only(self):
        for service in (_service(), _service(delivery=SELFHOST_SCALAR_SHARED_DELIVERY)):
            with patch("hepta.hia_agent_service.installation_manifest") as current:
                service._check_journal_replay_identity()
                current.assert_not_called()
        for service in (_service(hosted=True),
                        _service(delivery=SELFHOST_SCALAR_SHARED_DELIVERY,
                                 execution=SELFHOST_SCALAR_SHARED_EXECUTION)):
            with patch("hepta.hia_agent_service.installation_manifest",
                       return_value=dict(service.identities)) as current:
                service._check_journal_replay_identity()
                current.assert_called_once_with()
            with patch("hepta.hia_agent_service.installation_manifest", return_value={}), \
                    self.assertRaises(AgentRejected) as rejected:
                service._check_journal_replay_identity()
            self.assertEqual(rejected.exception.code, "E_HIA_IMPLEMENTATION_STALE")


class ExecutionRequestBindingNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse only the original explicit matching-cold/development fixture,
        # not its test methods; never silently compile or select another owner.
        from tests import test_hia_agent_journal_native as fixture
        fixture.JournalNativeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_discovery_observation_has_a_distinct_native_owner(self):
        from hepta.hia_agent_journal_native import LOOKUP, REFUSE
        retained = None
        for section in ("manifest", "backend"):
            binding = {"tool": "hia_describe", "arguments": {
                "section": section, "observation_key": "current-installation"}}
            session = self.image.session()
            self.assertEqual(session.prepare(_independent_wire(binding)).action, LOOKUP)
            expected = sha256(b'{"observation_key":"current-installation","tool":"hia_describe"}').hexdigest()
            self.assertEqual(session.key, expected)
            self.assertEqual(session.request_digest, sha256(_independent_wire(binding)).hexdigest())
            if retained is None:
                retained = session.request_digest
            else:
                self.assertNotEqual(session.request_digest, retained)
                step = session.lookup({"digest": retained, "state": "completed"})
                self.assertEqual(step.action, REFUSE)
                with self.assertRaises(AgentRejected) as rejected:
                    session.raise_refusal()
                self.assertEqual(rejected.exception.code, "E_HIA_REQUEST_CONFLICT")
        other = self.image.session()
        binding["arguments"]["observation_key"] = "another-observation"
        self.assertEqual(other.prepare(_independent_wire(binding)).action, LOOKUP)
        self.assertNotEqual(other.key, expected)

    def test_original_two_field_identity_is_unchanged(self):
        from hepta.hia_agent_journal_native import LOOKUP
        value = {"tool": "hia_evaluate", "arguments": {"request_key": "owner", "value": 1}}
        session = self.image.session()
        self.assertEqual(session.prepare(_independent_wire(value)).action, LOOKUP)
        expected = sha256(_independent_wire(value)).hexdigest()
        self.assertEqual(session.request_digest, expected)
        self.assertEqual(session.request_id, "r-" + expected)
        self.assertEqual(session.key, sha256(b'{"key":"owner","tool":"hia_evaluate"}').hexdigest())

    def test_explicit_backend_digest_matches_hosted_helper_and_keeps_owner(self):
        from hepta.hia_agent_journal_native import LOOKUP
        arguments = {"request_key": "owner", "nested": ["雪", 7]}
        observed = []
        for backend in ("a" * 64, "b" * 64):
            service = _service(backend=backend, delivery=SELFHOST_SCALAR_SHARED_DELIVERY,
                               execution=SELFHOST_SCALAR_SHARED_EXECUTION)
            binding = service._journal_request_binding("hia_evaluate", arguments)
            # Unsorted JSON exercises the HIA canonical serializer independently.
            raw = json.dumps(binding, ensure_ascii=False, separators=(",", ":")).encode()
            session = self.image.session()
            self.assertEqual(session.prepare(raw).action, LOOKUP)
            self.assertEqual(session.request_digest, sha256(_independent_wire(binding)).hexdigest())
            observed.append((session.request_digest, session.key))
        self.assertNotEqual(observed[0][0], observed[1][0])
        self.assertEqual(observed[0][1], observed[1][1])
        self.assertEqual(observed[0][1], sha256(b'{"key":"owner","tool":"hia_evaluate"}').hexdigest())

    def test_lookup_refuses_mismatched_or_unknown_records_without_effects(self):
        from hepta.hia_agent_journal_native import LOOKUP, CACHE, REFUSE
        value = _service(delivery=SELFHOST_SCALAR_SHARED_DELIVERY,
                         execution=SELFHOST_SCALAR_SHARED_EXECUTION)._journal_request_binding(
                             "hia_evaluate", {"request_key": "owner"})
        for state, match, action, error in (
                ("completed", False, REFUSE, "E_HIA_REQUEST_CONFLICT"),
                ("running", True, REFUSE, "E_HIA_REQUEST_UNKNOWN"),
                ("completed", True, CACHE, None)):
            session = self.image.session()
            self.assertEqual(session.prepare(_independent_wire(value)).action, LOOKUP)
            row = {"digest": session.request_digest if match else "0" * 64, "state": state}
            original = dict(row)
            self.assertEqual(session.lookup(row).action, action)
            self.assertEqual(row, original)
            if error is not None:
                with self.assertRaises(AgentRejected) as rejected:
                    session.raise_refusal()
                self.assertEqual(rejected.exception.code, error)

    def test_internal_backend_field_requires_exact_canonical_digest_and_shape(self):
        base = {"tool": "hia_evaluate", "arguments": {"request_key": "owner"}}
        invalid = [dict(base, selfhost_execution_backend=value) for value in
                   (None, 0, True, [], "", "a" * 63, "a" * 65, "A" * 64,
                    "g" * 64, "0" * 63 + " ", "雪" * 64)]
        invalid += [dict(base, unexpected="a" * 64),
                    dict(base, selfhost_execution_backend="a" * 64, unexpected=0),
                    {"tool": "hia_evaluate", "selfhost_execution_backend": "a" * 64}]
        for value in invalid:
            with self.subTest(value=value):
                session = self.image.session()
                with self.assertRaisesRegex(RuntimeError, "protocol phase"):
                    session.prepare(_independent_wire(value))
                self.assertIsNone(session.request_id)
                self.assertIsNone(session.key)
