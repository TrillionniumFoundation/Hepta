"""Synthetic selector guards and owned environment scopes; no native entry."""
from collections.abc import Mapping
from contextlib import contextmanager
import builtins
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tests.hia_owned_manifest_environment import owned_manifest_environment

from hepta import hia_arm64_object_validation as validator
from hepta import hia_arm64_scalar as scalar
from hepta import hia_native_helpers as helpers
from hepta import hia_program_aarch64_direct as direct
from tools import qualify_hia_mcp_author_closure as authors


def owned(key):
    return key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")


class GuardedEnvironment(Mapping):
    """Synthetic values only; reads of unrelated values are deliberate errors."""

    def __init__(self, rows, *, forbid_iteration=False):
        self._values = dict(rows)
        self._initial = dict(rows)
        self.forbid_iteration = forbid_iteration
        self.iterations = 0
        self.reads = []
        self.unowned_reads = 0
        self.items_calls = 0
        self.mutations = 0
        self.copy_clear_calls = 0

    def __iter__(self):
        self.iterations += 1
        if self.forbid_iteration:
            raise AssertionError("the earlier composition refusal must precede iteration")
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def __getitem__(self, key):
        if not owned(key):
            self.unowned_reads += 1
            raise AssertionError("an unrelated synthetic value was fetched")
        self.reads.append(key)
        return self._values[key]

    def items(self):
        self.items_calls += 1
        return super().items()

    def __setitem__(self, key, value):
        self.mutations += 1
        raise AssertionError("selector guards cannot mutate their input")

    def __delitem__(self, key):
        self.mutations += 1
        raise AssertionError("selector guards cannot delete their input")

    def copy(self):
        self.copy_clear_calls += 1
        raise AssertionError("selector guards cannot copy the full environment")

    def clear(self):
        self.copy_clear_calls += 1
        raise AssertionError("selector guards cannot clear the full environment")

    def assert_unchanged(self, case, *, expected_reads):
        case.assertEqual(self._values, self._initial)
        case.assertEqual(self.reads, expected_reads)
        case.assertEqual(self.unowned_reads, 0)
        case.assertEqual(self.items_calls, 0)
        case.assertEqual(self.mutations, 0)
        case.assertEqual(self.copy_clear_calls, 0)


def environment(active):
    # The similar-looking names are intentionally not owned selectors.
    return GuardedEnvironment([
        ("UNRELATED_SYNTHETIC_VALUE", object()),
        ("HEPTA_HIA_ZETA_MANIFEST", "z" if active else ""),
        ("HEPTA_HIA_EMPTY_MANIFEST", ""),
        ("HEPTA_HIA_ALPHA_MANIFEST", "a" if active else ""),
        ("HEPTA_HIA_ALMOST_MANIFEST_EXTRA", object()),
        ("OTHER_HEPTA_HIA_FAKE_MANIFEST", object()),
    ])


EXPECTED_READS = [
    "HEPTA_HIA_ZETA_MANIFEST",
    "HEPTA_HIA_EMPTY_MANIFEST",
    "HEPTA_HIA_ALPHA_MANIFEST",
]
SELECTED = "HEPTA_HIA_ALPHA_MANIFEST, HEPTA_HIA_ZETA_MANIFEST"


@contextmanager
def direct_environment(selected_environment):
    # The real function imports os locally. Intercept only that exact import;
    # leave sys.modules, the actual os module and its environ object untouched.
    original_import = builtins.__import__
    substitute = SimpleNamespace(environ=selected_environment)

    def limited_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "os" and level == 0 and globals is direct.__dict__:
            return substitute
        return original_import(name, globals, locals, fromlist, level)

    with patch.object(builtins, "__import__", new=limited_import):
        yield


