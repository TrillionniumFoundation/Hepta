"""Current physical-source checks plus four unchanged original admission methods.

The complete six-method historical source gate remains byte-for-byte in its
fixed fixture. Current regenerated HIA and the source suffix migration receive
separate explicit checks; historical bytes never authorize current compilation.
"""
from __future__ import annotations
import ast
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
import subprocess
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "tests/fixtures/hia_legacy_byte_components_ff636"

def literal_assignment(path, name):
    nodes = ast.parse(path.read_bytes()).body
    values = [node.value for node in nodes if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    if len(values) != 1:
        raise AssertionError("one fixed assignment required: " + name)
    return ast.literal_eval(values[0])

class _BoundedReadCustodyFixture:
    """Real Git/files for custody controls; the cold admission/compiler are mocked."""

    def __init__(self):
        from tools import build_hia_bounded_read as builder
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-bounded-custody-")
        self.base = Path(self.temporary.name).resolve()
        self.root = self.base / "source"
        self.root.mkdir()
        self.captured = builder.source_inputs()
        for name, data in self.captured.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod((ROOT / name).stat().st_mode & 0o777)
        self.git("init", "-q")
        self.git("config", "user.name", "Bounded read custody control")
        self.git("config", "user.email", "bounded-custody@example.invalid")
        self.git("add", "--all")
        self.git("commit", "-qm", "exact bounded component input control")
        self.full_sources = {name: sha256(data).hexdigest()
                             for name, data in self.captured.items()}
        self.native_sources = {name: self.full_sources[name]
                               for name in (builder.SOURCE, builder.ABI)}
        self.make_cold()

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.temporary.cleanup()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root,
                                       stderr=subprocess.PIPE, timeout=30)

    def make_cold(self, *, native=True, sources=None):
        from tools.hia_cold_compiler import ColdBuildInputs
        self.sources = dict(self.native_sources if sources is None else sources)
        compiler = b"custody boundary control; never executed or cold-qualified"
        generations = []
        for name in ("B1", "B2", "B3"):
            path = self.base / (name + ".control")
            path.write_bytes(compiler)
            generations.append((path, compiler))
        self.head = self.git("rev-parse", "HEAD").decode().strip()
        report = {
            "schema": "hepta.hia.selfhost-cold-replay.v2" if native
                      else "hepta.hia.selfhost-cold-replay.v1",
            "source_manifest": self.sources,
            "generation_sha256": [sha256(compiler).hexdigest()] * 3,
        }
        location = {"source_head": self.head}
        report_raw = json.dumps(report, sort_keys=True).encode()
        location_raw = json.dumps(location, sort_keys=True).encode()
        self.report = self.base / "cold.control.json"
        location_path = self.base / "locations.control.json"
        self.report.write_bytes(report_raw)
        location_path.write_bytes(location_raw)
        self.cold = ColdBuildInputs(
            self.report, report_raw, report, location_path, location_raw,
            location, tuple(generations), self.sources, self.head if native else None,
        )

    @contextmanager
    def bindings(self):
        from tools import build_hia_bounded_read as builder
        with ExitStack() as stack:
            stack.enter_context(patch.object(builder, "ROOT", self.root))
            stack.enter_context(patch.object(builder, "current_sources", return_value=self.sources))
            stack.enter_context(patch.object(builder, "admit_cold_build", return_value=self.sources))
            stack.enter_context(patch.object(builder, "read_cold_build_inputs", return_value=self.cold))
            yield builder

    def build(self, *, change=None, output_name="built"):
        from tools import build_hia_bounded_read as builder
        def compile_control(directory, label, compiler, source):
            if change is not None:
                change()
            image = Path(directory) / (label + ".image.bin")
            image.write_bytes(b"unexecuted component compiler-boundary control")
            return image, {}
        def observe_control(directory, compiler, compiler_raw, source, image, receipt):
            return image.read_bytes(), {}
        with self.bindings():
            with patch.object(builder, "compile_stage", side_effect=compile_control):
                with patch.object(builder, "observe_compile", side_effect=observe_control):
                    return builder.build(self.base / output_name, self.cold.compiler, self.report)


