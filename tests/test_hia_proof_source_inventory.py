"""Proof provenance tracks admission sources without invoking a producer.

Comment-only changes happen in private source copies. Live checker bindings
continue to execute the genuine implementation; only source metadata changes.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from hepta import hia_safe_core as safe
from hepta import hia_scalar_proof_contract as scope
from hepta import hia_translation_validation as scalar

ROOT = Path(__file__).resolve().parents[1]
AVAILABLE = (platform.system() == "Linux"
             and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None
             and importlib.util.find_spec("z3") is not None)

# These independent entry points are not called by Core admission. The custody
# classes remain in the inventory because pinned_image calls check_owner on an
# existing binding; constructing that binding has a separate source contract.
# The v4 artifact store is an independent consumer of that constructed binding.
IMPORT_BOUNDARIES = {
    ("hia_program.py", ("execute_program",)),
    ("hia_core_json_source_map.py", ("mapping_for_migrated_core",)),
    ("hia_opcodes.py", ("validate_execution_observation",)),
    ("hia_worker_artifact_bundle.py", ("ArtifactBundleInputs", "__init__")),
    ("hia_worker_artifact_bundle.py", ("NativeWorkerArtifactBinding", "__init__")),
    ("hia_worker_artifact_bundle.py", ("NativeWorkerArtifactBinding", "artifact_store_code")),
    ("hia_worker_bundle.py", ("NativeWorkerBundleBinding", "__init__")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "__init__")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "capture_base")),
    ("hia_worker_scheduling_bundle.py", ("NativeWorkerSchedulingBinding", "capture_scheduler")),
}
COMMENT_TARGETS = (
    "hia_json_decode.py",
    "hia_core_admission_native.py",
    "hia_core_admission_sources.py",
    "hia_core_diagnostic_protocol.py",
    "hia_core_json_source_map.py",
    "hia_loaded_source.py",
    "hia_native_admission_io.py",
    "hia_worker_artifact_bundle.py",
    "object_structure.py",
)


class CoreAdmissionSourceInventoryTests(unittest.TestCase):
    def relative_import_closure(self, directory):
        pending, visited, boundaries = ["hia_program.py"], set(), set()

        def visit(node, filename, context=()):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                context += (node.name,)
                boundary = (filename, context)
                if boundary in IMPORT_BOUNDARIES:
                    boundaries.add(boundary)
                    return
            if isinstance(node, ast.ImportFrom) and node.level:
                self.assertEqual(node.level, 1, (filename, node.lineno))
                modules = [node.module] if node.module else [alias.name for alias in node.names]
                pending.extend(module + ".py" for module in modules)
            for child in ast.iter_child_nodes(node):
                visit(child, filename, context)

        while pending:
            filename = pending.pop()
            if filename in visited:
                continue
            visited.add(filename)
            visit(ast.parse((directory / filename).read_text()), filename)
        return visited, boundaries

    def assert_inventory(self, directory):
        visited, boundaries = self.relative_import_closure(directory)
        expected = visited | {"hia_core_admission_sources.py"}
        self.assertEqual(tuple(sorted(expected)), CORE_ADMISSION_SOURCE_FILES)
        self.assertEqual(boundaries, IMPORT_BOUNDARIES)
        for producer in ("hia_program_native.py", "hia_machine_x64.py",
                         "hia_machine_elf.py", "hia_native_byte_abi.py"):
            self.assertNotIn(producer, CORE_ADMISSION_SOURCE_FILES)
            self.assertNotIn(producer, safe.CHECKER_SOURCE_FILES)
        self.assertTrue(expected <= set(safe.CHECKER_SOURCE_FILES))
        self.assertTrue(expected <= set(scope._DEPENDENCIES))

    def test_relative_import_closure_and_inventory_itself_are_bound(self):
        self.assert_inventory(ROOT / "hepta")

    @contextmanager
    def admission_source_copy(self):
        with tempfile.TemporaryDirectory(prefix="hia-admission-source-closure-") as temporary:
            directory = Path(temporary)
            for name in CORE_ADMISSION_SOURCE_FILES:
                shutil.copyfile(ROOT / "hepta" / name, directory / name)
            yield directory

    def test_unlisted_missing_import_is_not_an_external_boundary(self):
        with self.admission_source_copy() as directory:
            path = directory / "hia_worker_artifact_bundle.py"
            path.write_text(path.read_text() + "\nfrom .hia_unlisted_missing_source import value\n")
            with self.assertRaises(FileNotFoundError):
                self.assert_inventory(directory)

    def test_artifact_owner_and_neighbor_methods_keep_their_imports_bound(self):
        for method in ("check_owner", "artifact_store_code_extra"):
            with self.subTest(method=method), self.admission_source_copy() as directory:
                path = directory / "hia_worker_artifact_bundle.py"
                source = path.read_text()
                if method == "check_owner":
                    needle = "    def check_owner(self):\n"
                    self.assertEqual(source.count(needle), 1)
                    source = source.replace(needle, needle +
                        "        from .hia_unlisted_checker_probe import value\n")
                else:
                    needle = "    def artifact_store_code(self, manifest):\n"
                    self.assertEqual(source.count(needle), 1)
                    source = source.replace(needle,
                        "    def artifact_store_code_extra(self):\n"
                        "        from .hia_unlisted_checker_probe import value\n\n" + needle)
                path.write_text(source)
                (directory / "hia_unlisted_checker_probe.py").write_text("value = None\n")
                visited, boundaries = self.relative_import_closure(directory)
                self.assertIn("hia_unlisted_checker_probe.py", visited)
                self.assertEqual(boundaries, IMPORT_BOUNDARIES)
                with self.assertRaises(AssertionError):
                    self.assert_inventory(directory)

    def test_active_v4_owner_is_checked_before_image_lookup(self):
        from hepta import hia_native_helpers as authority
        from hepta.hia_worker_artifact_bundle import NativeWorkerArtifactBinding

        owner = (authority.os.getpid(), authority.threading.get_ident())
        binding = NativeWorkerArtifactBinding.__new__(NativeWorkerArtifactBinding)
        binding.owner = owner
        image, factory = object(), object()
        with tempfile.TemporaryDirectory(prefix="hia-v4-owner-lookup-") as temporary:
            manifest, source = Path(temporary) / "manifest", Path(temporary) / "source"
            manifest.write_bytes(b"manifest")
            source.write_bytes(b"source")
            binding.images = {(str(manifest.resolve()), str(source.resolve()), "schema", factory): image}
            with (patch.object(authority, "_ACTIVE", binding),
                  patch.object(authority, "_SCOPE_OWNER", owner),
                  patch.object(binding, "check_owner", wraps=binding.check_owner) as check):
                self.assertIs(authority.pinned_image(str(manifest), source, "schema", factory), image)
                check.assert_called_once_with()
                binding.owner = (-1, -1)
                with self.assertRaisesRegex(ValueError, "original process and thread"):
                    authority.pinned_image(str(manifest), source, "schema", factory)


    def test_migration_map_has_only_its_explicit_hosted_caller(self):
        references = []

        def visit(node, filename, context=()):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                context += (node.name,)
            if (isinstance(node, ast.ImportFrom) and node.level == 1
                    and node.module == "hia_core_json_source_map"
                    and any(alias.name == "mapping_for_migrated_core" for alias in node.names)):
                references.append((filename, context, "import"))
            if ((isinstance(node, ast.Name) and node.id == "mapping_for_migrated_core")
                    or (isinstance(node, ast.Attribute) and node.attr == "mapping_for_migrated_core")):
                references.append((filename, context, "use"))
            for child in ast.iter_child_nodes(node):
                visit(child, filename, context)

        for path in sorted((ROOT / "hepta").glob("*.py")):
            visit(ast.parse(path.read_text(encoding="utf-8")), path.name)
        self.assertEqual(references, [
            ("hia_core_upgrade.py", ("migrate_program",), "import"),
            ("hia_core_upgrade.py", ("migrate_program",), "use"),
        ])
        self.assertNotIn("hia_core_upgrade.py", CORE_ADMISSION_SOURCE_FILES)
        self.assertIn("hia_core_json_source_map.py", CORE_ADMISSION_SOURCE_FILES)

    def test_only_exact_migration_entry_is_an_import_boundary(self):
        missing = "from .hia_unlisted_missing_migration_probe import value"
        with self.admission_source_copy() as directory:
            path = directory / "hia_core_json_source_map.py"
            source = path.read_text()
            needle = "    from .hia_core_upgrade import require_hosted_migration, select_migration\n"
            self.assertEqual(source.count(needle), 1)
            path.write_text(source.replace(needle, needle + "    " + missing + "\n"))
            self.assert_inventory(directory)

        for location in ("top_level", "admitted_helper", "neighbor_function", "class_method"):
            with self.subTest(location=location), self.admission_source_copy() as directory:
                path = directory / "hia_core_json_source_map.py"
                source = path.read_text()
                if location == "top_level":
                    source += "\n" + missing + "\n"
                elif location == "admitted_helper":
                    needle = "def _map_from_positions(checked, raw, source_name, positioned):\n"
                    self.assertEqual(source.count(needle), 1)
                    source = source.replace(needle, needle + "    " + missing + "\n")
                elif location == "neighbor_function":
                    source += "\ndef mapping_for_migrated_core_neighbor():\n    " + missing + "\n"
                else:
                    source += ("\nclass MigrationMapNeighbor:\n"
                               "    def mapping_for_migrated_core(self):\n        " + missing + "\n")
                path.write_text(source)
                with self.assertRaises(FileNotFoundError):
                    self.relative_import_closure(directory)

    def test_real_admission_and_source_map_do_not_call_hosted_migration(self):
        import json
        from hepta import hia_core_json_source_map as maps
        from hepta import hia_core_upgrade as migration
        from hepta.hia_program import verify_program
        from tests.test_hia_program import arithmetic

        raw = json.dumps(arithmetic("int.add.wrap", "u32"),
                         sort_keys=True, separators=(",", ":")).encode("utf-8")
        with (patch.object(maps, "mapping_for_migrated_core",
                           side_effect=AssertionError("independent migration map reached")),
              patch.object(migration, "migrate_program",
                           side_effect=AssertionError("hosted migration dispatcher reached")),
              patch.object(maps, "_map_from_positions", wraps=maps._map_from_positions) as original_map):
            checked = verify_program(raw)
            mapped = maps.mapping_for_admitted_core(checked, raw, "<admission-boundary>")
        original_map.assert_called_once()
        self.assertEqual(mapped["core_sha256"], checked.sha256)
        self.assertEqual(mapped["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(mapped["source_bytes"], len(raw))
        self.assertFalse(mapped["mapping_grants_admission"])


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned z3-solver are required")
class ProofSourceInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_program import verify_program
        from hepta.hia_program_native import emit_program_machine, compile_program_machine
        from tests.test_hia_program import arithmetic

        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-proof-source-inventory-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.core = verify_program(arithmetic("int.add.wrap", "u32"))
        cls.image = emit_program_machine(cls.core)
        final = cls.root / "reference.so"
        compile_program_machine(cls.image, program=cls.core, output=final, linker="ld")
        cls.final_bytes = final.read_bytes()

    @contextmanager
    def source_copy(self):
        original = Path(safe.__file__).parent
        names = set(safe.CHECKER_SOURCE_FILES) | set(scope._source_identity("validate_translation"))
        with tempfile.TemporaryDirectory(prefix="source-", dir=self.root) as temporary:
            directory = Path(temporary)
            for name in names:
                shutil.copyfile(original / name, directory / name)
            with (patch.object(safe, "__file__", str(directory / "hia_safe_core.py")),
                  patch.object(scope, "__file__", str(directory / "hia_scalar_proof_contract.py"))):
                yield directory

    @staticmethod
    def comment(path):
        path.write_bytes(path.read_bytes() + b"\n# private source metadata consistency control\n")

    def test_comment_only_changes_update_both_source_identities(self):
        for target in COMMENT_TARGETS:
            with self.subTest(target=target), self.source_copy() as directory:
                safe_before = safe._checker_source_identity()
                scalar_before = scope._source_identity("validate_translation")
                self.comment(directory / target)
                digest = sha256((directory / target).read_bytes()).hexdigest()
                safe_after = safe._checker_source_identity()
                scalar_after = scope._source_identity("validate_translation")
                self.assertNotEqual(safe_before[target], safe_after[target])
                self.assertNotEqual(scalar_before[target], scalar_after[target])
                self.assertEqual(safe_after[target], digest)
                self.assertEqual(scalar_after[target], digest)

    def test_unchanged_private_sources_keep_both_positive_proofs(self):
        with self.source_copy():
            machine = safe.validate_safe_core_artifact(
                self.core, self.image.object_bytes, self.final_bytes)
            scalar_result = scalar.validate_translation(self.core, self.core)
            self.assertTrue(machine["ok"])
            self.assertEqual(scalar_result["status"], "proved")
            self.assertEqual(machine["checker"]["source_identity"], safe._checker_source_identity())
            self.assertEqual(scalar_result["checker"]["source_identity"],
                             scope._source_identity("validate_translation"))
            self.assertFalse(machine["checker"]["producer_reemission_used"])

    def test_safe_core_refuses_comment_drift_during_validation(self):
        original = safe._Theory.reference
        for target in COMMENT_TARGETS:
            with self.subTest(target=target), self.source_copy() as directory:
                before = safe._checker_source_identity()

                def reference(theory, *args, **kwargs):
                    result = original(theory, *args, **kwargs)
                    self.comment(directory / target)
                    return result

                with patch.object(safe._Theory, "reference", reference):
                    with self.assertRaisesRegex(safe.SafeCoreRejected, "checker or solver source changed"):
                        safe.validate_safe_core_artifact(
                            self.core, self.image.object_bytes, self.final_bytes)
                self.assertNotEqual(before[target], safe._checker_source_identity()[target])

    def test_scalar_proof_refuses_comment_drift_during_validation(self):
        original = scalar._Encoder.function
        for target in COMMENT_TARGETS:
            with self.subTest(target=target), self.source_copy() as directory:
                before = scope._source_identity("validate_translation")

                def function(encoder, *args, **kwargs):
                    result = original(encoder, *args, **kwargs)
                    self.comment(directory / target)
                    return result

                with patch.object(scalar._Encoder, "function", function):
                    result = scalar.validate_translation(self.core, self.core)
                self.assertNotEqual(before[target], scope._source_identity("validate_translation")[target])
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(result["reason"], "scope_checker_identity_changed_or_unavailable")
                self.assertEqual(result["checker"]["source_identity"], before)
                self.assertIsNone(result["counterexample"])


if __name__ == "__main__":
    unittest.main()