class HostedSelectorEnvironmentTests(unittest.TestCase):
    def test_scalar_reads_only_owned_values_and_retains_sorted_truthy_refusal(self):
        for active in (False, True):
            with self.subTest(active=active):
                selected_environment = environment(active)
                with patch.object(scalar, "os", SimpleNamespace(environ=selected_environment)), \
                        patch.object(helpers, "core_arm64_composition_selected", return_value=False) as composition:
                    if active:
                        with self.assertRaises(scalar.MacOSArm64ScalarRejected) as error:
                            scalar._require_hosted_selection()
                        self.assertEqual(str(error.exception), "E_HIA_MACOS_ARM64_SCALAR: "
                            "this hosted profile does not accept native helper selections: " + SELECTED)
                    else:
                        self.assertIsNone(scalar._require_hosted_selection())
                    composition.assert_called_once_with()
                selected_environment.assert_unchanged(self, expected_reads=EXPECTED_READS)

        selected_environment = GuardedEnvironment(
            [("UNRELATED_SYNTHETIC_VALUE", object())], forbid_iteration=True)
        with patch.object(scalar, "os", SimpleNamespace(environ=selected_environment)), \
                patch.object(helpers, "core_arm64_composition_selected", return_value=True):
            with self.assertRaises(scalar.MacOSArm64ScalarRejected) as error:
                scalar._require_hosted_selection()
            self.assertEqual(str(error.exception), "E_HIA_MACOS_ARM64_SCALAR: "
                "this hosted profile does not accept the native Core ARM64 composition")
        self.assertEqual(selected_environment.iterations, 0)
        selected_environment.assert_unchanged(self, expected_reads=[])

    def test_direct_local_os_import_retains_sorted_truthy_refusal(self):
        for active in (False, True):
            with self.subTest(active=active):
                selected_environment = environment(active)
                with direct_environment(selected_environment):
                    if active:
                        with self.assertRaises(direct.HIAProgramAArch64DirectRejected) as error:
                            direct._reject_native_helper_selections()
                        self.assertEqual(str(error.exception), "E_HIA_PROGRAM_AARCH64_DIRECT: "
                            "this hosted profile does not accept native helper selections: " + SELECTED)
                    else:
                        self.assertIsNone(direct._reject_native_helper_selections())
                selected_environment.assert_unchanged(self, expected_reads=EXPECTED_READS)

    def test_validator_retains_identity_refusal_and_selection_short_circuit(self):
        for active, identity in ((False, {}), (True, {}),
                                 (False, {"native_helpers_sha256": "synthetic-owner"})):
            with self.subTest(active=active, selected_identity=bool(identity)):
                selected_environment = environment(active)
                with patch.object(validator, "os", SimpleNamespace(environ=selected_environment)), \
                        patch.object(validator, "native_helpers_identity", return_value=identity) as native_identity:
                    if active or identity:
                        with self.assertRaises(validator.Arm64ObjectUnsupported) as error:
                            validator._selection()
                        self.assertEqual(str(error.exception),
                            "E_HIA_ARM64_OBJECT_PROFILE: this independent hosted validator "
                            "does not accept selected native helpers")
                    else:
                        self.assertIsNone(validator._selection())
                    if active:
                        native_identity.assert_not_called()
                    else:
                        native_identity.assert_called_once_with()
                selected_environment.assert_unchanged(self, expected_reads=EXPECTED_READS)

    def test_author_capture_rejects_selector_presence_without_fetching_its_value(self):
        # Author admission is intentionally stricter than the three ARM guards:
        # even an empty owned selector is rejected before any source is read.
        for value in ("", "selected"):
            with self.subTest(value=value):
                selected_environment = GuardedEnvironment([
                    ("UNRELATED_SYNTHETIC_VALUE", object()),
                    ("HEPTA_HIA_ALPHA_MANIFEST", value),
                ])
                with patch.object(authors, "os", SimpleNamespace(environ=selected_environment)), \
                        patch.object(authors, "build_manifest", side_effect=AssertionError("source read")) as build:
                    with self.assertRaises(ValueError) as error:
                        authors.capture(Path("source-must-not-be-opened"), {})
                    self.assertEqual(str(error.exception),
                        "native selection is not admitted in the source-only author profile")
                    build.assert_not_called()
                selected_environment.assert_unchanged(self, expected_reads=[])


