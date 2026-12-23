"""Inert retained-observation controls; no HIA image or compiler is loaded."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "hepta" / "hia_module_core_observation.py"
SPEC = importlib.util.spec_from_file_location("isolated_core_observation", SOURCE)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ObservationControls(unittest.TestCase):
    def setUp(self):
        raw = b'{"schema":"hepta.hia.program.v9","fixture":"inert"}'
        self.program = SimpleNamespace(canonical_bytes=raw, sha256=sha256(raw).hexdigest())
        self.binding = {
            "manifest_sha256": "a" * 64,
            "scope": {"execution_authority": False, "native_core_helpers": 1},
        }
        self.observation = {
            "schema": MODULE.OBSERVATION_SCHEMA,
            "observation_scope": "0123456789abcdef" * 2,
            "invocation": 1,
            "canonical_core_sha256": self.program.sha256,
            "canonical_bytes": len(raw),
            "native_entry_completed": True,
            "return_status": 0,
            "owner_binding": deepcopy(self.binding),
            "hosted_declaration_or_body_policy_used": False,
            "receipt_authorizes_execution": False,
        }

    def matches(self, observation=None, *, binding=None, program=None):
        return MODULE.matches_core_observation(
            self.observation if observation is None else observation,
            self.program if program is None else program,
            self.binding if binding is None else binding,
        )

    def test_exact_subject_and_binding_are_admitted_without_mutation(self):
        before = deepcopy((self.observation, self.binding))
        self.assertIs(self.matches(), True)
        self.assertEqual(before, (self.observation, self.binding))

    def test_scope_is_exact_lowercase_128_bit_text(self):
        for bad in (None, 1, True, b"0" * 32, "", "0" * 31, "0" * 33,
                    "A" * 32, "g" * 32, "0" * 32 + "\n"):
            with self.subTest(bad=bad):
                self.observation["observation_scope"] = bad
                self.assertIs(self.matches(), False)

    def test_invocation_bounds_and_exact_integer_type(self):
        for good in (1, 0xffffffffffffffff):
            self.observation["invocation"] = good
            self.assertIs(self.matches(), True)
        for bad in (0, -1, 1 << 64, True, False, 1.0, "1", None):
            with self.subTest(bad=bad):
                self.observation["invocation"] = bad
                self.assertIs(self.matches(), False)

    def test_every_field_is_required_and_extra_fields_are_refused(self):
        for name in self.observation:
            with self.subTest(name=name):
                altered = deepcopy(self.observation)
                del altered[name]
                self.assertIs(self.matches(altered), False)
        altered = deepcopy(self.observation)
        altered["qualified"] = True
        self.assertIs(self.matches(altered), False)

    def test_non_dictionary_and_dictionary_subclass_are_refused(self):
        class Derived(dict):
            pass
        for bad in ([], (), "", 0, Derived(self.observation)):
            with self.subTest(kind=type(bad).__name__):
                self.assertIs(self.matches(bad), False)
        self.assertIs(MODULE.matches_core_observation(None, self.program, self.binding), False)

    def test_exact_schema_and_core_identity(self):
        for name, bad in (("schema", "hepta.hia.module-v9-native-core-observation.v2"),
                          ("canonical_core_sha256", "b" * 64),
                          ("canonical_core_sha256", self.program.sha256.upper())):
            with self.subTest(name=name, bad=bad):
                altered = deepcopy(self.observation)
                altered[name] = bad
                self.assertIs(self.matches(altered), False)
        other = SimpleNamespace(canonical_bytes=self.program.canonical_bytes,
                                sha256="c" * 64)
        self.assertIs(self.matches(program=other), False)

    def test_byte_count_is_exact_and_not_a_boolean_or_float(self):
        count = len(self.program.canonical_bytes)
        for bad in (count - 1, count + 1, 0, True, float(count), str(count), None):
            with self.subTest(bad=bad):
                self.observation["canonical_bytes"] = bad
                self.assertIs(self.matches(), False)
        altered = deepcopy(self.observation)
        altered["canonical_bytes"] = count
        other = SimpleNamespace(canonical_bytes=self.program.canonical_bytes + b" ",
                                sha256=self.program.sha256)
        self.assertIs(self.matches(altered, program=other), False)

    def test_completion_and_authority_flags_have_exact_boolean_values(self):
        for name, values in (
            ("native_entry_completed", (False, 1, 1.0, "true", None)),
            ("hosted_declaration_or_body_policy_used", (True, 0, 0.0, "false", None)),
            ("receipt_authorizes_execution", (True, 0, 0.0, "false", None)),
        ):
            for bad in values:
                with self.subTest(name=name, bad=bad):
                    altered = deepcopy(self.observation)
                    altered[name] = bad
                    self.assertIs(self.matches(altered), False)

    def test_native_status_is_exact_zero_integer(self):
        for bad in (False, True, 0.0, 1, -1, "0", None):
            with self.subTest(bad=bad):
                self.observation["return_status"] = bad
                self.assertIs(self.matches(), False)

    def test_binding_uses_json_literal_identity_at_nested_depth(self):
        for bad in (True, 1.0, "1", None):
            with self.subTest(bad=bad):
                altered = deepcopy(self.observation)
                altered["owner_binding"]["scope"]["native_core_helpers"] = bad
                self.assertIs(self.matches(altered), False)
        for bad in (0, 0.0, None):
            with self.subTest(bad=bad):
                altered = deepcopy(self.observation)
                altered["owner_binding"]["scope"]["execution_authority"] = bad
                self.assertIs(self.matches(altered), False)

    def test_different_owner_or_scope_is_refused(self):
        for path, bad in (("manifest_sha256", "d" * 64), ("scope", {})):
            altered = deepcopy(self.observation)
            altered["owner_binding"][path] = bad
            self.assertIs(self.matches(altered), False)
        altered = deepcopy(self.observation)
        altered["owner_binding"]["extra"] = "retained"
        self.assertIs(self.matches(altered), False)

    def test_invalid_json_binding_never_matches_itself(self):
        cyclic = {}
        cyclic["self"] = cyclic
        for bad in ({"x": float("nan")}, {"x": float("inf")},
                    {"x": object()}, cyclic):
            altered = deepcopy(self.observation)
            altered["owner_binding"] = bad
            self.assertIs(self.matches(altered, binding=bad), False)

    def test_binding_key_order_is_not_execution_authority(self):
        self.observation["owner_binding"] = dict(reversed(tuple(self.binding.items())))
        self.assertIs(self.matches(), True)
        self.observation["receipt_authorizes_execution"] = True
        self.assertIs(self.matches(), False)


if __name__ == "__main__":
    unittest.main()
