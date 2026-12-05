"""Exact additive deadline-caller relation; historical bytes are data only.

All seven new deadline methods remain in the physical module and in its full
runtime TestLoader inventory. The inverse feeds only the unchanged historical
source authorities; it never imports or executes a reconstructed caller.
"""
from hashlib import sha256
from pathlib import Path

SELF = "tools/hia_agent_deadline_source_history.py"
CALLER = "tests/test_hia_agent_native_tools.py"
CURRENT = {'bytes': 58298, 'sha256': '807ec3a9c8c46e482e94efa401734811f00a5d401e958207833053e61e2034d3'}
PRIOR = {'bytes': 47052, 'sha256': '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2'}
ADDED_METHODS = ('test_child_gets_only_the_allowance_remaining_after_preparation_and_startup', 'test_expired_argument_validation_does_not_start_a_child', 'test_expired_direct_transport_without_planner_does_not_start_a_child', 'test_expired_serialization_does_not_start_a_child', 'test_isolated_reference_receives_original_deadline_after_admission', 'test_report_validation_expiry_cannot_return_success', 'test_startup_expiry_terminates_original_child_without_sending_work')
INSERT_OFFSET = 46288
ANCHOR = b'class AgentStoreDirectoryPermissionTests('
ADDITION = b'class AgentRunnerDeadlineTests(unittest.TestCase):\n    """One runner allowance covers request preparation and child execution."""\n\n    def reference(self, runner, timeout_ms):\n        from hepta.hia_program import verify_program\n        return runner.run_reference_batch(verify_program(add_program()),\n            [{"function": "transform", "arguments": [1]}],\n            timeout_ms=timeout_ms, memory_bytes=256 << 20)\n\n    def test_expired_argument_validation_does_not_start_a_child(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        original_validate = runner.validate_cases\n        observed_ns, validated = [1_000_000_000], []\n\n        def validate(signatures, cases):\n            result = original_validate(signatures, cases)\n            validated.append(result)\n            observed_ns[0] += 20_000_000\n            return result\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: observed_ns[0])),\n              patch.object(runner, "validate_cases", side_effect=validate),\n              patch.object(runner.subprocess, "Popen", side_effect=AssertionError("expired child started"))):\n            result = runner.run_native_batch(b"unexecuted artifact",\n                {"transform": {"params": ["u8"], "returns": ["u8"]}},\n                [{"function": "transform", "arguments": [1]}], timeout_ms=10)\n        self.assertEqual(validated, [0])\n        self.assertEqual(result["status"], "budget_exceeded")\n        self.assertFalse(result["started"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertEqual(result["wall_ns"], "20000000")\n        self.assertIsNone(result["report"])\n\n    def test_expired_direct_transport_without_planner_does_not_start_a_child(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        # Real sealed descriptors are used, but these synthetic bytes must never\n        # be executed. Both the legacy and native owner routes must stop here.\n        for protocol in (3, 5):\n            observed_ns, prepared = [1_000_000_000], []\n\n            def prepare(*arguments):\n                prepared.append(arguments[-1])\n                observed_ns[0] += 20_000_000\n                return ["unexecuted"], b"unsubmitted", {}\n\n            with (self.subTest(protocol=protocol),\n                  patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: observed_ns[0])),\n                  patch.object(runner, "_direct_call_transport", side_effect=prepare),\n                  patch.object(runner, "_run_owned_process", side_effect=AssertionError("expired child started")),\n                  patch.object(runner, "_observe_native_direct_owner", side_effect=AssertionError("expired owner started"))):\n                result = runner._run_direct_cases(b"unexecuted artifact", b"unexecuted owner",\n                    {"transform": {"params": ["u8"], "returns": ["u8"]}},\n                    [{"function": "transform", "arguments": [1]}], [[]], Path.cwd(),\n                    256 << 20, 1_010_000_000, protocol, 0, 1)\n            self.assertEqual(prepared, [None])\n            self.assertEqual(result, (None, bytearray(), bytearray(), True, []))\n\n    def test_isolated_reference_receives_original_deadline_after_admission(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner, hia_native_helpers, hia_scalar_reference_native\n        observed_ns, seen = [1_000_000_000], []\n        evaluator = SimpleNamespace(isolated_standalone_version=lambda _image: 1,\n                                    image_sha256="e" * 64)\n        admitted = object()\n\n        def admit(*_arguments, **_options):\n            observed_ns[0] += 25_000_000\n            return admitted\n\n        def run(*arguments, **options):\n            seen.append((arguments[0], options["deadline"], observed_ns[0]))\n            # This is a routing control: no native executable is run and no\n            # successful native/reference receipt is synthesized.\n            return None, b"", b"", True\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: observed_ns[0])),\n              patch.object(hia_scalar_reference_native, "selected_scalar_reference", return_value=evaluator),\n              patch.object(hia_native_helpers, "pinned_reference_executable", return_value=(b"unexecuted", "f" * 64)),\n              patch.object(hia_native_helpers, "pinned_owned_reference_executable", return_value=None),\n              patch.object(runner, "_direct_reference_program", side_effect=admit),\n              patch.object(runner, "_run_reference_direct", side_effect=run),\n              patch.object(runner.subprocess, "Popen", side_effect=AssertionError("routing control started child"))):\n            result = self.reference(runner, 100)\n        self.assertEqual(seen, [(admitted, 1_100_000_000, 1_025_000_000)])\n        self.assertEqual(result["status"], "budget_exceeded")\n        self.assertFalse(result["started"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertIsNone(result["report"])\n\n    def test_expired_serialization_does_not_start_a_child(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        original_wire = runner.wire\n        observed_ns = [1_000_000_000]\n\n        def prepare(value):\n            payload = original_wire(value)\n            observed_ns[0] += 20_000_000\n            return payload\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: observed_ns[0])),\n              patch.object(runner, "wire", side_effect=prepare),\n              patch.object(runner.subprocess, "Popen", side_effect=AssertionError("expired child started"))):\n            result = self.reference(runner, 10)\n        self.assertEqual(result["status"], "budget_exceeded")\n        self.assertFalse(result["started"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertEqual(result["wall_ns"], "20000000")\n        self.assertIsNone(result["report"])\n\n    def test_child_gets_only_the_allowance_remaining_after_preparation_and_startup(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        original_wire, original_popen = runner.wire, subprocess.Popen\n        actual_clock, offset, timeouts = time.monotonic_ns, [0], []\n\n        def prepare(value):\n            payload = original_wire(value)\n            offset[0] += 100_000_000\n            return payload\n\n        def start(*args, **kwargs):\n            child = original_popen(*args, **kwargs)\n            original_communicate = child.communicate\n            offset[0] += 50_000_000\n\n            def communicate(*arguments, **options):\n                timeouts.append(options.get("timeout"))\n                return original_communicate(*arguments, **options)\n\n            child.communicate = communicate\n            return child\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: actual_clock() + offset[0])),\n              patch.object(runner, "wire", side_effect=prepare),\n              patch.object(runner.subprocess, "Popen", side_effect=start)):\n            result = self.reference(runner, 1000)\n        self.assertEqual(result["status"], "returned", result)\n        self.assertTrue(result["report"]["complete"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertGreater(timeouts[0], 0)\n        self.assertLessEqual(timeouts[0], 0.85)\n\n    def test_startup_expiry_terminates_original_child_without_sending_work(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        original_popen, actual_clock = subprocess.Popen, time.monotonic_ns\n        offset, payloads, children = [0], [], []\n\n        def start(*args, **kwargs):\n            child = original_popen(*args, **kwargs)\n            children.append(child)\n            original_communicate = child.communicate\n            offset[0] += 2_000_000_000\n\n            def communicate(*arguments, **options):\n                payloads.append(arguments[0] if arguments else options.get("input"))\n                return original_communicate(*arguments, **options)\n\n            child.communicate = communicate\n            return child\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: actual_clock() + offset[0])),\n              patch.object(runner.subprocess, "Popen", side_effect=start)):\n            result = self.reference(runner, 1000)\n        self.assertEqual(result["status"], "budget_exceeded", result)\n        self.assertTrue(result["started"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertTrue(all(payload is None for payload in payloads))\n        self.assertIsNotNone(children[0].poll())\n        self.assertGreaterEqual(int(result["wall_ns"]), 2_000_000_000)\n\n    def test_report_validation_expiry_cannot_return_success(self):\n        from types import SimpleNamespace\n        from hepta import hia_agent_runner as runner\n        original_loads, actual_clock = runner.json.loads, time.monotonic_ns\n        offset, validated = [0], []\n\n        def decode(*arguments, **options):\n            value = original_loads(*arguments, **options)\n            if (type(value) is dict and\n                    value.get("schema") == "hepta.hia.agent.reference-observation.v1"):\n                validated.append(value["complete"])\n                offset[0] += 2_000_000_000\n            return value\n\n        with (patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: actual_clock() + offset[0])),\n              patch.object(runner.json, "loads", side_effect=decode)):\n            result = self.reference(runner, 1000)\n        self.assertEqual(validated, [True])\n        self.assertEqual(result["status"], "budget_exceeded", result)\n        self.assertTrue(result["started"])\n        self.assertTrue(result["termination_confirmed"])\n        self.assertEqual(result["returncode"], 0)\n        self.assertIsNone(result["report"])\n        self.assertGreaterEqual(int(result["wall_ns"]), 2_000_000_000)\n\n\n'
_EXECUTED_PATH = Path(__file__)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("deadline caller relation requires exact bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def verify_executed_source(raw):
    if (type(raw) is not bytes or raw != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError("deadline caller imported another complete source relation")


# Exact fixture-only successor of the complete 57,234-byte A2 caller.
# The original 47,052-byte endpoint and seven-method insertion stay fixed.
PRE_FIXTURE = {'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769'}
FIXTURE_SPLICES = ((34990, 34990, b'        _base, _candidate, baseline, build, receipts = self.build_pair(\n            document=looping, candidate=looping, workload=workload,\n            budget={"max_total_wall_ms": 3000, "max_native_wall_ms": 1000})\n        frozen = next(row["response"]["result"] for row in reversed(self.client.records)\n                      if row["tool"] == "hia_context")\n', b'        budget = {"max_total_wall_ms": 3000, "max_native_wall_ms": 1000}\n        self.session.freeze(workload, budget=budget)\n        program = self.session.import_program(looping)\n        frozen = self.session.freeze(workload, baseline=program, budget=budget)\n        # Both sides are the same loop. Build it once in the target context so\n        # duplicate fixture work cannot consume the reference runner\'s budget.\n        # Verification, emission and the independent encoding check still run\n        # inside that original three-second context; no old receipt is reused.\n        check = self.session.verify(program)\n        build = self.session.emit(program, receipts=[check["verification_receipt"]])\n        encoding = self.session.encoding(program, build)\n        receipts = [check["verification_receipt"], encoding["verification_receipt"]]\n'), (38398, 38886, b'            evaluation = self.session.evaluate(baseline, build, receipts=receipts)\n', b'            evaluation = self.session.evaluate(build, build, receipts=receipts)\n'), (39525, 40010, b'        _base, _candidate, baseline, build, receipts = self.build_pair(\n            budget={"max_total_wall_ms": 3000, "max_native_wall_ms": 1000})\n', b'        budget = {"max_total_wall_ms": 3000, "max_native_wall_ms": 1000}\n        workload = exhaustive_u8_workload()\n        self.session.freeze(workload, budget=budget)\n        program = self.session.import_program(add_program())\n        self.session.freeze(workload, baseline=program, budget=budget)\n        # One valid artifact suffices for both sides of the expired request.\n        # Issue every native artifact and receipt in this new bounded context.\n        check = self.session.verify(program)\n        build = self.session.emit(program, receipts=[check["verification_receipt"]])\n        encoding = self.session.encoding(program, build)\n        receipts = [check["verification_receipt"], encoding["verification_receipt"]]\n'), (40358, 41425, b'                baseline_artifact=baseline["native_artifact"], candidate_artifact=build["native_artifact"],\n', b'                baseline_artifact=build["native_artifact"], candidate_artifact=build["native_artifact"],\n'))


def fixture_predecessor(raw):
    if pin(raw) != CURRENT:
        raise ValueError("deadline fixture current complete module differs")
    restored, position = bytearray(), 0
    for old_offset, new_offset, before, after in FIXTURE_SPLICES:
        if (type(old_offset) is not int or type(new_offset) is not int
                or new_offset < position or raw[new_offset:new_offset + len(after)] != after):
            raise ValueError("deadline fixture exact inverse splice differs")
        restored.extend(raw[position:new_offset])
        restored.extend(before)
        position = new_offset + len(after)
    restored.extend(raw[position:])
    restored = bytes(restored)
    if pin(restored) != PRE_FIXTURE:
        raise ValueError("deadline fixture inverse lost the complete A2 endpoint")
    replay, position = bytearray(), 0
    for old_offset, new_offset, before, after in FIXTURE_SPLICES:
        if old_offset < position or restored[old_offset:old_offset + len(before)] != before:
            raise ValueError("deadline fixture exact forward splice differs")
        replay.extend(restored[position:old_offset])
        replay.extend(after)
        position = old_offset + len(before)
    replay.extend(restored[position:])
    if bytes(replay) != raw:
        raise ValueError("deadline fixture forward replay differs from physical source")
    return restored, {
        "schema": "hepta.hia.agent-deadline-fixture-source-relation.v1",
        "physical_current": dict(CURRENT),
        "complete_pre_fixture": dict(PRE_FIXTURE),
        "fixture_methods": [
            "test_reference_loop_cannot_restart_or_overrun_frozen_context_deadline",
            "test_expired_evaluation_is_rejected_before_any_reference_or_native_runner"],
        "complete_inverse_and_forward_replay_verified": True,
        "original_three_second_allowances_retained": True,
        "original_created_ns_and_wall_window_assertions_retained": True,
        "fixture_artifacts_created_in_original_context": True,
        "prior_projection_is_physical_source": False,
        "current_product_execution_qualified": False,
    }


def predecessor(raw):
    physical = raw
    raw, fixture_review = fixture_predecessor(raw)
    if pin(raw) != PRE_FIXTURE:
        raise ValueError("deadline caller pre-fixture complete module differs")
    end = INSERT_OFFSET + len(ADDITION)
    if (len(ADDITION) != 10182 or raw[INSERT_OFFSET:end] != ADDITION
            or not raw[end:].startswith(ANCHOR) or raw.count(ADDITION) != 1):
        raise ValueError("deadline caller exact seven-method addition differs")
    prior = raw[:INSERT_OFFSET] + raw[end:]
    if pin(prior) != PRIOR or not prior[INSERT_OFFSET:].startswith(ANCHOR):
        raise ValueError("deadline caller inverse did not restore the complete prior module")
    if prior[:INSERT_OFFSET] + ADDITION + prior[INSERT_OFFSET:] != raw:
        raise ValueError("deadline caller forward replay differs from the complete current module")
    return prior, {
        "schema": "hepta.hia.agent-deadline-caller-source-relation.v1",
        "path": CALLER, "physical_current": dict(CURRENT),
        "complete_predecessor": dict(PRIOR),
        "exact_additional_test_class": "AgentRunnerDeadlineTests",
        "exact_additional_test_methods": list(ADDED_METHODS),
        "additional_test_bytes": len(ADDITION),
        "complete_inverse_and_forward_replay_verified": True,
        "all_preexisting_source_bytes_retained": False,
        "all_preexisting_bytes_retained_after_exact_fixture_inverse": True,
        "fixture_source_relation": fixture_review,
        "physical_capture_rewritten": False,
        "prior_projection_is_physical_source": False,
        "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }
