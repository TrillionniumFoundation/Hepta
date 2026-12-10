"""Exact package-only development inputs; fixtures grant no native execution."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import unittest
from unittest.mock import patch

from tools import hia_native_package_custody as custody
from tools import hia_component_input_custody as component
from tests import test_hia_native_package_custody as original_controls

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "tests/fixtures/hia_package_development_source_predecessor.json"
SOURCE = "tools/hia_native_package_custody.py"
SUFFIX_PROFILE = "tests/fixtures/hia_authoring_source_suffix_v1.json"
SUFFIX_PROFILE_PIN = {
    "bytes": 12579,
    "sha256": "72f00ce47ae97b4ffd50b26e7d27f7174f2e7b9a689f1472c260e89e4944aa27",
}
EXPECTED = (
    "examples/hia_bootstrap/cold_qualification_codec.hepta",
    "examples/hia_bootstrap/cold_report_admit.hepta",
    "examples/hia_bootstrap/multiversion_future_packer.hepta",
    "examples/hia_bootstrap/multiversion_intake_packer.hepta",
    "examples/hia_bootstrap/multiversion_measurement_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_build_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_owner_packer.hepta",
    "examples/hia_bootstrap/multiversion_prepare_proof_packer.hepta",
    "examples/hia_bootstrap/multiversion_probe_packer.hepta",
    "examples/hia_bootstrap/multiversion_retirement_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_generation_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_handles_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_identity_packer.hepta",
    "examples/hia_bootstrap/multiversion_runtime_numbers_packer.hepta",
    "tests/fixtures/hia_kernel_frame_boot.S",
    "tests/fixtures/hia_kernel_invlpg_qemu_boot.S",
    "tests/fixtures/hia_kernel_iretq_user_boot.S",
    "tests/fixtures/hia_kernel_irq_boot.S",
    "tests/fixtures/hia_kernel_tr_qemu_boot.S",
    "tests/x86_privileged_qemu/boot.S",
    "tools/hia_cell_bridge_entry.S",
    "tools/hia_core_unpack_transaction.S",
    "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "tools/hia_selfhost_borrowed_coordinator.S",
)


def identity(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def project(raw, profile, reverse):
    # Compose the exact naming successor with the retained development
    # relation. Original method bodies, endpoints and fixture stay unchanged.
    from tools.hia_native_package_source_history import rewrite
    from tools import hia_native_package_optional_target_successor as target_successor
    from tools import hia_native_package_development_successor as development_successor
    suffix_raw = (ROOT / SUFFIX_PROFILE).read_bytes()
    if identity(suffix_raw) != SUFFIX_PROFILE_PIN:
        raise ValueError("complete authoring suffix successor profile differs")
    suffix = json.loads(suffix_raw)["source_relations"][SOURCE]
    if reverse:
        raw = development_successor.classifier(raw, reverse=True)
        raw = target_successor.project(raw, reverse=True)
        raw = rewrite(raw, suffix, inverse=True)
    expected = profile["current_source" if reverse else "original_source"]
    if type(raw) is not bytes or identity(raw) != expected:
        raise ValueError("complete source differs from the finite custody relation")
    before = "new" if reverse else "old"
    after = "old" if reverse else "new"
    out, cursor = [], 0
    for hunk in profile["hunks"]:
        offset = hunk[before + "_offset"]
        prior = bytes.fromhex(hunk[before + "_hex"])
        replacement = bytes.fromhex(hunk[after + "_hex"])
        if offset < cursor or raw[offset:offset + len(prior)] != prior:
            raise ValueError("finite custody source hunk differs")
        out.extend((raw[cursor:offset], replacement))
        cursor = offset + len(prior)
    result = b"".join((*out, raw[cursor:]))
    if identity(result) != profile["original_source" if reverse else "current_source"]:
        raise ValueError("complete reconstructed custody source differs")
    if not reverse:
        result = rewrite(result, suffix)
        result = target_successor.project(result)
        result = development_successor.classifier(result)
    return result


class DevelopmentPackageCustodyTests(unittest.TestCase):
    setUp = original_controls.NativePackageCustodyTests.setUp
    git = original_controls.NativePackageCustodyTests.git
    commit = original_controls.NativePackageCustodyTests.commit
    capture = original_controls.NativePackageCustodyTests.capture
    _builder_fixture = original_controls.NativePackageCustodyTests._builder_fixture
    _verify_builder_fixture = original_controls.NativePackageCustodyTests._verify_builder_fixture

    def add_sources(self, names=EXPECTED):
        for name in names:
            self.captured[name] = ("data-only package fixture: " + name + "\n").encode()
        self.captured["MANIFEST.in"] = "".join(
            "include " + name + "\n" for name in names).encode()
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        self.names = tuple(sorted(self.captured))
        self.commit()
        return names

    def test_all_22_declared_sources_have_disjoint_complete_real_git_custody(self):
        self.add_sources()
        before = deepcopy(self.report)
        value = self.capture()
        self.assertEqual(self.report, before)
        self.assertEqual(set(value["development_package_inputs"]), set(EXPECTED))
        self.assertEqual(set(value["native_inputs"]), set(self.sources))
        self.assertEqual(value["optional_target_package_inputs"], {})
        domains = ("native_inputs", "optional_target_package_inputs",
                   "development_package_inputs", "host_package_and_authoring_inputs")
        self.assertEqual(sum(len(value[name]) for name in domains), len(self.captured))
        self.assertEqual(set().union(*(value[name] for name in domains)), set(self.captured))
        for name, row in value["development_package_inputs"].items():
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), self.captured[name])
            self.assertEqual(row["git_mode"], "100644")
            self.assertEqual(row["sha256"], sha256(self.captured[name]).hexdigest())
            self.assertEqual(row["bytes"], len(self.captured[name]))
        for name in ("development_package_is_native_qualified",
                     "optional_target_package_is_native_qualified",
                     "host_package_is_native_qualified", "whole_native_delivery_qualified"):
            self.assertIs(value[name], False)

    def test_each_name_requires_one_exact_manifest_line_and_package_membership(self):
        self.add_sources()
        for name in EXPECTED:
            line = ("include " + name + "\n").encode()
            for raw in (self.captured["MANIFEST.in"].replace(line, b""),
                        self.captured["MANIFEST.in"] + line):
                captured = {**self.captured, "MANIFEST.in": raw}
                with self.subTest(path=name, duplicate=raw.endswith(line)), self.assertRaisesRegex(
                        ValueError, "exact declared package member"):
                    self.capture(captured=captured)
            with self.subTest(path=name, omitted=True), self.assertRaisesRegex(
                    ValueError, "exact declared package member"):
                self.capture(names=tuple(n for n in self.names if n != name))

    def test_manifest_is_captured_immutable_explicit_and_canonical(self):
        self.add_sources()
        captured = {n: raw for n, raw in self.captured.items() if n != "MANIFEST.in"}
        with self.assertRaisesRegex(ValueError, "captured package manifest"):
            self.capture(captured=captured, names=tuple(sorted(captured)))
        for suffix in (b"recursive-include examples *.hepta\n",
                       b"include examples//policy.hepta\n",
                       b"include ../outside.hepta\n"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                self.capture(captured={**self.captured, "MANIFEST.in":
                                       self.captured["MANIFEST.in"] + suffix})
        with self.assertRaisesRegex(ValueError, "captured package manifest"):
            self.capture(captured={**self.captured, "MANIFEST.in":
                                   bytearray(self.captured["MANIFEST.in"])})

    def test_unknown_implementation_cannot_be_promoted_by_manifest_or_suffix(self):
        names = ("examples/hia_bootstrap/unknown_development.hepta",
                 "examples/hia_bootstrap/cold_qualification_codec.hia",
                 "tests/fixtures/unknown_boot.S", "tools/unknown_transaction.S",
                 "hepta/native/unknown_development.inc")
        self.add_sources(names)
        with self.assertRaisesRegex(ValueError, "absent from native authority"):
            self.capture()
        for name in names:
            selected = {n: raw for n, raw in self.captured.items()
                        if n not in names or n == name}
            with self.subTest(name=name), self.assertRaisesRegex(
                    ValueError, "absent from native authority"):
                self.capture(captured=selected, names=tuple(sorted(selected)))

    def test_each_package_only_source_remains_refused_by_both_native_builder_guards(self):
        self.add_sources()
        value = self._builder_fixture()
        ordinary = {n: raw for n, raw in self.captured.items() if n not in EXPECTED}
        accepted = self._verify_builder_fixture(value, captured=ordinary)
        self.assertEqual(set(accepted["native_inputs"]), set(self.sources))
        for name in EXPECTED:
            selected = {name: self.captured[name]}
            with self.subTest(path=name, guard="package"), self.assertRaisesRegex(
                    ValueError, "package-only development source is outside"):
                self._verify_builder_fixture(value, captured=selected)
            with self.subTest(path=name, guard="component"), self.assertRaisesRegex(
                    ValueError, "native implementation source is absent from cold authority"):
                component.capture_component_custody(
                    self.compiler, json.dumps(self.report).encode(), self.sources,
                    selected, root=self.root)

    def test_original_native_bytes_cannot_be_demoted_to_development(self):
        self.add_sources()
        self.sources.clear()
        with self.assertRaisesRegex(ValueError, "absent from native authority"):
            self.capture()
        self.sources["native/owner.hepta"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "original cold"):
            self.capture()

    def test_each_development_file_binds_hidden_bytes_and_all_permission_bits(self):
        self.add_sources()
        self.git("config", "core.filemode", "false")
        for name in EXPECTED:
            path = self.root / name
            for mode in (0o600, 0o640, 0o755, 0o4644):
                with self.subTest(path=name, mode=oct(mode)):
                    path.chmod(mode)
                    try:
                        with self.assertRaises(ValueError):
                            self.capture()
                    finally:
                        path.chmod(0o644)
            self.git("update-index", "--assume-unchanged", name)
            raw = path.read_bytes()
            try:
                path.write_bytes(raw + b"changed")
                self.assertEqual(self.git("status", "--porcelain", "--untracked-files=no"), b"")
                with self.subTest(path=name, hidden_bytes=True), self.assertRaises(ValueError):
                    self.capture()
            finally:
                path.write_bytes(raw)
                self.git("update-index", "--no-assume-unchanged", name)

    def test_symlink_hardlink_and_replaced_parent_are_refused(self):
        self.add_sources()
        name = EXPECTED[0]
        path = self.root / name
        raw = path.read_bytes()
        alias = self.root / "outside-original"
        path.rename(alias)
        path.symlink_to(alias)
        with self.assertRaises(ValueError):
            self.capture()
        path.unlink()
        alias.rename(path)
        alias = self.root / "hardlinked-original"
        os.link(path, alias)
        try:
            with self.assertRaises(ValueError):
                self.capture()
        finally:
            alias.unlink()
        parent = path.parent
        saved = self.root / "saved-source-parent"
        parent.rename(saved)
        parent.symlink_to(saved, target_is_directory=True)
        try:
            with self.assertRaises(ValueError):
                self.capture()
        finally:
            parent.unlink()
            saved.rename(parent)
        self.assertEqual(path.read_bytes(), raw)

    def test_late_during_git_capture_bytes_file_parent_and_mode_changes_are_refused(self):
        self.add_sources()
        name = EXPECTED[0]
        path = self.root / name
        original = custody._git_inputs
        for kind in ("bytes", "file-replace", "parent-replace", "mode"):
            raw = path.read_bytes()
            original_mode = stat.S_IMODE(path.stat().st_mode)
            moved = self.root / ("retained-" + kind)
            def change_after_git(root, captured):
                result = original(root, captured)
                if kind == "bytes":
                    path.write_bytes(raw + b"late")
                elif kind == "mode":
                    path.chmod(0o600)
                elif kind == "file-replace":
                    path.rename(moved)
                    path.write_bytes(raw)
                    path.chmod(original_mode)
                else:
                    path.parent.rename(moved)
                    shutil.copytree(moved, path.parent)
                return result
            try:
                with self.subTest(kind=kind), patch.object(
                        custody, "_git_inputs", side_effect=change_after_git), self.assertRaises(ValueError):
                    self.capture()
            finally:
                if kind == "parent-replace":
                    shutil.rmtree(path.parent)
                    moved.rename(path.parent)
                elif kind == "file-replace":
                    path.unlink()
                    moved.rename(path)
                else:
                    path.write_bytes(raw)
                    path.chmod(original_mode)

    def test_committed_revised_development_bytes_change_only_their_custody_identity(self):
        self.add_sources()
        before = self.capture()
        name = EXPECTED[0]
        self.captured[name] += b"new committed development source\n"
        (self.root / name).write_bytes(self.captured[name])
        self.commit()
        after = self.capture()
        self.assertEqual(before["native_inputs"], after["native_inputs"])
        self.assertNotEqual(before["host_source_head"], after["host_source_head"])
        self.assertNotEqual(before["development_package_inputs"][name],
                            after["development_package_inputs"][name])
        self.assertFalse(after["development_package_is_native_qualified"])

    def test_current_complete_manifest_is_classified_without_expanding_native_authority(self):
        from tools.build_hia_json_preflight import current_sources
        from tools.hia_selfhost_contract import SOURCE_FILES
        self.assertEqual(custody.DEVELOPMENT_PACKAGE_SOURCES, frozenset(EXPECTED))
        sources = current_sources()
        native = json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]
        cold = json.loads((ROOT / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").read_bytes())["files"]
        self.assertEqual(len(native), 1924)
        self.assertEqual(len(set(native)), 1924)
        self.assertEqual(len(cold), 1923)
        self.assertEqual(len(set(cold)), 1923)
        self.assertEqual(set(sources), set(native))
        self.assertEqual(set(native), set(cold) | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"})
        self.assertEqual(set(native) - set(cold), {"docs/HIA_SELFHOST_CORE_SUPPORT.json"})
        self.assertFalse(set(EXPECTED) & set(sources))
        self.assertFalse(set(EXPECTED) & custody.OPTIONAL_TARGET_SOURCES)
        names, captured = custody._inventory(ROOT, native_sources=sources)
        lines = (ROOT / "MANIFEST.in").read_text().splitlines()
        for name in EXPECTED:
            self.assertEqual(lines.count("include " + name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertIn(name, names)
            self.assertEqual(captured[name], (ROOT / name).read_bytes())
        outside = {name for name in captured if Path(name).suffix in custody.PACKAGE_SOURCE_SUFFIXES
                   and name not in sources and name not in custody.HOST_TRANSPORT_INCLUDES
                   and name not in custody.OPTIONAL_TARGET_SOURCES}
        self.assertEqual(outside, set(EXPECTED))
        for name in (PROFILE, "tests/test_hia_native_package_development.py",
                     "docs/HIA_PACKAGE_DEVELOPMENT_SOURCE_CUSTODY.md",
                     ".github/workflows/hia-native-package-custody.yml"):
            self.assertEqual(lines.count("include " + name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)

    def test_complete_finite_source_relation_preserves_every_other_original_body(self):
        profile = json.loads((ROOT / PROFILE).read_bytes())
        current = (ROOT / SOURCE).read_bytes()
        original = project(current, profile, True)
        self.assertEqual(project(original, profile, False), current)
        self.assertEqual(profile["original_commit"],
                         "d7f93ecb2bfae9bc4eca9e222703fbbf990c84ac")
        self.assertEqual(identity(original)["sha256"],
                         "fb9529fc273974e5bc218f7abd37d17fe3bf28b27988f840d3cf2ace90c6fca5")
        before = {node.name: ast.dump(node, include_attributes=False)
                  for node in ast.parse(original).body
                  if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        after = {node.name: ast.dump(node, include_attributes=False)
                 for node in ast.parse(current).body
                 if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        changed = {name for name in before if before[name] != after[name]}
        self.assertEqual(changed, {"capture_package_custody", "verify_package_build_inputs"})
        self.assertEqual(set(after) - set(before), {"_development_physical_sources"})
        for raw in (current + b"\n", current[:-1], bytearray(current)):
            with self.subTest(kind=type(raw).__name__), self.assertRaises(ValueError):
                project(raw, profile, True)
        changed_profile = deepcopy(profile)
        changed_profile["hunks"][0]["new_hex"] += "00"
        with self.assertRaises(ValueError):
            project(current, changed_profile, True)


if __name__ == "__main__":
    unittest.main()
