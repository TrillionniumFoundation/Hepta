"""Name development templates honestly while preserving complete HIA outputs."""
from contextlib import redirect_stdout
from copy import deepcopy
import ast
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import hia_native_package_custody as custody
from tools.hia_native_package_source_history import pin, rewrite
from tools import hia_native_package_optional_target_successor as target_successor
from tests import test_hia_native_package_custody as original_controls

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "tests/fixtures/hia_authoring_source_suffix_v1.json"
PROFILE_SHA256 = "72f00ce47ae97b4ffd50b26e7d27f7174f2e7b9a689f1472c260e89e4944aa27"


def profile():
    raw = (ROOT / PROFILE).read_bytes()
    if sha256(raw).hexdigest() != PROFILE_SHA256:
        raise ValueError("complete authoring naming profile differs")
    return json.loads(raw)


class AuthoringSourceSuffixTests(unittest.TestCase):
    def test_templates_keep_complete_bytes_and_cannot_be_mislabelled_as_hia(self):
        value = profile()
        self.assertEqual(value["original_commit"],
                         "7dffa867f8fa6cea68ecc1eafb373196850c0468")
        self.assertEqual(value["source_language"],
                         "python-syntax-development-authoring-template")
        self.assertFalse(value["public_hia_source"])
        for row in value["renames"]:
            with self.subTest(path=row["new_path"]):
                raw = (ROOT / row["new_path"]).read_bytes()
                self.assertEqual(pin(raw), row["unchanged_source"])
                self.assertFalse((ROOT / row["old_path"]).exists())
                self.assertTrue(row["new_path"].endswith(".author.py"))
                tree = ast.parse(raw)
                self.assertTrue(tree.body)
                self.assertTrue(all(isinstance(node, ast.FunctionDef) for node in tree.body))
                with self.assertRaises(ValueError):
                    assemble_program(raw)
                self.assertIn(row["new_path"], custody.OPTIONAL_TARGET_SOURCES)
                self.assertNotIn(row["old_path"], custody.OPTIONAL_TARGET_SOURCES)

    def test_complete_generator_and_custody_relations_are_exact_in_both_directions(self):
        for name, relation in profile()["source_relations"].items():
            with self.subTest(path=name):
                current = target_successor.retained_source(ROOT, name)
                previous = rewrite(current, relation, inverse=True)
                self.assertEqual(rewrite(previous, relation), current)
                for raw in (current + b"\n", current[:-1], bytearray(current)):
                    with self.assertRaises(ValueError):
                        rewrite(raw, relation, inverse=True)
                bad = deepcopy(relation)
                bad["hunks"][0]["new_hex"] += "00"
                with self.assertRaises(ValueError):
                    rewrite(current, bad, inverse=True)
        relation = profile()["source_relations"]["tools/hia_native_package_custody.py"]
        current = target_successor.retained_source(ROOT, "tools/hia_native_package_custody.py")
        previous = rewrite(current, relation, inverse=True)
        expected = previous
        for row in profile()["renames"]:
            self.assertEqual(expected.count(row["old_path"].encode()), 1)
            expected = expected.replace(row["old_path"].encode(), row["new_path"].encode())
        self.assertEqual(expected, current)

    def test_hia_outputs_historical_records_and_original_assertions_are_unchanged(self):
        value = profile()
        for name, expected in (value["generated_hia_unchanged"]
                               | value["preserved_historical_records"]).items():
            with self.subTest(path=name):
                self.assertEqual(pin((ROOT / name).read_bytes()), expected)
        control = value["retained_development_control"]
        raw = target_successor.retained_source(ROOT, control["path"])
        lines = raw.splitlines(keepends=True)
        methods = {
            node.name: sha256(b"".join(lines[node.lineno - 1:node.end_lineno])).hexdigest()
            for node in ast.walk(ast.parse(raw))
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        }
        self.assertEqual(methods, control["test_method_sha256"])
        for field in ("core_only_gate_changed", "historical_assertions_changed",
                      "native_execution_claimed", "whole_native_delivery_qualified"):
            self.assertIs(value[field], False)

    def test_admission_generator_reproduces_the_entire_checked_source_and_record(self):
        from authoring.aarch64_darwin_cold_admission import generate
        source, definition = generate.generate()
        self.assertEqual(source, (ROOT / "examples/hia_bootstrap/darwin_cold_construction_admit.hepta").read_bytes())
        self.assertEqual(generate.canonical(definition),
                         (ROOT / "authoring/aarch64_darwin_cold_admission/definition.json").read_bytes())
        self.assertFalse(definition["native_admission_qualified"])

    def test_construction_generator_reads_new_name_and_preserves_complete_outputs(self):
        template = "authoring/aarch64_darwin_cold_construction/construction.author.py"
        generator = "authoring/aarch64_darwin_cold_construction/generate.py"
        record = "authoring/aarch64_darwin_cold_construction/definition.json"
        native = "examples/hia_bootstrap/darwin_cold_construction_owner.hepta"
        current = (ROOT / generator).read_bytes()
        previous = rewrite(current, profile()["source_relations"][generator], inverse=True)

        def emit(raw, template_name, output_name):
            with tempfile.TemporaryDirectory(prefix="hia-authoring-name-") as temporary:
                stage = Path(temporary)
                target = stage / template_name
                target.parent.mkdir(parents=True)
                target.write_bytes((ROOT / template).read_bytes())
                predecessor = "authoring/aarch64_darwin_leaf_owner/definition.json"
                (stage / predecessor).parent.mkdir(parents=True)
                shutil.copyfile(ROOT / predecessor, stage / predecessor)
                (stage / native).parent.mkdir(parents=True)
                output = stage / "author-output"
                generator_path = str(stage / generator)
                namespace = {"__file__": generator_path, "__name__": "suffix_author"}
                with (patch.object(sys, "path", list(sys.path)),
                      patch.object(sys, "argv", [generator_path, "--output", str(output)]),
                      redirect_stdout(io.StringIO())):
                    exec(compile(raw, generator_path, "exec"), namespace)
                    namespace["main"]()
                self.assertEqual((stage / native).read_bytes(), (ROOT / native).read_bytes())
                self.assertEqual((output / "REPORT.json").read_bytes(), (stage / record).read_bytes())
                authored = (output / output_name).read_text()
                self.assertEqual(authored,
                                 json.loads((ROOT / record).read_bytes())["authored_complete_source"])
                other = ("authored-complete-policy.hia" if output_name.endswith(".author.py")
                         else "authored-complete-policy.author.py")
                self.assertFalse((output / other).exists())
                return ((stage / native).read_bytes(), (stage / record).read_bytes(), authored)

        # ast.dump's empty-field spelling varies across Python versions. Both
        # exact author versions must reproduce identical complete reports on
        # this interpreter; the historical report itself remains immutable.
        before = emit(previous, template.replace(".author.py", ".hia"),
                      "authored-complete-policy.hia")
        after = emit(current, template, "authored-complete-policy.author.py")
        self.assertEqual(after, before)

    def test_leaf_packer_loads_renamed_template_and_reproduces_retained_capsule_source(self):
        # Reuse the original checked capsule bytes as development data. This
        # tests source reproduction; it neither assembles nor executes Darwin.
        from authoring.aarch64_darwin_leaf_owner import generate
        from authoring.aarch64_darwin_executable.generate import document
        value = json.loads((ROOT / "authoring/aarch64_darwin_leaf_owner/definition.json").read_bytes())
        retained = value["native_policy"][1]
        self.assertEqual(retained["name"], "darwin_leaf_process_owner_packer")
        size = value["mechanical_adapter"]["native_code"]["bytes"]
        code = bytearray(size)
        covered = set()
        tree = ast.parse(retained["authored_source"])
        for statement in tree.body[0].body:
            if (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
                    and isinstance(statement.value.func, ast.Name)
                    and statement.value.func.id == "put"):
                call = statement.value
                self.assertEqual(len(call.args), 3)
                offset, word = (ast.literal_eval(node) for node in call.args[1:])
                self.assertTrue(0 <= offset <= size - 8)
                self.assertFalse(set(range(offset, offset + 8)) & covered)
                struct.pack_into("<Q", code, offset, word)
                covered.update(range(offset, offset + 8))
        self.assertEqual(covered, set(range(size)))
        self.assertEqual({key: pin(bytes(code))[key] for key in ("bytes", "sha256")},
                         value["mechanical_adapter"]["native_code"])
        source = generate.packer_source(bytes(code), value["mechanical_adapter"]["policy_call_offset"])
        self.assertEqual(source, retained["authored_source"])
        assembled = document(source)
        assembled["module"] = retained["name"]
        self.assertEqual(render_assembly(assembled).encode(),
                         (ROOT / "examples/hia_bootstrap/darwin_leaf_process_owner_packer.hepta").read_bytes())


