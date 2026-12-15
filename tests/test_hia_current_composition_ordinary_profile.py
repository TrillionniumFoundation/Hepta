"""The current1913 interface is registered but cannot borrow old qualifications."""
from __future__ import annotations

import ast
from hashlib import sha256
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_composition_ordinary_profile as current

ROOT = Path(__file__).resolve().parents[1]
ENTRY_INVERSES = json.loads("{\"tools/hia_native_final_proof_consumer_prepare.py\":{\"before\":{\"bytes\":60957,\"sha256\":\"74b8012ee9936412b9df869e406ec7fe9a6a92db55990ceeac41abe19ed8c96b\",\"git_blob\":\"5afc800a99def7d78993403328e908f37e578f57\"},\"edits\":[[\"\\ndef run_borrowed(root=ROOT, *, suite=\\\"borrowed\\\"):\",\"\\ndef prepare_current_composition(root=ROOT, *, write=False):\\n    \\\"\\\"\\\"Explicit registered current1913 entry; absent complete bindings refuse.\\\"\\\"\\\"\\n    from tools import hia_current_composition_ordinary_profile as composition\\n    return composition.prepare(root, write=write)\\n\\n\\ndef run_borrowed(root=ROOT, *, suite=\\\"borrowed\\\"):\"],[\"    parser.add_argument(\\\"--suite\\\", choices=(\\\"borrowed\\\",))\\n\",\"    parser.add_argument(\\\"--suite\\\", choices=(\\\"borrowed\\\",))\\n    parser.add_argument(\\\"--native-source-profile\\\",\\n                        choices=(\\\"native-current-composition-1913-v1\\\",))\\n\"],[\"    result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)\\n\",\"    require(not (args.native_source_profile and args.suite),\\n            \\\"current composition selection cannot run a historical suite\\\")\\n    if args.native_source_profile:\\n        result = prepare_current_composition(args.root, write=args.write)\\n    else:\\n        result = run_borrowed(args.root, suite=args.suite) if args.suite else prepare(args.root, write=args.write)\\n\"]]},\"tools/verify_hia_current_constructor_components.py\":{\"before\":{\"bytes\":9788,\"sha256\":\"32c1ceaf82777060bd2d5e28f6005464a9dbd619bea0328afebc41d53fad45de\",\"git_blob\":\"105a77a081f22436ad79f19a2a1aaff48fc6d6dc\"},\"edits\":[[\"    parser.add_argument(\\\"--native-input-profile\\\", choices=binding.NATIVE_INPUT_PROFILES,\\n\",\"    parser.add_argument(\\\"--native-input-profile\\\", choices=(*binding.NATIVE_INPUT_PROFILES,\\n                        \\\"current-composition-1913-post-release-and-publication-v1\\\"),\\n\"],[\"    run(args)\\n\",\"    if args.native_input_profile == \\\"current-composition-1913-post-release-and-publication-v1\\\":\\n        from tools import hia_current_composition_ordinary_profile as composition\\n        composition.component(args)\\n    else:\\n        run(args)\\n\"]]}}")
REGISTRATION_NAMES = (current.DOCUMENT, "tests/test_hia_current_composition_ordinary_profile.py", current.SELF)