class OwnedEnvironmentProbe(Mapping):
    """Mutable only for synthetic owned keys, with observable fault injection."""

    def __init__(self):
        self.unrelated = object()
        self.lookalike = object()
        self._values = {
            "UNRELATED_SYNTHETIC_VALUE": self.unrelated,
            "HEPTA_HIA_ALPHA_MANIFEST": "original-alpha",
            "HEPTA_HIA_ALMOST_MANIFEST_EXTRA": self.lookalike,
            "HEPTA_HIA_BETA_MANIFEST": "",
        }
        self.iterations = 0
        self.reads = []
        self.writes = []
        self.deletes = []
        self.unowned_accesses = 0
        self.full_mapping_calls = 0
        self.fail_write = None
        self.fail_delete = None
        self.failure = RuntimeError("synthetic owned application failure")

    def __iter__(self):
        self.iterations += 1
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def _require_owned(self, key):
        if not owned(key):
            self.unowned_accesses += 1
            raise AssertionError("unrelated synthetic entry accessed")

    def __getitem__(self, key):
        self._require_owned(key)
        self.reads.append(key)
        return self._values[key]

    def __setitem__(self, key, value):
        self._require_owned(key)
        self.writes.append((key, value))
        if key == self.fail_write:
            self.fail_write = None
            raise self.failure
        self._values[key] = value

    def __delitem__(self, key):
        self._require_owned(key)
        self.deletes.append(key)
        if key == self.fail_delete:
            self.fail_delete = None
            raise self.failure
        del self._values[key]

    def items(self):
        self.full_mapping_calls += 1
        raise AssertionError("full environment items requested")

    def copy(self):
        self.full_mapping_calls += 1
        raise AssertionError("full environment copy requested")

    def clear(self):
        self.full_mapping_calls += 1
        raise AssertionError("full environment clear requested")

    def update(self, *args, **kwargs):
        self.full_mapping_calls += 1
        raise AssertionError("full environment update requested")

    def assert_contents(self, case, expected):
        observed = {key: self._values[key] for key in self._values if owned(key)}
        case.assertEqual(observed, expected)
        case.assertEqual(set(self._values), set(expected) | {
            "UNRELATED_SYNTHETIC_VALUE", "HEPTA_HIA_ALMOST_MANIFEST_EXTRA"})
        case.assertIs(self._values["UNRELATED_SYNTHETIC_VALUE"], self.unrelated)
        case.assertIs(self._values["HEPTA_HIA_ALMOST_MANIFEST_EXTRA"], self.lookalike)
        case.assertEqual(self.unowned_accesses, 0)
        case.assertEqual(self.full_mapping_calls, 0)


class UnreadableUpdates(Mapping):
    def __init__(self, keys):
        self.keys = tuple(keys)
        self.value_reads = 0
        self.failure = RuntimeError("synthetic update value failure")

    def __iter__(self):
        return iter(self.keys)

    def __len__(self):
        return len(self.keys)

    def __getitem__(self, key):
        self.value_reads += 1
        raise self.failure


ORIGINAL_OWNED = {
    "HEPTA_HIA_ALPHA_MANIFEST": "original-alpha",
    "HEPTA_HIA_BETA_MANIFEST": "",
}