class AuthoringPackageCustodyTests(unittest.TestCase):
    setUp = original_controls.NativePackageCustodyTests.setUp
    git = original_controls.NativePackageCustodyTests.git
    commit = original_controls.NativePackageCustodyTests.commit
    capture = original_controls.NativePackageCustodyTests.capture

    def test_new_paths_have_real_git_custody_without_native_qualification(self):
        names = [row["new_path"] for row in profile()["renames"]]
        for name in names:
            self.captured[name] = (ROOT / name).read_bytes()
        self.captured["MANIFEST.in"] = "".join("include " + name + "\n" for name in names).encode()
        for name, raw in self.captured.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.names = tuple(sorted(self.captured))
        self.commit()
        result = self.capture()
        self.assertEqual(set(result["optional_target_package_inputs"]), set(names))
        self.assertEqual(set(result["native_inputs"]), set(self.sources))
        self.assertFalse(result["optional_target_package_is_native_qualified"])
        self.assertFalse(result["whole_native_delivery_qualified"])
        for name, row in result["optional_target_package_inputs"].items():
            self.assertEqual(self.git("cat-file", "blob", row["git_blob"]), self.captured[name])
        for name in names:
            missing = self.captured["MANIFEST.in"].replace(("include " + name + "\n").encode(), b"")
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, "exact declared package member"):
                self.capture(captured={**self.captured, "MANIFEST.in": missing})


if __name__ == "__main__":
    unittest.main()