class CurrentCompositionOrdinaryProfileSourceTests(unittest.TestCase):
    def test_complete_fixed_declaration_keeps_all_obligations_unbound(self):
        raw = (ROOT / current.DOCUMENT).read_bytes()
        value = current.declaration(raw)
        self.assertEqual(value["state"], "UNBOUND")
        self.assertEqual(value["native_domain"]["authority_paths"], 1913)
        self.assertEqual(value["native_domain"]["cold_source_files"], 1912)
        self.assertEqual(value["obligations"], {
            "cold_checks": 14, "cold_phases": 60, "qualification_families": 19,
            "compiler_generations": 3, "chain_commands": 6, "publication_stages": 7,
            "portable_assets": 13, "component_replays": 6, "ordinary_graphs": 14})
        self.assertEqual(value["budgets"], {
            "cold_seconds": 180, "cleanup_seconds": 3, "component_seconds": 1830,
            "per_native_call_seconds": 120, "release_seconds": 1800,
            "release_observer_seconds": 1830})
        self.assertEqual(set(value["bindings"]), set(current.MISSING_BINDINGS))
        self.assertTrue(all(v is None for v in value["bindings"].values()))
        self.assertFalse(any(v for k, v in value["qualification"].items() if k != "interface_only"))

    def test_ordinary_entry_refuses_both_write_modes_and_preserves_registered_bytes(self):
        before = {p: (ROOT / p).read_bytes() for p in current.SOURCES}
        for write in (False, True):
            with self.subTest(write=write), self.assertRaises(current.ProfileUnbound) as caught:
                current.prepare(ROOT, write=write)
            self.assertEqual(caught.exception.operation, "ordinary")
            self.assertEqual(caught.exception.missing, current.MISSING_BINDINGS)
            self.assertFalse(caught.exception.native_execution_authorized)
        self.assertEqual(before, {p: (ROOT / p).read_bytes() for p in current.SOURCES})

    def test_component_entry_refuses_without_reading_supplier_or_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "must-not-exist"
            class Arguments:
                native_input_profile = current.INPUT_PROFILE
                @property
                def compiler(self):
                    raise AssertionError("an unbound interface cannot read the compiler")
                @property
                def output(self):
                    raise AssertionError("an unbound interface cannot create output")
            with self.assertRaises(current.ProfileUnbound) as caught:
                current.component(Arguments())
            self.assertEqual(caught.exception.operation, "component")
            self.assertFalse(output.exists())

    def test_unknown_and_cross_profile_values_refuse_before_capture(self):
        old = ("enum-workspace-1888-post-release-and-publication-v1",
               "unified-runtime-1889-post-release-and-publication-v1")
        with patch.object(current, "_capture_declaration", side_effect=AssertionError("no capture")) as capture:
            for profile in (None, False, 1913, "", current.INPUT_PROFILE, *old):
                with self.subTest(source_profile=profile), self.assertRaisesRegex(ValueError, "unknown source profile"):
                    current.prepare(profile=profile)
            for profile in (None, False, 1913, "", current.SOURCE_PROFILE, *old):
                with self.subTest(input_profile=profile), self.assertRaisesRegex(ValueError, "unknown native input profile"):
                    current.component(SimpleNamespace(native_input_profile=profile))
            capture.assert_not_called()

    def test_single_binding_or_qualification_bit_cannot_enable_execution(self):
        value = json.loads(current.DECLARATION_BYTES)
        edits = [("bindings", name, {}) for name in current.MISSING_BINDINGS]
        edits += [("qualification", name, True) for name in value["qualification"] if name != "interface_only"]
        for group, name, replacement in edits:
            candidate = json.loads(current.DECLARATION_BYTES)
            candidate[group][name] = replacement
            raw = (json.dumps(candidate, sort_keys=True, indent=2) + "\n").encode()
            with self.subTest(group=group, name=name), self.assertRaisesRegex(ValueError, "declaration differs"):
                current.declaration(raw)

    def test_changed_shape_counts_budget_and_duplicate_keys_refuse(self):
        value = json.loads(current.DECLARATION_BYTES)
        candidates = []
        for field, replacement in (("state", "BOUND"), ("extra", None),
                                    ("source_profile", "unified-runtime-1889-post-release-and-publication-v1")):
            item = json.loads(current.DECLARATION_BYTES)
            item[field] = replacement
            candidates.append((json.dumps(item, sort_keys=True, indent=2) + "\n").encode())
        for group, key in (("native_domain", "authority_paths"), ("obligations", "cold_phases"),
                           ("budgets", "component_seconds")):
            item = json.loads(current.DECLARATION_BYTES)
            item[group][key] = True
            candidates.append((json.dumps(item, sort_keys=True, indent=2) + "\n").encode())
        candidates.append(current.DECLARATION_BYTES.replace(b'"state": "UNBOUND"', b'"state": "UNBOUND", "state": "BOUND"'))
        for ordinal, raw in enumerate(candidates):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                current.declaration(raw)
        with self.assertRaises(ValueError):
            current._unique([("same", 1), ("same", 1)])

    def test_fixed_physical_capture_rejects_links_and_oversized_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / current.DOCUMENT
            path.parent.mkdir()
            path.write_bytes(b"{}")
            self.assertEqual(current._physical_read(root, current.DOCUMENT)[0], b"{}")
            other = path.with_name("other.json")
            path.rename(other)
            path.symlink_to(other.name)
            with self.assertRaises(OSError):
                current._physical_read(root, current.DOCUMENT)
            path.unlink()
            os.link(other, path)
            with self.assertRaisesRegex(ValueError, "single-link"):
                current._physical_read(root, current.DOCUMENT)
            path.unlink()
            path.write_bytes(b"x" * ((1 << 20) + 1))
            with self.assertRaisesRegex(ValueError, "bounded"):
                current._physical_read(root, current.DOCUMENT)

    def test_postflight_runs_and_preserves_the_original_unbound_error(self):
        with patch.object(current, "_verify", side_effect=ValueError("changed source")) as verify:
            with self.assertRaises(current.ProfileUnbound) as caught:
                current.prepare(ROOT)
            verify.assert_called_once()
        self.assertEqual(caught.exception.operation, "ordinary")
        self.assertFalse(caught.exception.native_execution_authorized)
        self.assertEqual(len(caught.exception.__notes__), 1)
        self.assertIn("postflight registered source verification failed", caught.exception.__notes__[0])

    def test_complete_previous_entrypoint_bytes_and_functions_restore(self):
        for name, record in ENTRY_INVERSES.items():
            actual = (ROOT / name).read_text()
            restored = actual
            for before, after in reversed(record["edits"]):
                self.assertEqual(restored.count(after), 1)
                restored = restored.replace(after, before, 1)
            raw = restored.encode()
            self.assertEqual(len(raw), record["before"]["bytes"])
            self.assertEqual(sha256(raw).hexdigest(), record["before"]["sha256"])
            earlier = {node.name: ast.get_source_segment(restored, node)
                       for node in ast.parse(restored).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            current_nodes = {node.name: ast.get_source_segment(actual, node)
                             for node in ast.parse(actual).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
            for function, body in earlier.items():
                if function != "main":
                    self.assertEqual(current_nodes[function], body)

    def test_real_public_clis_select_the_unbound_profile_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "component-output"
            cases = (
                ("tools.hia_native_final_proof_consumer_prepare", [
                    "--root", str(ROOT), "--native-source-profile", current.SOURCE_PROFILE], "ordinary"),
                ("tools.verify_hia_current_constructor_components", [
                    "--base", "0" * 40, "--native-input-profile", current.INPUT_PROFILE,
                    "--compiler", str(root / "absent-compiler"),
                    "--source-builder", str(root / "absent-builder"),
                    "--post-release-report", str(root / "absent-post"),
                    "--publication-report", str(root / "absent-publication"),
                    "--cold-report", str(root / "absent-cold"),
                    "--output", str(output)], "component"))
            for module, args, operation in cases:
                script = ("import runpy,sys;sys.path.insert(0,sys.argv[1]);"
                          "module=sys.argv[2];sys.argv=[module,*sys.argv[3:]];"
                          "runpy.run_module(module,run_name='__main__')")
                result = subprocess.run([sys.executable, "-I", "-B", "-c", script,
                                         str(ROOT), module, *args],
                                        cwd=root, capture_output=True, timeout=30)
                with self.subTest(module=module):
                    self.assertEqual(result.returncode, 1, result.stderr.decode(errors="replace"))
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(("current1913 ordinary profile is UNBOUND for " + operation).encode(),
                                  result.stderr)
                    self.assertFalse(output.exists())

    def test_three_registered_sources_and_explicit_public_cli_choices(self):
        contract = (ROOT / "tools/hia_selfhost_contract.py").read_text()
        manifest = (ROOT / "MANIFEST.in").read_text()
        for name in REGISTRATION_NAMES:
            self.assertEqual(contract.count('    "' + name + '",\n'), 1)
            self.assertEqual(manifest.splitlines().count("include " + name), 1)
        ordinary = ast.parse((ROOT / "tools/hia_native_final_proof_consumer_prepare.py").read_text())
        components = ast.parse((ROOT / "tools/verify_hia_current_constructor_components.py").read_text())
        for tree, literal in ((ordinary, current.SOURCE_PROFILE), (components, current.INPUT_PROFILE)):
            self.assertTrue(any(isinstance(node, ast.Constant) and node.value == literal for node in ast.walk(tree)))
        self.assertEqual(set(current.SOURCES), {current.SELF, current.DOCUMENT})


if __name__ == "__main__":
    unittest.main()