class BoundedReadCurrentSourceTests(unittest.TestCase):
    def test_current_generated_program_and_original_abi_limits(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.generate_hia_bounded_read import generated_files, document, SOURCE_PATH, ABI_PATH
        generated = generated_files()
        for name, raw in generated.items():
            self.assertEqual((ROOT / name).read_bytes(), raw)
        assembly = generated[SOURCE_PATH]
        self.assertEqual((len(assembly), sha256(assembly).hexdigest()),
                         (57752, "ae9172bc1a794e9a377652415e66fe672d643352c5ca6d964a352f04d2fc437e"))
        self.assertEqual(assemble_program(assembly).as_dict(), document())
        abi = json.loads(generated[ABI_PATH])
        self.assertEqual(abi["function"], "f0")
        self.assertEqual([p["type"] for p in abi["parameters"]], ["readbuf", "mutbuf", "mutbuf"])
        self.assertEqual([p["bytes"] for p in abi["parameters"]], [64, 24, 1024])
        self.assertEqual(abi["returns"], ["u32"])
        self.assertEqual(abi["source_sha256"], sha256(assembly).hexdigest())
        self.assertEqual(len(document()["functions"]), 14)
        self.assertLessEqual(len(assembly), 1 << 20)
        self.assertLessEqual(len(assembly.splitlines()), 16384)
        self.assertLessEqual(sum(len(f["blocks"]) for f in document()["functions"]), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in document()["functions"] for b in f["blocks"]), 8192)

    def test_original_caller_whole_bytes_and_read_function_are_preserved(self):
        historical = ORIGINAL / "tests/test_hia_program_tools.py.txt"
        old = historical.read_bytes()
        self.assertEqual(sha256(old).hexdigest(),
                         "8e885163d57ec41e869d5b8cb206de1b9942e0c636bcacf3b362bd5e669317c6")
        current = (ROOT / "tests/test_hia_program_tools.py").read_bytes()
        self.assertEqual(current.replace(b'.hepta"', b'.hia"'), old)
        reference = (ROOT / "tests/fixtures/hia_program_tools_acffa.py.txt").read_bytes()
        self.assertEqual(sha256(reference).hexdigest(),
                         "953bcc57375f34210c319852091ce5a3a5a1479a723e388a4c989898911bf99c")
        def definitions(raw):
            return {n.name: ast.dump(n, include_attributes=False)
                    for n in ast.parse(raw).body
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef))
                    and n.name in {"HIAEditRejected", "_reject", "read_bounded"}}
        self.assertEqual(definitions((ROOT / "hepta/hia_program_tools.py").read_bytes()),
                         definitions(reference))
        from hepta import hia_program_tools as public
        from hepta import hia_bounded_read_native as bridge
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(bridge.selected_bounded_read())
            with patch.object(public, "_RETAINED_READ_BOUNDED") as retained:
                retained.return_value = object()
                self.assertIs(public.read_bounded("test-only-path"), retained.return_value)
                retained.assert_called_once_with("test-only-path", 8 << 20)
        with patch.dict(os.environ, {bridge.SELECTOR: ""}, clear=True):
            with self.assertRaises((ValueError, OSError)):
                bridge.selected_bounded_read()

    def test_complete_historical_source_gate_is_immutable(self):
        path = ORIGINAL / "tests/test_hia_bounded_read_source.py.txt"
        self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                         "8ad3941525165af4fbb8feff4ed70ce7ae4f40e740d4abb0bfce31630e38ed89")
        methods = [m for n in ast.parse(path.read_bytes()).body if isinstance(n, ast.ClassDef)
                   for m in n.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test_")]
        self.assertEqual(len(methods), 6)

    def test_all_55_cases_and_original_eight_ids_and_deadlines_remain_explicit(self):
            from tools.qualify_hia_bounded_read import population
            groups = population()
            self.assertEqual([g["method_count"] for g in groups], [12, 24, 10, 9, 8])
            self.assertEqual([g["qualification_seconds"] for g in groups], [30, 30, 30, 30, 180])
            directory = ROOT / "tools/hia_bounded_read_checks"
            for group in groups:
                if group["name"] == "reject":
                    actual = [row[0] for row in literal_assignment(directory / group["script"], "CASES")]
                else:
                    actual = list(literal_assignment(directory / group["script"], "EXPECTED_IDS"))
                self.assertEqual(actual, group["expected_ids"])
            module = ast.parse((ROOT / "tests/test_hia_program_tools.py").read_bytes())
            names = sorted("tests.test_hia_program_tools.HIAProgramToolsTests." + method.name
                           for cls in module.body if isinstance(cls, ast.ClassDef)
                           and cls.name == "HIAProgramToolsTests"
                           for method in cls.body if isinstance(method, ast.FunctionDef)
                           and method.name.startswith("test_"))
            self.assertEqual(names, groups[-1]["expected_ids"])

    def test_component_resource_and_full_source_membership_are_declared(self):
        from hepta.hia_agent_contract import NATIVE_SOURCE_FILES
        from tools import build_hia_bounded_read as builder
        # The release contains two native inputs. All original authoring and
        # caller files remain mandatory, separately bound to real Git objects.
        with _BoundedReadCustodyFixture() as fixture, fixture.bindings():
            inputs = builder.source_inputs()
            custody = builder.admit_component_inputs(fixture.cold, fixture.sources, inputs)
            self.assertEqual(set(inputs), set(builder.OWNED_SOURCE_FILES))
            self.assertEqual(len(inputs), len(builder.OWNED_SOURCE_FILES))
            native = {builder.SOURCE, builder.ABI}
            self.assertEqual(set(custody["native_inputs"]), native)
            self.assertEqual(set(custody["host_authoring_inputs"]), set(inputs) - native)
            entries = custody["native_inputs"] | custody["host_authoring_inputs"]
            for name in builder.OWNED_SOURCE_FILES:
                self.assertEqual(entries[name]["sha256"], sha256((ROOT / name).read_bytes()).hexdigest())
                self.assertEqual(fixture.git("cat-file", "blob", entries[name]["git_blob"]), inputs[name])
            self.assertIs(custody["host_authoring_is_native_qualified"], False)
        manifest = (ROOT / "MANIFEST.in").read_text().splitlines()
        for name in (builder.SOURCE, builder.ABI):
            self.assertEqual(NATIVE_SOURCE_FILES.count(name), 1)
            self.assertEqual(manifest.count("include " + name), 1)

    def test_matching_cold_refusal_precedes_output_or_compiler_invocation(self):
            from tools import build_hia_bounded_read as builder
            with tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                compiler, report, output = directory / "compiler", directory / "cold.json", directory / "out"
                compiler.write_bytes(b"not-a-qualified-compiler")
                report.write_text("{}")
                with patch.object(builder, "compile_stage") as compile_native:
                    with self.assertRaises(ValueError):
                        builder.build(output, compiler, report)
                    compile_native.assert_not_called()
                self.assertFalse(output.exists())
                with patch.object(builder, "current_sources", return_value={}):
                    with patch.object(builder, "compile_stage") as compile_native:
                        with self.assertRaises(ValueError):
                            builder.build_development(output, compiler)
                        compile_native.assert_not_called()
                self.assertFalse(output.exists())

    def test_actual_manifest_source_admission_rechecks_warm_source_without_native_mapping(self):
            from hepta import hia_bounded_read_native as bridge
            from hepta.hia_json_preflight_native import _load_manifest
            calls = []
            def observe_factory(image, digest):
                calls.append((image, digest))
                return object()
            with tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                source, image, manifest = directory / "source", directory / "image", directory / "manifest.json"
                source.write_bytes(b"source-one")
                image.write_bytes(b"not-executable-observer-input")
                value = {"schema": bridge.SCHEMA, "source_sha256": sha256(source.read_bytes()).hexdigest(),
                         "image_path": image.name, "image_sha256": sha256(image.read_bytes()).hexdigest(),
                         "compiler_sha256": "0" * 64}
                manifest.write_text(json.dumps(value))
                _load_manifest.cache_clear()
                try:
                    with patch.object(bridge, "SOURCE", source), patch.object(bridge, "NativeBoundedRead", observe_factory):
                        first = bridge.installed_bounded_read(manifest)
                        self.assertIs(bridge.installed_bounded_read(manifest), first)
                        self.assertEqual(len(calls), 1)
                        source.write_bytes(b"source-two")
                        with self.assertRaises(ValueError):
                            bridge.installed_bounded_read(manifest)
                        self.assertEqual(len(calls), 1)
                        source.write_bytes(b"source-one")
                        self.assertIs(bridge.installed_bounded_read(manifest), first)
                        source.unlink()
                        with self.assertRaises(FileNotFoundError):
                            bridge.installed_bounded_read(manifest)
                finally:
                    _load_manifest.cache_clear()

class BoundedReadBuildCustodyTests(unittest.TestCase):
    """Exercise actual builder/qualifier custody with real Git and physical files."""

    def setUp(self):
        self.fixture = _BoundedReadCustodyFixture()
        self.addCleanup(self.fixture.temporary.cleanup)

    def assert_build_refused_before_compile(self, pattern):
        fixture = self.fixture
        with fixture.bindings() as builder:
            with patch.object(builder, "compile_stage") as compile_native:
                with self.assertRaisesRegex(ValueError, pattern):
                    builder.build(fixture.base / "refused", fixture.cold.compiler, fixture.report)
                compile_native.assert_not_called()
        self.assertFalse((fixture.base / "refused").exists())

    def test_native_cold_build_keeps_full_authoring_custody_outside_native_manifest(self):
        fixture = self.fixture
        manifest = fixture.build()
        report = json.loads((manifest.parent / "build.json").read_bytes())
        custody = report["component_input_custody"]
        self.assertEqual(report["source_manifest"], fixture.native_sources)
        self.assertEqual(report["owned_source_sha256"], fixture.full_sources)
        self.assertEqual(custody["source_head"], fixture.head)
        self.assertEqual(set(custody["native_inputs"]), set(fixture.native_sources))
        self.assertEqual(set(custody["host_authoring_inputs"]),
                         set(fixture.full_sources) - set(fixture.native_sources))
        self.assertIs(custody["host_authoring_is_native_qualified"], False)
        self.assertIs(custody["whole_native_delivery_qualified"], False)
        self.assertTrue(report["build_inputs_stable"])
        self.assertEqual(report["status"], "NATIVE_CANDIDATE_BUILT")

    def test_committed_unknown_native_source_cannot_enter_host_authoring(self):
        from tools import build_hia_bounded_read as builder
        fixture = self.fixture
        name = "examples/hia_bootstrap/unknown_bounded_owner.hepta"
        (fixture.root / name).write_bytes(b"unqualified native implementation control")
        fixture.git("add", name)
        fixture.git("commit", "-qm", "unknown native source control")
        fixture.make_cold()
        with patch.object(builder, "OWNED_SOURCE_FILES", (*builder.OWNED_SOURCE_FILES, name)):
            self.assert_build_refused_before_compile("native implementation source is absent")

    def test_native_abi_cannot_be_relabelled_as_host_authoring(self):
        from tools import build_hia_bounded_read as builder
        fixture = self.fixture
        fixture.make_cold(sources={builder.SOURCE: fixture.native_sources[builder.SOURCE]})
        self.assert_build_refused_before_compile("outside the current source closure")

    def test_dirty_hosted_input_refuses_before_output_or_compilation(self):
        fixture = self.fixture
        path = fixture.root / "tools/generate_hia_bounded_read.py"
        path.write_bytes(path.read_bytes() + b"\n")
        self.assert_build_refused_before_compile("uncommitted tracked changes")

    def test_post_compile_hosted_drift_keeps_hold_and_never_publishes_manifest(self):
        fixture = self.fixture
        path = fixture.root / "tools/generate_hia_bounded_read.py"
        def change():
            path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "build inputs changed"):
            fixture.build(change=change)
        self.assertFalse((fixture.base / "built/manifest.json").exists())
        report = json.loads((fixture.base / "built/build.json").read_bytes())
        self.assertEqual(report["status"], "HOLD")

    def test_another_commit_with_identical_files_cannot_borrow_cold_campaign(self):
        fixture = self.fixture
        fixture.git("commit", "--allow-empty", "-qm", "different campaign identity")
        self.assert_build_refused_before_compile("commit differs from the native cold campaign")

    def test_post_compile_commit_drift_is_rejected_with_unchanged_input_bytes(self):
        fixture = self.fixture
        def change():
            fixture.git("commit", "--allow-empty", "-qm", "post compile identity control")
        with self.assertRaisesRegex(ValueError, "component input custody changed"):
            fixture.build(change=change)
        self.assertFalse((fixture.base / "built/manifest.json").exists())

    def test_wrong_physical_root_cannot_borrow_captured_inputs(self):
        fixture = self.fixture
        with fixture.bindings() as builder:
            with patch.object(builder, "ROOT", fixture.root / "tools"):
                with self.assertRaisesRegex(ValueError, "not the Git worktree root"):
                    builder.admit_component_inputs(fixture.cold, fixture.sources, fixture.captured)
        self.assertFalse((fixture.base / "built").exists())

    def test_admitted_source_map_must_equal_physical_cold_source_map(self):
        fixture = self.fixture
        with fixture.bindings() as builder:
            changed = dict(fixture.sources, **{"unknown.hepta": "0" * 64})
            with self.assertRaisesRegex(ValueError, "differs from physical cold inputs"):
                builder.admit_component_inputs(fixture.cold, changed, fixture.captured)

    def test_legacy_and_development_keep_complete_source_map_requirement(self):
        fixture = self.fixture
        fixture.make_cold(native=False, sources=fixture.native_sources)
        self.assert_build_refused_before_compile("outside the current source closure")
        with fixture.bindings() as builder:
            with patch.object(builder, "compile_stage") as compile_native:
                with self.assertRaisesRegex(ValueError, "outside the current source closure"):
                    builder.build_development(fixture.base / "development", fixture.cold.compiler)
                compile_native.assert_not_called()
        self.assertFalse((fixture.base / "development").exists())
        fixture.make_cold(native=False, sources=fixture.full_sources)
        path = fixture.build()
        report = json.loads((path.parent / "build.json").read_bytes())
        self.assertEqual(report["source_manifest"], fixture.full_sources)
        self.assertIsNone(report["component_input_custody"])

    def qualifier_control(self, *, change=None):
        from tools import qualify_hia_bounded_read as qualifier
        fixture = self.fixture
        args = SimpleNamespace(output=fixture.base / "qualification",
                               compiler=fixture.cold.compiler,
                               cold_report=fixture.report, development=False)
        def stop_before_child(*args, **kwargs):
            if change is not None:
                change()
            raise RuntimeError("stop before actual native child control")
        with fixture.bindings():
            with ExitStack() as stack:
                stack.enter_context(patch.object(qualifier, "ROOT", fixture.root))
                stack.enter_context(patch.object(qualifier, "current_sources", return_value=fixture.sources))
                stack.enter_context(patch.object(qualifier, "read_cold_build_inputs", return_value=fixture.cold))
                run = stack.enter_context(patch.object(qualifier, "owned_step", side_effect=stop_before_child))
                self.assertEqual(qualifier.worker(args), 1)
                run.assert_called_once()
        return json.loads((args.output / "report.json").read_bytes())

    def test_qualifier_admits_same_cold_and_authoring_domains_before_child(self):
        report = self.qualifier_control()
        self.assertEqual(report["source_before"], self.fixture.native_sources)
        self.assertEqual(report["component_source_before"], self.fixture.full_sources)
        self.assertEqual(report["component_source_after"], self.fixture.full_sources)
        self.assertTrue(report["component_source_preserved"])
        self.assertEqual(report["component_input_custody"]["source_head"], self.fixture.head)
        self.assertEqual(report["status"], "HOLD")
        self.assertTrue(any("stop before actual native child" in row["text"] for row in report["errors"]))

    def test_qualifier_rejects_child_custody_scope_type_mismatch(self):
        from tools import qualify_hia_bounded_read as qualifier
        fixture = self.fixture
        args = SimpleNamespace(output=fixture.base / "qualification",
                               compiler=fixture.cold.compiler,
                               cold_report=fixture.report, development=False)
        def child_control(owner, output, report, label, command, cwd, environment, seconds):
            self.assertEqual(label, "build")
            manifest = fixture.build(output_name="qualification/build")
            path = manifest.parent / "build.json"
            record = json.loads(path.read_bytes())
            # 0 == False in Python; the complete JSON scope must remain typed.
            record["component_input_custody"]["host_authoring_is_native_qualified"] = 0
            path.write_text(json.dumps(record))
        def bundle_control(path):
            return {"value": json.loads(Path(path).read_bytes())}
        with fixture.bindings():
            with ExitStack() as stack:
                stack.enter_context(patch.object(qualifier, "ROOT", fixture.root))
                stack.enter_context(patch.object(qualifier, "current_sources", return_value=fixture.sources))
                stack.enter_context(patch.object(qualifier, "read_cold_build_inputs", return_value=fixture.cold))
                stack.enter_context(patch.object(qualifier, "image_bundle", side_effect=bundle_control))
                run = stack.enter_context(patch.object(qualifier, "owned_step", side_effect=child_control))
                self.assertEqual(qualifier.worker(args), 1)
                run.assert_called_once()
        report = json.loads((args.output / "report.json").read_bytes())
        self.assertEqual(report["status"], "HOLD")
        self.assertTrue(report["component_source_preserved"])
        self.assertTrue(any("component build binding differs" in row["text"]
                            for row in report["errors"]))

    def test_qualifier_terminal_custody_refuses_hosted_drift(self):
        fixture = self.fixture
        path = fixture.root / "tools/generate_hia_bounded_read.py"
        def change():
            path.write_bytes(path.read_bytes() + b"\n")
        report = self.qualifier_control(change=change)
        self.assertFalse(report["component_source_preserved"])
        self.assertEqual(report["status"], "HOLD")
        self.assertTrue(any(row.get("phase") == "final_component" for row in report["errors"]))


if __name__ == "__main__":
    unittest.main()
