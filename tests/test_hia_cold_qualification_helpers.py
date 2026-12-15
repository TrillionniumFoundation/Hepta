"""The separately derived tools preserve the original cold qualification graph."""
from hashlib import sha256
import struct
import unittest

from tools import generate_hia_cold_toolchain_build as build


class ColdQualificationHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.generate_hia_cold_source_phase_plans import source_frame_recipe_predecessor
        actual = (build.ROOT / build.BUNDLE_RECIPE).read_bytes()
        if struct.unpack_from("<Q", actual, 16)[0] == 56:
            actual = build.qualification_factory_predecessor(actual)
        cls.current = source_frame_recipe_predecessor(actual)
        cls.original = build.original_qualification_recipe(cls.current)
        cls.extended = build.qualification_helper_recipe(cls.current)
        cls.graph = build.Build(build.ROOT)
        build.stage_semantic(cls.graph)
        cls.stage = cls.graph.stages[0]

    def test_complete_predecessor_and_idempotent_extension(self):
        self.assertEqual(len(self.original), 304864)
        self.assertEqual(sha256(self.original).hexdigest(),
                         "cb3ff5a00c0a282aa29d08b255e4f4c9f51d58d87dc7f7d97c880144d43ac7e0")
        self.assertEqual(build.original_qualification_recipe(self.extended), self.original)
        self.assertEqual(build.qualification_helper_recipe(self.extended), self.extended)
        self.assertEqual(struct.unpack_from("<3Q", self.extended, 16), (55, 60, 907))

    def test_every_original_root_and_phase_record_remains_exact(self):
        self.assertEqual(self.extended[256:256 + 53 * 384],
                         self.original[256:256 + 53 * 384])
        self.assertEqual(self.extended[256 + 55 * 384:256 + 115 * 384],
                         self.original[256 + 53 * 384:256 + 113 * 384])
        self.assertEqual(self.extended[56:96], self.original[56:96])
        self.assertEqual(build.phase_sources(self.extended), build.phase_sources(self.original))
        self.assertEqual(len(build.phase_sources(self.extended)), 60)

    def test_only_declared_compiler_bindings_change(self):
        old_start, new_start = 256 + 113 * 384, 256 + 115 * 384
        replacements = {"assembly": (4, 53), "projector": (5, 54)}
        counts = {name: 0 for name in replacements}
        for index in range(907):
            before = self.original[old_start + index * 288:old_start + (index + 1) * 288]
            after = self.extended[new_start + index * 288:new_start + (index + 1) * 288]
            kind, role = struct.unpack_from("<2Q", before)
            size = struct.unpack_from("<Q", before, 24)[0]
            alias = before[160:160 + size].decode("ascii")
            if kind == 0 and alias in replacements and role == replacements[alias][0]:
                self.assertEqual(after[:8], before[:8])
                self.assertEqual(after[16:], before[16:])
                self.assertEqual(struct.unpack_from("<Q", after, 8)[0], replacements[alias][1])
                counts[alias] += 1
            else:
                self.assertEqual(after, before)
        self.assertEqual(counts["assembly"], 52)
        self.assertGreater(counts["projector"], 0)

    def test_changed_original_or_helper_fields_are_rejected(self):
        # These alter actual trust-root, phase, binding and helper identity bytes.
        locations = (256 + 4 * 384 + 192, 256 + 5 * 384 + 64,
                     256 + 55 * 384 + 104, 256 + 115 * 384 + 8,
                     256 + 53 * 384 + 24, 256 + 53 * 384 + 32,
                     256 + 54 * 384 + 64, 256 + 54 * 384 + 192)
        for location in locations:
            changed = bytearray(self.extended)
            changed[location] ^= 1
            with self.subTest(location=location), self.assertRaises(ValueError):
                build.qualification_helper_recipe(bytes(changed))
        for invalid in (self.extended[:-1], self.extended + b"\0",
                        self.original[:-1], b"HIAQBT01" + bytes(248)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                build.qualification_helper_recipe(invalid)
        partial = bytearray(self.extended)
        struct.pack_into("<Q", partial, 16, 54)
        with self.assertRaises(ValueError):
            build.qualification_helper_recipe(partial)

    def test_original_root_equalities_and_separate_native_publications(self):
        rows = self.stage.p.describe()
        equality_labels = {row["label"] for row in rows if row["operation"] == 6}
        for name in ("generic-filter", "v1", "assembly", "projector"):
            self.assertIn("bootstrap-" + name + "-entire-image-equality", equality_labels)
        publications = {row["name"]: row for row in self.graph.publications}
        for name in build.BOOTSTRAP[:4]:
            self.assertEqual(publications[name]["path"], name)
        for index, name, _, _ in build.QUALIFICATION_HELPERS:
            row = publications[build.artifact(index, name)]
            self.assertEqual(row["path"], build.root_path(index, name))
            self.assertEqual(row["mode"], 0o500)
            self.assertEqual(row["flags"], 1)
            self.assertNotIn(row["path"], build.BOOTSTRAP)
        self.assertEqual(publications[build.COLD_ASSEMBLY]["path"], "")
        self.assertEqual(publications[build.COLD_ASSEMBLY]["flags"], 0)

    def test_projector_emissions_use_same_current_wire_and_original_roots(self):
        calls = {row["label"]: row for row in self.stage.p.describe()
                 if row["operation"] == 5}
        name = build.PROJECTOR_FRONT
        original = calls[name + ":independent-word-machine-emission"]
        derived = calls[name + ":derived-cold-frontend-machine-emission"]
        self.assertEqual(original["args"][1], derived["args"][1])
        self.assertEqual(derived["args"][0], self.stage.seeds["cold-bulk-word"])
        self.assertEqual(calls[name + ":actual-source-to-Core"]["args"][0],
                         self.stage.bound[(0, 0)])
        labels = {row["label"] for row in self.stage.p.describe()}
        for label in (original["label"], derived["label"], "derive-qualification-projector"):
            self.assertIn(label + ":exit-zero", labels)
            self.assertIn(label + ":stderr-empty", labels)


class CurrentWordQualificationFactoryTests(unittest.TestCase):
    """One explicit factory binding; original bootstrap and complete plans remain."""

    @staticmethod
    def predecessor():
        raw = (build.ROOT / build.BUNDLE_RECIPE).read_bytes()
        return build.qualification_factory_predecessor(raw)

    @staticmethod
    def fixture_root(directory):
        import shutil
        from pathlib import Path
        from tools import generate_hia_cold_source_phase_plans as phases
        root = Path(directory)
        previous = CurrentWordQualificationFactoryTests.predecessor()
        for path in (*build.phase_sources(previous), phases.CATALOG, phases.METADATA):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(build.ROOT / path, target)
        (root / build.BUNDLE_RECIPE).write_bytes(previous)
        return root

    def test_complete_recipe_inverse_keeps_all_roots_phases_and_other_bindings(self):
        previous = self.predecessor()
        actual = build.qualification_factory_recipe(previous, profile=build.QUALIFICATION_FACTORY_PROFILE)
        self.assertEqual(struct.unpack_from("<3Q", actual, 16), (56, 60, 907))
        self.assertEqual(len(actual), len(previous) + 384)
        self.assertEqual(actual[256:256 + 55 * 384], previous[256:256 + 55 * 384])
        self.assertEqual(actual[256 + 56 * 384:256 + 116 * 384],
                         previous[256 + 55 * 384:256 + 115 * 384])
        self.assertEqual(actual[56:96], previous[56:96])
        self.assertEqual(actual[128:256], previous[128:256])
        changes = []
        for index in range(907):
            old_at = 256 + 115 * 384 + index * 288
            new_at = 256 + 116 * 384 + index * 288
            old = previous[old_at:old_at + 288]
            new = actual[new_at:new_at + 288]
            if old != new:
                changes.append(index)
                self.assertEqual(struct.unpack_from("<4Q", old), (0, 40, 0, 7))
                self.assertEqual(struct.unpack_from("<4Q", new), (0, 55, 0, 7))
                self.assertEqual(old[:8] + old[16:], new[:8] + new[16:])
                self.assertEqual(new[160:167], b"factory")
        self.assertEqual(changes, [268])
        self.assertEqual(build.qualification_factory_predecessor(actual), previous)
        self.assertEqual(build.qualification_factory_recipe(actual,
                         profile=build.QUALIFICATION_FACTORY_PROFILE), actual)
        from tools.generate_hia_cold_source_phase_plans import source_frame_recipe_predecessor
        old = build.original_qualification_recipe(source_frame_recipe_predecessor(previous))
        self.assertEqual(sha256(old).hexdigest(), build.ORIGINAL_QUALIFICATION_RECIPE_SHA256)

    def test_changed_original_or_new_recipe_bytes_and_partial_extensions_refuse(self):
        previous = self.predecessor()
        actual = build.qualification_factory_recipe(previous, profile=build.QUALIFICATION_FACTORY_PROFILE)
        locations = (256 + 40 * 384 + 192, 256 + 55 * 384 + 24,
                     256 + 55 * 384 + 32, 256 + 55 * 384 + 64,
                     256 + 55 * 384 + 192, 256 + (56 + 21) * 384 + 104,
                     256 + 116 * 384 + 267 * 288 + 8,
                     256 + 116 * 384 + 268 * 288 + 8,
                     256 + 116 * 384 + 268 * 288 + 160, 96)
        for offset in locations:
            changed = bytearray(actual)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                build.qualification_factory_recipe(bytes(changed), profile=build.QUALIFICATION_FACTORY_PROFILE)
        for value in (actual[:-1], actual + b"\0", previous[:-1], bytearray(actual)):
            with self.subTest(kind=type(value).__name__, size=len(value)), self.assertRaises(ValueError):
                build.qualification_factory_predecessor(value)
        with self.assertRaisesRegex(ValueError, "original complete"):
            build.original_qualification_recipe(actual)

    def test_semantic_plan_adds_only_one_publication_of_the_existing_word_image(self):
        original, selected = build.Build(build.ROOT), build.Build(build.ROOT)
        build.stage_semantic(original)
        build.stage_semantic(selected, qualification_factory_profile=build.QUALIFICATION_FACTORY_PROFILE)
        old, new = original.stages[0], selected.stages[0]
        self.assertEqual(new.p.nodes[:-1], old.p.nodes)
        self.assertEqual(new.bindings, old.bindings)
        self.assertEqual(new.flats, old.flats)
        self.assertEqual(new.tools, old.tools)
        self.assertEqual(new.seeds, old.seeds)
        self.assertEqual(selected.publications[:-1], original.publications)
        extra = selected.publications[-1]
        self.assertEqual(extra, {"name": "artifact-055-qualification_factory",
            "path": "roots/artifact-055-qualification_factory", "mode": 0o500,
            "flags": 1, "max_bytes": 64 << 20})
        last = new.p.describe()[-1]
        self.assertEqual(last["operation"], 12)
        self.assertEqual(last["args"], [new.seeds["word"]])
        self.assertEqual(build.TOP_ROOTS[40], "hia-seed-backend")
        calls = {row["label"]: row for row in new.p.describe() if row["operation"] == 5}
        self.assertEqual(calls["seed_word_backend:independent-v1-machine-emission"]["args"][0],
                         new.seeds["v1"])
        self.assertIn("bootstrap-v1-entire-image-equality",
                      {row["label"] for row in new.p.describe() if row["operation"] == 6})

    def test_normal_profile_is_explicit_idempotent_and_checks_actual_source_again(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture_root(directory)
            path = root / build.BUNDLE_RECIPE
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            selected = build.normalize_bundle_recipe(path, source_phase_profile=build.SOURCE_FRAME_PROFILE,
                qualification_factory_profile=build.QUALIFICATION_FACTORY_PROFILE)
            self.assertEqual(selected, build.qualification_factory_recipe(before[build.BUNDLE_RECIPE],
                             profile=build.QUALIFICATION_FACTORY_PROFILE))
            self.assertEqual(build.normalize_bundle_recipe(path, source_phase_profile=build.SOURCE_FRAME_PROFILE,
                qualification_factory_profile=build.QUALIFICATION_FACTORY_PROFILE), selected)
            expected = {**before, build.BUNDLE_RECIPE: selected}
            self.assertEqual({str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}, expected)
            with self.assertRaises(ValueError):
                build.normalize_bundle_recipe(path, source_phase_profile=build.SOURCE_FRAME_PROFILE)
            with self.assertRaises(ValueError):
                build.normalize_bundle_recipe(path)
            self.assertEqual(path.read_bytes(), selected)

    def test_new_factory_selection_does_not_bypass_any_actual_plan_or_deadline(self):
        import json
        import tempfile
        from tools import generate_hia_cold_source_phase_plans as phases
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture_root(directory)
            recipe = root / build.BUNDLE_RECIPE
            previous = recipe.read_bytes()
            plan = root / (phases.PLANS + "reference-exports.hiacases")
            original_plan = plan.read_bytes()
            plan.write_bytes(original_plan[:-1] + bytes([original_plan[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, "catalog-bound"):
                build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE,
                    qualification_factory_profile=build.QUALIFICATION_FACTORY_PROFILE)
            self.assertEqual(recipe.read_bytes(), previous)
            plan.write_bytes(original_plan)
            metadata_path = root / phases.METADATA
            metadata = json.loads(metadata_path.read_bytes())
            metadata["native_cold_qualification"]["qualification_wall_limit_seconds"] = 181
            metadata_path.write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError, "original deadlines"):
                build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE,
                    qualification_factory_profile=build.QUALIFICATION_FACTORY_PROFILE)
            self.assertEqual(recipe.read_bytes(), previous)

    def test_unknown_and_unpaired_profile_refuse_before_source_access(self):
        import subprocess
        import sys
        for profile, phase in (("unknown", build.SOURCE_FRAME_PROFILE),
                               (build.QUALIFICATION_FACTORY_PROFILE, None)):
            with self.subTest(profile=profile, phase=phase), self.assertRaisesRegex(ValueError, "profile"):
                build.generate("/absent-qualification-source", source_phase_profile=phase,
                               qualification_factory_profile=profile)
        for script, args in (
            ("generate_hia_cold_toolchain_build.py", ["--source", "/absent-source"]),
            ("hia_native_cold_prepare.py", ["--source", "/absent-source", "--base", "absent",
              "--preseed", "/absent-preseed", "--output", "/absent-output"]),
        ):
            path = str(build.ROOT / "tools" / script)
            argv = [path, *args, "--qualification-factory-profile", "unknown"]
            code = ("import sys,runpy;sys.path.insert(0," + repr(str(build.ROOT))
                    + ");sys.argv=" + repr(argv) + ";runpy.run_path("
                    + repr(path) + ",run_name='__main__')")
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code],
                                    capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"invalid choice", result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)

    def test_original_complete_recipe_and_contract_authors_remain_byte_identical(self):
        import ast
        from pathlib import Path
        raw = Path(build.__file__).read_text()
        expected = {
            "qualification_helper_row": "f1ea8958881fee88f56f680c7bc26e3c4f288267598a390249a1bef2a15bdaed",
            "original_qualification_recipe": "58c9eba5024451356b94f6a362328d269e5d9d25fb518b40fcf34469d1e2c8df",
            "qualification_helper_recipe": "c43eb0d4149ac138069e938d1fd7cadfd65a8beb5b36e9c548d28dfdc91a3d4d",
            "stage_binding": "bdd17f33a0c394b97114d9667739b46b0fe4cd73c267406dcd8ad5e5deba9cc3",
            "encode_metadata": "64e4db4bd64f3e1b0a8fbbac347d255ce4724201a5d0326587b204113f4c1286",
        }
        actual = {node.name: sha256("\n".join(raw.split("\n")[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                  for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name in expected}
        self.assertEqual(actual, expected)

    def test_original_v1_refuses_resource26_and_separate_word_admission_keeps_bounds(self):
        import ast
        from tools.generate_hia_seed_backend import program as original_program
        from tools.generate_hia_seed_word_backend import program as word_program
        names = {"data", "register_list", "zero_tail", "resource_admit"}
        def functions(source):
            body = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name in names]
            self.assertEqual({n.name for n in body}, names)
            def word(buf, at):
                self.assertTrue(type(at) is int and 0 <= at <= len(buf) - 8)
                return struct.unpack_from("<Q", buf, at)[0]
            scope = {"readbuf": bytes, "mutbuf": bytearray, "u64": int,
                     "word": word, "get": word, "choose": lambda c, y, n: y if c else n}
            exec(compile(ast.Module(body=body, type_ignores=[]), "<complete-admission-only>", "exec"), scope)
            return scope["resource_admit"]
        old, selected = functions(original_program()), functions(word_program())
        def packet(op, kind=4, inputs=3, outputs=0, register=2):
            wire = bytearray(128)
            struct.pack_into("<8Q", wire, 0, 38, 64, 96, inputs, 120, outputs, 0, 0)
            struct.pack_into("<4Q", wire, 64, op, kind, inputs, outputs)
            struct.pack_into("<3Q", wire, 96, 0, 1, register)
            return bytes(wire)
        workspace = bytearray(128)
        for offset, value in ((48, 64), (56, 3), (64, 3), (88, 128)):
            struct.pack_into("<Q", workspace, offset, value)
        self.assertEqual((old(packet(5), workspace, 0), selected(packet(5), workspace, 0)), (1, 1))
        self.assertEqual((old(packet(26), workspace, 0), selected(packet(26), workspace, 0)), (0, 1))
        for raw in (packet(26, kind=3), packet(26, inputs=2), packet(26, outputs=1),
                    packet(26, register=3), packet(27), packet(25)):
            with self.subTest(packet=raw.hex()):
                self.assertEqual(old(raw, workspace, 0), 0)
                self.assertEqual(selected(raw, workspace, 0), 0)


if __name__ == "__main__":
    unittest.main()
