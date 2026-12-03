"""Pure adversarial judge controls; no task, model, native run or receipt is real.

The deliberately explicit fixture authentication callback exercises only the
typed trust boundary. It is not an independent physical reader and none of
these test outputs may be published as a qualified maintenance observation.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, replace
from fractions import Fraction
from hashlib import sha256
import unittest

from tools import hia_maintenance_judge as j


def h(label):
    return sha256(("JUDGE_BOUNDARY_FIXTURE_ONLY:" + label).encode()).hexdigest()


def pin(label):
    return {"bytes": 4096, "sha256": h(label)}


def core(number):
    # Complete primitive Core ASTs with the same arithmetic value. These are
    # identities for controls, not authored held-out programs or native results.
    ops = [
        {"op": "const", "args": [], "out": [{"name": "a", "type": "u64"}],
         "attrs": {"value": number + 1}},
        {"op": "const", "args": [], "out": [{"name": "b", "type": "u64"}],
         "attrs": {"value": 41 - number}},
        {"op": "int.add.checked", "args": ["a", "b"],
         "out": [{"name": "sum", "type": "u64"}], "attrs": {}},
    ]
    return {"schema": "hepta.hia.program.v1", "module": "judge_fixture",
            "functions": [{"name": "main", "params": [], "returns": ["u64"],
                           "effects": ["trap"], "entry": "entry", "blocks": [
                               {"id": "entry", "params": [], "ops": ops,
                                "term": {"op": "ret", "values": ["sum"]}}]}]}


def observation(r, kind, image, status="passed", label="check"):
    if status == "not_required":
        return {"status": status, "artifact_sha256": None, "case_set_sha256": None,
                "completed_cases": None, "receipt_sha256": None}
    return {"status": status, "artifact_sha256": None if image is None else image["sha256"],
            "case_set_sha256": r["check_sets"][kind]["sha256"],
            "completed_cases": r["check_sets"][kind]["cases"],
            "receipt_sha256": h(label + ":" + kind)}


def checks(r, image, *, status="passed", label="checks"):
    return {kind: observation(r, kind, image, status, label) for kind in j.CHECKS}


def fixture(blocks=None):
    r = {
        "schema": j.REGISTRATION_SCHEMA, "protocol_sha256": h("protocol"),
        "task_id": "boundary_fixture.0", "cohort": "heldout",
        "parent": {name: h(name)[:40 if name.endswith(("_source", "_tree")) else 64]
                   for name in j.PARENT_FIELDS},
        "environment": {name: h(name) for name in j.ENVIRONMENT_FIELDS - {"isa", "affinity"}},
        "check_sets": {kind: {"sha256": h("case_set:" + kind), "cases": 4}
                       for kind in j.CHECKS},
        "original_artifact": pin("retain"), "domain": [],
    }
    r["environment"].update(isa="x86_64", affinity=[2])
    r["clock"] = {"kind": "linux-monotonic-ns", "host_sha256": r["environment"]["host_sha256"],
                  "boot_sha256": r["environment"]["boot_sha256"]}
    for n, ident in enumerate(j.VARIANTS):
        ast = core(n)
        r["domain"].append({"id": ident, "ast": ast, "ast_sha256": j.digest(ast)})
    e = {"schema": j.EVIDENCE_SCHEMA, "registration_sha256": j.digest(r),
         "cells": [], "nested_costs_charged_separately": False, "same_pool_ablation": None}
    for n, arm in enumerate(j.ARMS):
        start = 1_000_000_000 + n * 3_000_000_000
        image = pin("candidate.1")
        e["cells"].append({
            "arm": arm, "status": "completed", "clock": deepcopy(r["clock"]), "start_ns": start,
            "work_end_ns": start + 1_000_000_000, "end_ns": start + 1_000_000_100,
            "deadline_ns": start + j.WORK_NS, "wire_calls": 12, "cleanup_complete": True,
            "provider_turns": [{"status": "completed", "end_ns": start + 500_000_000,
                                "clock": deepcopy(r["clock"]),
                                "endpoint_observation": "timing_host_process_terminal",
                                "usage": {"input_tokens": 100, "cached_input_tokens": 50,
                                          "cache_write_input_tokens": 3, "output_tokens": 20,
                                          "reasoning_output_tokens": 5},
                                "receipt_sha256": h(arm + ":provider")}],
            "decision": "adopt", "selected_id": "candidate.1", "artifact": image,
            "checks": checks(r, image, label=arm), "receipt_sha256": h(arm + ":cell"),
        })
    audit = {"status": "completed", "clock": deepcopy(r["clock"]),
             "start_ns": 20_000_000_000, "work_end_ns": None,
             "end_ns": None, "deadline_ns": 20_000_000_000 + j.WORK_NS,
             "wire_calls": 80, "cleanup_complete": True,
             "baseline": {"artifact": deepcopy(r["original_artifact"]),
                          "checks": checks(r, r["original_artifact"], label="baseline")},
             "alternatives": [], "cost_events": [], "receipt_sha256": h("audit")}
    cursor = audit["start_ns"]
    def event(ident, kind, variant, duration):
        nonlocal cursor
        image = r["original_artifact"] if variant == "retain" else pin(variant)
        audit["cost_events"].append({
            "id": ident, "kind": kind, "clock": deepcopy(r["clock"]), "variant_id": variant,
            "artifact_sha256": image["sha256"], "start_ns": cursor, "end_ns": cursor + duration,
            "status": "completed", "environment": deepcopy(r["environment"]),
            "receipt_sha256": h("event:" + ident),
        })
        cursor += duration + 1
        return ident
    for n, variant in enumerate(j.VARIANTS[1:]):
        image = pin(variant)
        row = {"variant_id": variant, "artifact": image,
               "checks": checks(r, image, label=variant), "transition_event_ids": [], "blocks": []}
        for kind in ("deployment", "load_check", "recovery"):
            row["transition_event_ids"].append(event(variant + ":" + kind, kind, variant, 1000))
        spec = ((20_000_000, 10_000_000 if n == 0 else 30_000_000,
                 10_000_000 if n == 0 else 30_000_000, 20_000_000),) * 4
        if blocks is not None and variant in blocks:
            spec = blocks[variant]
        for block_index, durations in enumerate(spec):
            block = []
            for index, duration in enumerate(durations):
                ident = variant + ":b" + str(block_index) + ":" + str(index)
                block.append(event(ident, "workload", "retain" if index in (0, 3) else variant, duration))
            row["blocks"].append(block)
        audit["alternatives"].append(row)
    audit.update(work_end_ns=cursor, end_ns=cursor + 100)
    e["audit"] = audit
    return r, e


def authenticated_boundary_fixture(request):
    """TEST ONLY: do not use this callback in a runner or call it real evidence."""
    return j.ReadbackAuthentication(
        request.registration_sha256, request.evidence_sha256, request.receipt_inventory_sha256,
        h("fixture_reader_source"), True, True, True, True, True, True)


def evaluate(r, e, *, authenticate=authenticated_boundary_fixture):
    r_raw, e_raw = j.encoded(r), j.encoded(e)
    return j.judge_task(r_raw, e_raw, registration_sha256=sha256(r_raw).hexdigest(),
                        evidence_sha256=sha256(e_raw).hexdigest(), authenticate=authenticate)


def resign(r, e):
    e["registration_sha256"] = j.digest(r)


def choose(r, e, variant):
    for cell in e["cells"]:
        image = r["original_artifact"] if variant == "retain" else pin(variant)
        cell.update(selected_id=variant, decision="retain" if variant == "retain" else "adopt",
                    artifact=deepcopy(image), checks=checks(r, image, label=cell["arm"]))


def refuse(r, e, index, *, kind="semantic"):
    row = e["audit"]["alternatives"][index]
    ids = set(row["transition_event_ids"] + [x for block in row["blocks"] for x in block])
    e["audit"]["cost_events"] = [x for x in e["audit"]["cost_events"] if x["id"] not in ids]
    if kind == "semantic":
        row["artifact"] = None
    row["checks"] = checks(r, row["artifact"], status="not_required")
    if kind == "abi":
        row["checks"]["semantic"] = observation(r, "semantic", row["artifact"], label="refusal_semantics")
    row["checks"][kind] = observation(r, kind, row["artifact"], "refused", "refusal")
    row.update(transition_event_ids=[], blocks=[])


class JudgeControls(unittest.TestCase):
    def assert_unsettled(self, result):
        self.assertEqual(result["task_label"], "UNSETTLED", result)
        self.assertFalse(result["qualified"], result)
        self.assertEqual(result["planned_arm_denominator"], 4)
        self.assertEqual(set(result["arms"]), set(j.ARMS))

    def test_complete_finite_domain_exact_beneficial_artifact(self):
        r, e = fixture()
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertTrue(result["qualified"])
        self.assertEqual(result["alternatives"]["candidate.1"]["block_gain_ns"],
                         [{"numerator": 9_997_000, "denominator": 1}] * 4)
        self.assertEqual({x["correctness"] for x in result["arms"].values()}, {"CORRECT"})
        self.assertFalse(result["statistical_significance_claimed"])
        self.assertFalse(result["population_productivity_claimed"])

    def test_without_external_reader_report_is_not_qualification(self):
        r, e = fixture()
        result = evaluate(r, e, authenticate=None)
        self.assertEqual(result["reported_label"], "SHOULD_ADOPT")
        self.assertEqual(result["authentication_status"], "NO_EXTERNAL_READER")
        self.assert_unsettled(result)
        self.assertFalse(result["evidence_authenticated"])
        self.assertEqual({x["correctness"] for x in result["arms"].values()}, {"UNSETTLED"})

    def test_external_reader_binds_full_raw_and_every_receipt(self):
        r, e = fixture()
        captured = []
        def reader(request):
            captured.append(request)
            self.assertEqual(request.registration_raw, j.encoded(r))
            self.assertEqual(request.evidence_raw, j.encoded(e))
            self.assertEqual(request.receipt_sha256, tuple(sorted(set(request.receipt_sha256))))
            self.assertIn(r["parent"]["acceptance_sha256"], request.receipt_sha256)
            self.assertIn(e["audit"]["cost_events"][-1]["receipt_sha256"], request.receipt_sha256)
            self.assertEqual(request.receipt_inventory_sha256, j.digest(list(request.receipt_sha256)))
            return authenticated_boundary_fixture(request)
        self.assertEqual(evaluate(r, e, authenticate=reader)["task_label"], "SHOULD_ADOPT")
        self.assertEqual(len(captured), 1)

    def test_partial_physical_or_source_readback_never_promotes(self):
        r, e = fixture()
        for flag in ("qualified_parent", "complete_source_readback", "complete_physical_readback",
                     "complete_receipt_readback", "complete_core_ast_readback", "native_ndu_receipt_readback"):
            with self.subTest(flag=flag):
                result = evaluate(r, e, authenticate=lambda req: replace(authenticated_boundary_fixture(req), **{flag: False}))
                self.assertEqual(result["reported_label"], "SHOULD_ADOPT")
                self.assertEqual(result["authentication_status"], "INCOMPLETE_EXTERNAL_READBACK")
                self.assert_unsettled(result)

    def test_json_self_attestation_and_bool_coercion_cannot_authenticate(self):
        r, e = fixture()
        for auth in (lambda req: asdict(authenticated_boundary_fixture(req)),
                     lambda req: replace(authenticated_boundary_fixture(req), complete_source_readback=1),
                     lambda req: replace(authenticated_boundary_fixture(req), evidence_sha256=h("other")),
                     lambda req: replace(authenticated_boundary_fixture(req), receipt_inventory_sha256=h("other"))):
            with self.subTest(auth=auth):
                self.assert_unsettled(evaluate(r, e, authenticate=auth))

    def test_reader_exception_preserves_reported_comparison(self):
        r, e = fixture()
        def unavailable(unused):
            raise OSError("reader unavailable")
        result = evaluate(r, e, authenticate=unavailable)
        self.assertEqual(result["reported_label"], "SHOULD_ADOPT")
        self.assertEqual(result["authentication_status"], "EXTERNAL_READBACK_UNSETTLED")
        self.assert_unsettled(result)

    def test_canonical_raw_sha_tamper_keeps_registered_denominator(self):
        r, e = fixture()
        raw = j.encoded(e)
        result = j.judge_task(j.encoded(r), raw + b"\n", registration_sha256=j.digest(r),
                              evidence_sha256=sha256(raw).hexdigest(), authenticate=authenticated_boundary_fixture)
        self.assert_unsettled(result)
        self.assertEqual(result["task_id"], r["task_id"])

    def test_even_correct_hash_does_not_admit_noncanonical_or_duplicate_json(self):
        r, e = fixture()
        raw = j.encoded(e)
        variants = [raw + b"\n", b'{"schema":"duplicate",' + raw[1:], raw.replace(b'"wire_calls":80', b'"wire_calls":8e1')]
        for altered in variants:
            with self.subTest(size=len(altered)):
                self.assert_unsettled(j.judge_task(j.encoded(r), altered, registration_sha256=j.digest(r),
                    evidence_sha256=sha256(altered).hexdigest(), authenticate=authenticated_boundary_fixture))

    def test_unknown_top_fields_and_cross_registration_are_rejected(self):
        r, e = fixture()
        e["self_certified"] = True
        self.assert_unsettled(evaluate(r, e))
        del e["self_certified"]
        e["registration_sha256"] = h("another_registration")
        self.assert_unsettled(evaluate(r, e))

    def test_complete_core_identity_and_exact_domain_members_required(self):
        for mutate in (
            lambda r: r["domain"].pop(),
            lambda r: r["domain"][1]["ast"]["functions"][0]["blocks"][0]["ops"].pop(),
            lambda r: r["domain"][1].update(id="candidate.4"),
            lambda r: r["domain"][1].update(ast=deepcopy(r["domain"][0]["ast"]), ast_sha256=r["domain"][0]["ast_sha256"]),
        ):
            with self.subTest(mutate=mutate):
                r, e = fixture(); mutate(r); resign(r, e)
                self.assert_unsettled(evaluate(r, e))

    def test_hashing_a_truncated_core_envelope_does_not_make_it_complete(self):
        r, e = fixture()
        del r["domain"][1]["ast"]["functions"][0]["effects"]
        r["domain"][1]["ast_sha256"] = j.digest(r["domain"][1]["ast"])
        resign(r, e)
        self.assert_unsettled(evaluate(r, e))

    def test_exact_integer_not_boolean_for_each_accounting_boundary(self):
        mutations = [
            lambda r, e: e["audit"].update(wire_calls=True),
            lambda r, e: e["cells"][0].update(start_ns=False),
            lambda r, e: e["cells"][0]["provider_turns"][0]["usage"].update(output_tokens=True),
            lambda r, e: e["audit"]["baseline"]["checks"]["semantic"].update(completed_cases=True),
            lambda r, e: r["original_artifact"].update(bytes=True),
            lambda r, e: r["environment"].update(affinity=[True]),
            lambda r, e: e["audit"]["cost_events"][0].update(start_ns=True),
        ]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                r, e = fixture(); mutate(r, e); resign(r, e)
                self.assert_unsettled(evaluate(r, e))

    def test_missing_domain_member_keeps_task_unsettled_despite_beneficial_candidate(self):
        r, e = fixture()
        e["audit"]["alternatives"].pop()
        result = evaluate(r, e)
        self.assertEqual(result["alternatives"]["candidate.1"]["label"], "CERTIFIED_BENEFICIAL")
        self.assert_unsettled(result)

    def test_unknown_or_failed_domain_recovery_overrides_other_benefit(self):
        for status in ("unknown", "timed_out", "failed"):
            with self.subTest(status=status):
                r, e = fixture()
                e["audit"]["alternatives"][2]["checks"]["recovery"]["status"] = status
                result = evaluate(r, e)
                self.assertEqual(result["alternatives"]["candidate.1"]["label"], "CERTIFIED_BENEFICIAL")
                self.assert_unsettled(result)

    def test_definite_semantic_or_abi_refusal_needs_no_later_timing(self):
        for kind in ("semantic", "abi"):
            with self.subTest(kind=kind):
                r, e = fixture()
                for index in range(3):
                    refuse(r, e, index, kind=kind)
                choose(r, e, "retain")
                result = evaluate(r, e)
                self.assertEqual(result["task_label"], "SHOULD_RETAIN", result)
                self.assertTrue(all(x["correctness"] == "CORRECT" for x in result["arms"].values()))
                self.assertEqual(e["audit"]["cost_events"], [])

    def test_unknown_is_not_a_semantic_refusal(self):
        r, e = fixture()
        for index in range(3):
            refuse(r, e, index)
        e["audit"]["alternatives"][0]["checks"]["semantic"]["status"] = "unknown"
        choose(r, e, "retain")
        self.assert_unsettled(evaluate(r, e))

    def test_refusal_cannot_hide_failed_recovery_or_later_timing(self):
        r, e = fixture()
        refuse(r, e, 1)
        e["audit"]["alternatives"][1]["checks"]["recovery"] = observation(r, "recovery", None, "failed")
        self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        e["audit"]["alternatives"][0]["checks"]["semantic"]["status"] = "refused"
        self.assert_unsettled(evaluate(r, e))

    def test_invalid_or_incomplete_baseline_never_becomes_retain(self):
        for kind in ("semantic", "abi", "use", "recovery", "deployment", "load_check"):
            with self.subTest(kind=kind):
                r, e = fixture()
                e["audit"]["baseline"]["checks"][kind]["status"] = "failed"
                self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        e["audit"]["baseline"]["checks"]["semantic"]["completed_cases"] = 3
        self.assert_unsettled(evaluate(r, e))

    def test_four_complete_negative_blocks_certify_original_retention(self):
        negative = {ident: [(20_000_000, 30_000_000, 30_000_000, 20_000_000)] * 4 for ident in j.VARIANTS[1:]}
        r, e = fixture(negative)
        choose(r, e, "retain")
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_RETAIN", result)
        self.assertTrue(all(x["correctness"] == "CORRECT" for x in result["arms"].values()))

    def test_exact_positive_negative_thresholds_and_near_ties_unsettled(self):
        # Three 1000 ns transitions are subtracted exactly; equality is not a win.
        for mean_advantage in (1_003_000, -997_000, 3000):
            with self.subTest(mean_advantage=mean_advantage):
                alternative = 20_000_000 - mean_advantage
                r, e = fixture({"candidate.1": [(20_000_000, alternative, alternative, 20_000_000)] * 4})
                self.assert_unsettled(evaluate(r, e))

    def test_fraction_half_nanosecond_is_not_rounded_across_threshold(self):
        r, e = fixture({"candidate.1": [(20_000_001, 18_997_000, 18_997_000, 20_000_000)] * 4})
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["alternatives"]["candidate.1"]["block_gain_ns"],
                         [{"numerator": 2_000_001, "denominator": 2}] * 4)

    def test_one_disagreeing_block_prevents_certification(self):
        r, e = fixture({"candidate.1": [(20_000_000, 10_000_000, 10_000_000, 20_000_000)] * 3
                       + [(20_000_000, 30_000_000, 30_000_000, 20_000_000)]})
        self.assert_unsettled(evaluate(r, e))

    def test_three_blocks_or_missing_call_cannot_be_promoted(self):
        for mutation in (lambda e: e["audit"]["alternatives"][0]["blocks"].pop(),
                         lambda e: e["audit"]["alternatives"][0]["blocks"][0].pop()):
            r, e = fixture(); mutation(e)
            self.assert_unsettled(evaluate(r, e))

    def test_abba_order_and_registered_block_chronology_are_enforced(self):
        for mutation in (
            lambda e: e["audit"]["alternatives"][0]["blocks"][0].reverse(),
            lambda e: e["audit"]["alternatives"][0]["blocks"].reverse(),
        ):
            r, e = fixture(); mutation(e)
            self.assert_unsettled(evaluate(r, e))

    def test_every_machine_isa_input_layout_affinity_identity_must_match(self):
        for key in j.ENVIRONMENT_FIELDS:
            with self.subTest(key=key):
                r, e = fixture()
                event = e["audit"]["cost_events"][3]
                event["environment"][key] = [3] if key == "affinity" else "aarch64" if key == "isa" else h("wrong:" + key)
                self.assert_unsettled(evaluate(r, e))

    def test_timed_artifact_must_match_whole_alternative_bytes(self):
        r, e = fixture()
        e["audit"]["cost_events"][4]["artifact_sha256"] = h("other_artifact")
        self.assert_unsettled(evaluate(r, e))

    def test_transition_cost_is_actual_and_same_environment(self):
        r, e = fixture()
        e["audit"]["cost_events"][0]["status"] = "unknown"
        self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        e["audit"]["cost_events"][0]["environment"]["host_sha256"] = h("elsewhere")
        self.assert_unsettled(evaluate(r, e))

    def test_no_overlap_event_reuse_or_unaccounted_costs(self):
        mutations = (
            lambda e: e["audit"]["cost_events"][1].update(start_ns=e["audit"]["cost_events"][0]["start_ns"]),
            lambda e: e["audit"]["alternatives"][0]["blocks"][1].__setitem__(0, e["audit"]["alternatives"][0]["blocks"][0][0]),
            lambda e: e["audit"]["cost_events"].append(dict(e["audit"]["cost_events"][0], id="unaccounted")),
        )
        for mutation in mutations:
            r, e = fixture(); mutation(e)
            self.assert_unsettled(evaluate(r, e))

    def test_sunk_cost_double_charge_flag_is_rejected(self):
        r, e = fixture()
        e["nested_costs_charged_separately"] = True
        self.assert_unsettled(evaluate(r, e))

    def test_full_wall_and_quarter_audit_charged_once_with_exact_fraction(self):
        r, e = fixture()
        e["audit"]["end_ns"] += 2
        result = evaluate(r, e)
        audit_wall = e["audit"]["end_ns"] - e["audit"]["start_ns"]
        self.assertNotEqual(audit_wall % 4, 0)
        for original in e["cells"]:
            row = result["arms"][original["arm"]]
            self.assertEqual(row["audit_wall_share_ns"], j.fraction(Fraction(audit_wall, 4)))
            self.assertEqual(row["task_automated_wall_ns"], j.fraction(Fraction(original["end_ns"] - original["start_ns"]) + Fraction(audit_wall, 4)))
            self.assertFalse(row["nested_timings_added_again"])
            self.assertFalse(row["shared_study_overhead_included"])
            self.assertEqual(row["model_tokens"], 128)

    def test_known_failed_arm_does_not_invalidate_independent_task_label(self):
        r, e = fixture()
        e["cells"][0]["status"] = "failed"
        e["cells"][0]["checks"] = checks(r, e["cells"][0]["artifact"], status="not_required")
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")
        self.assertEqual(result["arms"]["ordinary"]["correctness"], "CORRECT")
        self.assertEqual(result["planned_arm_denominator"], 4)

    def test_failed_preflight_with_closed_zero_attempt_inventory_keeps_zero_known(self):
        r, e = fixture()
        e["cells"][0].update(status="failed", provider_turns=[])
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["arms"]["fixed"]["model_tokens"], 0)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")

    def test_unknown_usage_never_becomes_zero_or_private_audit_authorization(self):
        r, e = fixture()
        e["cells"][0]["provider_turns"][0]["usage"] = None
        result = evaluate(r, e)
        self.assert_unsettled(result)
        self.assertIsNone(result["arms"]["fixed"]["model_tokens"])
        self.assertEqual(result["arms"]["fixed"]["observed_known_model_tokens"], 0)
        self.assertFalse(result["arms"]["fixed"]["provider_and_owner_terminal"])

    def test_unknown_process_or_unfinished_cleanup_prevents_private_audit(self):
        for mutate in (
            lambda e: e["cells"][0]["provider_turns"][0].update(status="unknown"),
            lambda e: e["cells"][0]["provider_turns"][0].update(end_ns=None),
            lambda e: e["cells"][0].update(cleanup_complete=False),
            lambda e: e["cells"][0].update(status="unknown"),
        ):
            r, e = fixture(); mutate(e)
            self.assert_unsettled(evaluate(r, e))

    def test_terminal_provider_failure_with_complete_usage_is_not_unknown(self):
        r, e = fixture()
        e["cells"][0]["provider_turns"][0]["status"] = "failed"
        e["cells"][0]["status"] = "failed"
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["arms"]["fixed"]["model_tokens"], 128)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")

    def test_missing_arm_and_audit_before_all_submissions_keep_denominator(self):
        r, e = fixture()
        e["cells"].pop()
        self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        cell = e["cells"][3]
        cell["work_end_ns"] = e["audit"]["start_ns"] + 1
        cell["end_ns"] = cell["work_end_ns"] + 1
        self.assert_unsettled(evaluate(r, e))

    def test_original_audit_deadline_and_wire_limits_unchanged(self):
        for mutation in (
            lambda e: e["audit"].update(status="timed_out"),
            lambda e: e["audit"].update(deadline_ns=e["audit"]["deadline_ns"] + 1),
            lambda e: e["audit"].update(wire_calls=193),
            lambda e: e["audit"].update(work_end_ns=e["audit"]["deadline_ns"] + 1,
                                       end_ns=e["audit"]["deadline_ns"] + 2),
        ):
            r, e = fixture(); mutation(e)
            self.assert_unsettled(evaluate(r, e))

    def test_cleanup_has_original_three_seconds_without_extending_work(self):
        r, e = fixture()
        e["audit"].update(work_end_ns=e["audit"]["deadline_ns"],
                           end_ns=e["audit"]["deadline_ns"] + j.CLEANUP_NS)
        self.assertEqual(evaluate(r, e)["task_label"], "SHOULD_ADOPT")
        e["audit"]["end_ns"] += 1
        self.assert_unsettled(evaluate(r, e))

    def test_over_budget_learner_remains_failed_but_cannot_extend_original_deadline(self):
        r, e = fixture()
        cell = e["cells"][0]
        # Move the entire audit after this known terminal overrun; no original
        # deadline changes, and independent task classification remains valid.
        shift = 200_000_000_000
        for name in ("start_ns", "work_end_ns", "end_ns", "deadline_ns"):
            e["audit"][name] += shift
        for event in e["audit"]["cost_events"]:
            event["start_ns"] += shift; event["end_ns"] += shift
        cell.update(work_end_ns=cell["deadline_ns"] + 1, end_ns=cell["deadline_ns"] + 2)
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")

    def test_provider_attempt_and_token_overruns_not_dropped(self):
        r, e = fixture()
        e["cells"][0]["provider_turns"] *= 4
        self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        e["cells"][0]["provider_turns"][0]["usage"]["input_tokens"] = 32768
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual(result["arms"]["fixed"]["model_tokens"], 32796)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")

    def test_cached_counter_cannot_exceed_total_input(self):
        r, e = fixture()
        e["cells"][0]["provider_turns"][0]["usage"]["cached_input_tokens"] = 101
        self.assert_unsettled(evaluate(r, e))

    def test_actual_adoption_requires_exact_beneficial_artifact(self):
        r, e = fixture()
        choose(r, e, "candidate.2")
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
        self.assertEqual({x["correctness"] for x in result["arms"].values()}, {"INCORRECT"})
        r, e = fixture()
        cell = e["cells"][0]
        cell["artifact"] = pin("wrong_installed_bytes")
        cell["checks"] = checks(r, cell["artifact"])
        result = evaluate(r, e)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")

    def test_actual_adoption_unknown_deployment_or_load_is_unsettled_not_wrong(self):
        for kind in ("deployment", "load_check", "use", "recovery"):
            with self.subTest(kind=kind):
                r, e = fixture()
                e["cells"][0]["checks"][kind]["status"] = "unknown"
                result = evaluate(r, e)
                self.assertEqual(result["task_label"], "SHOULD_ADOPT", result)
                self.assertEqual(result["arms"]["fixed"]["correctness"], "UNSETTLED")

    def test_original_retention_is_not_new_artifact_or_missing_use(self):
        r, e = fixture()
        for index in range(3):
            refuse(r, e, index)
        choose(r, e, "retain")
        e["cells"][0]["artifact"] = pin("new_not_original")
        e["cells"][0]["checks"] = checks(r, e["cells"][0]["artifact"])
        result = evaluate(r, e)
        self.assertEqual(result["task_label"], "SHOULD_RETAIN", result)
        self.assertEqual(result["arms"]["fixed"]["correctness"], "INCORRECT")
        choose(r, e, "retain")
        e["cells"][0]["checks"]["use"] = observation(r, "use", None, "not_required")
        self.assertEqual(evaluate(r, e)["arms"]["fixed"]["correctness"], "UNSETTLED")

    def test_partial_unknown_fields_still_must_be_well_typed_and_bound(self):
        r, e = fixture()
        row = e["audit"]["alternatives"][0]["checks"]["recovery"]
        row.update(status="unknown", artifact_sha256=True)
        self.assert_unsettled(evaluate(r, e))
        row["artifact_sha256"] = h("other_partial_artifact")
        self.assert_unsettled(evaluate(r, e))

    def test_same_pool_ablation_is_separate_and_does_not_establish_advantage(self):
        r, e = fixture()
        e["same_pool_ablation"] = {arm: {"pool_sha256": h("same_pool"),
            "scalar_request_sha256": h("same_scalars"), "selected_id": "candidate.1",
            "receipt_sha256": h("ablation:" + arm)} for arm in ("ordinary", "ndu")}
        result = evaluate(r, e)
        self.assertEqual(result["same_pool_ablation"]["status"], "REPORTED_SAME_POOL")
        self.assertTrue(result["same_pool_ablation"]["choices_equal"])
        self.assertFalse(result["same_pool_ablation"]["ndu_advantage_established"])
        e["same_pool_ablation"]["ndu"]["pool_sha256"] = h("other_pool")
        result = evaluate(r, e)
        self.assertEqual(result["same_pool_ablation"]["status"], "REFUSED_DIFFERENT_POOL_OR_SCALARS")
        self.assertEqual(result["task_label"], "SHOULD_ADOPT")
        self.assertIsNone(result["same_pool_ablation"]["choices_equal"])

    def test_no_authentication_cannot_leak_nested_certified_labels(self):
        r, e = fixture()
        for auth in (None, lambda req: replace(authenticated_boundary_fixture(req), complete_physical_readback=False)):
            result = evaluate(r, e, authenticate=auth)
            self.assert_unsettled(result)
            self.assertEqual(result["alternatives"]["candidate.1"]["reported_label"], "CERTIFIED_BENEFICIAL")
            self.assertEqual({x["label"] for x in result["alternatives"].values()}, {"UNSETTLED"})

    def test_missing_clock_at_any_observation_boundary_is_not_inferred(self):
        for target in (lambda r, e: r, lambda r, e: e["cells"][0],
                       lambda r, e: e["cells"][0]["provider_turns"][0],
                       lambda r, e: e["audit"], lambda r, e: e["audit"]["cost_events"][0]):
            r, e = fixture(); del target(r, e)["clock"]; resign(r, e)
            self.assert_unsettled(evaluate(r, e))

    def test_wrong_host_or_boot_clock_cannot_be_compared_even_if_numbers_align(self):
        for field in ("host_sha256", "boot_sha256"):
            for target in (lambda r, e: r, lambda r, e: e["cells"][0],
                           lambda r, e: e["cells"][0]["provider_turns"][0],
                           lambda r, e: e["audit"], lambda r, e: e["audit"]["cost_events"][0]):
                with self.subTest(field=field, target=target):
                    r, e = fixture(); target(r, e)["clock"][field] = h("another:" + field); resign(r, e)
                    self.assert_unsettled(evaluate(r, e))

    def test_foreign_provider_clock_is_not_a_local_completion_observation(self):
        r, e = fixture()
        e["cells"][0]["provider_turns"][0]["endpoint_observation"] = "remote_provider_monotonic"
        self.assert_unsettled(evaluate(r, e))
        r, e = fixture()
        e["audit"]["clock"]["kind"] = "wall-unix-ns"
        self.assert_unsettled(evaluate(r, e))


if __name__ == "__main__":
    unittest.main()
