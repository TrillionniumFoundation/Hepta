"""Execute the original and explicit current installed-resource source domains."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from tests import hia_installed_resource_source_domains as subject

FIXTURE_PIN = {'bytes': 925515, 'sha256': '919273c9db1132a06d1f1c856ac6db1f6e3dd33b87649674a670daf045fa955b'}
HELPER_PIN = {'bytes': 23795, 'sha256': 'c2e70a4932f3c4901b478be0d3f0b0b5fae83f6df13bd875bd06531caca28868'}


class _PhysicalDomain:
    @classmethod
    def setUpClass(cls):
        cls.prepared = subject.Prepared(cls.domain, fixture_pin=FIXTURE_PIN,
                                        helper_pin=HELPER_PIN)
        cls.addClassCleanup(cls.prepared.close)

    def _original_method(self, method):
        result = self.prepared.run(method)
        # Preserve the complete child runner observations, including failures.
        sys.stdout.buffer.write(result.stdout)
        sys.stderr.buffer.write(result.stderr)
        sys.stdout.flush()
        sys.stderr.flush()
        self.assertEqual(result.returncode, 0,
                         (result.stdout + result.stderr).decode(errors="replace")[-16000:])


class OriginalInstalledResourceSourceTests(_PhysicalDomain, unittest.TestCase):
    """The unchanged whole 116672-byte test and all three original inputs."""
    domain = "original"


class CurrentInstalledResourceSourceTests(_PhysicalDomain, unittest.TestCase):
    """The same five methods, with exactly the three declared source changes."""
    domain = "current"


def _bind_method(method):
    def execute(self):
        self._original_method(method)
    execute.__name__ = method
    return execute


for _owner in (OriginalInstalledResourceSourceTests, CurrentInstalledResourceSourceTests):
    for _name in subject.METHODS:
        setattr(_owner, _name, _bind_method(_name))
del _owner, _name


class InstalledResourceSourceCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw, mode = subject.physical(subject.ROOT / subject.FIXTURE)
        assert subject.pin(raw) == FIXTURE_PIN and mode == 0o644
        cls.relation = json.loads(raw, object_pairs_hook=subject.pairs)
        names = (set(cls.relation["additional_support"])
                 | set(cls.relation["support_authorities"]["source_programs"])
                 | set(subject.SOURCE_INPUTS) | {subject.ORIGINAL_TEST}
                 | set(cls.relation["support_authorities"]["aarch64_selected"])
                 | set(cls.relation["support_authorities"]["python_package_selected"]))
        cls.sources = {name: subject.physical(subject.ROOT / name) for name in sorted(names)}
        cls.extra = subject.expected_support(cls.relation, cls.sources)

    def test_complete_three_original_inputs_and_test_have_full_byte_inverses(self):
        self.assertEqual(set(self.relation["source_inputs"]), set(subject.SOURCE_INPUTS))
        for name in subject.SOURCE_INPUTS:
            row = self.relation["source_inputs"][name]
            with self.subTest(source=name):
                current = self.sources[name][0]
                original = subject.inverse(current, row)
                self.assertEqual(subject.splice(original, row["splices"]), current)
                self.assertEqual(subject.blob(original), row["original_git_blob"])
        original = self.sources[subject.ORIGINAL_TEST][0]
        self.assertEqual(subject.pin(original), subject.ORIGINAL_TEST_PIN)
        current = subject.current_program(original, self.extra)
        self.assertEqual(subject.inverse(current, self.relation["current_test"]), original)
        self.assertEqual(len(self.relation["current_test"]["splices"]), 3)
        self.assertEqual(subject.original_methods(original), subject.METHODS)
        self.assertEqual(subject.original_methods(current), subject.METHODS)

    def test_support_expectation_is_independent_of_the_manifest_under_test(self):
        independent = dict(self.sources)
        independent.pop("MANIFEST.in")
        self.assertEqual(subject.expected_support(self.relation, independent), self.extra)
        independent["MANIFEST.in"] = (b"include unrelated/forged\n", 0o644)
        self.assertEqual(subject.expected_support(self.relation, independent), self.extra)
        self.assertEqual(len(self.relation["additional_support"]), 1502)
        self.assertEqual(self.extra[-len(subject.NEW_TEST_SUPPORT):], subject.NEW_TEST_SUPPORT)
        self.assertEqual(len(self.extra), len(set(self.extra)))

    def test_each_independent_group_rejects_changed_bytes_modes_and_missing_members(self):
        representatives = {}
        for name, row in self.relation["additional_support"].items():
            representatives.setdefault(row["group"], name)
        self.assertEqual(set(representatives), {
            "current-source-files", "darwin-original-tree",
            "aarch64-original-source-distribution", "python-package",
            "current-consumer", "current-ci-declaration", "source-authority-program",
        })
        for group, name in representatives.items():
            raw, mode = self.sources[name]
            for mutation in ("bytes", "mode", "missing"):
                with self.subTest(group=group, mutation=mutation):
                    values = dict(self.sources)
                    if mutation == "bytes":
                        values[name] = (raw + b"\n", mode)
                    elif mutation == "mode":
                        values[name] = (raw, 0o600)
                    else:
                        values.pop(name)
                    with self.assertRaises((ValueError, KeyError)):
                        subject.expected_support(self.relation, values)

    def test_unknown_support_group_and_self_reference_are_rejected(self):
        value = deepcopy(self.relation)
        name = next(iter(value["additional_support"]))
        value["additional_support"][name]["group"] = "manifest-said-so"
        with self.assertRaisesRegex(ValueError, "unsupported source group"):
            subject.expected_support(value, self.sources)
        value = deepcopy(self.relation)
        name = next(name for name, row in value["additional_support"].items()
                    if row["group"] == "current-consumer")
        value["additional_support"][name]["consumers"] = [{
            "path": name, "needle": name}]
        with self.assertRaisesRegex(ValueError, "not independent"):
            subject.expected_support(value, self.sources)

        value = deepcopy(self.relation)
        name = next(name for name, row in value["additional_support"].items()
                    if row["group"] == "current-consumer")
        value["additional_support"][name]["group"] = "source-authority-program"
        with self.assertRaisesRegex(ValueError, "source authority program is not declared"):
            subject.expected_support(value, self.sources)

    def test_optional_a64_compiler_stays_packaged_and_outside_linux_worker_identity(self):
        role_names = ("COMPILER_BUILD_FILES", "NATIVE_SOURCE_FILES",
                      "SOURCE_BUILD_FILES", "PUBLICATION_BUILD_FILES")
        roles = subject.constants(self.sources["hepta/hia_agent_contract.py"][0], role_names)
        shared = subject.constants(self.sources["tools/hia_selfhost_contract.py"][0],
                                   ("SOURCE_FILES",))["SOURCE_FILES"]
        self.assertEqual(roles["COMPILER_BUILD_FILES"], (
            "examples/hia_bootstrap/core_json_cli_packer.hepta",
            subject.OPTIONAL_COMPILER))
        self.assertNotIn(subject.OPTIONAL_COMPILER, shared)
        for name in role_names[1:]:
            self.assertNotIn(subject.OPTIONAL_COMPILER, roles[name])
        self.assertNotIn(subject.OPTIONAL_COMPILER, self.extra)

    def test_unknown_whole_program_bytes_cannot_enter_either_source_relation(self):
        original = self.sources[subject.ORIGINAL_TEST][0]
        with self.assertRaisesRegex(ValueError, "original full test bytes"):
            subject.current_program(original + b"\n", self.extra)
        for name in subject.SOURCE_INPUTS:
            with self.subTest(source=name):
                with self.assertRaisesRegex(ValueError, "complete current source"):
                    subject.inverse(self.sources[name][0] + b"\n",
                                    self.relation["source_inputs"][name])

    def test_duplicate_authority_keys_and_unsafe_names_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            json.loads('{"source": 1, "source": 2}', object_pairs_hook=subject.pairs)
        for name in ("../escape", "/absolute", "x/../escape", "x//y", "./x", ""):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    subject.source_name(name)

    def test_live_source_rechecks_reject_replacement_truncation_mode_and_directory_changes(self):
        for mutation in ("bytes", "truncate", "mode", "replace", "directory"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory(
                    prefix="hia-resource-source-drift-") as temporary:
                root = Path(temporary)
                parent = root / "source"
                parent.mkdir()
                path = parent / "input.py"
                path.write_bytes(b"source = 1\n")
                path.chmod(0o644)
                before = subject.physical_record(path)
                captured = {"source/input.py": before[:2]}
                identities = {"source/input.py": before[2]}
                subject.verify_snapshot(root, captured, identities)
                if mutation == "bytes":
                    path.write_bytes(b"source = 2\n")
                elif mutation == "truncate":
                    path.write_bytes(b"")
                elif mutation == "mode":
                    path.chmod(0o600)
                elif mutation == "replace":
                    replacement = parent / "replacement"
                    replacement.write_bytes(before[0])
                    replacement.chmod(before[1])
                    os.replace(replacement, path)
                else:
                    parent.rename(root / "retained")
                    parent.mkdir()
                    path.write_bytes(before[0])
                    path.chmod(before[1])
                with self.assertRaises(ValueError):
                    subject.verify_snapshot(root, captured, identities)

    def test_physical_sources_refuse_symlink_and_hardlink_aliases(self):
        with tempfile.TemporaryDirectory(prefix="hia-resource-link-drift-") as temporary:
            root = Path(temporary)
            source = root / "original"
            source.write_bytes(b"source\n")
            source.chmod(0o644)
            subject.physical(source)
            symlink = root / "symlink"
            symlink.symlink_to(source)
            with self.assertRaises(ValueError):
                subject.physical(symlink)
            hardlink = root / "hardlink"
            os.link(source, hardlink)
            with self.assertRaises(ValueError):
                subject.physical(hardlink)
            with self.assertRaises(ValueError):
                subject.physical(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
