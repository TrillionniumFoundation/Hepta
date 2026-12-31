"""Source controls for the explicit complete-pipeline source export.

All process edges are controlled observations; data-only ELF buffers are never
executed. These tests exercise actual hosted Core admission, framing, object
structure/symbol parsing, bounded file custody and publication. They do not
establish native compiler correctness, a successful native build or MCP access.
"""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import builtins
import copy
import io
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import cli
from hepta import hia_core_api as api
from hepta import hia_complete_pipeline_source as source
from hepta import hia_program_selfhost as custody
from hepta import artifact_publication as publication
from hepta.hia_core_module_graph_native import CoreModuleRejected
from hepta.hia_machine_elf import _reference_write_elf_object
from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_schema import SCHEMA_V8, SCHEMA_V9
from tools import compile_hia_core_workspace as pipeline
from tools import build_hia_core_workspace_pipeline as builder

ROOT = Path(__file__).resolve().parents[1]


def _parameter(name):
    return {"name": name, "type": "u32"}


def _function(name, parameter, operations, result):
    params = [] if parameter is None else [_parameter(parameter)]
    return {"name": name, "params": copy.deepcopy(params), "returns": ["u32"],
            "effects": [], "entry": "entry",
            "blocks": [{"id": "entry", "params": params, "ops": operations,
                        "term": {"op": "ret", "values": [result]}}]}


def _program():
    return {
        "schema": SCHEMA_V8, "module": "source_export_unit", "exports": ["main"],
        "functions": [
            _function("main", "input_word", [
                {"op": "call", "args": ["input_word"], "out": [_parameter("answer")],
                 "attrs": {"function": "helper"}}], "answer"),
            _function("helper", "word", [
                {"op": "const", "args": [], "out": [_parameter("one")],
                 "attrs": {"value": 1}},
                {"op": "int.add.wrap", "args": ["word", "one"],
                 "out": [_parameter("next_word")], "attrs": {}}], "next_word"),
            _function("unused_private", None, [
                {"op": "const", "args": [], "out": [_parameter("nine")],
                 "attrs": {"value": 9}}], "nine"),
        ],
    }


def _object(export="main", imported=None):
    # This is a relocatable data fixture, not native generation or execution.
    text = b"\xc3" if imported is None else b"\xe8\0\0\0\0\xc3"
    relocations = [] if imported is None else [
        {"offset": 1, "symbol": imported, "type": 4, "addend": -4}]
    return _reference_write_elf_object(
        text, [{"name": export, "offset": 0, "size": len(text), "global": True}],
        relocations)


def _capture(wire, obj):
    # Explicit controlled process observation, never labelled an actual run.
    return {
        "returncode": 0, "wall_seconds": 0.125,
        "stdin_bytes": len(wire), "stdin_written_bytes": len(wire),
        "stdin_sha256": sha256(wire).hexdigest(),
        "stdout_bytes": len(obj), "stdout_sha256": sha256(obj).hexdigest(),
        "stderr_bytes": 0, "stderr_sha256": sha256(b"").hexdigest(),
        "stdout_complete": True, "stderr_complete": True, "leader_reaped": True,
        "execution": "sealed-memfd-exec", "runtime_executable_dependencies": [],
        "source_control_observation": True,
    }


