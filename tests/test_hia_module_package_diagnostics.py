"""Ordinary package failures retain exact original text and checker context."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import _parse_assembly_document, _render_assembly_document
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, SCHEMA, SOURCE
from hepta.hia_diagnostics import program_diagnostic
from hepta.hia_module_interface import TARGET, adapt_workspace_interfaces, link_module_workspace
from hepta.hia_module_package import (
    LOCK_SCHEMA, PACKAGE_SCHEMA, create_module_package_lock,
    link_locked_module_package, build_locked_module_package,
)
from hepta.hia_module_package_diagnostics import package_diagnostic
from hepta.hia_program import HIAProgramRejected
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
from tests.test_hia_source_map import loan_refusal_sources, structural_refusal_sources

ROOT = Path(__file__).resolve().parents[1]
_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


@unittest.skipUnless(_NATIVE, "actual package diagnostics require the Linux x86-64 native graph")
class NativePackageDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-package-diagnostic-graph-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, _ = compile_stage(folder, "package-diagnostic-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        raw = image.read_bytes()
        cls.native = NativeCoreModuleGraph(raw, sha256(raw).hexdigest())
        cls.typed, _ = adapt_workspace_interfaces(project(), native=cls.native, target=TARGET)
        cls.manifest = folder / "manifest.json"
        cls.manifest.write_bytes(wire({"schema": SCHEMA, "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
            "image_path": image.name, "image_sha256": cls.native.image_sha256,
            "compiler_sha256": sha256(seed.read_bytes()).hexdigest()}))
        cls.manifest_sha256 = sha256(cls.manifest.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def write_package(self, root, typed=None, *, version=2, json_source=False):
        typed = self.typed if typed is None else typed
        (root / "src").mkdir()
        modules = []
        for row in typed["modules"]:
            source_format = "core-json" if json_source else f"hia-asm.v{version}"
            path = "src/" + row["core"]["module"] + (".json" if json_source else ".hepta")
            if json_source:
                raw = json.dumps(row["core"], indent=2, ensure_ascii=False).replace("\n", "\r\n").encode()
            else:
                text = _render_assembly_document(row["core"])
                if version == 2:
                    text = "# 模块来源：雪 🦊\n" + text.replace("hia-asm.v1", "hia-asm.v2", 1)
                raw = text.replace("\n", "\r\n").encode()
            (root / path).write_bytes(raw)
            modules.append({"path": path, "format": source_format, "interface": deepcopy(row["interface"])})
        package = {"schema": PACKAGE_SCHEMA, "target": TARGET, "entry": typed["entry"], "modules": modules}
        (root / "hia.package.json").write_bytes(wire(package))
        return package

    def create(self, root):
        return create_module_package_lock(root, "hia.package.json", native=self.native, target=TARGET)

    def refusal(self, root):
        with self.assertRaises(HIAProgramRejected) as caught:
            self.create(root)
        return caught.exception

    def assert_span(self, diagnostic, raw, needle, *, path=None):
        span = diagnostic["span"]
        self.assertIsInstance(span, dict, diagnostic)
        selected = raw[span["byte_start"]:span["byte_end"]]
        self.assertIn(needle.encode(), selected)
        lines = raw.splitlines(keepends=True)
        line_start = sum(map(len, lines[:span["line"] - 1]))
        line = lines[span["line"] - 1].rstrip(b"\r\n").decode()
        self.assertEqual(span["byte_start"], line_start + len(line[:span["column"] - 1].encode()))
        self.assertEqual(span["byte_end"], line_start + len(line[:span["end_column"] - 1].encode()))
        self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(diagnostic["source_bytes"], len(raw))
        if path is not None:
            self.assertEqual(span["path"], path)

    def test_type_and_effect_refusals_join_original_text_without_reparsing(self):
        for version in (1, 2):
            for field, expected_code, needle, source_path in (
                    ("type", "E_HIA_TYPE", "result:u64", "/functions/0/blocks/0/ops/1"),
                    # The actual checker compares accumulated effects in
                    # finish(), so preserve its terminator coordinate.
                    ("effect", "E_HIA_EFFECT", "ret(result)", "/functions/0/blocks/0/term")):
                with self.subTest(version=version, field=field), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    self.write_package(root, version=version)
                    path = root / "src/lib.hepta"
                    raw = path.read_bytes()
                    raw = raw.replace(b"result:u32 =", b"result:u64 =") if field == "type" else raw.replace(b"int.add.wrap", b"int.add.checked")
                    path.write_bytes(raw)
                    with patch("hepta.hia_agent_assembly._parse_assembly_document", wraps=_parse_assembly_document) as parse, \
                            patch.object(self.native, "run", wraps=self.native.run) as graph:
                        error = self.refusal(root)
                        self.assertEqual(parse.call_count, 2, "each original module must be parsed exactly once")
                        self.assertEqual(graph.call_count, 1)
                    diagnostic = program_diagnostic(error)
                    self.assertEqual(diagnostic["code"], expected_code)
                    self.assertEqual(diagnostic["source_name"], "src/lib.hepta")
                    self.assert_span(diagnostic, raw, needle, path=source_path)
                    context = diagnostic["core_location"]
                    self.assertEqual(context["function"], "f1", "keep the original linked Core context")
                    self.assertEqual(context["workspace_origin"]["function"], "work")
                    self.assertEqual(context["package_origin"]["source"]["path"], "src/lib.hepta")
                    self.assertEqual(context["package_origin"]["core_path"], source_path)
                    self.assertFalse(context["package_origin"]["mapping_grants_admission"])
                    self.assertEqual(context["workspace_origin"]["inputs"][0]["schema"], "hepta.hia.module-workspace.v1")

    def test_module_reordering_and_nonzero_original_function_index_keep_correct_source(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                typed = deepcopy(self.typed)
                provider = typed["modules"][1]["core"]
                unused = deepcopy(provider["functions"][0]); unused["name"] = "unused"
                provider["functions"].insert(0, unused)
                if reverse:
                    typed["modules"].reverse()
                self.write_package(root, typed)
                path = root / "src/lib.hepta"
                raw = path.read_bytes()
                last = raw.rfind(b"result:u32 =")
                raw = raw[:last] + raw[last:].replace(b"result:u32 =", b"result:u64 =", 1)
                path.write_bytes(raw)
                diagnostic = program_diagnostic(self.refusal(root))
                self.assert_span(diagnostic, raw, "result:u64", path="/functions/1/blocks/0/ops/1")
                self.assertEqual(diagnostic["span"]["function"], "work")
                self.assertEqual(diagnostic["core_location"]["package_origin"]["module_index"], 0 if reverse else 1)

    def test_actual_returned_loan_failure_names_original_provider_and_related_parameters(self):
        for version in (8, 9):
            with self.subTest(core_version=version), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                typed, _ = adapt_workspace_interfaces(returned_loan_workspace(version), native=self.native, target=TARGET)
                self.write_package(root, typed)
                path = root / "src/lib.hepta"
                raw = path.read_bytes().replace(b"ret(left)", b"ret(right)")
                path.write_bytes(raw)
                diagnostic = program_diagnostic(self.refusal(root))
                self.assertEqual(diagnostic["code"], "E_HIA_LOAN")
                self.assert_span(diagnostic, raw, "ret(right)", path="/functions/0/blocks/0/term")
                self.assertEqual({row["value"] for row in diagnostic["related"]}, {"left", "right"})
                self.assertTrue(all(row["function"] == "pick" for row in diagnostic["related"]))
                for row in diagnostic["related"]:
                    self.assertEqual(raw[row["byte_start"]:row["byte_end"]].decode(), row["value"])

    def test_original_shape_and_local_borrow_diagnostics_keep_first_failure_and_related_spans(self):
        for version in (1, 2):
            cases = [*structural_refusal_sources(version), *loan_refusal_sources(version)]
            for case in cases:
                with self.subTest(version=version, case=case["label"]), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    raw = case["source"]
                    core = _parse_assembly_document(raw)
                    contract = {"schema": "hepta.hia.module-interface.v1", "namespace": core["module"],
                                "core_schema": core["schema"], "targets": [TARGET], "imports": [], "exports": []}
                    typed = {"entry": core["module"], "modules": [{"core": core, "interface": contract}]}
                    package = self.write_package(root, typed, version=version)
                    path = root / package["modules"][0]["path"]
                    path.write_bytes(raw)
                    diagnostic = program_diagnostic(self.refusal(root))
                    self.assertEqual(diagnostic["code"], case["code"])
                    self.assertEqual(diagnostic["line"], case["line"])
                    self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                    self.assertIsInstance(diagnostic["span"], dict)
                    if "path" in case:
                        self.assertEqual(diagnostic["span"]["path"], case["path"])
                        self.assertEqual([row["path"] for row in diagnostic["related"]], case["related"])
                    else:
                        self.assertEqual({row["value"] for row in diagnostic["related"]}, case["values"])

    def test_syntax_and_invalid_utf8_failures_bind_the_refused_bytes_before_graph(self):
        for invalid_utf8 in (False, True):
            with self.subTest(invalid_utf8=invalid_utf8), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.write_package(root)
                path = root / "src/lib.hepta"
                raw = path.read_bytes()
                raw = raw + b"\xff" if invalid_utf8 else raw.replace(b"  ret(result)", b"  ??? wrong syntax")
                path.write_bytes(raw)
                with patch.object(self.native, "run", side_effect=AssertionError("bad syntax reached native graph")):
                    error = self.refusal(root)
                diagnostic = package_diagnostic(error)
                self.assertEqual(diagnostic["source_name"], "src/lib.hepta")
                self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                self.assertEqual(diagnostic["package_origin"]["source"]["bytes"], len(raw))
                if invalid_utf8:
                    self.assertIsNone(diagnostic["span"])
                else:
                    self.assert_span(diagnostic, raw, "??? wrong syntax")

    def test_core_json_reports_bound_structure_without_inventing_text_spans(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_package(root, json_source=True)
            path = root / "src/lib.json"
            value = json.loads(path.read_bytes())
            value["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
            raw = json.dumps(value, indent=2, ensure_ascii=False).replace("\n", "\r\n").encode()
            path.write_bytes(raw)
            diagnostic = program_diagnostic(self.refusal(root))
            self.assertEqual(diagnostic["code"], "E_HIA_TYPE")
            self.assertEqual(diagnostic["source_name"], "src/lib.json")
            self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
            self.assertIsNone(diagnostic["span"])
            self.assertIsNone(diagnostic["line"])
            self.assertEqual(diagnostic["related"], [])
            self.assertEqual(diagnostic["core_location"]["package_origin"]["core_path"], "/functions/0/blocks/0/ops/1")
            path.write_bytes(b'{"schema":')
            with self.assertRaises(ValueError) as caught:
                self.create(root)
            malformed = package_diagnostic(caught.exception)
            self.assertEqual(malformed["source_name"], "src/lib.json")
            self.assertEqual(malformed["source_sha256"], sha256(b'{"schema":').hexdigest())
            self.assertIsNone(malformed["span"])
            self.assertIsNone(malformed["core_location"])

    def test_source_header_contract_mismatch_names_the_exact_file_without_a_guessed_span(self):
        for original, replacement in ((b"hepta.hia.program.v8 lib", b"hepta.hia.program.v8 other"),
                                      (b"hepta.hia.program.v8 lib", b"hepta.hia.program.v9 lib")):
            with self.subTest(replacement=replacement), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.write_package(root)
                path = root / "src/lib.hepta"
                raw = path.read_bytes().replace(original, replacement)
                path.write_bytes(raw)
                with patch.object(self.native, "run", side_effect=AssertionError("bad source contract reached graph")), \
                        self.assertRaises(ValueError) as caught:
                    self.create(root)
                diagnostic = package_diagnostic(caught.exception)
                self.assertEqual(diagnostic["source_name"], "src/lib.hepta")
                self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                self.assertEqual(diagnostic["phase"], "source_input")
                self.assertIsNone(diagnostic["span"])

    def test_source_mutation_during_graph_keeps_captured_error_bytes_and_original_error_priority(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_package(root)
            path = root / "src/lib.hepta"
            good = path.read_bytes()
            refused = good.replace(b"result:u32 =", b"result:u64 =")
            path.write_bytes(refused)
            original = self.native.run
            def mutate(packet):
                path.write_bytes(good)
                return original(packet)
            with patch.object(self.native, "run", side_effect=mutate):
                diagnostic = program_diagnostic(self.refusal(root))
            self.assertEqual(diagnostic["code"], "E_HIA_TYPE")
            self.assertEqual(path.read_bytes(), good)
            self.assert_span(diagnostic, refused, "result:u64", path="/functions/0/blocks/0/ops/1")
            self.assertNotEqual(diagnostic["source_sha256"], sha256(good).hexdigest())

    def test_invalid_or_absent_checker_origin_never_guesses_from_the_message(self):
        mutations = ("no-origin", "wrong-input", "bool-module-index", "wrong-module", "wrong-function",
                     "wrong-path", "wrong-operation", "wrong-linked-function-index", "unbounded-path-index")
        for mutation in mutations:
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.write_package(root)
                path = root / "src/lib.hepta"
                path.write_bytes(path.read_bytes().replace(b"result:u32 =", b"result:u64 ="))
                def forged(*args, **kwargs):
                    try:
                        return link_module_workspace(*args, **kwargs)
                    except HIAProgramRejected as error:
                        origin = error.location["workspace_origin"]
                        if mutation == "no-origin": del error.location["workspace_origin"]
                        if mutation == "wrong-input": origin["inputs"][0]["sha256"] = "0" * 64
                        if mutation == "bool-module-index": origin["module_index"] = True
                        if mutation == "wrong-module": origin["module"] = "app"
                        if mutation == "wrong-function": origin["function_index"] = 999
                        if mutation == "wrong-path": origin["path"] = "/modules/0/core/functions/0/blocks/0/ops/1"
                        if mutation == "wrong-operation": error.location["operation"] = 999
                        if mutation == "wrong-linked-function-index": error.location["function_index"] = 999
                        if mutation == "unbounded-path-index": origin["path"] = "/modules/1/core/functions/" + "9" * 5000
                        raise
                with patch("hepta.hia_module_package.link_module_workspace", side_effect=forged):
                    diagnostic = program_diagnostic(self.refusal(root))
                self.assertIsNone(diagnostic["source_name"])
                self.assertIsNone(diagnostic["span"])
                self.assertNotIn("package_origin", diagnostic["core_location"])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_package(root)
            with patch("hepta.hia_module_package.link_module_workspace", side_effect=HIAProgramRejected(
                    "src/lib.hepta lib.work f1 mentioned only in text", "E_HIA_TYPE")):
                diagnostic = program_diagnostic(self.refusal(root))
            self.assertIsNone(diagnostic["source_name"])
            self.assertIsNone(diagnostic["span"])

    def test_locked_link_and_build_still_recheck_core_and_expose_same_diagnostic(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_package(root)
            lock, _ = self.create(root)
            path = root / "src/lib.hepta"
            raw = path.read_bytes().replace(b"result:u32 =", b"result:u64 =")
            path.write_bytes(raw)
            # An explicitly forged data lock pins these bad bytes, but cannot
            # grant admission. Construct its workspace bytes independently.
            changed = deepcopy(self.typed)
            changed["modules"][1]["core"]["functions"][0]["blocks"][0]["ops"][1]["out"][0]["type"] = "u64"
            lock["sources"][1].update(sha256=sha256(raw).hexdigest(), bytes=len(raw))
            lock["workspace_sha256"] = sha256(wire(changed)).hexdigest()
            self.assertEqual(lock["schema"], LOCK_SCHEMA)
            for action in ("link", "build"):
                with self.subTest(action=action), self.assertRaises(HIAProgramRejected) as caught:
                    if action == "link":
                        link_locked_module_package(root, lock, native=self.native, target=TARGET)
                    else:
                        build_locked_module_package(root, lock, root / "must-not-exist.o", native=self.native, target=TARGET)
                self.assert_span(program_diagnostic(caught.exception), raw, "result:u64")
            self.assertFalse((root / "must-not-exist.o").exists())

    def test_real_cli_emits_the_original_diagnostic_and_detached_source_origin(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_package(root)
            path = root / "src/lib.hepta"
            raw = path.read_bytes().replace(b"result:u32 =", b"result:u64 =")
            path.write_bytes(raw)
            observed = subprocess.run([sys.executable, "-B", "-m", "hepta.hia_module_package", "lock",
                "--directory", str(root), "--graph-manifest", str(self.manifest),
                "--graph-manifest-sha256", self.manifest_sha256], cwd=ROOT, capture_output=True, timeout=30)
            self.assertEqual(observed.returncode, 2, observed.stderr.decode())
            self.assertEqual(observed.stdout, b"")
            refused = json.loads(observed.stderr)
            self.assertEqual(refused["code"], "E_HIA_TYPE")
            self.assert_span(refused["diagnostic"], raw, "result:u64", path="/functions/0/blocks/0/ops/1")
            error = self.refusal(root)
            first = package_diagnostic(error)
            first["package_origin"]["source"]["sha256"] = "changed"
            first["core_location"]["workspace_origin"]["inputs"].clear()
            again = package_diagnostic(error)
            self.assertEqual(again["package_origin"]["source"]["sha256"], sha256(raw).hexdigest())
            self.assertTrue(again["core_location"]["workspace_origin"]["inputs"])


if __name__ == "__main__":
    unittest.main()
