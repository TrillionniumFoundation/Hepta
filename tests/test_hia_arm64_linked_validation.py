"""Fresh original five obligations plus supplied static-function binding.

Only Python/Z3 and the owned validator child run. Retained A64 is never loaded.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from hepta import hia_arm64_linked_validation as linked
from hepta import hia_arm64_object_validation as original
from hepta.hia_arm64_final_image import TARGET
from tests.test_hia_arm64_final_image import ROOT, retained
from tools import check_hia_arm64_linked_function as command


class Arm64LinkedFunctionValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture, cls.final, cls.subjects = retained()

    def setUp(self):
        base = os.environ.get("HEPTA_HIA_ARM64_LINKED_EVIDENCE")
        if base:
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=base))
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-arm64-linked-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.name, self.core, self.obj = self.subjects[0]
        self.index = 0

    def validate(self, core=None, obj=None, final=None, **kwargs):
        index = self.index
        self.index += 1
        result = linked.validate_arm64_linked_function(
            self.core if core is None else core, self.obj if obj is None else obj,
            self.final if final is None else final, target=kwargs.pop("target", TARGET),
            profile=kwargs.pop("profile", linked.PROFILE),
            query_directory=self.root / ("queries-" + str(index)), **kwargs)
        (self.root / (str(index) + ".result.json")).write_text(
            json.dumps(result, sort_keys=True, indent=2) + "\n")
        return result

    def assert_validated(self, result):
        self.assertTrue(result["ok"], result.get("error", result.get("publication_error")))
        self.assertEqual(result["status"], "linked_function_smt_validated_not_executed")
        self.assertEqual(result["schema"], linked.SCHEMA)
        self.assertEqual(result["profile"], linked.PROFILE)
        self.assertTrue(result["final_function_bytes_bound"])
        self.assertEqual(result["checker_before"], result["checker_after"])
        nested = result["object_validation"]
        self.assertTrue(nested["ok"])
        self.assertEqual(nested["schema"], original.SCHEMA)
        self.assertEqual(nested["profile"], original.PROFILE)
        self.assertEqual([row["result"] for row in nested["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(nested["checker_before"], nested["checker_after"])
        self.assertEqual(nested["solver_before"], nested["solver_after"])
        self.assertIs(nested["scope"]["supplied_object_only"], True)
        for key in ("final_image_checked", "loaded_image_checked", "native_execution_observed",
                    "adopted", "whole_isa_proved", "whole_abi_proved"):
            self.assertIs(nested["scope"][key], False)
        for key, value in result["scope"].items():
            self.assertIs(value, False, key)
        self.assertEqual(nested["timeout_ms"], result["timeout_ms"])
        for row in nested["obligations"]:
            self.assertEqual(row["smt2_sha256"], sha256(row["smt2"].encode()).hexdigest())
            self.assertLessEqual(row["timeout_ms"], result["timeout_ms"])

    def test_all_eleven_retained_subjects_get_fresh_same_input_five_obligations(self):
        for name, core, obj in self.subjects:
            with self.subTest(name=name):
                result = self.validate(core, obj)
                self.assert_validated(result)
                self.assertEqual(result["input_sha256"], sha256(core).hexdigest())
                self.assertEqual(result["object_sha256"], sha256(obj).hexdigest())
                self.assertEqual(result["final_image_sha256"], sha256(self.final).hexdigest())
                self.assertEqual(result["linked_binding"]["object_sha256"], result["object_sha256"])
                self.assertEqual(result["linked_binding"]["final_image_sha256"], result["final_image_sha256"])

    def test_validator_consumes_supplied_bytes_without_hosted_reemission(self):
        with patch("hepta.hia_android_arm64_scalar.emit_android_arm64_scalar_object",
                   side_effect=AssertionError("producer used")), patch(
                   "hepta.hia_machine_aarch64_elf.write_elf_object",
                   side_effect=AssertionError("writer used")):
            result = self.validate()
        self.assert_validated(result)

    def test_matching_linkage_cannot_turn_a_refuted_core_into_approval(self):
        name, core, obj = next(row for row in self.subjects if row[0] == "hia_portable_constant_u64")
        document = json.loads(core)
        operations = document["functions"][0]["blocks"][0]["ops"]
        self.assertEqual(len(operations), 1)
        self.assertEqual(operations[0]["op"], "const")
        operations[0]["attrs"]["value"] = (operations[0]["attrs"]["value"] + 1) % (1 << 64)
        result = self.validate(json.dumps(document, sort_keys=True, separators=(",", ":")).encode(), obj)
        self.assertFalse(result["ok"])
        self.assertTrue(result["final_function_bytes_bound"])
        self.assertEqual(result["status"], "refuted")
        self.assertEqual([row["result"] for row in result["object_validation"]["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "sat"])
        self.assertEqual(result["claims"], {})

    def test_unsupported_final_profile_target_and_deadline_fail_before_solver(self):
        for kwargs in ({"final": self.final[:-1]}, {"profile": original.PROFILE},
                       {"profile": None}, {"target": "arm64-apple-macos13"}):
            with self.subTest(kwargs=list(kwargs)):
                result = self.validate(**kwargs)
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "unsupported")
                self.assertNotIn("object_validation", result)
        budget = original.Budget(100)
        budget.deadline = budget.started - 1
        result = linked._validate(self.core, self.obj, self.final, TARGET, linked.PROFILE, budget, None)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "ValidationDeadline")
        self.assertNotIn("object_validation", result)
        for timeout in (99, 60001, True):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                linked.validate_arm64_linked_function(self.core, self.obj, self.final,
                    target=TARGET, profile=linked.PROFILE, timeout_ms=timeout)

    def input_files(self):
        paths = {}
        for name, data in (("source", self.core), ("object", self.obj), ("final_image", self.final)):
            path = self.root / name
            path.write_bytes(data)
            paths[name] = path
        return paths

    def test_read_only_cli_retains_all_inputs_queries_and_original_owned_deadline(self):
        paths = self.input_files()
        pins = {name: sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}
        result = command.check(paths["source"], paths["object"], paths["final_image"],
            self.root / "cli", target=TARGET, profile=linked.PROFILE, expected_sha256=pins)
        self.assertTrue(result["ok"], result.get("error"))
        self.assert_validated(result["validation"])
        self.assertEqual(set(result["inputs"]), {"source", "object", "final_image"})
        for name, row in result["inputs"].items():
            self.assertEqual(row["sha256"], pins[name])
            self.assertEqual((self.root / "cli" / row["snapshot"]).read_bytes(), paths[name].read_bytes())
        self.assertEqual(result["owner_before"], result["owner_after"])
        self.assertEqual(result["process"]["returncode"], 0)
        self.assertTrue(result["process"]["leader_reaped"])
        self.assertTrue(result["process"]["cleanup_confirmed"])
        self.assertEqual(result["process"]["cleanup_budget_seconds"], 3.0)
        self.assertEqual(result["timeout_ms"], 15000)
        self.assertTrue(result["final_function_bytes_bound"])
        for key in ("compiler_invoked", "linker_invoked", "native_execution_observed",
                    "adopted", "loaded_image_checked", "execution_authority_granted",
                    "whole_final_executable_semantics_proved"):
            self.assertIs(result[key], False)
        raw = (self.root / "cli" / "attempt.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), result["published_receipt_sha256"])
        for module, location in result["import_locations"].items():
            self.assertTrue(Path(location).is_relative_to(ROOT / "hepta"), (module, location))
        self.assertEqual(len(list((self.root / "cli" / "queries" / "object").glob("*.smt2"))), 5)
        diagnostic = json.loads((self.root / "cli" / "queries" / "validation.json").read_bytes())
        self.assertFalse(diagnostic["ok"])
        self.assertFalse(diagnostic["finality"]["terminal"])

    def test_cli_pin_mismatch_is_retained_and_never_reaches_solver(self):
        paths = self.input_files()
        result = command.check(paths["source"], paths["object"], paths["final_image"],
            self.root / "wrong-pin", target=TARGET, profile=linked.PROFILE,
            expected_sha256={"final_image": "0" * 64})
        self.assertFalse(result["ok"])
        self.assertEqual(result["process"]["returncode"], 1)
        self.assertTrue(result["process"]["cleanup_confirmed"])
        self.assertNotIn("validation", result)
        self.assertFalse((self.root / "wrong-pin" / "queries").exists())
        self.assertIn("SHA256 differs", result["error"]["message"])
        self.assertEqual(result["inputs"]["final_image"]["sha256"], sha256(self.final).hexdigest())

    def test_cli_unknown_profile_and_exhausted_budget_start_no_child(self):
        paths = self.input_files()
        for index, options in enumerate(({"profile": original.PROFILE, "timeout_ms": 15000},
                                         {"profile": linked.PROFILE, "timeout_ms": 100})):
            result = command.check(paths["source"], paths["object"], paths["final_image"],
                self.root / ("no-child-" + str(index)), target=TARGET, **options)
            self.assertFalse(result["ok"])
            self.assertIs(result["process"]["started"], False)
            self.assertNotIn("worker_report", result)
            self.assertEqual(result["inputs"], {})

    def test_changed_checker_identity_cannot_keep_successful_object_proof(self):
        # Source drift is a refusal even after a real successful object proof.
        actual = linked._checker_identity
        count = 0

        def drifting(budget):
            nonlocal count
            result = actual(budget)
            count += 1
            if count == 2:
                result = deepcopy(result)
                result["sha256"] = "0" * 64
            return result

        with patch.object(linked, "_checker_identity", side_effect=drifting):
            result = self.validate()
        self.assertFalse(result["ok"])
        self.assertTrue(result["object_validation"]["ok"])
        self.assertEqual(result["claims"], {})
        self.assertIn("source identity changed", result["error"]["message"])


if __name__ == "__main__":
    unittest.main()