def _fixture(folder, *, now=100.0, document=None, source_profile=source.PROFILE):
    if document is None:
        document = _program()
    root = Path(folder).resolve()
    parent = root / "out"
    parent.mkdir(mode=0o700)
    code = bytearray(64)
    code[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HH", code, 16, 2, 62)
    code = bytes(code)
    executable = root / "hia-workspace-compile"
    executable.write_bytes(code)
    executable.chmod(0o600)
    # The data-only writer lazily imports product helpers. Finish it before
    # freezing the actual loaded-source authority for this fixture.
    obj = _object(export=document["exports"][0])
    # Only the authority lookup is controlled. Loaded product origins and
    # their file hashes are real; the five native source rows are unit data.
    paths = source._loaded_source_binding(ROOT)
    sources = {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}
    sources.update({path: sha256(path.encode("ascii")).hexdigest() for path in builder.SOURCES})
    metadata = {
        "schema": builder.SCHEMA, "status": "NATIVE_WORKSPACE_PIPELINE_BUILT",
        "profile": builder.PROFILE, "mandatory_complete_primitive_Core_admission": True,
        "source_manifest": sources,
        "source_sha256": {path: sources[path] for path in builder.SOURCES},
        "executable_path": executable.name, "executable_sha256": sha256(code).hexdigest(),
    }
    manifest = root / "build.json"
    manifest.write_bytes((json.dumps(metadata, sort_keys=True) + "\n").encode())
    manifest.chmod(0o600)
    deadline = now + 20.0
    wire, context = source._frame_core(document, ROOT, deadline, source_profile=source_profile)
    return SimpleNamespace(root=root, output=parent / "result", code=code,
                           executable=executable, sources=sources, metadata=metadata,
                           manifest=manifest, pin=sha256(manifest.read_bytes()).hexdigest(),
                           wire=wire, context=context, deadline=deadline, obj=obj)


def _invoke(fixture, **changes):
    kwargs = {"_deadline": fixture.deadline, "_manifest_sha256": fixture.pin,
              "_source_context": fixture.context}
    kwargs.update(changes)
    return pipeline.compile_pipeline(fixture.wire, fixture.manifest, fixture.output, **kwargs)


class CompletePipelineSourceTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        environment = {key: value for key, value in os.environ.items()
                       if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        self.stack.enter_context(patch.dict(os.environ, environment, clear=True))
        self.process_guard = self.stack.enter_context(
            patch.object(custody, "_run", side_effect=AssertionError(
                "an unconfigured real process edge is forbidden in Source controls")))
        source._unselected()

    def test_public_deadline_precedes_lazy_import_and_explicit_profiles_remain(self):
        now = [100.0]
        original_import = builtins.__import__
        imports = []

        def delayed(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_complete_pipeline_source" and level == 1:
                imports.append(name)
                now[0] = 106.0
            return original_import(name, globals, locals, fromlist, level)

        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=delayed), \
                patch.object(source, "_build_core_pipeline_object", return_value="controlled") as invoke:
            result = api.build_core_pipeline_object(
                _program(), "/not-created/object-dir", source_root=ROOT,
                manifest="/not-read/build.json", manifest_sha256="a" * 64)
        self.assertEqual(result, "controlled")
        self.assertEqual(imports, ["hia_complete_pipeline_source"])
        self.assertEqual(invoke.call_args.kwargs["deadline"], 120.0)

        now[0] = 100.0

        def too_late(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_complete_pipeline_source" and level == 1:
                now[0] = 120.0
            return original_import(name, globals, locals, fromlist, level)

        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=too_late), \
                patch.object(source, "_pipeline") as prepare:
            with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                api.build_core_pipeline_object(
                    _program(), "/not-created/object-dir", source_root=ROOT,
                    manifest="/not-read/build.json", manifest_sha256="a" * 64)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
        prepare.assert_not_called()
        expected = ("native", "selfhost", "aarch64-direct",
                    "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
                    "complete-pipeline-source-object")
        self.assertEqual(api.BUILD_BACKENDS, expected)
        profiles = api.build_profiles()
        self.assertEqual(set(profiles), set(expected))
        self.assertTrue(profiles["native"]["default_selected"])
        self.assertTrue(all(row["api_entry"] == "hepta.hia_core_api.build_core"
                            for row in profiles.values()))
        profiles["native"]["kinds"].clear()
        self.assertEqual(api.build_profiles()["native"]["kinds"], ["object", "shared"])
        with self.assertRaises(ValueError):
            api._validate_build_selection(backend=source.PROFILE)
        workflow = (ROOT / ".github/workflows/hia-core.yml").read_text()
        source_step = workflow.split("- name: Core source and independent reference controls", 1)[1].split("  native:", 1)[0]
        self.assertEqual(source_step.count(
            "'tests.test_hia_complete_pipeline_source.CompletePipelineSourceTests'"), 1)
        self.assertNotIn("CompletePipelineNativeTests", source_step)
        native_step = workflow.split("- name: Native Core workspace JSON materialization and actual ABI", 1)[1].split("      - name:", 1)[0]
        self.assertIn("tests.test_hia_core_workspace_json_native tests.test_hia_core_workspace_json_cli "
                      "tests.test_hia_core_workspace_pipeline tests.test_hia_complete_pipeline_source.CompletePipelineNativeTests", native_step)
        self.assertIn("HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT:", native_step)
        self.assertIn("HEPTA_HIA_COMPLETE_PIPELINE_SOURCE_EVIDENCE:", native_step)
        artifact_step = workflow.split("- name: Preserve actual cold failure and stage evidence", 1)[1]
        self.assertIn("if: always()", artifact_step)
        self.assertIn("${{ runner.temp }}/hia-complete-pipeline-source/", artifact_step)


    def test_ordinary_api_and_cli_preserve_full_receipt_and_two_output_contract(self):
        # Real admission, framing, descriptor custody, ELF inventory and
        # publication; only the child process and fixture authority are controlled.
        checked = cli._admit_program_input(json.dumps(_program()).encode())
        for route in ("api", "cli"):
            with self.subTest(route=route), patch.object(time, "monotonic", return_value=100.0), \
                    tempfile.TemporaryDirectory(prefix="hia-pipeline-public-build-") as temporary:
                fixture = _fixture(temporary)
                capture = _capture(fixture.wire, fixture.obj)
                input_path = fixture.root / "input.core.json"
                input_path.write_bytes(checked.canonical_bytes)
                with patch.object(builder, "current_sources", return_value=fixture.sources), \
                        patch.object(custody, "_run", return_value=(fixture.obj, capture)) as run:
                    if route == "api":
                        result = api.build_core(checked, fixture.output,
                            backend=api.COMPLETE_PIPELINE_BACKEND,
                            manifest=fixture.manifest, manifest_sha256=fixture.pin)
                    else:
                        output, errors = io.StringIO(), io.StringIO()
                        with redirect_stdout(output), redirect_stderr(errors):
                            code = cli.hia_main(["build", str(input_path),
                                "--backend", api.COMPLETE_PIPELINE_BACKEND,
                                "--output", str(fixture.output),
                                "--selfhost-manifest", str(fixture.manifest),
                                "--selfhost-manifest-sha256", fixture.pin])
                        self.assertEqual(code, 0, errors.getvalue() + output.getvalue())
                        result = json.loads(output.getvalue())
                self.assertTrue(result["ok"])
                self.assertEqual(result["backend"], api.COMPLETE_PIPELINE_BACKEND)
                self.assertEqual(result["profile"], source.PROFILE)
                self.assertEqual(Path(result["output"]), fixture.output / "core.o")
                self.assertEqual(Path(result["receipt"]), fixture.output / "workspace.receipt.json")
                self.assertEqual(Path(result["output"]).read_bytes(), fixture.obj)
                receipt = json.loads(Path(result["receipt"]).read_bytes())
                self.assertEqual(receipt["schema"], result["receipt_schema"])
                self.assertEqual(receipt["capture"], capture)
                self.assertEqual(receipt["operator_manifest"], fixture.metadata)
                self.assertEqual(receipt["source_export"]["context"], json.loads(fixture.context))
                self.assertEqual(receipt["output_sha256"], sha256(fixture.obj).hexdigest())
                for flag in ("generated_object_executed", "Agent_MCP_integrated", "installed_worker_qualified"):
                    self.assertFalse(result[flag])
                    self.assertFalse(receipt["source_export"][flag])
                self.assertEqual({path.name for path in fixture.output.iterdir()},
                                 {"core.o", "workspace.receipt.json"})
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.kwargs["deadline"], 120.0)

    def test_ordinary_build_deadline_includes_selection_and_lazy_import(self):
        now = [100.0]
        original_import = builtins.__import__

        def delayed(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_complete_pipeline_source" and level == 1:
                now[0] = 106.0
            return original_import(name, globals, locals, fromlist, level)

        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=delayed), \
                patch.object(source, "_build_core_pipeline_object",
                             return_value=Path("/not-created/result/core.o")) as invoke:
            result = api.build_core(_program(), "/not-created/result",
                backend=api.COMPLETE_PIPELINE_BACKEND,
                manifest="/not-read/build.json", manifest_sha256="a" * 64)
        self.assertTrue(result["ok"])
        self.assertEqual(invoke.call_args.kwargs["deadline"], 120.0)
        self.assertEqual(invoke.call_args.kwargs["source_root"], ROOT)

        now[0] = 100.0

        def too_late(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_complete_pipeline_source" and level == 1:
                now[0] = 120.0
            return original_import(name, globals, locals, fromlist, level)

        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=too_late), \
                patch.object(source, "_pipeline") as prepare:
            with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                api.build_core(_program(), "/not-created/result",
                    backend=api.COMPLETE_PIPELINE_BACKEND,
                    manifest="/not-read/build.json", manifest_sha256="a" * 64)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
        prepare.assert_not_called()

    def test_ordinary_cli_refuses_inherited_scope_before_input_read(self):
        from hepta.hia_native_helpers import native_helpers_scope
        from hepta import hia_program_tools
        argv = ["build", "/not-read/input.core.json",
                "--backend", api.COMPLETE_PIPELINE_BACKEND,
                "--output", "/not-created/result",
                "--selfhost-manifest", "/not-read/build.json",
                "--selfhost-manifest-sha256", "a" * 64]
        with native_helpers_scope(), \
                patch.object(hia_program_tools, "read_bounded",
                             side_effect=AssertionError("read input after profile refusal")) as read:
            output, errors = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                code = cli.hia_main(argv)
        self.assertEqual(code, 2)
        self.assertFalse(json.loads(output.getvalue())["ok"])
        self.assertIn("cannot inherit another producer", output.getvalue())
        read.assert_not_called()
        self.process_guard.assert_not_called()

    def test_closed_selection_and_operator_pin_refuse_before_preparation(self):
        base = {"source_root": ROOT, "manifest": "/not-read/build.json",
                "manifest_sha256": "a" * 64}
        variants = [
            {"target": "aarch64-unknown-linux-gnu"}, {"kind": "shared"}, {"linker": "ld"},
            {"machine_plan": {}}, {"foreign_buffer_exports": ["main"]},
            {"foreign_buffer_exports": None}, {"manifest": None},
            {"manifest_sha256": None}, {"manifest_sha256": "A" * 64},
            {"manifest_sha256": "a" * 63}, {"source_root": ROOT.parent},
        ]
        variants.extend({"timeout_seconds": value} for value in (
            False, 0, -1, 21, float("nan"), float("inf"), "20", 10 ** 500))
        with patch.object(source, "_pipeline") as prepare:
            for values in variants:
                with self.subTest(values=repr(values)), self.assertRaises((ValueError, TypeError)):
                    api.build_core_pipeline_object(_program(), "/not-created/result", **(base | values))
            for selector in ("HEPTA_HIA_JSON_DECODE_MANIFEST", "HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"):
                with self.subTest(selector=selector), patch.dict(os.environ, {selector: ""}):
                    with self.assertRaises(custody.SelfhostBuildRejected):
                        api.build_core_pipeline_object(_program(), "/not-created/result", **base)
            token = source.COMPILER_PRODUCER.set(object())
            try:
                with self.assertRaises(custody.SelfhostBuildRejected):
                    api.build_core_pipeline_object(_program(), "/not-created/result", **base)
            finally:
                source.COMPILER_PRODUCER.reset(token)
            with patch.object(source, "native_helpers_scope_active", return_value=True):
                with self.assertRaises(custody.SelfhostBuildRejected):
                    api.build_core_pipeline_object(_program(), "/not-created/result", **base)
        prepare.assert_not_called()
        self.process_guard.assert_not_called()

    def test_actual_core_admission_preserves_closed_single_module_and_detaches(self):
        document = _program()
        original = copy.deepcopy(document)
        checked = verify_program(document)
        deadline = time.monotonic() + 20
        wire, raw_context = source._frame_core(document, ROOT, deadline)
        workspace = json.loads(wire)
        context = json.loads(raw_context)
        self.assertEqual(set(workspace), {"schema", "entry", "modules"})
        self.assertEqual(workspace["schema"], "hepta.hia.core-workspace.v1")
        self.assertEqual(workspace["entry"], original["module"])
        self.assertEqual(len(workspace["modules"]), 1)
        module = workspace["modules"][0]
        self.assertEqual(module, {
            "core": {key: original[key] for key in ("schema", "module", "functions")},
            "imports": [], "exports": ["main"]})
        self.assertEqual([fn["name"] for fn in module["core"]["functions"]],
                         ["main", "helper", "unused_private"])
        self.assertEqual(module["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"],
                         {"function": "helper"})
        self.assertEqual(context["canonical_core_sha256"], sha256(checked.canonical_bytes).hexdigest())
        self.assertEqual(context["verified_input_sha256"], context["canonical_core_sha256"])
        self.assertEqual(context["workspace_sha256"], sha256(wire).hexdigest())
        self.assertEqual((context["function_count"], context["workspace_bytes"]), (3, len(wire)))
        document["functions"][1]["blocks"][0]["ops"][0]["attrs"]["value"] = 99
        self.assertEqual(json.loads(wire), workspace)
        self.assertEqual(source._frame_core(checked, ROOT, deadline), (wire, raw_context))
        self.process_guard.assert_not_called()

    def test_explicit_export_order_survives_whole_core_framing_and_context(self):
        document = _program()
        document["exports"] = ["main", "helper"]
        original = copy.deepcopy(document)
        deadline = time.monotonic() + 20
        wire, raw_context = source._frame_core(document, ROOT, deadline)
        self.assertEqual(json.loads(wire)["modules"][0]["exports"], ["main", "helper"])
        self.assertEqual(json.loads(raw_context)["exports"], ["main", "helper"])
        sources = {path: sha256((ROOT / path).read_bytes()).hexdigest()
                   for path in source._loaded_source_binding(ROOT)}
        context = source._admit_context(raw_context, wire, sources, deadline)
        self.assertEqual(context["exports"], ["main", "helper"])
        self.assertEqual(document, original)
        implicit = copy.deepcopy(document)
        del implicit["exports"]
        implicit_wire, _ = source._frame_core(implicit, ROOT, deadline)
        self.assertEqual(json.loads(implicit_wire)["modules"][0]["exports"],
                         ["helper", "main", "unused_private"])
        duplicate = copy.deepcopy(document)
        duplicate["exports"] = ["main", "main"]
        with self.assertRaises(ValueError):
            source._frame_core(duplicate, ROOT, deadline)
        self.process_guard.assert_not_called()

    def test_real_core_refusals_precede_native_edge_and_framing_budget(self):
        invalid = []
        old = _program()
        old["schema"] = "hepta.hia.program.v7"
        invalid.append(old)
        unknown = _program()
        unknown["unknown"] = 0
        invalid.append(unknown)
        private = _program()
        private["functions"][2]["blocks"][0]["term"]["values"] = ["undefined"]
        invalid.append(private)
        missing_call = _program()
        missing_call["functions"][0]["blocks"][0]["ops"][0]["attrs"]["function"] = "absent"
        invalid.append(missing_call)
        empty = _program()
        empty["exports"] = []
        invalid.append(empty)
        checked = verify_program(_program())
        # A caller-created dual form is re-admitted, never trusted by its class.
        invalid.append(VerifiedProgram(checked.canonical_bytes, checked.canonical_bytes))
        for document in invalid:
            with self.subTest(document=type(document).__name__), self.assertRaises(ValueError):
                source._frame_core(document, ROOT, time.monotonic() + 20)
        with patch.object(source, "MAX_BYTES", 32), self.assertRaises(ValueError):
            source._frame_core(_program(), ROOT, time.monotonic() + 20)
        self.process_guard.assert_not_called()

    def test_v9_requires_its_explicit_profile_and_rejects_mixed_schemas(self):
        from tools.hia_word_memory_cases import acyclic_program
        word = acyclic_program()
        old_word = copy.deepcopy(word)
        old_word["schema"] = SCHEMA_V8
        duplicate = json.dumps(word).replace(
            '"schema": ', '"schema": "' + SCHEMA_V8 + '", "schema": ', 1).encode()
        for profile, document in ((None, word), (source.PROFILE, word),
                                  (source.PROFILE_V9, _program()),
                                  (source.PROFILE_V9, old_word), (source.PROFILE_V9, duplicate)):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                source._frame_core(document, ROOT, time.monotonic() + 20, source_profile=profile)
        with patch.object(source, "_pipeline") as prepare:
            for profile in (False, 9, {}, [], "v9", source.PROFILE_V9 + " "):
                for route in ("source", "api"):
                    options = {"manifest": "/not-read/build.json", "manifest_sha256": "a" * 64,
                               "source_profile": profile}
                    with self.subTest(profile=profile, route=route), self.assertRaises(ValueError):
                        if route == "source":
                            api.build_core_pipeline_object(None, "/not-created/result",
                                source_root=ROOT, **options)
                        else:
                            api.build_core(None, "/not-created/result",
                                backend=api.COMPLETE_PIPELINE_BACKEND, **options)
            prepare.assert_not_called()
        with patch.object(api, "verify_core") as admission:
            for backend in set(api.BUILD_BACKENDS) - {api.COMPLETE_PIPELINE_BACKEND}:
                with self.subTest(backend=backend), self.assertRaisesRegex(ValueError, "source_profile"):
                    api.build_core(None, "/not-created/result", backend=backend,
                                   source_profile=source.PROFILE_V9)
            admission.assert_not_called()
        self.process_guard.assert_not_called()

    def test_v9_public_routes_bind_actual_input_profile_and_complete_receipt(self):
        from tools.hia_word_memory_cases import acyclic_program
        document = acyclic_program()
        raw_core = verify_program(document).canonical_bytes
        for route in ("source", "api"):
            with self.subTest(route=route), patch.object(time, "monotonic", return_value=100.0), \
                    tempfile.TemporaryDirectory(prefix="hia-pipeline-v9-source-") as temporary:
                fixture = _fixture(temporary, document=document, source_profile=source.PROFILE_V9)
                capture = _capture(fixture.wire, fixture.obj)
                with patch.object(builder, "current_sources", return_value=fixture.sources), \
                        patch.object(custody, "_run", return_value=(fixture.obj, capture)) as run:
                    options = {"manifest": fixture.manifest, "manifest_sha256": fixture.pin,
                               "source_profile": source.PROFILE_V9}
                    if route == "source":
                        image = api.build_core_pipeline_object(raw_core, fixture.output,
                            source_root=ROOT, **options)
                    else:
                        dispatch = api.build_core(raw_core, fixture.output,
                            backend=api.COMPLETE_PIPELINE_BACKEND, **options)
                        self.assertEqual(dispatch["profile"], source.PROFILE_V9)
                        self.assertFalse(dispatch["generated_object_executed"])
                        image = Path(dispatch["output"])
                self.assertEqual(image.read_bytes(), fixture.obj)
                self.assertEqual(run.call_args.args[1], fixture.wire)
                self.assertEqual(run.call_args.kwargs["deadline"], 120.0)
                receipt = json.loads((image.parent / "workspace.receipt.json").read_bytes())
                context = receipt["source_export"]["context"]
                self.assertEqual(context, json.loads(fixture.context))
                self.assertEqual((context["profile"], context["schema"], context["core_schema"]),
                                 (source.PROFILE_V9, source.CONTEXT_SCHEMA_V9, SCHEMA_V9))
                self.assertEqual(context["verified_input_sha256"], sha256(raw_core).hexdigest())
                self.assertEqual(context["workspace_sha256"], sha256(fixture.wire).hexdigest())
                self.assertEqual(json.loads(fixture.wire)["modules"][0]["core"]["schema"], SCHEMA_V9)
                self.assertEqual(receipt["capture"], capture)
                self.assertEqual(receipt["operator_manifest"], fixture.metadata)
                self.assertEqual(receipt["binary_inventory"], {"defined": ["probe"], "undefined": []})
                self.assertEqual(sorted(path.name for path in fixture.output.iterdir()),
                                 ["core.o", "workspace.receipt.json"])

    def test_v9_context_or_capture_mismatch_cannot_publish(self):
        from tools.hia_word_memory_cases import acyclic_program
        with patch.object(time, "monotonic", return_value=100.0), \
                tempfile.TemporaryDirectory(prefix="hia-pipeline-v9-context-") as temporary:
            fixture = _fixture(temporary, document=acyclic_program(), source_profile=source.PROFILE_V9)
            original = json.loads(fixture.context)
            variants = [{"profile": source.PROFILE}, {"schema": source.CONTEXT_SCHEMA},
                        {"core_schema": SCHEMA_V8}, {"profile": None},
                        {"workspace_sha256": "0" * 64}, {"verified_input_sha256": "0" * 64}]
            with patch.object(builder, "current_sources", return_value=fixture.sources):
                for changes in variants:
                    raw = source.bounded_json_wire(original | changes, source.MAX_CONTEXT_BYTES)
                    with self.subTest(changes=changes), self.assertRaises(custody.SelfhostBuildRejected):
                        _invoke(fixture, _source_context=raw)
                    self.assertFalse(fixture.output.exists())
                self.process_guard.assert_not_called()
                old_wire, _ = source._frame_core(_program(), ROOT, fixture.deadline)
                capture = _capture(fixture.wire, fixture.obj)
                capture["stdin_sha256"] = sha256(old_wire).hexdigest()
                with patch.object(custody, "_run", return_value=(fixture.obj, capture)):
                    with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                        api.build_core_pipeline_object(acyclic_program(), fixture.output,
                            source_root=ROOT, manifest=fixture.manifest, manifest_sha256=fixture.pin,
                            source_profile=source.PROFILE_V9)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_CAPTURE")
                self.assertFalse(fixture.output.exists())

    def test_manifest_origin_and_registered_source_fail_closed_before_publish(self):
        with patch.object(time, "monotonic", return_value=100.0), \
                tempfile.TemporaryDirectory(prefix="hia-pipeline-source-pins-") as temporary:
            fixture = _fixture(temporary)
            with patch.object(builder, "current_sources", return_value=fixture.sources) as current, \
                    patch.object(custody, "_sealed_executable") as seal:
                with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                    _invoke(fixture, _manifest_sha256="0" * 64)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PIN")
                current.assert_not_called()
                seal.assert_not_called()
                with self.assertRaises(custody.SelfhostBuildRejected):
                    pipeline.compile_pipeline(
                        fixture.wire, fixture.manifest, fixture.output, _deadline=120.0)
                seal.assert_not_called()
            bad = SimpleNamespace(__file__=str(fixture.root / "foreign.py"))
            with patch.dict(sys.modules, {"hepta._foreign_source_control": bad}):
                with self.assertRaises(custody.SelfhostBuildRejected):
                    source._loaded_source_binding(ROOT)
            valid_paths = source._loaded_source_binding(ROOT)
            self.assertTrue(set(source.LOADED_SOURCE_PATHS) <= set(valid_paths))
            missing = dict(fixture.sources)
            missing.pop("hepta/hia_complete_pipeline_source.py")
            with self.assertRaises(custody.SelfhostBuildRejected):
                source._admit_context(fixture.context, fixture.wire, missing, 120.0)
            value = json.loads(fixture.context)
            value["function_count"] = False
            malformed = (json.dumps(value, sort_keys=True, separators=(",", ":"))).encode()
            with self.assertRaises(custody.SelfhostBuildRejected):
                source._admit_context(malformed, fixture.wire, fixture.sources, 120.0)
            with patch.object(builder, "ROOT", fixture.root), \
                    self.assertRaises(custody.SelfhostBuildRejected):
                source._loaded_source_binding(ROOT)
            drift = dict(fixture.sources)
            drift["hepta/hia_core_api.py"] = "0" * 64
            with patch.object(builder, "current_sources",
                              side_effect=[fixture.sources, drift]), \
                    patch.object(custody, "_run", return_value=(fixture.obj, _capture(fixture.wire, fixture.obj))):
                with self.assertRaisesRegex(ValueError, "custody changed"):
                    _invoke(fixture)
            self.assertFalse(fixture.output.exists())

    def test_completed_capture_and_exact_object_inventory_precede_publication(self):
        import fcntl
        with patch.object(time, "monotonic", return_value=100.0), \
                tempfile.TemporaryDirectory(prefix="hia-pipeline-source-success-") as temporary:
            fixture = _fixture(temporary)
            capture = _capture(fixture.wire, fixture.obj)
            descriptors = []

            def observed(fd, wire, timeout, cwd, *, deadline):
                descriptors.append(fd)
                self.assertEqual(os.pread(fd, len(fixture.code) + 1, 0), fixture.code)
                self.assertEqual(fcntl.fcntl(fd, 1034) & 15, 15)
                self.assertEqual((wire, timeout, deadline), (fixture.wire, 20.0, 120.0))
                self.assertTrue(Path(cwd).is_dir())
                return fixture.obj, capture

            with patch.object(builder, "current_sources", return_value=fixture.sources), \
                    patch.object(custody, "_run", side_effect=observed) as run:
                result = _invoke(fixture)
            self.assertEqual(result, fixture.output / "core.o")
            self.assertEqual(result.read_bytes(), fixture.obj)
            record = json.loads((fixture.output / "workspace.receipt.json").read_bytes())
            self.assertEqual(record["capture"], capture)
            self.assertEqual(record["operator_manifest"], fixture.metadata)
            self.assertEqual(record["binary_inventory"], {"defined": ["main"], "undefined": []})
            self.assertEqual(record["output_sha256"], sha256(fixture.obj).hexdigest())
            self.assertEqual(record["source_export"]["context"], json.loads(fixture.context))
            self.assertTrue(record["source_export"]["hosted_Core_admission_and_workspace_framing"])
            self.assertTrue(record["source_export"]["inner_native_payload_scope_only"])
            self.assertFalse(record["host_payload_decoder_materializer_renderer_and_semantic_checker"])
            for flag in ("generated_object_executed", "operator_pin_is_correctness_proof",
                         "machine_refinement_proved", "installed_worker_qualified", "Agent_MCP_integrated"):
                self.assertFalse(record["source_export"][flag])
            self.assertTrue(set(source.LOADED_SOURCE_PATHS) <= record["source_export"]["loaded_source_sha256"].keys())
            self.assertEqual({path.name for path in fixture.output.iterdir()},
                             {"core.o", "workspace.receipt.json"})
            self.assertEqual(run.call_count, 1)
            with self.assertRaises(OSError):
                os.fstat(descriptors[0])

        invalid = [
            ("stdout_complete", False), ("stderr_complete", False), ("leader_reaped", False),
            ("stdin_written_bytes", 0), ("stdout_sha256", "0" * 64),
            ("stderr_bytes", 1), ("returncode", False), ("wall_seconds", float("nan")),
        ]
        for field, wrong in invalid:
            with self.subTest(field=field), patch.object(time, "monotonic", return_value=100.0), \
                    tempfile.TemporaryDirectory(prefix="hia-pipeline-source-capture-") as temporary:
                fixture = _fixture(temporary)
                observed = _capture(fixture.wire, fixture.obj)
                observed[field] = wrong
                with patch.object(builder, "current_sources", return_value=fixture.sources), \
                        patch.object(custody, "_run", return_value=(fixture.obj, observed)), \
                        patch.object(publication, "publish_verified") as publish:
                    with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                        _invoke(fixture)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_CAPTURE")
                self.assertIs(caught.exception.pipeline_capture, observed)
                publish.assert_not_called()
                self.assertFalse(fixture.output.exists())
        for obj in (_object(export="other"), _object(imported="forbidden_external")):
            with self.subTest(object_sha256=sha256(obj).hexdigest()), \
                    patch.object(time, "monotonic", return_value=100.0), \
                    tempfile.TemporaryDirectory(prefix="hia-pipeline-source-symbols-") as temporary:
                fixture = _fixture(temporary)
                with patch.object(builder, "current_sources", return_value=fixture.sources), \
                        patch.object(custody, "_run", return_value=(obj, _capture(fixture.wire, obj))), \
                        patch.object(publication, "publish_verified") as publish:
                    with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                        _invoke(fixture)
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_OBJECT")
                publish.assert_not_called()
                self.assertFalse(fixture.output.exists())
        permitted = _object(imported="calloc")
        self.assertEqual(source._inspect_capture_and_object(
            b"unit", permitted, _capture(b"unit", permitted), {"exports": ["main"]},
            time.monotonic() + 20)["undefined"], ["calloc"])

    def test_original_deadline_and_two_output_rollback_cover_final_work(self):
        original_publish = publication.publish_verified
        original_inspect = source._inspect_capture_and_object
        original_close = custody._OutputDirectory.close
        for case in ("admission-late", "child-late", "object-inspection-late",
                     "second-publication-error", "final-close-late"):
            with self.subTest(case=case), tempfile.TemporaryDirectory(prefix="hia-pipeline-source-time-") as temporary:
                now = [100.0]
                with patch.object(time, "monotonic", side_effect=lambda: now[0]):
                    fixture = _fixture(temporary)
                    original = OSError("controlled second publication refusal")
                    run_calls = []

                    def current():
                        if case == "admission-late":
                            now[0] = 120.0
                        return dict(fixture.sources)

                    def observed(fd, wire, timeout, cwd, *, deadline):
                        run_calls.append((timeout, deadline))
                        if case == "child-late":
                            now[0] = 120.0
                        return fixture.obj, _capture(wire, fixture.obj)

                    def inspect(*args):
                        result = original_inspect(*args)
                        if case == "object-inspection-late":
                            now[0] = 120.0
                        return result

                    def publish(stage, destination, raw):
                        if case == "second-publication-error" and destination.name == "workspace.receipt.json":
                            raise original
                        return original_publish(stage, destination, raw)

                    def close(directory):
                        original_close(directory)
                        if case == "final-close-late" and directory.path == fixture.output.parent:
                            now[0] = 120.0

                    with patch.object(builder, "current_sources", side_effect=current), \
                            patch.object(custody, "_run", side_effect=observed), \
                            patch.object(source, "_inspect_capture_and_object", side_effect=inspect), \
                            patch.object(publication, "publish_verified", side_effect=publish), \
                            patch.object(custody._OutputDirectory, "close", new=close):
                        with self.assertRaises((custody.SelfhostBuildRejected, OSError)) as caught:
                            _invoke(fixture)
                    if case == "second-publication-error":
                        self.assertIs(caught.exception, original)
                    else:
                        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                    self.assertFalse(fixture.output.exists())
                    self.assertFalse(list(fixture.output.parent.glob(".hia-workspace-*")))
                    if case == "admission-late":
                        self.assertEqual(run_calls, [])
                    else:
                        self.assertEqual(run_calls, [(20.0, 120.0)])

    def test_refusal_translation_preserves_original_partial_capture_and_first_cause(self):
        cases = [
            ("E_HIA_SELFHOST_COMPILE", 2, CoreModuleRejected),
            ("E_HIA_SELFHOST_COMPILE", 3, OverflowError),
            ("E_HIA_SELFHOST_COMPILE", 1, OSError),
            ("E_HIA_SELFHOST_TIMEOUT", 2, custody.SelfhostBuildRejected),
            ("E_HIA_SELFHOST_OUTPUT_LIMIT", 3, custody.SelfhostBuildRejected),
        ]
        for code, status, kind in cases:
            with self.subTest(code=code, status=status), \
                    patch.object(time, "monotonic", return_value=100.0), \
                    tempfile.TemporaryDirectory(prefix="hia-pipeline-source-refusal-") as temporary:
                fixture = _fixture(temporary)
                observation = {
                    "returncode": status, "stdin_bytes": len(fixture.wire),
                    "stdin_written_bytes": len(fixture.wire) - 1,
                    "stdout_bytes_retained": 2, "stdout_sha256": sha256(b"\x7fE").hexdigest(),
                    "stderr_bytes_retained": 0, "stderr_sha256": sha256(b"").hexdigest(),
                    "stdout_complete": False, "stderr_complete": False, "leader_reaped": True,
                }
                original = custody.SelfhostBuildRejected(code, "controlled process refusal")
                original.capture = observation
                before = copy.deepcopy(observation)
                with patch.object(builder, "current_sources", return_value=fixture.sources), \
                        patch.object(custody, "_run", side_effect=original):
                    with self.assertRaises(kind) as caught:
                        _invoke(fixture)
                self.assertIs(caught.exception.pipeline_capture, observation)
                self.assertEqual(observation, before)
                self.assertFalse(observation["stdout_complete"])
                self.assertNotIn("stdout_bytes", observation)
                self.assertNotIn("stdin_sha256", observation)
                if code == "E_HIA_SELFHOST_COMPILE":
                    self.assertIs(caught.exception.__cause__, original)
                else:
                    self.assertIs(caught.exception, original)
                self.assertFalse(fixture.output.exists())

    def test_legacy_pipeline_keeps_original_receipt_caps_and_default_authority(self):
        with patch.object(time, "monotonic", return_value=100.0), \
                tempfile.TemporaryDirectory(prefix="hia-pipeline-source-legacy-") as temporary:
            fixture = _fixture(temporary)
            with patch.object(builder, "current_sources", return_value=fixture.sources), \
                    patch.object(custody, "_run", return_value=(fixture.obj, {"returncode": 0})) as run:
                result = pipeline.compile_pipeline(fixture.wire, fixture.manifest, fixture.output)
            expected = {
                "schema": "hepta.hia.core-workspace-pipeline-compilation.v1",
                "status": "NATIVE_LINKED_CORE_COMPILED",
                "workspace_sha256": sha256(fixture.wire).hexdigest(),
                "output_sha256": sha256(fixture.obj).hexdigest(),
                "manifest_sha256": fixture.pin,
                "executable_sha256": sha256(fixture.code).hexdigest(),
                "host_payload_decoder_materializer_renderer_and_semantic_checker": False,
                "mandatory_native_semantic_compiler": True, "sealed_code_descriptor": True,
                "mandatory_complete_primitive_Core_admission": True,
                "host_filesystem_build_install_custody": True,
                "whole_native_delivery_qualified": False, "production_activated": False,
            }
            raw = (fixture.output / "workspace.receipt.json").read_bytes()
            self.assertEqual(raw, (json.dumps(expected, indent=2, sort_keys=True) + "\n").encode())
            self.assertEqual(result.read_bytes(), fixture.obj)
            self.assertEqual(run.call_args.kwargs["deadline"], 120.0)
            self.assertEqual((custody.MAX_MANIFEST_BYTES, custody.MAX_EXECUTABLE_BYTES,
                              custody.MAX_OBJECT_BYTES, builder.BUNDLE_LIMIT),
                             (16384, 1048576, 1048576, 4198400))



class CompletePipelineNativeTests(unittest.TestCase):
    """Explicit integration entry; never included by the Source class selector."""

    def _consume_v9_object(self, evidence, image, object_raw):
        """Separate bounded consumer; no product compiler or VM supplies the oracle."""
        from tools.hia_selfhost_process_owner import run_owned
        from tools.hia_word_memory_cases import ORDERS, expected
        cases = []
        for mode in ("load", "store"):
            for order in ORDERS:
                for n in (8, 9, 17, 32, 64):
                    for offset in sorted({0, min(1, n - 8), n - 8}):
                        for value in (0, 1, 0x0123456789ABCDEF, (1 << 64) - 1):
                            for probe in sorted({0, offset, offset + 7, n - 1}):
                                cases.append({"function": mode + "_" + order,
                                    "arguments": [n, offset, value, probe],
                                    "expected": expected(mode, order, n, offset, value, probe)})
        request_path = evidence / "v9-consumer-cases.json"
        request = {"object": str(image), "object_sha256": sha256(object_raw).hexdigest(),
                   "cases": cases}
        request_path.write_text(json.dumps(request, indent=2, sort_keys=True) + "\n")
        # The isolated child only links the retained object and calls its public
        # scalar exports. Every oracle uses byte arithmetic in the parent.
        script = r'''
import ctypes, hashlib, json, os, pathlib, resource, signal, subprocess, sys
for key, limit in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
                   (resource.RLIMIT_AS, 256 * 1024 * 1024),
                   (resource.RLIMIT_STACK, 8 * 1024 * 1024),
                   (resource.RLIMIT_FSIZE, 16 * 1024 * 1024), (resource.RLIMIT_NOFILE, 32)):
    resource.setrlimit(key, (limit, limit))
libc = ctypes.CDLL(None)
libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
libc.prctl.restype = ctypes.c_int
assert libc.prctl(4, 0, 0, 0, 0) == 0
request_path = pathlib.Path(sys.argv[1])
request = json.loads(request_path.read_bytes())
image = pathlib.Path(request["object"])
raw = image.read_bytes()
assert hashlib.sha256(raw).hexdigest() == request["object_sha256"]
library = request_path.parent / "v9-consumer.so"
command = ["/usr/bin/ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
           str(image), "-o", str(library), "-lc"]
linked = subprocess.run(command, capture_output=True, timeout=10)
assert linked.returncode == 0, (linked.returncode, linked.stdout, linked.stderr)
library_raw = library.read_bytes()
owner = ctypes.CDLL(str(library))
functions = {}
for name in ("load_le", "load_be", "store_le", "store_be"):
    fn = getattr(owner, name)
    fn.argtypes, fn.restype = [ctypes.c_uint64] * 4, ctypes.c_uint64
    functions[name] = fn
rows = []
for case in request["cases"]:
    actual = functions[case["function"]](*case["arguments"])
    rows.append({**case, "actual": actual})
    assert actual == case["expected"], rows[-1]
traps = []
for name, fn in functions.items():
    for arguments in ([7, 0, 0, 0], [8, 1, 0, 0], [8, (1 << 64) - 1, 0, 0]):
        pid = os.fork()
        if pid == 0:
            signal.alarm(3)
            fn(*arguments)
            os._exit(90)
        _, status = os.waitpid(pid, 0)
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, (name, arguments, status)
        traps.append({"function": name, "arguments": arguments, "signal": signal.SIGILL})
assert image.read_bytes() == raw and library.read_bytes() == library_raw
print(json.dumps({"status": "V9_OBJECT_CONSUMER_PASS", "object_sha256": request["object_sha256"],
                  "library_sha256": hashlib.sha256(library_raw).hexdigest(),
                  "link_command": command, "comparisons": rows, "bounds_traps": traps}, sort_keys=True))
'''
        owner = run_owned([sys.executable, "-I", "-S", "-B", "-c", script, str(request_path)],
            cwd=evidence, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
            stdout_path=evidence / "v9-consumer.stdout.json",
            stderr_path=evidence / "v9-consumer.stderr.log",
            receipt_path=evidence / "v9-consumer-owner.json",
            qualification_seconds=20, cleanup_seconds=3)
        self.assertEqual(owner["status"], "OWNED_PROCESS_COMPLETED", owner)
        self.assertIs(owner["exit_observed_before_deadline"], True)
        self.assertIs(owner["timed_out"], False)
        self.assertIs(owner["cleanup"]["complete"], True)
        self.assertEqual(owner["returncode"], 0, (evidence / "v9-consumer.stderr.log").read_text())
        observation = json.loads((evidence / "v9-consumer.stdout.json").read_bytes())
        self.assertEqual(observation["status"], "V9_OBJECT_CONSUMER_PASS")
        self.assertEqual(observation["object_sha256"], sha256(object_raw).hexdigest())
        self.assertEqual([{k: row[k] for k in ("function", "arguments", "expected")}
                          for row in observation["comparisons"]], cases)
        self.assertTrue(all(row["actual"] == row["expected"] for row in observation["comparisons"]))
        self.assertEqual(len(observation["bounds_traps"]), 12)
        self.assertEqual(image.read_bytes(), object_raw)
        return {"observation": observation, "process_owner": owner,
                "independent_test_consumer_executed": True,
                "API_build_executed_generated_objects": False,
                "machine_semantics_proved": False}

    def test_actual_cold_bound_public_object_and_complete_capture(self):
        cold_name = os.environ.get("HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT")
        evidence_name = os.environ.get("HEPTA_HIA_COMPLETE_PIPELINE_SOURCE_EVIDENCE")
        self.assertTrue(cold_name, "the existing same-source cold report is required; no skip/fallback")
        self.assertTrue(evidence_name, "a new explicit evidence directory is required")
        cold = Path(cold_name).resolve(strict=True)
        evidence = Path(evidence_name).absolute()
        self.assertEqual(evidence.parent.resolve(strict=True), evidence.parent)
        self.assertFalse(evidence.exists())
        evidence.mkdir(mode=0o700)
        before_sources = builder.current_sources()
        cold_raw = cold.read_bytes()
        cold_report = json.loads(cold_raw)
        nested_path = Path(cold_report["nested_report"])
        nested_raw = nested_path.read_bytes()
        nested = json.loads(nested_raw)
        compiler = Path(nested["generations"][-1]["produced_image"])
        compiler_raw = compiler.read_bytes()
        for name, raw in (("cold-report.json", cold_raw), ("nested-report.json", nested_raw)):
            (evidence / name).write_bytes(raw)
        result = {
            "schema": "hepta.hia.complete-pipeline-source-integration.v1",
            "status": "STARTED", "source_manifest": before_sources,
            "cold_report_sha256": sha256(cold_raw).hexdigest(),
            "nested_report_sha256": sha256(nested_raw).hexdigest(),
            "compiler_sha256": sha256(compiler_raw).hexdigest(),
            "generated_object_executed": False, "machine_semantics_proved": False,
            "Agent_MCP_integrated": False, "installed_worker_qualified": False,
        }
        result_path = evidence / "native-result.json"
        try:
            # This unchanged public builder requires the complete matching-source
            # cold qualification and builds its actual images.
            executable = builder.build(evidence / "pipeline", compiler, cold)
            manifest = executable.parent / "build.json"
            manifest_raw = manifest.read_bytes()
            manifest_pin = sha256(manifest_raw).hexdigest()
            manifest_value = json.loads(manifest_raw)
            executable_raw = executable.read_bytes()
            executable_pin = sha256(executable_raw).hexdigest()
            self.assertEqual(manifest_value["source_manifest"], before_sources)
            self.assertEqual(manifest_value["cold_report_sha256"], sha256(cold_raw).hexdigest())
            self.assertEqual(manifest_value["image_sha256"]["compiler"], sha256(compiler_raw).hexdigest())
            self.assertEqual(manifest_value["executable_sha256"], executable_pin)
            checked = verify_program(_program())
            (evidence / "core.json").write_bytes(checked.canonical_bytes)
            expected_wire, expected_context = source._frame_core(
                checked, ROOT, time.monotonic() + 20)
            (evidence / "expected-workspace.json").write_bytes(expected_wire)
            (evidence / "expected-context.json").write_bytes(expected_context)
            started = time.monotonic()
            image = api.build_core_pipeline_object(
                checked, evidence / "public-output", source_root=ROOT,
                manifest=manifest, manifest_sha256=manifest_pin)
            elapsed = time.monotonic() - started
            object_raw = image.read_bytes()
            receipt_raw = (image.parent / "workspace.receipt.json").read_bytes()
            receipt = json.loads(receipt_raw)
            self.assertEqual(receipt["manifest_sha256"], manifest_pin)
            self.assertEqual(receipt["operator_manifest"], manifest_value)
            self.assertEqual(receipt["executable_sha256"], executable_pin)
            self.assertEqual(receipt["source_export"]["context"], json.loads(expected_context))
            self.assertEqual(receipt["workspace_sha256"], sha256(expected_wire).hexdigest())
            self.assertEqual(receipt["output_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual(receipt["binary_inventory"], {"defined": ["main"], "undefined": []})
            capture = receipt["capture"]
            self.assertEqual(type(capture["returncode"]), int)
            self.assertEqual(capture["returncode"], 0)
            self.assertEqual(capture["stdin_sha256"], sha256(expected_wire).hexdigest())
            self.assertEqual(capture["stdout_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual((capture["stdin_written_bytes"], capture["stdout_bytes"],
                              capture["stderr_bytes"]),
                             (len(expected_wire), len(object_raw), 0))
            self.assertTrue(all(capture[field] is True for field in (
                "stdout_complete", "stderr_complete", "leader_reaped")))
            self.assertEqual(capture["execution"], "sealed-memfd-exec")
            self.assertEqual(capture["runtime_executable_dependencies"], [])
            self.assertNotIn("source_control_observation", capture)

            ordinary_routes = {}
            for route in ("api", "cli"):
                output_directory = evidence / ("ordinary-" + route)
                if route == "api":
                    dispatch = api.build_core(checked, output_directory,
                        backend=api.COMPLETE_PIPELINE_BACKEND,
                        manifest=manifest, manifest_sha256=manifest_pin)
                else:
                    output, errors = io.StringIO(), io.StringIO()
                    with redirect_stdout(output), redirect_stderr(errors):
                        code = cli.hia_main(["build", str(evidence / "core.json"),
                            "--backend", api.COMPLETE_PIPELINE_BACKEND,
                            "--output", str(output_directory),
                            "--selfhost-manifest", str(manifest),
                            "--selfhost-manifest-sha256", manifest_pin])
                    self.assertEqual(code, 0, errors.getvalue() + output.getvalue())
                    dispatch = json.loads(output.getvalue())
                self.assertTrue(dispatch["ok"])
                ordinary_object = Path(dispatch["output"]).read_bytes()
                ordinary_receipt_raw = Path(dispatch["receipt"]).read_bytes()
                ordinary_receipt = json.loads(ordinary_receipt_raw)
                self.assertEqual(ordinary_object, object_raw)
                self.assertEqual(ordinary_receipt["manifest_sha256"], manifest_pin)
                self.assertEqual(ordinary_receipt["operator_manifest"], manifest_value)
                self.assertEqual(ordinary_receipt["source_export"]["context"], json.loads(expected_context))
                self.assertEqual(ordinary_receipt["workspace_sha256"], sha256(expected_wire).hexdigest())
                self.assertEqual(ordinary_receipt["output_sha256"], sha256(ordinary_object).hexdigest())
                self.assertEqual(ordinary_receipt["capture"]["returncode"], 0)
                self.assertNotIn("source_control_observation", ordinary_receipt["capture"])
                ordinary_routes[route] = {
                    "dispatch": dispatch, "object_sha256": sha256(ordinary_object).hexdigest(),
                    "receipt_sha256": sha256(ordinary_receipt_raw).hexdigest(),
                    "capture": ordinary_receipt["capture"],
                }
            from tools.hia_word_memory_cases import owned_program
            word_core = verify_program(owned_program())
            word_raw = word_core.canonical_bytes
            (evidence / "v9-core.json").write_bytes(word_raw)
            word_wire, word_context = source._frame_core(word_raw, ROOT, time.monotonic() + 20,
                source_profile=source.PROFILE_V9)
            (evidence / "v9-expected-workspace.json").write_bytes(word_wire)
            (evidence / "v9-expected-context.json").write_bytes(word_context)
            v9_routes = {}
            v9_image = None
            v9_object = None
            for route in ("source", "api"):
                output_directory = evidence / ("v9-" + route)
                options = {"manifest": manifest, "manifest_sha256": manifest_pin,
                           "source_profile": source.PROFILE_V9}
                if route == "source":
                    word_image = api.build_core_pipeline_object(word_raw, output_directory,
                        source_root=ROOT, **options)
                else:
                    dispatch = api.build_core(word_raw, output_directory,
                        backend=api.COMPLETE_PIPELINE_BACKEND, **options)
                    self.assertEqual(dispatch["profile"], source.PROFILE_V9)
                    self.assertFalse(dispatch["generated_object_executed"])
                    word_image = Path(dispatch["output"])
                word_object = word_image.read_bytes()
                word_receipt_raw = (word_image.parent / "workspace.receipt.json").read_bytes()
                word_receipt = json.loads(word_receipt_raw)
                self.assertEqual(word_receipt["operator_manifest"], manifest_value)
                self.assertEqual(word_receipt["manifest_sha256"], manifest_pin)
                self.assertEqual(word_receipt["executable_sha256"], executable_pin)
                self.assertEqual(word_receipt["source_export"]["context"], json.loads(word_context))
                self.assertEqual(word_receipt["workspace_sha256"], sha256(word_wire).hexdigest())
                self.assertEqual(word_receipt["output_sha256"], sha256(word_object).hexdigest())
                self.assertEqual(word_receipt["binary_inventory"], {
                    "defined": ["load_be", "load_le", "store_be", "store_le"],
                    "undefined": ["calloc", "free"]})
                word_capture = word_receipt["capture"]
                self.assertEqual(word_capture["returncode"], 0)
                self.assertEqual(word_capture["stdin_sha256"], sha256(word_wire).hexdigest())
                self.assertEqual(word_capture["stdout_sha256"], sha256(word_object).hexdigest())
                self.assertEqual((word_capture["stdin_bytes"], word_capture["stdin_written_bytes"],
                                  word_capture["stdout_bytes"], word_capture["stderr_bytes"]),
                                 (len(word_wire), len(word_wire), len(word_object), 0))
                self.assertTrue(all(word_capture[key] is True for key in (
                    "stdout_complete", "stderr_complete", "leader_reaped")))
                self.assertEqual(word_capture["execution"], "sealed-memfd-exec")
                self.assertEqual(word_capture["runtime_executable_dependencies"], [])
                self.assertNotIn("source_control_observation", word_capture)
                if v9_object is not None:
                    self.assertEqual(word_object, v9_object)
                v9_image, v9_object = word_image, word_object
                v9_routes[route] = {"profile": source.PROFILE_V9,
                    "object_sha256": sha256(word_object).hexdigest(),
                    "receipt_sha256": sha256(word_receipt_raw).hexdigest(), "capture": word_capture}
            result["v9"] = {"routes": v9_routes, "core_sha256": sha256(word_raw).hexdigest(),
                            "workspace_sha256": sha256(word_wire).hexdigest()}
            result["v9"]["consumer"] = self._consume_v9_object(evidence, v9_image, v9_object)
            result["generated_object_executed"] = True
            result["API_build_executed_generated_objects"] = False
            self.assertEqual(manifest.read_bytes(), manifest_raw)
            self.assertEqual(executable.read_bytes(), executable_raw)
            self.assertEqual(cold.read_bytes(), cold_raw)
            self.assertEqual(nested_path.read_bytes(), nested_raw)
            self.assertEqual(compiler.read_bytes(), compiler_raw)
            self.assertEqual(builder.current_sources(), before_sources)
            result.update(status="ACTUAL_PUBLIC_OBJECT_AND_CAPTURE_PASS",
                          public_call_wall_seconds=elapsed,
                          manifest_sha256=manifest_pin,
                          executable_sha256=executable_pin,
                          object_sha256=sha256(object_raw).hexdigest(),
                          receipt_sha256=sha256(receipt_raw).hexdigest(),
                          capture=capture, ordinary_api_and_cli=ordinary_routes)
            result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        except BaseException as error:
            result.update(status="FAILURE", error_type=type(error).__name__, error=str(error))
            observation = getattr(error, "pipeline_capture", None)
            if observation is not None:
                result["original_pipeline_capture"] = observation
            try:
                result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
            except BaseException as preserve_error:
                error.add_note("integration result preservation failed: " + str(preserve_error))
            raise

if __name__ == "__main__":
    unittest.main()

