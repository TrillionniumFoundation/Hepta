"""Current physical C2 checks, separate from exact historical test projections."""
import ast
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from types import CodeType
import unittest
from unittest.mock import patch

from tools import hia_c2_source_history as history

ROOT = Path(__file__).resolve().parents[1]


class C2SourceHistoryTests(unittest.TestCase):
    def test_current_source_dependency_step_preserves_every_original_workflow_byte(self):
        raw = (ROOT / history.NORMAL_WORKFLOW).read_bytes()
        prior = history.normal_dependencies_predecessor(raw)
        self.assertEqual(history.pin(prior), (30202,
            "8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c"))
        self.assertEqual(raw.count(history.NORMAL_DEPENDENCY_STEP), 1)
        self.assertIn(b"'jsonschema==4.26.0'", history.NORMAL_DEPENDENCY_STEP)
        anchor = b"      - name: Bind the clean exact source and original construction roots\n"
        self.assertEqual(prior.replace(anchor, history.NORMAL_DEPENDENCY_STEP + anchor, 1), raw)
        self.assertEqual(history.pin(history.workflow_predecessor(history.NORMAL_WORKFLOW, raw)),
                         history.IDENTITIES[history.NORMAL_WORKFLOW][0])

    def test_current_source_dependency_refuses_missing_duplicate_changed_or_moved_steps(self):
        raw = (ROOT / history.NORMAL_WORKFLOW).read_bytes()
        step = history.NORMAL_DEPENDENCY_STEP
        variants = (
            raw.replace(step, b"", 1),
            raw.replace(step, step + step, 1),
            raw.replace(b"jsonschema==4.26.0", b"jsonschema==4.25.1", 1),
            step + raw.replace(step, b"", 1),
            raw + b"\n", raw[:-1],
            raw.replace(b"timeout-minutes: 20", b"timeout-minutes: 21", 1),
        )
        for index, changed in enumerate(variants):
            self.assertNotEqual(changed, raw)
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "unreviewed physical"):
                history.workflow_predecessor(history.NORMAL_WORKFLOW, changed)

    def test_current_journal_repair_has_exact_complete_inverse_into_unchanged_authority(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_frozen_component_sources as engine
        raw = (ROOT / generation.JOURNAL_SOURCE).read_bytes()
        self.assertEqual(generation.pin(raw), {"bytes": 420034,
            "sha256": "96c00613f3c4af8801ff0aa33a722dcba97c6392585524346d9047778a2ef6c2"})
        prior, review = generation.journal_catalog_source_predecessor(raw)
        self.assertEqual(generation.pin(prior), {"bytes": 420034,
            "sha256": "75eff67b2f9cdbd8535df70b1233fdb01a869520e0b9246c68b6c6aa11f26e65"})
        frozen = (ROOT / generation.QUALIFIER_DOMAIN_FIXTURE).read_bytes()
        self.assertEqual(generation.pin(frozen), {"bytes": 170890,
            "sha256": "a54550e0b584f59bcfa929fd49fa8d9aff8075dbe3f080ac0f7f81f04647a290"})
        row = json.loads(frozen)["files"][generation.JOURNAL_SOURCE]
        self.assertEqual(generation.pin(prior), row["current"])
        original = engine.history_inverse(prior, row["patch"], row["original"])
        self.assertEqual(generation.pin(original), {"bytes": 420035,
            "sha256": "393583b11dd990236ba499ada950b62e5e30daf3806c2dd7d2e042c147cda870"})
        self.assertEqual(review["physical_current"], generation.pin(raw))
        self.assertEqual(review["relation_current"], generation.pin(prior))
        self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
        for key in ("physical_capture_rewritten", "current_product_execution_qualified",
                    "whole_native_stack_qualified"):
            self.assertIs(review[key], False)
        self.assertEqual((ROOT / generation.JOURNAL_SOURCE).read_bytes(), raw)

    def test_current_journal_repair_refuses_all_partial_words_and_noncurrent_complete_bytes(self):
        from tools import hia_current_source_generation as generation
        raw = (ROOT / generation.JOURNAL_SOURCE).read_bytes()
        for mask in range(1, 16):
            mixed = raw
            for index, (old, new) in enumerate(generation.JOURNAL_CATALOG_REPLACEMENTS):
                self.assertEqual(raw.count(new), 1)
                if mask & (1 << index):
                    mixed = mixed.replace(new, old, 1)
            with self.subTest(reverted_words=mask), self.assertRaises(ValueError):
                generation.journal_catalog_source_predecessor(mixed)
        variants = (raw + b"\n", raw[:-1], bytearray(raw), b"", raw[:-1] + b"\0")
        for index, changed in enumerate(variants):
            with self.subTest(changed=index), self.assertRaises(ValueError):
                generation.journal_catalog_source_predecessor(changed)

    def test_current_journal_retained_comparison_keeps_physical_capture_current(self):
        from tools import hia_current_source_generation as generation
        _, held = generation.prepare(ROOT, project_reader=True)
        restored, review = generation._retained_store_sources(
            held, tuple(generation.RETAINED_STORE_CURRENT))
        journal = generation.JOURNAL_SOURCE
        self.assertEqual(generation.pin(held.captures[journal]), generation.JOURNAL_CATALOG_CURRENT_PIN)
        self.assertEqual(review["complete_current"][journal], generation.JOURNAL_CATALOG_CURRENT_PIN)
        self.assertEqual(review["complete_relation_current"][journal], generation.JOURNAL_CATALOG_RELATION_PIN)
        self.assertEqual(generation.pin(restored[journal]), generation.RETAINED_STORE_PRIOR[journal])
        self.assertEqual(review["original_journal_catalog_projection"]["physical_current"],
                         generation.JOURNAL_CATALOG_CURRENT_PIN)
        self.assertIs(review["physical_capture_rewritten"], False)
        self.assertIs(review["current_product_execution_qualified"], False)
        generation.verify_unchanged(held)

    def test_current_journal_retained_comparison_refuses_mixed_and_labels_historical_endpoint(self):
        from tools import hia_current_source_generation as generation
        _, actual = generation.prepare(ROOT, project_reader=True)
        names = tuple(generation.RETAINED_STORE_CURRENT)
        generation._retained_store_sources(actual, names)
        journal = generation.JOURNAL_SOURCE
        raw = actual.captures[journal]
        with tempfile.TemporaryDirectory(prefix="hia-journal-retained-current-") as temporary:
            root = Path(temporary)
            for name, value in actual.captures.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(value)
            path = root / journal
            for old, new in generation.JOURNAL_CATALOG_REPLACEMENTS:
                path.write_bytes(raw.replace(new, old, 1))
                held = generation.PhysicalHistory(root, Path.read_bytes)
                with self.subTest(word=new), self.assertRaises(ValueError):
                    generation._retained_store_sources(held, names)
            prior, _ = generation.journal_catalog_source_predecessor(raw)
            path.write_bytes(prior)
            held = generation.PhysicalHistory(root, Path.read_bytes)
            _, review = generation._retained_store_sources(held, names)
            self.assertIsNone(review["original_journal_catalog_projection"])
            self.assertEqual(review["complete_current"][journal], generation.JOURNAL_CATALOG_RELATION_PIN)
            self.assertEqual(held.captures[journal], prior)
            self.assertIs(review["current_product_execution_qualified"], False)
        generation.verify_unchanged(actual)

    def test_current_journal_source9_comparison_keeps_all_physical_inputs_current(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_delivery_source9_history as delivery
        _, held = generation.prepare(ROOT, project_reader=True)
        value = delivery.relation((ROOT / delivery.FIXTURE).read_bytes())
        names = sorted(set(value["files"]) | {delivery.SELF, delivery.FIXTURE, delivery.ENGINE})
        restored, _, review = delivery.prepare(held, names)
        journal = generation.JOURNAL_SOURCE
        self.assertEqual(generation.pin(held.captures[journal]), generation.JOURNAL_CATALOG_CURRENT_PIN)
        self.assertEqual(review["journal_catalog_source_history"]["physical_current"],
                         generation.JOURNAL_CATALOG_CURRENT_PIN)
        self.assertEqual(review["complete_relation_current_sources"][journal],
                         generation.JOURNAL_CATALOG_RELATION_PIN)
        self.assertEqual(generation.pin(restored[journal]),
                         {key: value["files"][journal]["old"][key] for key in ("bytes", "sha256")})
        self.assertIs(review["physical_capture_rewritten"], False)
        self.assertIs(review["current_product_execution_qualified"], False)
        generation.verify_unchanged(held)

    def test_current_source9_comparison_refuses_mixed_journal_deadline_and_gate_inputs(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_delivery_source9_history as delivery
        _, actual = generation.prepare(ROOT, project_reader=True)
        value = delivery.relation((ROOT / delivery.FIXTURE).read_bytes())
        names = sorted(set(value["files"]) | {delivery.SELF, delivery.FIXTURE, delivery.ENGINE})
        delivery.prepare(actual, names)
        journal = generation.JOURNAL_SOURCE
        raw = actual.captures[journal]
        with tempfile.TemporaryDirectory(prefix="hia-journal-source9-current-") as temporary:
            root = Path(temporary)
            for name, value in actual.captures.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(value)
                path.chmod(actual._initial[name][1])
            variants = [(journal, raw.replace(new, old, 1))
                        for old, new in generation.JOURNAL_CATALOG_REPLACEMENTS]
            variants.extend((name, actual.captures[name] + b"\n") for name in (
                generation.DEADLINE_CALLER_SOURCE, "tools/qualify_hia_emission_callers.py",
                "tools/qualify_hia_native_build_admission_callers.py",
                "tools/qualify_hia_store_artifact_profile_callers.py"))
            for index, (name, changed) in enumerate(variants):
                (root / name).write_bytes(changed)
                held = generation.PhysicalHistory(root, Path.read_bytes)
                try:
                    with self.subTest(index=index, path=name), self.assertRaises(ValueError):
                        delivery.prepare(held, names)
                finally:
                    (root / name).write_bytes(actual.captures[name])
        generation.verify_unchanged(actual)

    def test_current_cold_readback_binds_independently_declared_source_and_compiler(self):
        from tests.hia_installed_resource_history import NDU_COMPILER_SUCCESSOR
        raw = (ROOT / history.COLD_WORKFLOW).read_bytes()
        source = (ROOT / NDU_COMPILER_SUCCESSOR["compiler_source"]).read_bytes()
        self.assertEqual({"bytes": len(source), "sha256": history.pin(source)[1]},
                         NDU_COMPILER_SUCCESSOR["current_source"])
        rank = json.loads((ROOT / NDU_COMPILER_SUCCESSOR["rank_contract"]).read_bytes())
        self.assertEqual(rank["current_construction"]["compiler"],
                         NDU_COMPILER_SUCCESSOR["compiler_image"])
        for expected in (NDU_COMPILER_SUCCESSOR["current_source"],
                         NDU_COMPILER_SUCCESSOR["compiler_image"]):
            self.assertIn(str(expected["bytes"]).encode(), raw)
            self.assertIn(expected["sha256"].encode(), raw)
        prior = history.cold_readback_predecessor(raw)
        self.assertEqual(history.pin(prior), history.IDENTITIES[history.COLD_WORKFLOW][1])
        self.assertIn(b"acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9", prior)
        self.assertEqual(raw.count(b"qualification_wall_limit_seconds"),
                         prior.count(b"qualification_wall_limit_seconds"))
        self.assertEqual(raw.count(b"cleanup_wall_limit_seconds"),
                         prior.count(b"cleanup_wall_limit_seconds"))

    def test_current_cold_readback_refuses_wrong_source_compiler_and_missing_binding(self):
        raw = (ROOT / history.COLD_WORKFLOW).read_bytes()
        for before, after in (
            (b"645560", b"641344"),
            (b"0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2",
             b"acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"),
            (b"474309", b"474308"),
            (b"658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e",
             b"4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"),
            (b"          assert {'bytes': len(compiler_source)",
             b"          # assert {'bytes': len(compiler_source)"),
        ):
            self.assertEqual(raw.count(before), 1)
            with self.subTest(marker=before), self.assertRaisesRegex(ValueError, "unreviewed physical"):
                history.workflow_predecessor(history.COLD_WORKFLOW, raw.replace(before, after))

    def test_current_recipes_bind_all_sixty_source_phase_node_counts(self):
        catalog = json.loads((ROOT / "docs/HIA_COLD_PLAN_CATALOG.json").read_bytes())
        self.assertEqual(history.reviewed_phase_catalog(catalog), 479890)
        plans = {}
        for row in catalog:
            path = "examples/hia_bootstrap/cold_plans/" + row["id"] + ".hiacases"
            raw = (ROOT / path).read_bytes()
            self.assertEqual(raw[:8], b"HIAQPL01")
            self.assertEqual(struct.unpack_from("<3Q", raw, 8), (row["node_count"], 0, 0))
            self.assertEqual(history.pin(raw)[1], row["plan_sha256"])
            plans[row["id"]] = path
        for profile, roots in (("cold_front_inline_c2", 57), ("cold_front_word_c2", 59)):
            raw = (ROOT / "examples/hia_bootstrap" / profile / "cold_bundle_recipe.hiadat").read_bytes()
            self.assertEqual(raw[:8], b"HIAQBT01")
            self.assertEqual(struct.unpack_from("<3Q", raw, 16), (roots, 60, 907))
            for index, row in enumerate(catalog):
                at = 256 + (roots + index) * 384
                name_size = struct.unpack_from("<Q", raw, at + 168)[0]
                path_size = struct.unpack_from("<Q", raw, at + 176)[0]
                with self.subTest(profile=profile, phase=row["id"]):
                    self.assertEqual(raw[at:at + name_size].decode("ascii"), row["id"])
                    self.assertEqual(raw[at + 256:at + 256 + path_size].decode("ascii"), plans[row["id"]])
                    self.assertEqual(struct.unpack_from("<Q", raw, at + 104)[0], row["node_count"])

    def test_current_recipe_counts_have_complete_two_field_historical_inverses(self):
        for name, (roots, old_pin, current_pin) in history.RECIPE_IDENTITIES.items():
            current = (ROOT / name).read_bytes()
            historical = history.recipe_predecessor(name, current)
            with self.subTest(recipe=name):
                self.assertEqual(history.pin(current), current_pin)
                self.assertEqual(history.pin(historical), old_pin)
                self.assertEqual(history.recipe_successor(name, historical), current)
                self.assertEqual(history.reviewed_recipe_nodes(name, current), 479890)
                restored = bytearray(current)
                for index, label, before, after in history.RECIPE_NODE_ROWS:
                    at = 256 + (roots + index) * 384
                    self.assertEqual(struct.unpack_from("<Q", historical, at + 104)[0], before)
                    self.assertEqual(struct.unpack_from("<Q", current, at + 104)[0], after)
                    struct.pack_into("<Q", restored, at + 104, before)
                self.assertEqual(bytes(restored), historical)
        ancestor = (ROOT / "examples/hia_bootstrap/cold_bundle_recipe.hiadat").read_bytes()
        self.assertEqual(history.pin(ancestor),
                         (305632, "3ba3cf9771d59eb0df6d17bb899572b9ecf4dfbde9431be09a8284b7cc86e421"))

    def test_stale_partial_and_unrelated_recipe_changes_cannot_be_current(self):
        for name, (roots, _, _) in history.RECIPE_IDENTITIES.items():
            current = (ROOT / name).read_bytes()
            historical = history.recipe_predecessor(name, current)
            changes = [historical, current[:-1], current + b"\0"]
            for at in (16, 256 + 7 * 384 + 192, 256 + roots * 384 + 104,
                       256 + (roots + 60) * 384 + 8):
                changed = bytearray(current)
                changed[at] ^= 1
                changes.append(bytes(changed))
            for index, _, before, _ in history.RECIPE_NODE_ROWS:
                changed = bytearray(current)
                struct.pack_into("<Q", changed, 256 + (roots + index) * 384 + 104, before)
                changes.append(bytes(changed))
            for changed in changes:
                with self.subTest(recipe=name, changed=history.pin(changed)), \
                     self.assertRaisesRegex(ValueError, "unreviewed complete C2 recipe"):
                    history.reviewed_recipe_nodes(name, changed)
            with self.assertRaisesRegex(ValueError, "unreviewed complete C2 recipe"):
                history.recipe_successor(name, current)
            with self.assertRaisesRegex(ValueError, "immutable bytes"):
                history.recipe_predecessor(name, bytearray(current))

    def test_recipe_only_author_preserves_the_complete_default_author(self):
        physical = (ROOT / history.FRONTEND_AUTHOR).read_bytes()
        historical = history.frontend_author_predecessor(physical)
        old = {node.name: node for node in ast.parse(historical).body if isinstance(node, ast.FunctionDef)}
        new = {node.name: node for node in ast.parse(physical).body if isinstance(node, ast.FunctionDef)}
        self.assertEqual(ast.dump(new["generate"], include_attributes=False),
                         ast.dump(old["generate"], include_attributes=False))
        self.assertEqual(set(new), set(old) | {"generate_recipe"})
        contract = ast.parse((ROOT / "tools/hia_selfhost_contract.py").read_bytes())
        inventory, = (node.value for node in contract.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES"
                              for target in node.targets))
        self.assertIsInstance(inventory, ast.Tuple)
        self.assertEqual(sum(isinstance(value, ast.Constant) and value.value == history.FRONTEND_AUTHOR
                             for value in inventory.elts), 1)

    def test_actual_recipe_only_cli_writes_checks_and_refuses_bad_source_before_write(self):
        from tools import hia_front_inline_c2_profile as current
        catalog = json.loads((ROOT / "docs/HIA_COLD_PLAN_CATALOG.json").read_bytes())
        inputs = {"docs/HIA_NATIVE_SOURCE_AUTHORITY.json", history.METADATA,
                  "docs/HIA_COLD_PLAN_CATALOG.json", current.original.BUNDLE_RECIPE,
                  *current.front.AUTHOR_PINS}
        for role in current.front.PARENTS:
            inputs.add(current.original.BOOT + role + ".hepta")
            inputs.add(current.original.BOOT + current.front.selected_role(role) + ".hepta")
        inputs.update("examples/hia_bootstrap/cold_plans/" + row["id"] + ".hiacases" for row in catalog)
        with tempfile.TemporaryDirectory(prefix="hia-recipe-author-") as temporary:
            root = Path(temporary)
            before = {}
            for name in sorted(inputs):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
                before[name] = history.pin(target.read_bytes())
            authority = root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
            self.assertEqual(len(json.loads(authority.read_bytes())["paths"]), 1910)
            command = [sys.executable, "-B", str(ROOT / history.FRONTEND_AUTHOR),
                       "--source", str(root), "--recipe-only"]
            for flags in ([], ["--check"]):
                completed = subprocess.run([*command, *flags], cwd=ROOT,
                                           capture_output=True, text=True, timeout=120)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                report = json.loads(completed.stdout)
                self.assertEqual((report["phase_count"], report["qualification_nodes"]), (60, 479890))
                self.assertIs(report["whole_cold_qualified"], False)
                self.assertEqual([row["path"] for row in report["products"]], [current.CURRENT_BUNDLE])
                self.assertEqual((root / current.CURRENT_BUNDLE).read_bytes(),
                                 (ROOT / current.CURRENT_BUNDLE).read_bytes())
                self.assertEqual({name: history.pin((root / name).read_bytes()) for name in before}, before)
                self.assertEqual({path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()},
                                 set(inputs) | {current.CURRENT_BUNDLE})
            (root / current.CURRENT_BUNDLE).unlink()
            changed_path = root / "examples/hia_bootstrap/cold_plans/reference-names.hiacases"
            changed = bytearray(changed_path.read_bytes())
            struct.pack_into("<Q", changed, 8, 8220)
            changed_path.write_bytes(changed)
            refused = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("current C2 recipe source plan differs: reference-names", refused.stderr)
            self.assertFalse((root / current.CURRENT_BUNDLE).exists())
            self.assertEqual(history.pin(authority.read_bytes()), before["docs/HIA_NATIVE_SOURCE_AUTHORITY.json"])

    def test_complete_preparation_and_frontend_author_have_exact_source_inverses(self):
        prepared = history.preparation_predecessor((ROOT / history.PREPARATION).read_bytes())
        self.assertEqual(history.pin(prepared), history.PRIOR_PREPARE)
        profile = history.frontend_profile_predecessor((ROOT / history.FRONTEND_PROFILE).read_bytes())
        self.assertEqual(history.pin(profile),
                         (10908, "ed3bf939885294d98c5eba655f7f0236f5ade55c7ed114346feb2231a829c61e"))
        self.assertNotIn(b"source-qualification-phases", prepared)
        self.assertNotIn(b"hia_native_prepare_process", prepared)
        relation = json.loads((ROOT / history.FIXTURE).read_bytes())
        self.assertIs(relation["qualification_granted"], False)

    def test_current_wrappers_keep_source_phase_calls_and_owned_invocation(self):
        from tools import hia_native_cold_prepare as physical
        from tools import hia_native_front_inline_c2_prepare as inline
        from tools import hia_native_front_word_c2_prepare as word
        from tools import hia_native_prepare_process as process

        self.assertEqual(history.pin(Path(physical.__file__).read_bytes()), history.CURRENT_PREPARE)
        before = dict(vars(physical))
        for wrapper in (inline, word):
            fn = wrapper.preparation_function()
            with self.subTest(wrapper=wrapper.__name__):
                self.assertEqual(vars(physical), before)
                self.assertIsNot(fn.__globals__, vars(physical))
                self.assertEqual({key for key in before if fn.__globals__[key] is not before[key]}, {"main"})
                self.assertEqual(fn.__code__.co_consts.count("source-qualification-phases"), 1)
                self.assertEqual(fn.__code__.co_consts.count("source-qualification-phases-check"), 1)
                self.assertIn("tools.generate_hia_cold_source_phase_plans", fn.__code__.co_consts)
                invoke, = (value for value in fn.__code__.co_consts
                           if isinstance(value, CodeType) and value.co_name == "invoke")
                self.assertIn("capture", invoke.co_names)
                self.assertIn("tools.hia_native_prepare_process", invoke.co_names)
                self.assertIn("timed_out", invoke.co_consts)
                self.assertIn("preparation_completed", invoke.co_consts)
                self.assertIn("ownership", invoke.co_varnames)
        self.assertEqual((process.MAX_WORK_SECONDS, process.CLEANUP_SECONDS), (120, 3))

    def test_physical_metadata_binds_all_sixty_phases_and_the_eight_added_nodes(self):
        raw = (ROOT / history.METADATA).read_bytes()
        physical = json.loads(raw)
        historical = json.loads(history.metadata_predecessor(raw))
        current = physical["native_cold_qualification"]
        prior = historical["native_cold_qualification"]
        self.assertEqual((current["qualification_wall_limit_seconds"], current["cleanup_wall_limit_seconds"]),
                         (180, 3))
        self.assertEqual(current["checks"], prior["checks"])
        self.assertEqual(len(current["checks"]), 14)
        old_rows, new_rows = prior["phase_plan_catalog"], current["phase_plan_catalog"]
        self.assertEqual((len(old_rows), len(new_rows)), (60, 60))
        self.assertEqual(sum(row["node_count"] for row in old_rows), 479882)
        self.assertEqual(sum(row["node_count"] for row in new_rows), 479890)
        self.assertEqual(json.loads((ROOT / "docs/HIA_COLD_PLAN_CATALOG.json").read_bytes()), new_rows)
        changed = []
        for before, after in zip(old_rows, new_rows):
            if before != after:
                changed.append(after["id"])
                if after["id"] == "reference-core":
                    self.assertEqual((before["node_count"], after["node_count"]), (504, 504))
                    self.assertEqual(before["plan_sha256"],
                                     "1234727c5f130d51412fa2eaa7bd83d83fbc004cd1e8f86cf802a0cfedacc115")
                    self.assertEqual(after["plan_sha256"],
                                     "c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125")
                else:
                    self.assertEqual(after["node_count"], before["node_count"] + 4)
                self.assertEqual({key: value for key, value in before.items()
                                  if key not in ("node_count", "plan_sha256")},
                                 {key: value for key, value in after.items()
                                  if key not in ("node_count", "plan_sha256")})
            plan = (ROOT / "examples/hia_bootstrap/cold_plans" / (after["id"] + ".hiacases")).read_bytes()
            self.assertEqual(plan[:8], b"HIAQPL01")
            self.assertEqual(struct.unpack_from("<3Q", plan, 8), (after["node_count"], 0, 0))
            self.assertEqual(history.pin(plan)[1], after["plan_sha256"])
        self.assertEqual(changed, ["reference-names", "reference-core", "base"])
        restored = json.loads(raw)
        restored["native_cold_qualification"]["phase_plan_catalog"] = old_rows
        self.assertEqual(restored, historical)

    def test_every_original_combined_test_byte_and_ast_remains_recoverable(self):
        raw = (ROOT / history.COMBINED_TESTS).read_bytes()
        old = history.combined_test_predecessor(raw)
        self.assertEqual(history.pin(old),
                         (9022, "e311848c7c740bf64524aa22ced4d914b77930841d8ef73b314e4f176cd4e1bb"))
        original, selected = ast.parse(old), ast.parse(raw)
        original_class, = (node for node in original.body if isinstance(node, ast.ClassDef))
        selected_class, = (node for node in selected.body if isinstance(node, ast.ClassDef))
        self.assertEqual([node.name for node in original_class.body if isinstance(node, ast.FunctionDef)],
                         [node.name for node in selected_class.body if isinstance(node, ast.FunctionDef)])
        # The sole changed method statement explicitly reads a historical view.
        metadata_call = ast.parse('meta = json.loads(history.metadata_predecessor((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes()))["native_cold_qualification"]').body[0]
        prior_call = ast.parse('meta = json.loads((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())["native_cold_qualification"]').body[0]
        dump = lambda node: ast.dump(node, include_attributes=False)
        found = 0
        for method in selected_class.body:
            if isinstance(method, ast.FunctionDef):
                for index, node in enumerate(method.body):
                    if dump(node) == dump(metadata_call):
                        method.body[index] = prior_call
                        found += 1
        self.assertEqual(found, 1)
        self.assertEqual(dump(selected_class), dump(original_class))

    def test_unreviewed_physical_inputs_and_historical_substitution_are_refused(self):
        for name in history.IDENTITIES:
            raw = (ROOT / name).read_bytes()
            old = history._restore(name, raw)
            for changed in (raw[:-1], raw + b"\n", raw[:-1] + bytes([raw[-1] ^ 1]), old):
                with self.subTest(path=name), self.assertRaisesRegex(ValueError, "unreviewed physical"):
                    history._restore(name, changed)
        with self.assertRaisesRegex(ValueError, "immutable bytes"):
            history.metadata_predecessor(bytearray((ROOT / history.METADATA).read_bytes()))

    def test_current_workflows_require_new_nodes_and_run_framing_and_ownership_controls(self):
        for name, count in ((history.NORMAL_WORKFLOW, 1), (history.COLD_WORKFLOW, 3)):
            raw = (ROOT / name).read_bytes()
            prior = history.workflow_predecessor(name, raw)
            with self.subTest(workflow=name):
                self.assertEqual(raw.count(b"479890"), count)
                self.assertNotIn(b"479882", raw)
                self.assertEqual(prior.count(b"479882"), count)
                modules = lambda value: re.findall(rb"tests\.test_[A-Za-z0-9_]+", value)
                old_modules, new_modules = modules(prior), modules(raw)
                for module in set(old_modules):
                    self.assertEqual(new_modules.count(module), old_modules.count(module))
                self.assertEqual(new_modules.count(b"tests.test_hia_cold_source_phase_plans"), 1)
                self.assertEqual(new_modules.count(b"tests.test_hia_native_prepare_process"), 1)
                self.assertEqual(new_modules.count(b"tests.test_hia_cold_catalog_consumers"), 1)
                for marker in (b"timeout-minutes: 20", b"--kill-after=3s", b"--qualification-seconds 180"):
                    self.assertEqual(raw.count(marker), prior.count(marker))
                with self.assertRaisesRegex(ValueError, "unreviewed physical"):
                    history.workflow_predecessor(name, raw.replace(b"479890", b"479882", 1))
        normal = (ROOT / history.NORMAL_WORKFLOW).read_bytes()
        for name in (history.FIXTURE, "tools/hia_c2_source_history.py",
                     "tools/hia_native_prepare_process.py", "tests/test_hia_c2_source_history.py",
                     "tests/test_hia_native_prepare_process.py", "tests/test_hia_cold_catalog_consumers.py",
                     "tests/fixtures/hia_cold_catalog_consumers/**",
                     "tools/export_hia_native_cold_bootstrap.py", "tools/read_hia_exec_release.py"):
            trigger = "tests/fixtures/hia_c2_source_history/**" if name == history.FIXTURE else name
            self.assertIn(("      - '" + trigger + "'\n").encode(), normal)

    def test_complete_original_workflow_test_is_retained_with_reviewed_current_control(self):
        raw = (ROOT / history.WORKFLOW_TESTS).read_bytes()
        old = history.workflow_test_predecessor(raw)
        self.assertIn(b'(b"479882", b"479881")', old)
        self.assertIn(b'(b"479890", b"479881")', raw)
        old_tree, current_tree = ast.parse(old), ast.parse(raw)
        old_class, = (node for node in old_tree.body if isinstance(node, ast.ClassDef))
        current_class, = (node for node in current_tree.body if isinstance(node, ast.ClassDef))
        self.assertEqual([node.name for node in old_class.body if isinstance(node, ast.FunctionDef)],
                         [node.name for node in current_class.body if isinstance(node, ast.FunctionDef)])
        # The original mutation still refuses a smaller workload. Its positive
        # target is the reviewed current count, never an inequality or a skip.
        mutations = [node for node in ast.walk(current_class)
                     if isinstance(node, ast.Constant) and node.value == b"479890"]
        self.assertEqual(len(mutations), 1)
        mutations[0].value = b"479882"
        # Retained topology uses only the authenticated old view. The separate
        # current workflow control checks every actual step plus exactly one
        # capture step. Undo this exact adaptation before comparing the entire
        # original class, including all its other assertions and budgets.
        method, = (node for node in current_class.body if isinstance(node, ast.FunctionDef)
                   and node.name == "test_all_retained_steps_and_original_native_programs_remain")
        view = ast.parse("retained = history.workflow_predecessor(WORKFLOW, raw)").body[0]
        dump = lambda node: ast.dump(node, include_attributes=False)
        positions = [index for index, node in enumerate(method.body) if dump(node) == dump(view)]
        self.assertEqual(len(positions), 1)
        index = positions[0]
        self.assertEqual(dump(method.body[index + 1]),
                         dump(ast.parse("self.assertEqual(names(retained), names(parent))").body[0]))
        method.body[index:index + 2] = ast.parse("self.assertEqual(names(raw), names(parent))").body
        self.assertEqual(ast.dump(current_class, include_attributes=False),
                         ast.dump(old_class, include_attributes=False))

    def test_reviewed_catalog_requires_all_fields_order_and_actual_metadata(self):
        metadata = (ROOT / history.METADATA).read_bytes()
        entries = json.loads(metadata)["native_cold_qualification"]["phase_plan_catalog"]
        self.assertEqual(history.reviewed_phase_catalog(entries, metadata=metadata), 479890)
        self.assertEqual(history.reviewed_phase_catalog(entries), 479890)
        variants = [entries[:-1], list(reversed(entries)),
                    json.loads(history.metadata_predecessor(metadata))["native_cold_qualification"]["phase_plan_catalog"]]
        changed = json.loads(json.dumps(entries))
        changed[0]["node_count"] += 1
        changed[1]["node_count"] -= 1
        self.assertEqual(sum(row["node_count"] for row in changed), 479890)
        variants.append(changed)
        for field, value in (("plan_sha256", "0" * 64), ("extra", "unreviewed"),
                             ("node_count", float(entries[0]["node_count"]))):
            changed = json.loads(json.dumps(entries))
            changed[0][field] = value
            variants.append(changed)
        for changed in variants:
            with self.subTest(catalog=history.pin(json.dumps(changed).encode())), \
                 self.assertRaisesRegex(ValueError, "unreviewed complete current"):
                history.reviewed_phase_catalog(changed, metadata=metadata)
        with self.assertRaisesRegex(ValueError, "complete ordered"):
            history.reviewed_phase_catalog(tuple(entries), metadata=metadata)
        with self.assertRaisesRegex(ValueError, "unreviewed physical"):
            history.reviewed_phase_catalog(entries, metadata=metadata + b"\n")

    def test_changed_relation_or_retained_fixture_cannot_authorize_a_projection(self):
        physical = (ROOT / history.PREPARATION).read_bytes()
        relation = (ROOT / history.FIXTURE).read_bytes()
        with patch.object(Path, "read_bytes", return_value=relation + b"\n"), \
             self.assertRaisesRegex(ValueError, "complete C2 source history fixture changed"):
            history.preparation_predecessor(physical)
        raw = (ROOT / history.COMBINED_TESTS).read_bytes()
        actual_read = Path.read_bytes
        def changed_fixture(path):
            value = actual_read(path)
            return value + b"\n" if path == ROOT / history.RETAINED_TEST_FIXTURE else value
        with patch.object(Path, "read_bytes", changed_fixture), \
             self.assertRaisesRegex(ValueError, "complete original C2 test fixture changed"):
            history.combined_test_predecessor(raw)


if __name__ == "__main__":
    unittest.main()