class OwnedManifestEnvironmentTests(unittest.TestCase):
    def test_update_and_explicit_replace_preserve_distinct_entry_semantics(self):
        for replace_owned in (False, True):
            with self.subTest(replace_owned=replace_owned):
                selected_environment = OwnedEnvironmentProbe()
                replacement = {"HEPTA_HIA_ZETA_MANIFEST": "new-zeta"}
                with owned_manifest_environment(selected_environment, replacement,
                                                replace_owned=replace_owned):
                    expected = replacement if replace_owned else {**ORIGINAL_OWNED, **replacement}
                    selected_environment.assert_contents(self, expected)
                selected_environment.assert_contents(self, ORIGINAL_OWNED)

    def test_nested_update_and_replace_restore_their_own_entry_namespace(self):
        selected_environment = OwnedEnvironmentProbe()
        outer = {**ORIGINAL_OWNED, "HEPTA_HIA_ALPHA_MANIFEST": "outer-alpha"}
        with owned_manifest_environment(selected_environment,
                                        {"HEPTA_HIA_ALPHA_MANIFEST": "outer-alpha"}):
            selected_environment.assert_contents(self, outer)
            with owned_manifest_environment(selected_environment,
                    {"HEPTA_HIA_ZETA_MANIFEST": "inner-only"}, replace_owned=True):
                selected_environment.assert_contents(self, {"HEPTA_HIA_ZETA_MANIFEST": "inner-only"})
            selected_environment.assert_contents(self, outer)
            with owned_manifest_environment(selected_environment, {"HEPTA_HIA_GAMMA_MANIFEST": "inner-update"}):
                selected_environment.assert_contents(self, {**outer, "HEPTA_HIA_GAMMA_MANIFEST": "inner-update"})
            selected_environment.assert_contents(self, outer)
        selected_environment.assert_contents(self, ORIGINAL_OWNED)

    def test_body_exception_restores_owned_deletions_additions_and_values(self):
        for replace_owned in (False, True):
            with self.subTest(replace_owned=replace_owned):
                selected_environment = OwnedEnvironmentProbe()
                failure = RuntimeError("synthetic body failure")
                with self.assertRaises(RuntimeError) as caught:
                    with owned_manifest_environment(selected_environment,
                            {"HEPTA_HIA_ZETA_MANIFEST": "temporary"}, replace_owned=replace_owned):
                        del selected_environment["HEPTA_HIA_ZETA_MANIFEST"]
                        selected_environment["HEPTA_HIA_GAMMA_MANIFEST"] = "body-added"
                        selected_environment["HEPTA_HIA_ALPHA_MANIFEST"] = "body-changed"
                        raise failure
                self.assertIs(caught.exception, failure)
                selected_environment.assert_contents(self, ORIGINAL_OWNED)

    def test_partial_update_or_replace_application_failure_restores_owned_state(self):
        for operation in ("write", "delete"):
            with self.subTest(operation=operation):
                selected_environment = OwnedEnvironmentProbe()
                if operation == "write":
                    selected_environment.fail_write = "HEPTA_HIA_ZETA_MANIFEST"
                    updates = {"HEPTA_HIA_ALPHA_MANIFEST": "applied-before-failure",
                               "HEPTA_HIA_ZETA_MANIFEST": "must-fail"}
                else:
                    selected_environment.fail_delete = "HEPTA_HIA_BETA_MANIFEST"
                    updates = {"HEPTA_HIA_ZETA_MANIFEST": "never-applied"}
                with self.assertRaises(RuntimeError) as caught:
                    with owned_manifest_environment(selected_environment, updates,
                                                    replace_owned=operation == "delete"):
                        self.fail("application failure reached the body")
                self.assertIs(caught.exception, selected_environment.failure)
                if operation == "write":
                    self.assertEqual(selected_environment.writes[:2], list(updates.items()))
                else:
                    self.assertEqual(selected_environment.deletes[:2],
                                     ["HEPTA_HIA_ALPHA_MANIFEST", "HEPTA_HIA_BETA_MANIFEST"])
                selected_environment.assert_contents(self, ORIGINAL_OWNED)

    def test_invalid_update_key_is_rejected_before_any_value_or_environment_access(self):
        for invalid in ("UNRELATED_SYNTHETIC_VALUE", "HEPTA_HIA_ALMOST_MANIFEST_EXTRA", 1):
            with self.subTest(invalid=invalid):
                selected_environment = OwnedEnvironmentProbe()
                updates = UnreadableUpdates(["HEPTA_HIA_ALPHA_MANIFEST", invalid])
                with self.assertRaisesRegex(ValueError, "only owned HIA manifest selectors"):
                    with owned_manifest_environment(selected_environment, updates):
                        self.fail("invalid update entered the body")
                self.assertEqual(updates.value_reads, 0)
                self.assertEqual(selected_environment.iterations, 0)
                self.assertEqual(selected_environment.reads, [])
                self.assertEqual(selected_environment.writes, [])
                self.assertEqual(selected_environment.deletes, [])
                selected_environment.assert_contents(self, ORIGINAL_OWNED)

    def test_update_value_failure_occurs_before_environment_snapshot_or_mutation(self):
        selected_environment = OwnedEnvironmentProbe()
        updates = UnreadableUpdates(["HEPTA_HIA_ALPHA_MANIFEST"])
        with self.assertRaises(RuntimeError) as caught:
            with owned_manifest_environment(selected_environment, updates):
                self.fail("unreadable update entered the body")
        self.assertIs(caught.exception, updates.failure)
        self.assertEqual(updates.value_reads, 1)
        self.assertEqual(selected_environment.iterations, 0)
        self.assertEqual(selected_environment.reads, [])
        self.assertEqual(selected_environment.writes, [])
        self.assertEqual(selected_environment.deletes, [])
        selected_environment.assert_contents(self, ORIGINAL_OWNED)


if __name__ == "__main__":
    unittest.main()
