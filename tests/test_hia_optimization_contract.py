"""Actual before/after execution and rejection at expansion resource boundaries."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from hepta.hia_call_expansion import propose_leaf_call_expansion
from hepta.hia_optimization_contract import (
    HIAOptimizationContractRejected, POLICY_SCHEMA, execute_contracted_expansion,
    qualify_expansion_contract as qualify_contract, validate_expansion_contract as validate_contract,
)
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramBudgetExceeded, HIAProgramTrap, execute_program
from hepta.hia_static_budget import HIAStaticBudgetRejected
from tests.test_hia_program import b, branch, c, f, i, jump, m, ret


def policy(mode="both_fit_same_quotas", **changed):
    result = {"schema": POLICY_SCHEMA, "budget_mode": mode,
              "max_allocator_interactions": 2, "max_vm_ticks": 64,
              "max_call_depth": 2, "max_live_heap_bytes": 4}
    result.update(changed)
    return result


def qualify_expansion_contract(base, proposal, *, policy, arguments=(False, 3)):
    return qualify_contract(base, proposal, function="run", arguments=arguments, policy=policy)


def validate_expansion_contract(base, proposal, receipt, *, policy, arguments=(False, 3)):
    return validate_contract(base, proposal, receipt, function="run", arguments=arguments, policy=policy)


def cleanup_module():
    maker = f("make", [], ["buffer", "bool"], ["alloc"], [b("entry", [], [
        c("size", "usize", 4),
        i("buffer.try_new", ["size"], [("owner", "buffer"), ("ok", "bool")]),
    ], ret("owner", "ok"))])
    entry = f("run", [("cancel", "bool"), ("denominator", "u8")], ["u8"],
              ["alloc", "trap"], [
        b("entry", [("cancel", "bool"), ("denominator", "u8")], [
            i("call", [], [("owned", "buffer"), ("success", "bool")], function="make"),
        ], branch("success", ("accepted", "owned", "cancel", "denominator"), ("failed", "owned"))),
        b("failed", [("empty", "buffer")], [
            i("owner.drop", ["empty"]), c("failure", "u8", 1),
        ], ret("failure")),
        b("accepted", [("buffer", "buffer"), ("requested", "bool"), ("divisor", "u8")], [],
          branch("requested", ("cancelled", "buffer"), ("compute", "buffer", "divisor"))),
        b("cancelled", [("cancel_owner", "buffer")], [
            i("owner.drop", ["cancel_owner"]), c("cancel_value", "u8", 2),
        ], ret("cancel_value")),
        b("compute", [("compute_owner", "buffer"), ("compute_divisor", "u8")], [
            c("zero", "u8", 0),
            i("compare.eq", ["compute_divisor", "zero"], [("invalid", "bool")]),
        ], branch("invalid", ("abort", "compute_owner"), ("finish", "compute_owner"))),
        b("abort", [("aborted_owner", "buffer")], [],
          {"op": "trap", "code": "division_by_zero"}),
        b("finish", [("finished_owner", "buffer")], [
            c("answer", "u8", 4), i("owner.drop", ["finished_owner"]),
        ], ret("answer")),
    ])
    document = m(maker, entry)
    document["schema"] = "hepta.hia.program.v7"
    return document


def observe(core, arguments, **limits):
    try:
        return execute_program(core, "run", arguments, **limits)
    except (HIAProgramTrap, HIAProgramBudgetExceeded) as error:
        return error.report


class ExpansionResourceContractTests(unittest.TestCase):
    def setUp(self):
        self.base = cleanup_module()
        self.proposal = propose_leaf_call_expansion(self.base, callees=["make"])

    def test_actual_normal_failure_and_cooperative_cancel_cleanup_composes(self):
        receipt = qualify_expansion_contract(self.base, self.proposal, policy=policy())
        self.assertTrue(receipt["source_fits_same_quotas"])
        self.assertEqual(receipt["deltas"][0]["max_call_depth"], -1)
        for arguments, failure, expected in (([False, 3], None, 4), ([True, 0], None, 2),
                                              ([False, 0], 1, 1), ([True, 0], 1, 1)):
            with self.subTest(arguments=arguments, allocation_failure=failure):
                receipt = qualify_expansion_contract(self.base, self.proposal,
                                                     policy=policy(), arguments=arguments)
                source = observe(self.base, arguments, allocation_fail_at=failure)
                result = execute_contracted_expansion(self.base, self.proposal, "run", arguments,
                    policy=policy(), receipt=receipt, allocation_fail_at=failure)
                candidate = result["execution"]
                self.assertEqual(candidate["status"], "returned")
                self.assertEqual(candidate["result"], expected)
                self.assertEqual(source["values"], candidate["values"])
                self.assertEqual(source["resources"], candidate["resources"])
                self.assertEqual(candidate["resources"]["live_owners"], 0)
                self.assertEqual(candidate["resources"]["live_local_loans"], 0)
                self.assertFalse(result["automatic_cleanup_or_retry_claimed"])
                self.assertFalse(receipt["claims"]["source_cancellation_or_host_cleanup_proved"])

    def test_first_trap_keeps_live_resource_ledger_without_inventing_cleanup(self):
        before = observe(self.base, [False, 0])
        after = execute_contracted_expansion(self.base, self.proposal, "run", [False, 0],
                                              policy=policy())["execution"]
        self.assertEqual(before["status"], after["status"])
        self.assertEqual(after["status"], "trapped")
        self.assertEqual(before["error"]["code"], after["error"]["code"])
        self.assertEqual(after["error"]["code"], "division_by_zero")
        self.assertEqual(before["resources"], after["resources"])
        self.assertEqual(after["resources"]["live_owners"], 1)
        self.assertEqual(after["resources"]["owners_dropped"], 0)

    def test_budget_mode_distinguishes_actual_changed_call_failure(self):
        limited = policy("candidate_requalified", max_call_depth=1)
        receipt = qualify_expansion_contract(self.base, self.proposal, policy=limited)
        source = observe(self.base, [False, 3], max_call_depth=1)
        candidate = execute_contracted_expansion(self.base, self.proposal, "run", [False, 3],
                                                   policy=limited)["execution"]
        self.assertEqual(source["status"], "budget_exceeded")
        self.assertEqual(source["error"]["code"], "calls")
        self.assertEqual(candidate["status"], "returned")
        self.assertEqual(candidate["result"], 4)
        self.assertFalse(receipt["source_fits_same_quotas"])
        self.assertFalse(receipt["claims"]["exact_budget_stop_behavior_preserved"])
        with self.assertRaisesRegex(HIAOptimizationContractRejected, "source does not fit"):
            qualify_expansion_contract(self.base, self.proposal,
                policy=policy(max_call_depth=1))

    def test_actual_tick_reduction_requires_fresh_limits(self):
        preliminary = qualify_expansion_contract(self.base, self.proposal, policy=policy())
        after = {row["function"]: row for row in preliminary["after"]["functions"]}
        maximum = max(row["max_vm_ticks"] for row in after.values())
        tight = policy("candidate_requalified", max_vm_ticks=maximum)
        result = execute_contracted_expansion(self.base, self.proposal, "run", [False, 3],
                                                policy=tight)
        self.assertEqual(result["execution"]["status"], "returned")
        self.assertEqual(observe(self.base, [False, 3], max_steps=maximum)["status"], "budget_exceeded")
        with self.assertRaisesRegex(HIAOptimizationContractRejected, "candidate exceeds"):
            qualify_expansion_contract(self.base, self.proposal,
                policy=policy("candidate_requalified", max_vm_ticks=maximum - 1))

    def test_each_resource_cap_refuses_before_runtime(self):
        for key, value in (("max_allocator_interactions", 1), ("max_live_heap_bytes", 3),
                           ("max_vm_ticks", 1)):
            with self.subTest(key=key), patch("hepta.hia_program_runtime.execute_program") as runtime:
                with self.assertRaisesRegex(HIAOptimizationContractRejected, "candidate exceeds"):
                    execute_contracted_expansion(self.base, self.proposal, "run", [False, 3],
                                                 policy=policy(**{key: value}))
                runtime.assert_not_called()

    def test_receipt_cannot_change_budget_claim_policy_or_base_identity(self):
        receipt = qualify_expansion_contract(self.base, self.proposal, policy=policy())
        self.assertEqual(validate_expansion_contract(self.base, self.proposal, receipt, policy=policy()), receipt)
        for mutate in (
            lambda r: r["after"]["functions"][0].update(max_vm_ticks=0),
            lambda r: r["claims"].update(whole_language_soundness_proved=True),
            lambda r: r.update(candidate_fits_same_quotas=1),
            lambda r: r["policy"].update(max_call_depth=1),
            lambda r: r.update(base_sha256="0" * 64),
            lambda r: r["not_qualified"].clear(),
        ):
            changed = deepcopy(receipt)
            mutate(changed)
            with self.assertRaisesRegex(HIAOptimizationContractRejected, "independent actual-Core replay"):
                validate_expansion_contract(self.base, self.proposal, changed, policy=policy())

    def test_valid_but_different_resource_operation_and_unresolved_import_refused(self):
        changed = deepcopy(self.proposal)
        changed["candidate_core"]["functions"][1]["blocks"][0]["ops"][0]["attrs"]["value"] = 3
        verify_program(changed["candidate_core"])
        with self.assertRaisesRegex(HIAOptimizationContractRejected, "transformation rejected"):
            qualify_expansion_contract(self.base, changed, policy=policy())
        missing = deepcopy(self.base)
        missing["functions"] = missing["functions"][1:]
        with self.assertRaises(HIAProgramRejected):
            qualify_expansion_contract(missing, self.proposal, policy=policy())

    def test_exact_policy_rejects_missing_extra_and_numeric_boolean_fields(self):
        for changed in (policy(max_call_depth=True), policy(max_live_heap_bytes=-1),
                        policy(budget_mode="pretend_equivalent"), policy(extra="unproved")):
            with self.subTest(policy=changed), self.assertRaises(ValueError):
                qualify_expansion_contract(self.base, self.proposal, policy=changed)
        changed = policy()
        del changed["max_live_heap_bytes"]
        with self.assertRaises(ValueError):
            qualify_expansion_contract(self.base, self.proposal, policy=changed)

    def test_proposal_is_detached_before_semantic_checker_can_observe_caller_changes(self):
        from hepta import hia_call_expansion
        actual = hia_call_expansion.verify_leaf_call_expansion
        original_candidate = verify_program(self.proposal["candidate_core"]).sha256
        def change_caller_after_snapshot(base, frozen):
            self.proposal["candidate_core"]["module"] = "changed_outside"
            return actual(base, frozen)
        with patch.object(hia_call_expansion, "verify_leaf_call_expansion", change_caller_after_snapshot):
            result = qualify_expansion_contract(self.base, self.proposal, policy=policy())
        self.assertEqual(result["candidate_sha256"], original_candidate)
        self.assertNotEqual(result["candidate_sha256"], verify_program(self.proposal["candidate_core"]).sha256)

    def test_receipt_for_another_typed_invocation_cannot_authorize_execution(self):
        receipt = qualify_expansion_contract(self.base, self.proposal, policy=policy())
        self.assertFalse(receipt["claims"]["resource_bounds_for_all_input_values"])
        with patch("hepta.hia_program_runtime.execute_program") as runtime:
            with self.assertRaisesRegex(HIAOptimizationContractRejected, "retained contract differs"):
                execute_contracted_expansion(self.base, self.proposal, "run", [True, 3],
                                             policy=policy(), receipt=receipt)
            runtime.assert_not_called()

    def test_finite_contract_rejects_a_valid_owner_carrying_cycle(self):
        changed = deepcopy(self.base)
        blocks = changed["functions"][1]["blocks"]
        finish = next(block for block in blocks if block["id"] == "finish")
        finish["ops"] = []
        finish["term"] = jump("spin", "finished_owner")
        blocks.append(b("spin", [("loop_owner", "buffer")], [], jump("spin", "loop_owner")))
        verify_program(changed)
        proposal = propose_leaf_call_expansion(changed, callees=["make"])
        with self.assertRaisesRegex(HIAStaticBudgetRejected, "E_HIA_BUDGET_UNBOUNDED"):
            qualify_expansion_contract(changed, proposal, policy=policy())

    def test_recursive_chain_in_unused_definition_does_not_inherit_byte_profile(self):
        changed = deepcopy(self.base)
        changed["functions"].append(f("destroy_chain", [("chain_owner", "chain")], [], ["alloc"], [
            b("entry", [("chain_owner", "chain")], [i("owner.drop", ["chain_owner"])], ret())]))
        verify_program(changed)
        proposal = propose_leaf_call_expansion(changed, callees=["make"])
        with self.assertRaisesRegex(HIAStaticBudgetRejected, "E_HIA_BUDGET_PROFILE"):
            qualify_expansion_contract(changed, proposal, policy=policy())

    def test_cancel_cleanup_cannot_be_deleted_and_legacy_owner_return_is_not_upgraded(self):
        changed = deepcopy(self.proposal)
        block = next(block for block in changed["candidate_core"]["functions"][1]["blocks"]
                     if block["id"] == "cancelled")
        block["ops"].pop(0)
        with self.assertRaisesRegex(HIAOptimizationContractRejected, "transformation rejected"):
            qualify_expansion_contract(self.base, changed, policy=policy())
        legacy = deepcopy(self.base)
        legacy["schema"] = "hepta.hia.program.v6"
        proposal = propose_leaf_call_expansion(legacy, callees=["make"])
        with self.assertRaisesRegex(ValueError, "owned return needs a caller-size invariant"):
            qualify_expansion_contract(legacy, proposal, policy=policy())


def word_owner_module(store_order="be", load_order="le"):
    from tests.test_hia_optimization_v89 import coupled_word_loan

    document = coupled_word_loan()
    maker = f("make", [], ["buffer"], ["alloc", "trap"], [b("entry", [], [
        c("size", "usize", 17),
        i("buffer.new", ["size"], [("owner", "buffer")]),
    ], ret("owner"))])
    document["functions"].insert(0, maker)
    document["functions"][2]["blocks"][0]["ops"][:2] = [
        i("call", [], [("owner", "buffer")], function="make")]
    for fn in document["functions"]:
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"].startswith("buffer.store.u64."):
                    op["op"] = "buffer.store.u64." + store_order
                elif op["op"].startswith("buffer.load.u64."):
                    op["op"] = "buffer.load.u64." + load_order
    return document


def borrowed_word_owner_module():
    params = [("input", "mutbuf")]
    helper = f("copy_extent", params, ["buffer", "mutbuf"],
               ["alloc", "read", "write", "trap"], [b("entry", params, [
        i("buffer.len", ["input"], [("size", "usize")]),
        i("buffer.new", ["size"], [("extra", "buffer")]),
        c("offset", "usize", 1), c("word", "u64", 0x0102030405060708),
        i("buffer.store.u64.be", ["input", "offset", "word"]),
        i("borrow.mut", ["input"], [("child", "mutbuf")]),
    ], ret("extra", "child"))])
    helper["return_loans"] = [None, "input"]
    entry = f("entrypoint", [("size", "usize")], ["u64"],
              ["alloc", "read", "write", "trap"], [b("entry", [("size", "usize")], [
        i("buffer.new", ["size"], [("owner", "buffer")]),
        i("borrow.mut", ["owner"], [("view", "mutbuf")]),
        i("call", ["view"], [("extra", "buffer"), ("returned", "mutbuf")],
          function="copy_extent"),
        c("offset", "usize", 1),
        i("buffer.load.u64.le", ["returned", "offset"], [("answer", "u64")]),
        i("loan.end", ["returned"]), i("loan.end", ["view"]),
        i("owner.drop", ["extra"]), i("owner.drop", ["owner"]),
    ], ret("answer"))])
    return {"schema": "hepta.hia.program.v9", "module": "borrowed_word_extent",
            "exports": ["entrypoint"], "functions": [helper, entry]}


class V9ExpansionResourceContractTests(unittest.TestCase):
    def setUp(self):
        self.base = word_owner_module()
        self.proposal = propose_leaf_call_expansion(self.base, callees=["make"])
        self.arguments = [1, 0x0102030405060708, 0]
        self.policy = policy(max_live_heap_bytes=17, max_vm_ticks=128,
                             max_call_depth=3)

    def qualify(self, base=None, proposal=None, arguments=None, limits=None):
        return qualify_contract(
            self.base if base is None else base,
            self.proposal if proposal is None else proposal,
            function="entrypoint",
            arguments=self.arguments if arguments is None else arguments,
            policy=self.policy if limits is None else limits)

    def test_real_word_owner_and_returned_loan_program_uses_exact_v9_budget(self):
        receipt = self.qualify()
        for side, core in (("before", self.base),
                           ("after", self.proposal["candidate_core"])):
            budget = receipt[side]["heap_admission"]
            self.assertEqual(budget["schema"],
                             "hepta.hia.finite-entry-live-heap-admission.v4")
            self.assertEqual(budget["profile"],
                "acyclic-byte-owner-transfer-caller-borrowed-extents-word-memory-v9")
            self.assertEqual(budget["core_schema"], "hepta.hia.program.v9")
            self.assertEqual(budget["core_sha256"], verify_program(core).sha256)
            self.assertEqual(budget["arguments"], self.arguments)
            self.assertEqual(budget["peak_bound_bytes"], 17)
            self.assertTrue(budget["claims"]["returned_loan_caller_roots_preserved"])
            self.assertFalse(budget["claims"]["fixed_width_memory_allocates_payload"])
        self.assertTrue(receipt["source_fits_same_quotas"])
        self.assertFalse(receipt["claims"]["resource_bounds_for_all_input_values"])
        self.assertFalse(receipt["claims"]["backend_refinement_or_native_resource_bounds_proved"])

    def test_all_word_endian_pairs_execute_with_real_release_and_equal_results(self):
        orders = {"le": "little", "be": "big"}
        for store in orders:
            for load in orders:
                base = word_owner_module(store, load)
                proposal = propose_leaf_call_expansion(base, callees=["make"])
                for offset in (0, 1, 9):
                    for word in (0, 0xFEDCBA9876543210, (1 << 64) - 1):
                        arguments = [offset, word, 0]
                        with self.subTest(store=store, load=load, arguments=arguments):
                            before = execute_program(base, "entrypoint", arguments)
                            after = execute_contracted_expansion(
                                base, proposal, "entrypoint", arguments,
                                policy=self.policy)
                            self.assertEqual(after["execution"]["status"], "returned")
                            self.assertEqual(after["execution"]["result"],
                                int.from_bytes(word.to_bytes(8, orders[store]), orders[load]))
                            self.assertEqual(before["values"], after["execution"]["values"])
                            self.assertEqual(before["resources"], after["execution"]["resources"])
                            self.assertEqual(after["execution"]["resources"]["live_owners"], 0)
                            self.assertEqual(after["execution"]["resources"]["live_local_loans"], 0)
                            self.assertEqual(after["contract"]["after"]["heap_admission"]["peak_bound_bytes"], 17)

    def test_caller_borrowed_extent_bounds_real_allocation_before_and_after_expansion(self):
        base = borrowed_word_owner_module()
        proposal = propose_leaf_call_expansion(base, callees=["copy_extent"])
        for size in (9, 17, 25):
            limits = policy(max_allocator_interactions=4, max_vm_ticks=128,
                            max_call_depth=2, max_live_heap_bytes=2 * size)
            before = execute_program(base, "entrypoint", [size])
            result = execute_contracted_expansion(
                base, proposal, "entrypoint", [size], policy=limits)
            for side in ("before", "after"):
                heap = result["contract"][side]["heap_admission"]
                self.assertEqual(heap["peak_bound_bytes"], 2 * size)
                self.assertTrue(heap["claims"]["borrowed_extents_derived_from_canonical_caller_roots"])
                self.assertFalse(heap["claims"]["borrowed_lengths_assumed_exact"])
            self.assertEqual(result["execution"]["result"], 0x0807060504030201)
            self.assertEqual(before["resources"], result["execution"]["resources"])
            self.assertEqual(result["execution"]["resources"]["live_owners"], 0)

    def test_word_first_trap_and_checked_overflow_refusal_keep_actual_resource_semantics(self):
        from hepta.hia_heap_bound import HIAHeapBoundRejected

        for arguments in ([10, 1, 0], [(1 << 64) - 1, 1, 0]):
            with self.subTest(arguments=arguments):
                with self.assertRaises(HIAProgramTrap) as trapped:
                    execute_program(self.base, "entrypoint", arguments)
                after = execute_contracted_expansion(
                    self.base, self.proposal, "entrypoint", arguments,
                    policy=self.policy)["execution"]
                self.assertEqual(after["status"], "trapped")
                self.assertEqual(trapped.exception.report["error"]["code"],
                                 after["error"]["code"])
                self.assertEqual(trapped.exception.report["resources"], after["resources"])
                self.assertEqual(after["resources"]["live_owners"], 1)
        arguments = [0, (1 << 64) - 1, 1]
        observed = []
        for core in (self.base, self.proposal["candidate_core"]):
            with self.assertRaises(HIAProgramTrap) as trapped:
                execute_program(core, "entrypoint", arguments)
            observed.append(trapped.exception.report)
        self.assertEqual(observed[0]["error"]["code"], observed[1]["error"]["code"])
        self.assertEqual(observed[0]["resources"], observed[1]["resources"])
        # The existing finite bound refuses a known checked-arithmetic trap.
        # Routing v9 must preserve that refusal before entering the evaluator.
        with patch("hepta.hia_program_runtime.execute_program") as runtime:
            with self.assertRaisesRegex(HIAHeapBoundRejected, "checked constant arithmetic may trap"):
                execute_contracted_expansion(
                    self.base, self.proposal, "entrypoint", arguments,
                    policy=self.policy)
            runtime.assert_not_called()

    def test_fresh_v9_payload_limit_refuses_before_execution(self):
        with patch("hepta.hia_program_runtime.execute_program") as runtime:
            with self.assertRaisesRegex(HIAOptimizationContractRejected, "candidate exceeds"):
                execute_contracted_expansion(
                    self.base, self.proposal, "entrypoint", self.arguments,
                    policy={**self.policy, "max_live_heap_bytes": 16})
            runtime.assert_not_called()

    def test_word_endian_or_checked_arithmetic_change_is_not_leaf_expansion(self):
        for old, new in (("buffer.store.u64.be", "buffer.store.u64.le"),
                         ("int.add.checked", "int.add.wrap")):
            changed = deepcopy(self.proposal)
            operations = changed["candidate_core"]["functions"][1]["blocks"][0]["ops"]
            next(op for op in operations if op["op"] == old)["op"] = new
            verify_program(changed["candidate_core"])
            with self.assertRaisesRegex(HIAOptimizationContractRejected, "transformation rejected"):
                self.qualify(proposal=changed)

    def test_v9_receipt_profile_and_exact_invocation_are_freshly_replayed(self):
        receipt = self.qualify()
        self.assertEqual(validate_contract(
            self.base, self.proposal, receipt, function="entrypoint",
            arguments=self.arguments, policy=self.policy), receipt)
        changed = deepcopy(receipt)
        changed["after"]["heap_admission"]["schema"] = "hepta.hia.finite-entry-live-heap-admission.v3"
        with self.assertRaisesRegex(HIAOptimizationContractRejected, "independent actual-Core replay"):
            validate_contract(self.base, self.proposal, changed, function="entrypoint",
                              arguments=self.arguments, policy=self.policy)
        with patch("hepta.hia_program_runtime.execute_program") as runtime:
            with self.assertRaisesRegex(HIAOptimizationContractRejected, "retained contract differs"):
                execute_contracted_expansion(
                    self.base, self.proposal, "entrypoint", [0, 7, 0],
                    policy=self.policy, receipt=receipt)
            runtime.assert_not_called()

    def test_v8_contract_keeps_its_profile_and_word_program_cannot_be_relabelled(self):
        legacy = cleanup_module()
        legacy["schema"] = "hepta.hia.program.v8"
        proposal = propose_leaf_call_expansion(legacy, callees=["make"])
        receipt = qualify_contract(legacy, proposal, function="run",
                                   arguments=[False, 3], policy=policy())
        self.assertEqual(receipt["before"]["heap_admission"]["schema"],
                         "hepta.hia.finite-entry-live-heap-admission.v3")
        relabelled = deepcopy(self.base)
        relabelled["schema"] = "hepta.hia.program.v8"
        with self.assertRaises(HIAProgramRejected):
            verify_program(relabelled)


class GuardedEvidenceDeadlineTests(unittest.TestCase):
    def test_complete_guarded_evidence_sealing_keeps_the_policy_deadline(self):
        from hepta import hia_guarded_optimization as guarded
        from hepta.hia_call_expansion import propose_expanded_guarded
        from hepta.hia_optimization import DEFAULT_POLICY
        from tests.test_hia_call_expansion import checked_loop_resources
        import hashlib
        import json
        import time

        chain = propose_expanded_guarded(checked_loop_resources(), maximum=16)
        intermediate = chain["expansion"]["candidate_core"]
        proposal = chain["guarded"]
        policy = {**DEFAULT_POLICY, "timeout_ms": 5000}
        limit = policy["timeout_ms"] * 1_000_000
        original_digest = guarded._digest
        cases = (
            ("before", 1, 1),
            ("serialization-exact", limit, 0),
            ("serialization-late", limit + 1, 0),
            ("hash-exact", 0, limit),
            ("hash-late", 0, limit + 1),
        )
        for label, serialization_ns, hashing_ns in cases:
            with self.subTest(label=label):
                clock, sealed = [1_000_000_000], []
                started = clock[0]

                def complete_digest(value):
                    if type(value) is not dict or value.get("schema") != guarded.VERIFY_SCHEMA:
                        return original_digest(value)
                    # Serialize and hash the actual retained solver evidence.
                    # Advance the injected clock only at the two sealing edges.
                    raw = guarded._wire(value)
                    if value["status"] == "verified":
                        clock[0] += serialization_ns
                    actual = hashlib.sha256(raw).hexdigest()
                    if value["status"] == "verified":
                        clock[0] += hashing_ns
                    sealed.append({"input": json.loads(raw), "digest": actual,
                                   "after_ns": clock[0]})
                    return actual

                with patch("hepta.hia_guarded_optimization.time.monotonic_ns",
                           side_effect=lambda: clock[0]), patch(
                           "hepta.hia_guarded_optimization._digest", side_effect=complete_digest):
                    report = guarded.verify_guarded_optimization(intermediate, proposal, policy)
                    returned_at = time.monotonic_ns()

                late = serialization_ns + hashing_ns >= limit
                self.assertEqual(report["status"], "timeout" if late else "verified", report)
                self.assertEqual([row["input"]["status"] for row in sealed],
                                 ["verified", "timeout"] if late else ["verified"])
                self.assertTrue(report["obligations"])
                self.assertTrue(all(row["result"] == "unsat" for row in report["obligations"]))
                self.assertEqual(sealed[0]["input"]["obligations"], report["obligations"])
                self.assertEqual(report["policy"], policy)
                for row in sealed:
                    self.assertNotIn("verification_sha256", row["input"])
                    self.assertEqual(row["digest"], original_digest(row["input"]))
                self.assertEqual(report["verification_sha256"],
                    original_digest({key: value for key, value in report.items()
                                     if key != "verification_sha256"}))
                # elapsed_ns is sampled before its own final serialization.
                # The independent observation is made after the call returned.
                self.assertGreaterEqual(report["elapsed_ns"], 0)
                self.assertLessEqual(report["elapsed_ns"], returned_at - started)
                if late:
                    self.assertGreaterEqual(returned_at, started + limit)
                    self.assertEqual(report["reason"],
                                     "verification deadline exhausted during evidence sealing")
                    self.assertEqual(report["claims"], {
                        "deployment_authority": False, "backend_refinement_proved": False,
                        "whole_language_soundness_proved": False, "performance_qualified": False})
                    self.assertIsNone(report["resource_delta"]["peak_live_bytes_change_under_core_model"])
                    self.assertIs(report["resource_delta"]["allocation_failure_sequence_preserved"], False)
                    self.assertIs(report["resource_delta"]["resource_trace_equivalence_checked"], False)
                else:
                    self.assertLess(returned_at, started + limit)
                    self.assertIs(report["claims"]["inductive_invariants_checked"], True)
                    self.assertIs(report["claims"]["removed_checks_nontrapping"], True)
                    self.assertIs(report["claims"]["original_fallback_preserved"], True)
                    self.assertIs(report["claims"]["core_resource_trace_equivalence_checked"], True)
                    self.assertEqual(report["resource_delta"]["peak_live_bytes_change_under_core_model"], 0)
                    self.assertIs(report["resource_delta"]["allocation_failure_sequence_preserved"], True)
                    self.assertIs(report["resource_delta"]["resource_trace_equivalence_checked"], True)

    def test_late_guarded_evidence_cannot_construct_core_or_start_native_build(self):
        from hepta import hia_guarded_optimization as guarded
        from hepta.hia_call_expansion import (propose_expanded_guarded, verify_expanded_guarded,
            expanded_guarded_program, build_expanded_guarded_native)
        from hepta.hia_optimization import DEFAULT_POLICY, OptimizationRejected
        from tests.test_hia_call_expansion import checked_loop_resources
        from pathlib import Path
        import tempfile
        import time

        base = checked_loop_resources()
        chain = propose_expanded_guarded(base, maximum=16)
        intermediate, proposal = chain["expansion"]["candidate_core"], chain["guarded"]
        policy = {**DEFAULT_POLICY, "timeout_ms": 5000}
        limit = policy["timeout_ms"] * 1_000_000
        original_digest = guarded._digest
        for consumer in ("guarded-program", "guarded-native", "chain-report",
                         "chain-program", "chain-native"):
            for overrun in (0, 1):
                with self.subTest(consumer=consumer, overrun=overrun):
                    clock, sealed = [1_000_000_000], []
                    started = clock[0]

                    def late_digest(value):
                        actual = original_digest(value)
                        if type(value) is dict and value.get("schema") == guarded.VERIFY_SCHEMA:
                            self.assertNotIn("verification_sha256", value)
                            sealed.append(value["status"])
                            if value["status"] == "verified":
                                clock[0] += limit + overrun
                        return actual

                    with tempfile.TemporaryDirectory() as tmp:
                        output = Path(tmp) / "never.so"
                        calls = {
                            "guarded-program": lambda: guarded.guarded_program(intermediate, proposal, policy),
                            "guarded-native": lambda: guarded.build_guarded_native(
                                intermediate, proposal, output, policy=policy),
                            "chain-report": lambda: verify_expanded_guarded(base, chain, policy),
                            "chain-program": lambda: expanded_guarded_program(base, chain, policy),
                            "chain-native": lambda: build_expanded_guarded_native(
                                base, chain, output, policy=policy),
                        }
                        with patch("hepta.hia_guarded_optimization.time.monotonic_ns",
                                   side_effect=lambda: clock[0]), patch(
                                   "hepta.hia_guarded_optimization._digest", side_effect=late_digest), patch(
                                   "hepta.hia_program_llvm.emit_program_llvm",
                                   side_effect=AssertionError("late proof reached LLVM emission")) as emitter, patch(
                                   "hepta.hia_program_llvm.build_program_native",
                                   side_effect=AssertionError("late proof reached native compilation")) as compiler, patch(
                                   "hepta.artifact_publication.publish_verified",
                                   side_effect=AssertionError("late proof reached publication")) as publication:
                            if consumer == "chain-report":
                                report = calls[consumer]()
                                self.assertEqual(report["status"], "timeout", report)
                                self.assertEqual(report["stages"][-1]["status"], "timeout")
                                self.assertFalse(any(report["claims"].values()))
                            else:
                                with self.assertRaisesRegex(
                                        OptimizationRejected, "deadline exhausted during evidence sealing"):
                                    calls[consumer]()
                            returned_at = time.monotonic_ns()
                        emitter.assert_not_called()
                        compiler.assert_not_called()
                        publication.assert_not_called()
                        self.assertFalse(output.exists())
                        self.assertEqual(list(Path(tmp).iterdir()), [])
                    self.assertEqual(sealed, ["verified", "timeout"])
                    self.assertGreaterEqual(returned_at, started + limit)


if __name__ == "__main__":
    unittest.main()
