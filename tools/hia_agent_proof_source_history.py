"""Exact additive proof-caller source relation; no test executes here.

The physical caller retains its two native-checker selection counterexamples.
Only a separately labelled historical source view removes their exact bytes.
Existing caller inventories, fixed fixtures and execution budgets stay intact.
"""
from hashlib import sha256
from pathlib import Path

SELF = "tools/hia_agent_proof_source_history.py"
CALLER = "tests/test_hia_agent_native_proof_contract.py"
CURRENT = {"bytes": 25975,
           "sha256": "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"}
PRIOR = {"bytes": 24953,
         "sha256": "cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03"}
ADDED_METHODS = (
    "test_cached_checker_selection_cannot_be_substituted",
    "test_cached_checker_requires_its_original_native_selection",
)
INSERT_OFFSET = 23578
ANCHOR = "    def test_cached_valid_shape_cannot_change_the_retained_checker_conclusion(self):\n".encode("ascii")
ADDITION = "    def test_cached_checker_selection_cannot_be_substituted(self):\n        candidate = self.prepare()\n        self.session.verify(candidate)\n        recorded = self.last_verification_call()\n        changed = deepcopy(recorded[\"response\"])\n        changed[\"result\"][\"checks\"][0][\"checker\"][\"native_selection_sha256\"] = \"0\" * 64\n        self.replace_cached_response(changed)\n        result = self.reject(\"hia_verify\", recorded[\"arguments\"])\n        self.assertEqual(result[\"error\"][\"code\"], \"E_HIA_PROOF_SCOPE\")\n\n    def test_cached_checker_requires_its_original_native_selection(self):\n        candidate = self.prepare()\n        self.session.verify(candidate)\n        recorded = self.last_verification_call()\n        changed = deepcopy(recorded[\"response\"])\n        del changed[\"result\"][\"checks\"][0][\"checker\"][\"native_selection_sha256\"]\n        self.replace_cached_response(changed)\n        result = self.reject(\"hia_verify\", recorded[\"arguments\"])\n        self.assertEqual(result[\"error\"][\"code\"], \"E_HIA_PROOF_SCOPE\")\n\n".encode("ascii")
_EXECUTED_PATH = Path(__file__)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("proof caller relation requires exact bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def verify_executed_source(raw):
    if (type(raw) is not bytes or raw != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError("proof caller imported another complete source relation")


def predecessor(raw):
    if pin(raw) != CURRENT:
        raise ValueError("proof caller current complete module differs")
    end = INSERT_OFFSET + len(ADDITION)
    if (len(ADDITION) != 1022 or raw[INSERT_OFFSET:end] != ADDITION
            or not raw[end:].startswith(ANCHOR)
            or raw.count(ADDITION) != 1):
        raise ValueError("proof caller exact two-method addition differs")
    prior = raw[:INSERT_OFFSET] + raw[end:]
    if pin(prior) != PRIOR or not prior[INSERT_OFFSET:].startswith(ANCHOR):
        raise ValueError("proof caller inverse did not restore the complete prior module")
    if prior[:INSERT_OFFSET] + ADDITION + prior[INSERT_OFFSET:] != raw:
        raise ValueError("proof caller forward replay differs from the complete current module")
    return prior, {
        "schema": "hepta.hia.agent-proof-caller-source-relation.v1",
        "path": CALLER, "physical_current": dict(CURRENT),
        "complete_predecessor": dict(PRIOR),
        "exact_additional_test_methods": list(ADDED_METHODS),
        "additional_test_bytes": len(ADDITION),
        "complete_inverse_and_forward_replay_verified": True,
        "all_preexisting_source_bytes_retained": True,
        "physical_capture_rewritten": False,
        "prior_projection_is_physical_source": False,
        "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }
