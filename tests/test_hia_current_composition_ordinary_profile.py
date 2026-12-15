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


class CurrentCompositionOrdinaryBindingSourceTests(unittest.TestCase):
    """Finite source/data controls; no supplier or native qualification."""
    @staticmethod
    def modules():
        from tools import hia_current_composition_ordinary_binding as binding
        from tools import hia_current_composition_ordinary_views as views
        return binding, views

    def test_fixed_registry_cannot_be_replaced_in_loaded_namespace(self):
        from types import MappingProxyType
        binding, _ = self.modules()
        with self.assertRaisesRegex(binding.BindingRefused, "UNBOUND"):
            binding.registry(binding.SOURCE_PROFILE)
        value = MappingProxyType({binding.SOURCE_PROFILE: (b"{}", binding.pin(b"{}"))})
        with patch.object(binding, "REGISTRY", value):
            with self.assertRaisesRegex(binding.BindingRefused, "executing source"):
                binding.registry(binding.SOURCE_PROFILE)
        self.assertIsNone(binding.REGISTRY[binding.SOURCE_PROFILE])

    def test_complete_relations_replay_and_reject_other_preimages(self):
        import base64
        binding, _ = self.modules()
        before, after = b"first\nsecond\nlast\n", b"first\nSECOND!\nlast\n"
        relation = {"before": binding.pin(before), "after": binding.pin(after),
            "before_base64": base64.b64encode(before).decode(),
            "edits": [{"offset": 6, "old_base64": base64.b64encode(b"second").decode(),
                       "new_base64": base64.b64encode(b"SECOND!").decode()}]}
        self.assertEqual(binding.replay_relation(before, relation), after)
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before + b"x", relation)
        changed = json.loads(json.dumps(relation))
        changed["edits"][0]["offset"] = 7
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before, changed)
        changed = json.loads(json.dumps(relation))
        changed["edits"].append(dict(changed["edits"][0]))
        with self.assertRaises(binding.BindingRefused):
            binding.replay_relation(before, changed)

    def test_duplicate_json_nonfinite_and_boolean_byte_sizes_refuse(self):
        binding, _ = self.modules()
        for raw in (b'{"a":1,"a":1}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                binding.document(raw)
        for size in (True, False, -1, 1 << 31):
            with self.subTest(size=size), self.assertRaises(binding.BindingRefused):
                binding.checked_pin({"bytes": size, "sha256": "0" * 64})
        self.assertEqual(binding.checked_pin(binding.pin(b"")), binding.pin(b""))

    def test_capture_checks_same_bytes_inode_replacement_and_links(self):
        binding, _ = self.modules()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "source"
            source.write_bytes(b"complete source")
            capture = binding.Capture(root, {"source": binding.pin(source.read_bytes())}, {})
            self.assertEqual(capture.read("source"), b"complete source")
            moved = root / "held"
            source.rename(moved)
            source.write_bytes(b"complete source")
            with self.assertRaisesRegex(binding.BindingRefused, "physical input changed"):
                capture.read("source")
            source.unlink()
            source.symlink_to("held")
            with self.assertRaises(OSError):
                binding.Capture._read(source, binding.pin(b"complete source"))
            source.unlink()
            os.link(moved, source)
            with self.assertRaisesRegex(binding.BindingRefused, "identity"):
                binding.Capture._read(source, binding.pin(b"complete source"))

    def test_named_comparison_never_replaces_physical_callback(self):
        import base64
        binding, views = self.modules()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "item").write_bytes(b"current")
            expected = binding.pin(b"current")
            capture = binding.Capture(root, {"item": expected}, {})
            owner = object.__new__(binding.Session)
            owner.capture = capture
            owner.binding = {"source": {"native_files": {}, "host_inputs": {"item": expected}},
                "relations": {"item": {"before": binding.pin(b"before"), "after": expected,
                    "before_base64": base64.b64encode(b"before").decode(),
                    "edits": [{"offset": 0, "old_base64": base64.b64encode(b"before").decode(),
                               "new_base64": base64.b64encode(b"current").decode()}]}}}
            named = views._NamedComparison(owner, capture.read)
            self.assertEqual(named.read("item"), b"before")
            self.assertEqual(capture.read("item"), b"current")
            self.assertEqual(capture.rows[root / "item"][0], b"current")
            named.verify()
            false_read = views._NamedComparison(owner, lambda name: b"before")
            with self.assertRaisesRegex(binding.BindingRefused, "physical bytes"):
                false_read.read("item")

    def test_private_complete_classes_preserve_super_defaults_and_original_namespace(self):
        from types import ModuleType
        binding, views = self.modules()
        raw = (b"OFFSET = 1\n"
               b"def call(value=3, *, extra=2):\n    return Child().run(value) + extra\n"
               b"class Base:\n    def run(self, value):\n        return value + OFFSET\n"
               b"class Child(Base):\n    def run(self, value):\n        return super().run(value) + OFFSET\n")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "complete.py"
            path.write_bytes(raw)
            module = ModuleType("complete1913_fixture")
            module.__file__ = str(path)
            exec(compile(raw, str(path), "exec", dont_inherit=True), vars(module))
            output = SimpleNamespace()
            chosen = views._private(module, raw, overrides={"OFFSET": 7},
                                    rebuild=("Base", "Child"), destination=vars(output))
            self.assertIs(chosen, vars(output))
            self.assertIs(output.call.__globals__, vars(output))
            self.assertEqual(output.call(), 19)
            self.assertEqual(module.call(), 7)
            self.assertEqual(output.call.__defaults__, module.call.__defaults__)
            self.assertEqual(output.call.__kwdefaults__, module.call.__kwdefaults__)
            self.assertIs(output.Child.__bases__[0], output.Base)
            self.assertIsNot(output.Child, module.Child)
            self.assertEqual(path.read_bytes(), raw)

    def test_complete_program_selection_requires_unique_preimage_and_full_inverse(self):
        binding, views = self.modules()
        raw = b"def value():\n    return 1889\n"
        selected = views.selected_source(raw, (("return 1889", "return 1913"),))
        self.assertEqual(selected, b"def value():\n    return 1913\n")
        self.assertEqual(selected.replace(b"return 1913", b"return 1889"), raw)
        for bad in (b"def value():\n    return 1913\n",
                    raw + b"def other():\n    return 1889\n"):
            with self.assertRaises(binding.BindingRefused):
                views.selected_source(bad, (("return 1889", "return 1913"),))

    def test_all_complete_retained_programs_and_selections_replay_inversely(self):
        binding, views = self.modules()
        factory_raw = (ROOT / views.SELF).read_bytes()
        programs = {}
        for name, expected in views.PROGRAM_PINS.items():
            raw = (ROOT / (name.replace(".", "/") + ".py")).read_bytes()
            self.assertEqual(binding.pin(raw), {"bytes": expected[0], "sha256": expected[1]})
            programs[name] = raw
        pairs = (("build_current", views.CURRENT), ("build_generation", views.GENERATION),
                 ("build_replay", views.REPLAY), ("build_source_owner", views.SOURCE_OWNER))
        for method, module in pairs:
            node = views._definition(factory_raw, method, "_Views")
            assignment = [item for item in node.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "edits"
                                  for target in item.targets)]
            self.assertEqual(len(assignment), 1)
            rows = []
            for row in assignment[0].value.elts:
                values = []
                for item in row.elts:
                    if isinstance(item, ast.Name):
                        self.assertEqual((method, item.id), ("build_current", "block"))
                        value = views._constructor_slice(programs[module])
                    else:
                        value = ast.literal_eval(item)
                    values.append(value)
                rows.append(tuple(values))
            original = programs[module]
            selected = views.selected_source(original, tuple(rows))
            restored = selected.decode()
            for before, after in reversed(rows):
                self.assertEqual(restored.count(after), 1)
                restored = restored.replace(after, before, 1)
            self.assertEqual(restored.encode(), original)
            self.assertEqual(ast.dump(ast.parse(restored), include_attributes=False),
                             ast.dump(ast.parse(original), include_attributes=False))
        ordinary = views._definition(factory_raw, "selected_namespace")
        calls = [n for n in ast.walk(ordinary) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Call)
                 and isinstance(n.func.func, ast.Attribute) and n.func.func.attr == "make_reader"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.dump(calls[0].args[0]), "Name(id='root', ctx=Load())")
        self.assertEqual(len(calls[0].args), 1)

    def test_full_supplier_bodies_are_reused_without_dropping_predicates(self):
        from types import CodeType
        binding, _ = self.modules()
        raw = (ROOT / binding.REPLAY).read_bytes()
        selected = binding.retained_programs(raw, {"sentinel": object()})
        code = compile(raw, "<captured-current1913-retained-supplier>", "exec", dont_inherit=True)
        originals = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
        for name in binding.RETAINED_FUNCTIONS:
            self.assertEqual(selected[name].__code__, originals[name])
            self.assertIs(selected[name].__globals__, selected)
            self.assertIsNone(selected[name].__closure__)
        self.assertEqual(selected["check_provenance"].__kwdefaults__, {"native_contract": None})
        with self.assertRaisesRegex(binding.BindingRefused, "original supplier program"):
            binding.retained_programs(raw + b"\n", {})

    def test_original_sixty_phase_topology_and_cleanup_remain_required(self):
        from copy import deepcopy
        binding, _ = self.modules()
        scope = binding.retained_programs((ROOT / binding.REPLAY).read_bytes(),
            {"require": binding.require})
        catalog, executions, indexes = [], [], []
        cold_root = Path("/synthetic-current1913/cold")
        for index in range(60):
            name = "phase-%02d" % index
            kind = "reference" if index < 19 else "base" if index == 19 else "qualification"
            plan = {"id": name, "kind": kind, "family": "retained-family", "label": name,
                    "plan_sha256": "1" * 64, "node_count": index + 1}
            catalog.append(plan)
            executions.append(dict(plan, journal_sha256="2" * 64, archive_sha256="3" * 64,
                nodes_retained=index + 1, returncode=0, cleanup_complete=True, sealed=True))
            indexes.append({"id": name,
                "journal": {"path": str(cold_root / "qualification" / name / "evidence.hiaqj"),
                            "bytes": 8, "sha256": "2" * 64},
                "archive": {"path": str(cold_root / "qualification" / (name + ".hiaqar")),
                            "bytes": 8, "sha256": "3" * 64}})
        post = {"phases": indexes, "qualification_nodes": sum(range(1, 61))}
        cold = {"phases": executions}
        contract = {"native_cold_qualification": {"phase_plan_catalog": catalog}}
        check = scope["_check_supplier_phases"]
        self.assertTrue(check(post, cold, contract, cold_root))
        for field, replacement in (("sealed", False), ("cleanup_complete", False),
                                   ("nodes_retained", 0), ("returncode", 1), ("kind", "reference")):
            changed = deepcopy(cold)
            changed["phases"][-1][field] = replacement
            with self.subTest(field=field), self.assertRaises(binding.BindingRefused):
                check(post, changed, contract, cold_root)
        changed = deepcopy(post)
        changed["phases"][0]["archive"]["path"] += ".other"
        with self.assertRaises(binding.BindingRefused):
            check(changed, cold, contract, cold_root)
        with self.assertRaises(binding.BindingRefused):
            check(post, {"phases": executions[:-1]}, contract, cold_root)

    def test_current_provenance_rejects_old_domain_and_broader_claims(self):
        from copy import deepcopy
        binding, _ = self.modules()
        identities = {name: binding.pin(name.encode()) for name in binding.INPUT_NAMES}
        supplier = {"profile": binding.INPUT_PROFILE, "inputs": identities,
            "source": {"commit": "a" * 40, "tree": "b" * 40},
            "native_sources": 1913, "cold_sources": 1912, "source_profile": binding.SOURCE_PROFILE}
        scope = binding.retained_programs((ROOT / binding.REPLAY).read_bytes(),
            {"require": binding.require, "Path": Path,
             "_supplier_profile": binding.selected_supplier(supplier)})
        record = {"schema": "hepta.hia.current-constructor-native-input-provenance.v2",
            "input_domain": binding.INPUT_PROFILE,
            "post_release_report": identities["post_release_report"],
            "publication_report": identities["publication_report"], "cold_report": identities["cold_report"],
            "compiler_generations": [identities["compiler"]] * 3,
            "source_builder": identities["source_builder"], "native_source_count": 1913,
            "native_source_domain_matches_current": True,
            "actual_retained_supplier_source": "/synthetic-current1913",
            "actual_retained_supplier_identity": supplier["source"],
            "old_seed_report_used": False, "new_cold_run_claimed": False,
            "default_public_both_profiles_qualified": False,
            "whole_current_release_qualification_transferred": False}
        native = {"authority_paths": 1913, "source_files": 1912,
                  "source_profile": binding.SOURCE_PROFILE, "normal_source_domain_check_passed": True}
        check = scope["check_provenance"]
        self.assertTrue(check(record, identities, native_contract=native))
        for key, value in (("native_source_count", 1889), ("new_cold_run_claimed", True),
                           ("input_domain", "unified-runtime-1889-post-release-and-publication-v1"),
                           ("whole_current_release_qualification_transferred", True), ("extra", None)):
            changed = deepcopy(record)
            changed[key] = value
            with self.subTest(field=key), self.assertRaises(binding.BindingRefused):
                check(changed, identities, native_contract=native)
        for field, value in (("source_files", 1888), ("source_profile", "old")):
            with self.subTest(field=field), self.assertRaises(binding.BindingRefused):
                check(record, identities, native_contract=dict(native, **{field: value}))

    def test_complete_binding_data_schema_is_implemented_without_granting_execution(self):
        from copy import deepcopy
        binding, views = self.modules()
        fixed = binding.pin(b"synthetic complete buffer")
        native = {"native/item-%04d" % i: dict(fixed) for i in range(1911)}
        native.update({binding.AUTHORITY: binding.AUTHORITY_PIN, binding.CONTRACT: dict(fixed)})
        hosts = {name.replace(".", "/") + ".py": dict(fixed) for name in views.CORE_MODULES}
        hosts.update({binding.REPLAY: binding.REPLAY_PIN,
            "tools/hia_release_contract.py": dict(fixed), binding.FACTORY_PATH: dict(fixed),
            "tools/hia_native_cold_chain.py": dict(fixed),
            "tools/verify_hia_current_constructor_components.py": dict(fixed),
            "evidence/retained.json": dict(fixed), "evidence/normal.json": dict(fixed),
            "evidence/manifest.json": dict(fixed)})
        adapters = {}
        for operation, (module, entry) in binding.ADAPTERS.items():
            adapters[operation] = {"module": module, "entry": entry, "source": dict(fixed),
                "program_sha256": "1" * 64,
                "factory": {"module": binding.FACTORY_MODULE, "entry": binding.FACTORY_ENTRY,
                            "source": dict(fixed), "program_sha256": "2" * 64},
                "namespace": {name: {"kind": "function" if operation == "ordinary" else "namespace",
                                     "factory_export": name} for name in binding.NAMESPACE_KEYS[operation]}}
        selected = {"schema": binding.SCHEMA, "source_profile": binding.SOURCE_PROFILE,
            "input_profile": binding.INPUT_PROFILE,
            "supplier": {"profile": binding.INPUT_PROFILE,
                "source": {"commit": "a" * 40, "tree": "b" * 40},
                "inputs": {name: dict(fixed) for name in binding.INPUT_NAMES},
                "native_sources": 1913, "cold_sources": 1912, "whole_source_files": 11239,
                "source_profile": binding.SOURCE_PROFILE, "package_members": 373,
                "post_schema": "hepta.hia.current-native-production-chain.v1",
                "publication_schema": "synthetic-data-schema"},
            "source": {"authority": binding.AUTHORITY_PIN, "contract": dict(fixed),
                       "native_files": native, "host_inputs": hosts},
            "locations": {name: "/synthetic-current1913/" + name for name in binding.INPUT_NAMES},
            "relations": {}, "physical": {"retained_comparison": {
                "path": "evidence/retained.json", "pin": dict(fixed)}, "current_record": None},
            "adapters": adapters,
            "views": {"constructor_table_stage36": dict(fixed), "root_graph": dict(fixed),
                "products": {name: dict(fixed) for name in (
                    "hia-generation-prepare.so", "hia-generation-sidecar-component.so", "hia-generation-component-root.so")},
                "normal_generation": {"base_commit": "c" * 40,
                    "report": {"path": "evidence/normal.json", "pin": dict(fixed)},
                    "manifest": {"path": "evidence/manifest.json", "pin": dict(fixed)}}},
            "claims": {name: False for name in binding.FALSE_CLAIMS}}
        self.assertTrue(binding.validate_registry(selected))
        self.assertIsNone(binding.REGISTRY[binding.SOURCE_PROFILE])
        for group, key, value in (("supplier", "native_sources", 1889),
                ("supplier", "cold_sources", 1913), ("supplier", "package_members", True),
                ("claims", "historical_qualification_transferred", True),
                ("locations", "compiler", "relative/image")):
            changed = deepcopy(selected)
            changed[group][key] = value
            with self.subTest(group=group, field=key), self.assertRaises(binding.BindingRefused):
                binding.validate_registry(changed)
        changed = deepcopy(selected)
        del changed["source"]["host_inputs"][views.SOURCE_OWNER.replace(".", "/") + ".py"]
        with self.assertRaises(binding.BindingRefused):
            binding.validate_registry(changed)
        changed = deepcopy(selected)
        changed["adapters"]["ordinary"]["factory"]["module"] = "tools.caller_supplied"
        with self.assertRaises(binding.BindingRefused):
            binding.validate_registry(changed)

    def test_loaded_factory_defaults_constants_and_full_code_are_checked(self):
        binding, views = self.modules()
        expected = binding.pin((ROOT / views.SELF).read_bytes())
        capture = binding.Capture(ROOT, {views.SELF: expected}, {})
        code = binding.CodeCustody(capture)
        self.assertTrue(code.declarations(binding.FACTORY_MODULE))
        self.assertTrue(code.verify())
        old = views.PROGRAM_PINS[views.CURRENT]
        try:
            views.PROGRAM_PINS[views.CURRENT] = (old[0] + 1, old[1])
            with self.assertRaisesRegex(binding.BindingRefused, "factory data"):
                code.verify()
        finally:
            views.PROGRAM_PINS[views.CURRENT] = old
        self.assertTrue(code.verify())
        function = views.selected_source
        original = function.__code__
        try:
            function.__code__ = (lambda raw, edits: raw).__code__
            with self.assertRaisesRegex(binding.BindingRefused, "canonical function code"):
                code.verify()
        finally:
            function.__code__ = original
        self.assertTrue(code.verify())
        original = views._private.__kwdefaults__
        try:
            views._private.__kwdefaults__ = dict(original, rebuild=("other",))
            with self.assertRaisesRegex(binding.BindingRefused, "defaults"):
                code.verify()
        finally:
            views._private.__kwdefaults__ = original
        self.assertTrue(code.verify())



    def test_complete_frozen_comparison_projects_changed_extra_inputs_before_original_reader(self):
        import base64
        from types import FunctionType
        binding, views = self.modules()
        raw = (ROOT / (views.GENERATION.replace(".", "/") + ".py")).read_bytes()
        node = views._definition((ROOT / views.SELF).read_bytes(), "build_generation", "_Views")
        assignment = next(item for item in node.body if isinstance(item, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == "edits"
                                  for target in item.targets))
        edits = tuple(tuple(ast.literal_eval(value) for value in row.elts)
                      for row in assignment.value.elts)
        selected = views.selected_source(raw, edits)
        programs = binding._code_index(compile(selected, "<complete-current1913-source-generation>",
                                              "exec", dont_inherit=True))
        code = programs["capture_source_generation.<locals>.comparison_read"][0]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "extra").write_bytes(b"actual-current")
            (root / "original-six").write_bytes(b"actual-six")
            capture = binding.Capture(root, {"extra": binding.pin(b"actual-current"),
                "original-six": binding.pin(b"actual-six")}, {})
            owner = object.__new__(binding.Session)
            owner.capture = capture
            owner.binding = {"source": {"native_files": {}, "host_inputs": {
                "extra": binding.pin(b"actual-current"), "original-six": binding.pin(b"actual-six")}},
                "relations": {"extra": {"before": binding.pin(b"frozen-before"),
                    "after": binding.pin(b"actual-current"),
                    "before_base64": base64.b64encode(b"frozen-before").decode(),
                    "edits": [{"offset": 0, "old_base64": base64.b64encode(b"frozen-before").decode(),
                               "new_base64": base64.b64encode(b"actual-current").decode()}]}}}
            captures = {}
            previous = {"original-six": b"complete-original-six-predecessor"}
            cell = lambda value: (lambda: value).__closure__[0]
            values = {"captures": captures, "previous": previous, "read": capture.read}
            function = FunctionType(code, {"require": binding.require,
                "_current1913_comparison_predecessor": owner.predecessor}, "comparison_read", None,
                tuple(cell(values[name]) for name in code.co_freevars))
            self.assertEqual(function("extra"), b"frozen-before")
            self.assertEqual(function("original-six"), b"complete-original-six-predecessor")
            self.assertEqual(captures, {"extra": b"actual-current", "original-six": b"actual-six"})
            self.assertEqual(capture.rows[root / "extra"][0], b"actual-current")
            self.assertEqual(capture.read("extra"), b"actual-current")
            capture.verify()
            owner.binding["relations"]["extra"]["after"] = binding.pin(b"other")
            with self.assertRaises(binding.BindingRefused):
                function("extra")

        # Exercise the unchanged production Registry and Graph on all five
        # real current HIA buffers. This is a data-only source publication
        # graph: no compiler or native image may run. The preimages below are
        # explicitly synthetic comparison fixtures, not historical receipts.
        import gzip
        import struct
        import time
        names = tuple("examples/hia_bootstrap/" + name + ".hepta" for name in (
            "composite_types", "core_admission", "core_nominal_report_json",
            "json_canonical", "nominal_json"))
        actual = {name: (ROOT / name).read_bytes() for name in names}
        self.assertEqual(tuple(sha256(actual[name]).hexdigest() for name in names), (
            "15babf63d418fd238bcb333ba1379a026d72a1258390677a39aed7c6f8f049b2",
            "f04bd06d91ec335044393f9ca0e15ca4a22d3034ebaa21dde4fcc087d71cfecc",
            "da58563ba07f4df3be75e76ea1f6332b4a60503482d9f5457c208070826e1f90",
            "a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092",
            "1b480aee30878cbb270a7902198a0e4b3778de50ebb53aa52bbd5013d6b50b42"))
        declared = json.loads((ROOT / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
        self.assertTrue(all(declared["source_identity"]["files"][name] == sha256(raw).hexdigest()
                            for name, raw in actual.items()))
        native = {name: binding.pin(raw) for name, raw in actual.items()}
        actual_capture = binding.Capture(ROOT, native, {})
        owner = object.__new__(binding.Session)
        owner.capture = actual_capture
        owner.binding = {"source": {"native_files": native, "host_inputs": {}},
                         "relations": {}}
        for index, (name, raw) in enumerate(actual.items()):
            before = ("synthetic-retained-comparison-" + str(index)).encode()
            owner.binding["relations"][name] = {"before": binding.pin(before),
                "after": binding.pin(raw), "before_base64": base64.b64encode(before).decode(),
                "edits": [{"offset": 0, "old_base64": base64.b64encode(before).decode(),
                           "new_base64": base64.b64encode(raw).decode()}]}
        captures = {}
        values = {"captures": captures, "previous": {}, "read": actual_capture.read}
        compare = FunctionType(code, {"require": binding.require,
            "_current1913_comparison_predecessor": owner.predecessor}, "comparison_read", None,
            tuple(cell(values[name]) for name in code.co_freevars))
        historical = {name: compare(name) for name in names}
        self.assertEqual(captures, actual)
        self.assertTrue(all(historical[name] != actual[name] for name in names))

        engine_raw = (ROOT / (views.ENGINE.replace(".", "/") + ".py")).read_bytes()
        toolchain_raw = (ROOT / "tools/hia_native_toolchain_binding.py").read_bytes()
        engine_codes = binding._code_index(compile(engine_raw, "<complete-original-engine>",
                                                   "exec", dont_inherit=True))
        toolchain_codes = binding._code_index(compile(toolchain_raw, "<complete-original-graph-codec>",
                                                      "exec", dont_inherit=True))
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder).resolve()
            (output / "dependency-products").mkdir()
            (output / "native-cas").mkdir()
            def refuse_native(*args, **kwargs):
                self.fail("a source-only registry control attempted native execution")
            namespace = {"__builtins__": __builtins__, "__name__": "source_registry_control",
                "Path": Path, "struct": struct, "sha256": sha256, "json": json,
                "gzip": gzip, "time": time, "SOURCE": ROOT, "OUT": output,
                "read": actual_capture.read, "need": binding.require,
                "PINS": {}, "TARGETS": {}, "report": {"dependencies": {}},
                "started": time.monotonic(), "run": refuse_native}
            for name in ("parse_graph", "encode_graph", "_capture_names"):
                namespace[name] = FunctionType(toolchain_codes[name][0], namespace, name)
            for name in ("pin", "canonical", "save", "retain", "named", "operands"):
                namespace[name] = FunctionType(engine_codes[name][0], namespace, name)
            for name in ("Graph", "Registry"):
                namespace[name] = __build_class__(FunctionType(engine_codes[name][0], namespace), name)
            nodes, publications = [], {}
            for index, (name, raw) in enumerate(actual.items()):
                handle = index * 2 + 1
                alias, path = ("current-" + str(index)).encode(), name.encode()
                capture_payload = struct.pack("<3Q", 1, len(alias), len(path)) + alias + path
                product = "current-source-" + str(index) + ".hepta"
                nodes.extend(((1, handle, (int.from_bytes(b"HIARAW01", "little"),), capture_payload),
                    (12, handle + 1, (), sha256(raw).digest()),
                    (7, 0, (handle, handle + 1), product.encode())))
                publications[product] = raw
            graph_raw = namespace["encode_graph"](5, nodes)
            namespace["PINS"]["current_sources"] = (None, None, len(nodes), 5)
            registry = namespace["Registry"]({"current_sources": graph_raw})
            published = {name: registry.product(name) for name in publications}
            self.assertEqual(published, publications)
            self.assertEqual(registry.products, publications)
            self.assertEqual(registry.graph("current_sources").overrides, {})
            self.assertEqual({name: (output / "dependency-products" / name).read_bytes()
                              for name in publications}, publications)
            self.assertEqual({name: actual_capture.read(name) for name in names}, actual)
            self.assertEqual(captures, actual)
            self.assertEqual(owner.binding["source"]["native_files"], native)
            self.assertEqual({name: row["complete_product"] for name, row in
                              namespace["report"]["dependencies"].items()},
                             {name: binding.pin(raw) for name, raw in publications.items()})
            # The exact same original publication guard rejects history in
            # the execution graph, even when history passed named comparison.
            wrong = namespace["Registry"]({"current_sources": graph_raw})
            wrong.graphs["current_sources"] = namespace["Graph"](
                "current_sources", graph_raw, historical, wrong, "history-must-not-publish")
            with self.assertRaisesRegex(binding.BindingRefused, "publication identity"):
                wrong.product(next(iter(publications)))
            self.assertEqual(wrong.products, {})
            actual_capture.verify()


    def test_exported_private_views_keep_complete_identity_and_binding_domain(self):
        binding, views = self.modules()
        owner = object.__new__(binding.Session)
        owner.closed = False
        selected = object.__new__(views._Views)
        selected.owner, selected.selection = owner, {"control": "synthetic"}
        selected.selection_bytes = binding.canonical(selected.selection)
        selected.histories, selected.namespaces, selected.guards = [], {}, []
        selected.export_guards = ()
        def complete_entry(value=3, *, extra=2):
            return value + extra
        for name in views.EXPORTED_VIEWS:
            namespace = {"entry": complete_entry, "settings": {"original": [1, 2]}}
            if name == "engine_view":
                exported = SimpleNamespace(**namespace, LIMIT=1830, PER_CALL=120)
                for field in views.RUNTIME_ENGINE_FIELDS:
                    setattr(exported, field, None)
            else:
                exported = selected.retain(name, namespace)
            setattr(selected, name, exported)
        selected.guards = [(value, dict(value)) for value in selected.namespaces.values()]
        selected.freeze_exports()
        selected.verify()
        for name in views.EXPORTED_VIEWS:
            exported = getattr(selected, name)
            with self.subTest(view=name, mutation="replacement"):
                try:
                    setattr(selected, name, SimpleNamespace(**vars(exported)))
                    with self.assertRaisesRegex(binding.BindingRefused, "exported view identity"):
                        selected.verify()
                finally:
                    setattr(selected, name, exported)
            with self.subTest(view=name, mutation="added-field"):
                try:
                    exported.unregistered = object()
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    del exported.unregistered
            with self.subTest(view=name, mutation="deleted-field"):
                original_entry = exported.entry
                original_bindings = dict(vars(exported))
                try:
                    del exported.entry
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    vars(exported).clear()
                    vars(exported).update(original_bindings)
                self.assertIs(exported.entry, original_entry)
                selected.verify()
            with self.subTest(view=name, mutation="nested-data"):
                try:
                    exported.settings["original"][0] = 9
                    with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                        selected.verify()
                finally:
                    exported.settings["original"][0] = 1
            selected.verify()
        original_code = complete_entry.__code__
        original_defaults = complete_entry.__defaults__
        original_kwdefaults = complete_entry.__kwdefaults__
        try:
            complete_entry.__code__ = (lambda: 0).__code__
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__code__ = original_code
        try:
            complete_entry.__defaults__ = (4,)
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__defaults__ = original_defaults
        try:
            complete_entry.__kwdefaults__ = {"extra": 4}
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            complete_entry.__kwdefaults__ = original_kwdefaults
        engine = selected.engine_view
        old_runtime = {name: getattr(engine, name) for name in views.RUNTIME_ENGINE_FIELDS}
        try:
            for name in views.RUNTIME_ENGINE_FIELDS:
                setattr(engine, name, object())
            selected.verify()
        finally:
            for name, value in old_runtime.items():
                setattr(engine, name, value)
        try:
            engine.PER_CALL = 121
            with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                selected.verify()
        finally:
            engine.PER_CALL = 120
        selected.verify()
        with self.assertRaisesRegex(binding.BindingRefused, "frozen twice"):
            selected.freeze_exports()


    def test_one_engine_runtime_values_remain_permitted_through_complete_view_aliases(self):
        binding, views = self.modules()
        owner = object.__new__(binding.Session)
        owner.closed = False
        selected = object.__new__(views._Views)
        selected.owner, selected.selection = owner, {"control": "synthetic-real-view-aliases"}
        selected.selection_bytes = binding.canonical(selected.selection)
        selected.histories, selected.namespaces, selected.guards = [], {}, []
        selected.export_guards = ()
        for name in views.EXPORTED_VIEWS:
            exported = selected.retain(name, {"settings": {"current": 1}})
            setattr(selected, name, exported)
        engine = selected.engine_view
        engine.LIMIT, engine.PER_CALL = 1830, 120
        for field in views.RUNTIME_ENGINE_FIELDS:
            setattr(engine, field, None)
        # These are the real private factory's exported object references.
        selected.constructor_view.engine = engine
        selected.replay_view.constructor = selected.constructor_view
        selected.replay_view.current = selected.current_view
        selected.replay_view.generation = selected.generation_view
        selected.replay_view.components = selected.component_view
        selected.physical_view.replay = selected.replay_view
        selected.source_view.generation = selected.generation_view
        selected.source_view.constructor = selected.current_view
        selected.source_view.physical_evidence = selected.physical_view
        # Identically named fields on any other namespace have no exception.
        unrelated = SimpleNamespace(**{field: None for field in views.RUNTIME_ENGINE_FIELDS})
        selected.constructor_view.other_namespace = unrelated
        selected.guards = [(value, dict(value)) for value in selected.namespaces.values()]
        selected.freeze_exports()
        selected.verify()
        before = vars(engine).copy()
        try:
            for field in views.RUNTIME_ENGINE_FIELDS:
                setattr(engine, field, object())
            selected.verify()
            for field in views.RUNTIME_ENGINE_FIELDS:
                with self.subTest(other_namespace=field):
                    try:
                        setattr(unrelated, field, object())
                        with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                            selected.verify()
                    finally:
                        setattr(unrelated, field, None)
                    selected.verify()
            for field in views.RUNTIME_ENGINE_FIELDS:
                ordered = vars(engine).copy()
                with self.subTest(missing_engine_field=field):
                    try:
                        delattr(engine, field)
                        with self.assertRaisesRegex(binding.BindingRefused, "runtime field domain"):
                            selected.verify()
                    finally:
                        vars(engine).clear()
                        vars(engine).update(ordered)
                    selected.verify()
            try:
                selected.constructor_view.engine = SimpleNamespace(**vars(engine))
                with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                    selected.verify()
            finally:
                selected.constructor_view.engine = engine
            selected.verify()
            try:
                engine.PER_CALL = 121
                with self.assertRaisesRegex(binding.BindingRefused, "bindings/code/data"):
                    selected.verify()
            finally:
                engine.PER_CALL = 120
            selected.verify()
        finally:
            vars(engine).clear()
            vars(engine).update(before)
        selected.verify()


if __name__ == "__main__":
    unittest.main()
