"""Source routing controls and independent SMT controls for the explicit v8 leaf API."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as native_helpers
from hepta import hia_translation_validation as legacy
from hepta import hia_v8_leaf_translation as leaf
from hepta.hia_program import HIAProgramRejected, MAX_BYTES, VerifiedProgram, verify_program
from hepta.hia_scalar_proof_contract import begin_scalar_proof, finish_scalar_proof


def _param(name, typ):
    return {"name": name, "type": typ}


def _op(name, args, output, typ, **attrs):
    return {"op": name, "args": list(args), "out": [_param(output, typ)], "attrs": attrs}


def _const(name, typ, value):
    return _op("const", [], name, typ, value=value)


def _function(name="calculate", typ="u8", *, params=None, returns=None, effects=None,
              ops=None, term=None):
    params = [_param("a", typ), _param("z", typ)] if params is None else deepcopy(params)
    return {"name": name, "params": params,
            "returns": [typ] if returns is None else list(returns),
            "effects": ["trap"] if effects is None else list(effects), "entry": "entry",
            "blocks": [{"id": "entry", "params": deepcopy(params),
                        "ops": [] if ops is None else deepcopy(ops),
                        "term": {"op": "ret", "values": ["a"]} if term is None else deepcopy(term)}]}


def _module(*functions, exports=None):
    value = {"schema": leaf.SOURCE_SCHEMA, "module": "v8_leaf_fixture",
             "functions": list(functions) if functions else [_function()]}
    if exports is not None:
        value["exports"] = list(exports)
    return value


def _raw(document, *, pretty=False):
    return json.dumps(document, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      indent=2 if pretty else None,
                      separators=None if pretty else (",", ":")).encode("utf-8")


def _f96():
    # Exact operation/type/effect sequence of selfhost.hepta f96 at 9e6ffec.
    ops = [_const("v1", "u64", 1), _op("compare.ge", ["v0", "v1"], "v2", "bool"),
           _const("v3", "u64", 4), _op("compare.le", ["v0", "v3"], "v4", "bool"),
           _op("bool.and", ["v2", "v4"], "v5", "bool"), _const("v6", "u64", 10),
           _op("compare.ge", ["v0", "v6"], "v7", "bool"), _const("v8", "u64", 15),
           _op("compare.le", ["v0", "v8"], "v9", "bool"),
           _op("bool.and", ["v7", "v9"], "v10", "bool"),
           _op("bool.or", ["v5", "v10"], "v11", "bool"),
           _const("v12", "u64", 0), _op("select", ["v11", "v1", "v12"], "v13", "u64")]
    return _function("f96", "u64", params=[_param("v0", "u64")],
                     effects=["read", "write", "trap"], ops=ops,
                     term={"op": "ret", "values": ["v13"]})


def _f98():
    ops = [_op("call", ["v0"], "v1", "u64", function="f96"), _const("v2", "u64", 1),
           _op("compare.eq", ["v1", "v2"], "v3", "bool"), _const("v4", "u64", 5),
           _op("compare.eq", ["v0", "v4"], "v5", "bool"),
           _op("bool.or", ["v3", "v5"], "v6", "bool"), _const("v7", "u64", 16),
           _op("compare.eq", ["v0", "v7"], "v8", "bool"),
           _op("bool.or", ["v6", "v8"], "v9", "bool"), _const("v10", "u64", 0),
           _op("select", ["v9", "v2", "v10"], "v11", "u64")]
    return _function("f98", "u64", params=[_param("v0", "u64")],
                     effects=["read", "write", "trap"], ops=ops,
                     term={"op": "ret", "values": ["v11"]})


def _synthetic_terminal(before, after, *, function, timeout_ms, status="proved"):
    """Inert terminal fixture for negative adapter guards; never SMT evidence."""
    left, right = verify_program(before), verify_program(after)
    result = legacy._receipt(function, timeout_ms)
    result.update(status=status, reason="synthetic_negative_control",
                  before_sha256=left.sha256, after_sha256=right.sha256,
                  before_input_sha256=left.input_sha256, after_input_sha256=right.input_sha256)
    result["structural_verification"] = {"before": True, "after": True}
    result["solver"].update(result="unsat" if status == "proved" else "sat",
                            identity={"binding_sha256": "0" * 64, "library_sha256": "1" * 64})
    result["claims"].update(canonical_core_reverified=True,
                            all_input_behavior_equivalence_proved=status == "proved",
                            first_trap_code_preserved=status == "proved")
    return finish_scalar_proof(result, begin_scalar_proof("validate_translation"))


class V8LeafSourceTests(unittest.TestCase):
    def rejected_without_query(self, before, after=None, *, reason, function="calculate"):
        raw_after = before if after is None else after
        with patch.object(legacy, "validate_translation",
                          side_effect=AssertionError("profile refusal reached old proof")) as proof:
            result = leaf.validate_v8_leaf_translation(
                before, raw_after, function=function, timeout_ms=2000)
        proof.assert_not_called()
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(result["reason"], reason, result)
        self.assertFalse(result["claims"]["all_input_behavior_equivalence_proved"])
        self.assertFalse(result["execution_authority"])
        return result

    def test_native_manifest_presence_refuses_before_admission_or_source_read(self):
        raw = _raw(_module())
        keys = (
            "HEPTA_HIA_CORE_ADMISSION_MANIFEST",
            "HEPTA_HIA_INSTRUCTION_POLICY_MANIFEST",
            "HEPTA_HIA_FUNCTION_SHAPE_MANIFEST",
            "HEPTA_HIA_PROGRAM_SHAPE_MANIFEST",
            "HEPTA_HIA_JSON_PREFLIGHT_MANIFEST",
            "HEPTA_HIA_JSON_DECODE_MANIFEST",
            "HEPTA_HIA_JSON_CANONICAL_MANIFEST",
            "HEPTA_HIA_SHA256_MANIFEST",
            "HEPTA_HIA_SHA256_STREAM_MANIFEST",
            "HEPTA_HIA_FUTURE_HELPER_MANIFEST",
        )
        for key in keys:
            for value in ("", "/unopened-native-selection"):
                with self.subTest(key=key, value=value):
                    with patch.dict(os.environ, {key: value}):
                        with patch.object(leaf, "verify_program",
                                          side_effect=AssertionError("admission reached")) as admission:
                            with patch.object(leaf, "_source_identity",
                                              side_effect=AssertionError("source read reached")) as source:
                                with patch.object(native_helpers, "_read",
                                                  side_effect=AssertionError("owner custody read reached")) as custody:
                                    result = self.rejected_without_query(raw,
                                        reason="native_manifest_selection_outside_v8_leaf_profile")
                        self.assertEqual(os.environ[key], value)
                        admission.assert_not_called()
                        source.assert_not_called()
                        custody.assert_not_called()
                        self.assertIsNone(result["subject"]["before"])
                        self.assertIsNone(result["checker"]["source_identity"])

    def test_real_empty_worker_scope_is_refused_without_owner_loading(self):
        raw = _raw(_module())
        self.assertFalse(native_helpers.native_helpers_scope_active())
        with patch.object(native_helpers, "_read",
                          side_effect=AssertionError("empty scope read an owner")) as custody:
            with native_helpers.native_helpers_scope():
                self.assertTrue(native_helpers.native_helpers_scope_active())
                with patch.object(leaf, "verify_program",
                                  side_effect=AssertionError("scope reached admission")) as admission:
                    self.rejected_without_query(raw,
                        reason="native_helper_scope_outside_v8_leaf_profile")
                admission.assert_not_called()
        custody.assert_not_called()
        self.assertFalse(native_helpers.native_helpers_scope_active())

    def test_scope_presence_query_never_checks_bound_objects(self):
        class UnreadableBinding:
            def __getattribute__(self, name):
                raise AssertionError("pure scope query consulted a bound object: " + name)
        raw = _raw(_module())
        states = (
            "_SCOPE_OWNER", "_ACTIVE", "_SCHEDULER_BUILD",
            "_ARM64_OBJECT_BINDING", "_ARM64_OBJECT_BUILD",
            "_CORE_ARM64_BINDING", "_CORE_ARM64_BUILD",
        )
        for state in states:
            with self.subTest(state=state):
                with patch.object(native_helpers, state, UnreadableBinding()):
                    self.assertTrue(native_helpers.native_helpers_scope_active())
                    with patch.object(leaf, "verify_program",
                                      side_effect=AssertionError("scope reached admission")) as admission:
                        self.rejected_without_query(raw,
                            reason="native_helper_scope_outside_v8_leaf_profile")
                    admission.assert_not_called()
        with native_helpers._SCOPE_LOCK:
            self.assertTrue(native_helpers.native_helpers_scope_active())
            with patch.object(leaf, "verify_program",
                              side_effect=AssertionError("locked scope reached admission")) as admission:
                self.rejected_without_query(raw,
                    reason="native_helper_scope_outside_v8_leaf_profile")
            admission.assert_not_called()
        self.assertFalse(native_helpers.native_helpers_scope_active())

    def test_selection_after_legacy_return_refuses_before_subject_hash_or_replay(self):
        raw = _raw(_module())
        selector = "HEPTA_HIA_SHA256_MANIFEST"
        def select_after_terminal(*args, **kwargs):
            result = _synthetic_terminal(*args, **kwargs)
            os.environ[selector] = ""
            return result
        with patch.dict(os.environ, {}, clear=False):
            with patch.object(legacy, "validate_translation", side_effect=select_after_terminal):
                with patch.object(leaf, "_legacy_bound",
                                  side_effect=AssertionError("selected route reached subject hashing")) as binding:
                    with patch.object(legacy, "_execute_observation",
                                      side_effect=AssertionError("selected route reached replay")) as replay:
                        result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate")
            self.assertIn(selector, os.environ)
            self.assertEqual(os.environ[selector], "")
        binding.assert_not_called()
        replay.assert_not_called()
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "native_manifest_selection_outside_v8_leaf_profile")
        self.assertEqual(result["legacy_evidence"]["status"], "proved")
        self.assertFalse(result["claims"]["all_input_behavior_equivalence_proved"])

    def test_selection_during_final_source_observation_cannot_be_accepted(self):
        raw, identity = _raw(_module()), leaf._source_identity()
        selector, reads = "HEPTA_HIA_CORE_ADMISSION_MANIFEST", []
        def source_identity():
            reads.append(None)
            if len(reads) == 2:
                os.environ[selector] = ""
            return identity
        with patch.dict(os.environ, {}, clear=False):
            with patch.object(leaf, "_source_identity", side_effect=source_identity):
                with patch.object(legacy, "validate_translation", side_effect=_synthetic_terminal):
                    result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate")
            self.assertIn(selector, os.environ)
        self.assertEqual(len(reads), 2)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "native_manifest_selection_outside_v8_leaf_profile")
        self.assertTrue(result["checker"]["source_stable"])
        self.assertFalse(result["claims"]["all_input_behavior_equivalence_proved"])

    def test_explicit_raw_bytes_and_function_are_required(self):
        document, raw = _module(), _raw(_module())
        for submitted in (document, bytearray(raw), VerifiedProgram(raw), b"", b" " * (MAX_BYTES + 1)):
            with self.subTest(kind=type(submitted).__name__):
                self.rejected_without_query(submitted, raw,
                    reason="before_requires_bounded_primitive_bytes")
        self.rejected_without_query(raw, reason="explicit_function_required", function=None)

    def test_timeout_is_bounded_before_query(self):
        raw = _raw(_module())
        with patch.object(legacy, "validate_translation") as proof:
            for value in (True, 0, -1, leaf.MAX_TIMEOUT_MS + 1, "2000"):
                result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate", timeout_ms=value)
                self.assertEqual(result["reason"], "invalid_proof_timeout")
                self.assertEqual(result["status"], "unknown")
            proof.assert_not_called()

    def test_whole_original_is_verified_before_extracting_valid_leaf(self):
        invalid = _function("invalid_unselected",
                            term={"op": "ret", "values": ["undefined"]})
        result = self.rejected_without_query(
            _raw(_module(_function(), invalid, exports=["calculate"])),
            reason="invalid_before_program")
        self.assertEqual(result["validation_error"]["code"], "E_HIA_SSA")
        self.assertFalse(result["verification"]["originals"]["before"])

    def test_public_selection_and_full_signature_are_preserved(self):
        self.rejected_without_query(
            _raw(_module(_function(), _function("other"), exports=["other"])),
            reason="not_a_public_scalar_entrypoint")
        self.rejected_without_query(_raw(_module()), _raw(_module(_function(typ="u16"))),
                                    reason="signature_mismatch")

    def test_real_f96_effects_and_f98_call_remain_unknown(self):
        raw = _raw(_module(_f96(), _f98(), exports=["f96", "f98"]))
        verify_program(raw)
        self.rejected_without_query(raw, function="f96",
                                    reason="resource_effects_outside_scalar_profile")
        self.rejected_without_query(raw, function="f98",
                                    reason="calls_outside_v8_leaf_profile")

    def test_resources_and_explicit_null_return_loans_are_not_erased(self):
        owned = _function("calculate", params=[_param("owned", "buffer")],
                          returns=["buffer"], effects=[],
                          term={"op": "ret", "values": ["owned"]})
        self.rejected_without_query(_raw(_module(owned)),
                                    reason="not_a_public_scalar_entrypoint")
        fn = _function()
        fn["return_loans"] = [None]
        self.rejected_without_query(_raw(_module(fn)),
                                    reason="return_loans_outside_v8_leaf_profile")

    def test_valid_acyclic_branch_is_still_outside_new_leaf_domain(self):
        params = [_param("flag", "bool"), _param("a", "u8"), _param("z", "u8")]
        fn = _function(params=params, term={
            "op": "branch", "cond": "flag", "then": {"target": "join", "args": ["a"]},
            "else": {"target": "join", "args": ["z"]}})
        fn["blocks"].append({"id": "join", "params": [_param("p", "u8")], "ops": [],
                             "term": {"op": "ret", "values": ["p"]}})
        verify_program(_raw(_module(fn)))
        self.rejected_without_query(_raw(_module(fn)), reason="multiple_blocks_outside_v8_leaf_profile")

    def test_old_primitive_version_and_structured_projection_are_not_new_raw_v8(self):
        old = _module()
        old["schema"] = leaf.PROJECTION_SCHEMA
        self.rejected_without_query(_raw(old), reason="input_outside_primitive_v8_profile")
        # Direct shape guard only; this is not a fabricated admission success.
        structured = VerifiedProgram(_raw(_module()), b'{"schema":"structured-test-input"}')
        with self.assertRaisesRegex(leaf._Unknown, "input_outside_primitive_v8_profile"):
            leaf._leaf(structured, "calculate")

    def test_raw_identity_and_independently_reverified_projection_stay_separate(self):
        document = _module()
        raw, pretty = _raw(document), _raw(document, pretty=True)
        verify = leaf.verify_program
        with patch.object(leaf, "verify_program", wraps=verify) as admission:
            with patch.object(legacy, "_z3_module", side_effect=ImportError("source-only control")):
                with patch.object(legacy, "validate_translation", wraps=legacy.validate_translation) as proof:
                    result = leaf.validate_v8_leaf_translation(raw, pretty, function="calculate")
        self.assertEqual(result["status"], "unknown", result)
        self.assertEqual(result["legacy_reason"], "solver_unavailable")
        self.assertEqual(admission.call_count, 4)
        self.assertEqual(proof.call_count, 1)
        self.assertNotEqual(result["subject"]["before"]["submitted"], result["subject"]["after"]["submitted"])
        self.assertEqual(result["subject"]["before"]["canonical"], result["subject"]["after"]["canonical"])
        self.assertEqual(result["subject"]["before"]["submitted"]["sha256"], sha256(raw).hexdigest())
        for projected in proof.call_args.args:
            parsed = verify(projected).as_dict()
            self.assertEqual(parsed["schema"], leaf.PROJECTION_SCHEMA)
            self.assertEqual(parsed["functions"], document["functions"])
            self.assertEqual(parsed["exports"], ["calculate"])
        self.assertEqual(result["legacy_evidence"]["before_sha256"],
                         result["projection"]["before"]["canonical"]["sha256"])
        self.assertNotEqual(result["subject"]["before"]["canonical"]["sha256"],
                            result["legacy_evidence"]["before_sha256"])

    def test_projection_is_rechecked_before_the_old_query(self):
        raw, real_verify = _raw(_module()), leaf.verify_program
        def reject_projection(value):
            if json.loads(value)["schema"] == leaf.PROJECTION_SCHEMA:
                raise HIAProgramRejected("deliberate projection refusal", "E_HIA_PROJECTION_TEST")
            return real_verify(value)
        with patch.object(leaf, "verify_program", side_effect=reject_projection):
            result = self.rejected_without_query(raw, reason="projection_or_original_replay_rejected")
        self.assertTrue(all(result["verification"]["originals"].values()))
        self.assertFalse(result["verification"]["projections"]["before"])

    def test_changed_source_cannot_promote_a_synthetic_terminal(self):
        raw, original = _raw(_module()), leaf._source_identity()
        changed = {**original, "hia_v8_leaf_translation.py": "f" * 64}
        with patch.object(leaf, "_source_identity", side_effect=[original, changed]):
            with patch.object(legacy, "validate_translation", side_effect=_synthetic_terminal):
                result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate")
        self.assertEqual(result["reason"], "checker_source_changed_or_unavailable")
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["claims"]["all_input_behavior_equivalence_proved"])

    def test_late_synthetic_terminal_is_not_a_proof(self):
        raw, now = _raw(_module()), [0]
        def late(*args, **kwargs):
            result = _synthetic_terminal(*args, **kwargs)
            now[0] = 20_000_000
            return result
        with patch.object(leaf.time, "monotonic_ns", side_effect=lambda: now[0]):
            with patch.object(legacy, "validate_translation", side_effect=late):
                result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate", timeout_ms=20)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "proof_deadline_exhausted")

    def test_wrong_legacy_subject_cannot_promote_a_synthetic_terminal(self):
        raw = _raw(_module())
        def wrong(*args, **kwargs):
            result = _synthetic_terminal(*args, **kwargs)
            result["before_sha256"] = "e" * 64
            return result
        with patch.object(legacy, "validate_translation", side_effect=wrong):
            result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "legacy_evidence_not_bound_to_projection")

    def test_original_replay_mismatch_cannot_promote_a_synthetic_counterexample(self):
        raw = _raw(_module())
        def wrong(*args, **kwargs):
            result = _synthetic_terminal(*args, **kwargs, status="disproved")
            result["counterexample"] = {
                "arguments": [0, 0], "parameter_types": ["u8", "u8"],
                "before": {"status": "returned", "values": [1]},
                "after": {"status": "returned", "values": [0]}}
            return result
        with patch.object(legacy, "validate_translation", side_effect=wrong):
            result = leaf.validate_v8_leaf_translation(raw, raw, function="calculate")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "original_counterexample_differs_from_projection")

    def test_legacy_v1_v7_whitelist_and_receipt_schema_are_unchanged(self):
        raw = _raw(_module())
        receipt = legacy.validate_translation(raw, raw, function="calculate")
        self.assertEqual(receipt["status"], "unknown")
        self.assertEqual(receipt["reason"], "core_schema_outside_qualified_v1_v7_profile")
        self.assertNotIn(leaf.SOURCE_SCHEMA, legacy.QUALIFIED_CORE_SCHEMAS)
        with self.assertRaises(HIAProgramRejected):
            leaf.verify_v8_leaf_translation_receipt(raw, raw, receipt, function="calculate")


@unittest.skipUnless(importlib.util.find_spec("z3"), "optional z3-solver is not installed")
class V8LeafSmtTests(unittest.TestCase):
    # The formal gate rejects every skipped test; generic optional discovery
    # can skip this class, but no such skip is evidence of a successful proof.

    def proved(self, before, after, *, function="calculate"):
        result = leaf.validate_v8_leaf_translation(
            _raw(before), _raw(after), function=function, timeout_ms=2000)
        self.assertEqual(result["status"], "proved", result)
        self.assertEqual(result["legacy_evidence"]["solver"]["result"], "unsat")
        self.assertTrue(result["claims"]["all_input_behavior_equivalence_proved"])
        self.assertTrue(result["claims"]["first_trap_code_preserved"])
        self.assertFalse(result["claims"]["projection_implementation_machine_proved"])
        self.assertFalse(result["claims"]["core_to_native_refinement_proved"])
        self.assertFalse(result["execution_authority"])
        return result

    def test_wrapping_cancellation_signed_and_unsigned(self):
        for typ in ("i8", "u8", "i64", "u64"):
            before = _module(_function(typ=typ, ops=[
                _op("int.add.wrap", ["a", "z"], "sum", typ),
                _op("int.sub.wrap", ["sum", "z"], "back", typ)],
                term={"op": "ret", "values": ["back"]}))
            with self.subTest(type=typ):
                self.proved(before, _module(_function(typ=typ)))

    def test_boolean_and_unit_return_values_share_the_original_signature(self):
        params = [_param("flag", "bool"), _param("token", "unit")]
        before = _module(_function(params=params, returns=["bool", "unit"], effects=[],
            ops=[_op("bool.not", ["flag"], "inv", "bool"),
                 _op("bool.not", ["inv"], "back", "bool")],
            term={"op": "ret", "values": ["back", "token"]}))
        after = _module(_function(params=params, returns=["bool", "unit"], effects=[],
                                  term={"op": "ret", "values": ["flag", "token"]}))
        self.proved(before, after)

    def test_wrong_scalar_rewrite_replays_the_original_v8(self):
        before = _module(_function(ops=[_op("int.add.wrap", ["a", "z"], "r", "u8")],
                                   term={"op": "ret", "values": ["r"]}))
        after = _module(_function(ops=[_op("int.sub.wrap", ["a", "z"], "r", "u8")],
                                  term={"op": "ret", "values": ["r"]}))
        result = leaf.validate_v8_leaf_translation(_raw(before), _raw(after), function="calculate")
        self.assertEqual(result["status"], "disproved", result)
        self.assertTrue(result["claims"]["original_counterexample_replayed"])
        self.assertNotEqual(result["counterexample"]["before"], result["counterexample"]["after"])
        self.assertEqual(result["counterexample"], result["legacy_evidence"]["counterexample"])

    def test_unsigned_compare_is_not_a_signed_compare_after_wrap_cast(self):
        params = [_param("a", "u8")]
        before = _module(_function(params=params, returns=["bool"], ops=[
            _const("zero", "u8", 0), _op("compare.lt", ["a", "zero"], "r", "bool")],
            term={"op": "ret", "values": ["r"]}))
        after = _module(_function(params=params, returns=["bool"], ops=[
            _op("int.cast", ["a"], "signed", "i8", mode="wrap"),
            _const("zero", "i8", 0), _op("compare.lt", ["signed", "zero"], "r", "bool")],
            term={"op": "ret", "values": ["r"]}))
        result = leaf.validate_v8_leaf_translation(_raw(before), _raw(after), function="calculate")
        self.assertEqual(result["status"], "disproved", result)
        self.assertGreaterEqual(result["counterexample"]["arguments"][0], 128)
        self.assertEqual(result["counterexample"]["before"], {"status": "returned", "values": [False]})
        self.assertEqual(result["counterexample"]["after"], {"status": "returned", "values": [True]})

    def test_checked_operation_order_preserves_the_first_trap_code(self):
        constants = [_const("zero", "i8", 0), _const("one", "i8", 1)]
        divide = _op("int.div.checked", ["a", "zero"], "q", "i8")
        add = _op("int.add.checked", ["a", "one"], "r", "i8")
        before = _module(_function(typ="i8", ops=constants + [divide, add]))
        after = _module(_function(typ="i8", ops=constants + [add, divide]))
        result = leaf.validate_v8_leaf_translation(_raw(before), _raw(after), function="calculate")
        self.assertEqual(result["status"], "disproved", result)
        self.assertEqual(result["counterexample"]["arguments"][0], 127)
        self.assertEqual(result["counterexample"]["before"], {"status": "trapped", "code": "division_by_zero"})
        self.assertEqual(result["counterexample"]["after"], {"status": "trapped", "code": "overflow"})

    def test_receipt_rebinds_raw_and_full_original_not_only_selected_canonical(self):
        original = _module(_function(), _function("unselected"), exports=["calculate"])
        receipt = self.proved(original, original)
        raw, pretty = _raw(original), _raw(original, pretty=True)
        fresh = leaf.verify_v8_leaf_translation_receipt(raw, raw, receipt)
        self.assertEqual(fresh["status"], "proved")
        self.assertNotEqual(receipt["schema"], receipt["legacy_evidence"]["schema"])
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_V8_LEAF_RECEIPT"):
            leaf.verify_v8_leaf_translation_receipt(pretty, raw, receipt)
        changed = deepcopy(original)
        changed["functions"][1]["blocks"][0]["term"]["values"] = ["z"]
        with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_V8_LEAF_RECEIPT"):
            leaf.verify_v8_leaf_translation_receipt(_raw(changed), raw, receipt)

    def test_forged_scope_projection_and_nested_authority_are_rejected(self):
        original, raw = _module(), _raw(_module())
        receipt = self.proved(original, original)
        variants = []
        altered = deepcopy(receipt)
        altered["projection"]["before"]["canonical"]["sha256"] = "f" * 64
        variants.append(altered)
        altered = deepcopy(receipt)
        altered["subject"]["before"]["canonical"]["sha256"] = "e" * 64
        variants.append(altered)
        altered = deepcopy(receipt)
        altered["unproved_obligations"] = []
        variants.append(altered)
        altered = deepcopy(receipt)
        altered["execution_authority"] = True
        variants.append(altered)
        altered = deepcopy(receipt)
        altered["legacy_evidence"]["assumptions"] = []
        variants.append(altered)
        for index, altered in enumerate(variants):
            with self.subTest(alteration=index):
                with self.assertRaisesRegex(HIAProgramRejected, "E_HIA_V8_LEAF_RECEIPT"):
                    leaf.verify_v8_leaf_translation_receipt(raw, raw, altered)


if __name__ == "__main__":
    unittest.main()
