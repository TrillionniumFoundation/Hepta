"""Explicit Source controls and a separate real native record integration.

Source fixtures contain unexecuted images and recording process edges. Their
synthetic cold records are test data, not qualification evidence. The Native
class requires the original completed, same-source cold run with no fallback.
"""
from contextlib import ExitStack
from copy import deepcopy
import base64
import builtins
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

from hepta import clang_capture
from hepta import hia_core_api as api
from hepta import hia_complete_pipeline_source as primitive
from hepta import hia_scalar_record_pipeline_source as source
from hepta import hia_program_selfhost as custody
from hepta.hia_program import verify_program
from hepta.hia_schema import COMPOSITE_SCHEMA_V4, SCHEMA_V8
from tools import build_hia_core_workspace_pipeline as builder
from tools import compile_hia_core_workspace as pipeline
from tools.package_hia_scalar_record_pipeline import package
from tests.test_hia_complete_pipeline_source import _object, _capture

ROOT = Path(__file__).resolve().parents[1]


def _parameter(name, typ="u32"):
    return {"name": name, "type": typ}


def _instruction(op, args=(), out=(), **attrs):
    return {"op": op, "args": list(args), "out": [_parameter(*p) for p in out], "attrs": attrs}


def _program():
    params = [_parameter("a"), _parameter("b")]
    return {"schema": COMPOSITE_SCHEMA_V4, "module": "native_scalar_record_unit",
        "types": [{"name": "Pair", "kind": "record", "params": [],
                   "fields": [_parameter("left"), _parameter("right")]}],
        "functions": [{"name": "main", "params": params, "returns": ["u32"],
            "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": params,
                "ops": [_instruction("record.make", ["a", "b"], [("pair", "Pair")]),
                        _instruction("record.get", ["pair"], [("picked", "u32")], field="left"),
                        _instruction("record.unpack", ["pair"], [("left", "u32"), ("right", "u32")]),
                        _instruction("int.add.wrap", ["picked", "right"], [("answer", "u32")])],
                "term": {"op": "ret", "values": ["answer"]}}]}]}


def _primitive():
    result = _program(); result.pop("types"); result["schema"] = SCHEMA_V8; result["exports"] = ["main"]
    result["functions"][0]["blocks"][0]["ops"] = [
        _instruction("int.add.wrap", ["a", "b"], [("answer", "u32")])]
    return verify_program(result).canonical_bytes


def _write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw); path.chmod(0o600)
    return path


def _write_json(path, value):
    return _write(path, (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode())


def _fixture(folder):
    root = Path(folder).resolve(); obj = _object()  # finish data-only lazy imports before source snapshots
    sources = builder.current_sources()  # real, complete generated authority, never mocked
    compiler = _write(root / "compiler.raw", b"Source fixture: unexecuted compiler")
    compiler_sha = sha256(compiler.read_bytes()).hexdigest()
    checks = {key: True for key in (
        "export_manifest_matches_qualification", "isolated_python_without_site", "nested_full_qualification_pass",
        "nested_process_exit_zero", "no_ancestor_git_identity", "no_bytecode_cache_created",
        "no_inherited_home_or_python_cache", "no_inherited_seed_or_successor_images", "origin_hashes_preserved",
        "owned_process_tree_cleanup_confirmed", "source_export_hashes_preserved")}
    cold = _write_json(root / "cold.test-data.json", {"schema": "hepta.hia.selfhost-cold-replay.v1",
        "profile": builder.PROFILE, "status": "COLD_SELFHOST_REPLAY_PASS", "returncode": 0,
        "checks": checks, "generation_sha256": [compiler_sha] * 3, "source_manifest": sources})
    prefix = "examples/hia_bootstrap/"
    def single(directory, stem, schema):
        image = _write(directory / "image.raw", ("Source fixture: unexecuted " + stem).encode())
        return _write_json(directory / "manifest.json", {"schema": schema,
            "source_sha256": sources[prefix + stem + ".hepta"], "image_path": image.name,
            "image_sha256": sha256(image.read_bytes()).hexdigest(), "compiler_sha256": compiler_sha})
    selectors = {
        "types": single(root / "types", "composite_types", "hepta.hia.composite-types-native.v1"),
        "helpers": single(root / "helpers", "task_helpers", "hepta.hia.task-helpers-native.v1")}
    for role in ("functions", "constructor", "outer"):
        singular = "function" if role == "functions" else role
        kernels = {name: single(root / role / name, "composite_" + singular + "_" + name,
                   "hepta.hia.composite-" + singular + "-" + name + "-native.v1").relative_to(root / role).as_posix()
                   for name in source.KERNELS[role]}
        value = {"schema": "hepta.hia.composite-" + role + "-native.v1", "kernels": kernels,
                 "types_source_sha256": sources[prefix + "composite_types.hepta"]}
        if role != "constructor":
            value["helpers_source_sha256"] = sources[prefix + "task_helpers.hepta"]
        if role == "outer":
            value["function_sources_sha256"] = {n: sources[prefix + "composite_function_" + n + ".hepta"]
                                                for n in source.KERNELS["functions"]}
        selectors[role] = _write_json(root / role / "manifest.json", value)
    code = bytearray(64); code[:7] = b"\x7fELF\x02\x01\x01"; struct.pack_into("<HH", code, 16, 2, 62)
    executable = _write(root / "pipeline" / "hia-workspace-compile", bytes(code))
    pipeline_manifest = _write_json(root / "pipeline" / "build.json", {
        "schema": builder.SCHEMA, "profile": builder.PROFILE, "status": "NATIVE_WORKSPACE_PIPELINE_BUILT",
        "source_manifest": sources, "source_sha256": {name: sources[name] for name in builder.SOURCES},
        "cold_report_sha256": sha256(cold.read_bytes()).hexdigest(), "image_sha256": {"compiler": compiler_sha},
        "mandatory_complete_primitive_Core_admission": True, "executable_path": executable.name,
        "executable_sha256": sha256(executable.read_bytes()).hexdigest()})
    manifest = package(root / "operator.json", compiler=compiler, cold_report=cold,
                       pipeline=pipeline_manifest, selectors=selectors)
    return SimpleNamespace(root=root, sources=sources, manifest=manifest,
        pin=sha256(manifest.read_bytes()).hexdigest(), output=root / "result", obj=obj,
        selectors=selectors, compiler=compiler, cold=cold, pipeline_manifest=pipeline_manifest)


def _recorded_result(raw, fixture):
    _, canonical = source._profile(raw); core = _primitive()
    return {"schema": source.RESULT_SCHEMA, "status": "NATIVE_SCALAR_RECORD_LOWERED",
        "input_bytes": len(raw), "input_sha256": sha256(raw).hexdigest(),
        "structured_sha256": sha256(canonical).hexdigest(), "primitive_core": core.decode(),
        "primitive_sha256": sha256(core).hexdigest(), "operator_sha256": fixture.pin,
        "source_manifest_sha256": source._map_sha(fixture.sources),
        "loaded_source_sha256": {name: value for name, value in fixture.sources.items()
                                 if name.startswith("hepta/") or name == source.CHILD},
        "native_transport_calls": {name: 1 for name in ("constructor", "types", "functions", "outer")},
        "hosted_lowering_calls": 0, "primitive_admission_rechecked": True,
        "generated_object_executed": False, "machine_refinement_proved": False}


class ScalarRecordPipelineSourceTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        environment = {key: value for key, value in os.environ.items()
                       if not (key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST"))}
        self.stack.enter_context(patch.dict(os.environ, environment, clear=True))
        self.native_child = self.stack.enter_context(patch.object(source, "run_bounded",
            side_effect=AssertionError("unconfigured native child is forbidden in Source controls")))
        self.native_pipeline = self.stack.enter_context(patch.object(custody, "_run",
            side_effect=AssertionError("unconfigured native pipeline is forbidden in Source controls")))
        source.primitive._pipeline(ROOT)

    def fixture(self):
        directory = self.stack.enter_context(tempfile.TemporaryDirectory(prefix="hia-record-source-"))
        return _fixture(directory)

    def invoke(self, fixture, document=None, **changes):
        kwargs = {"source_root": ROOT, "manifest": fixture.manifest, "manifest_sha256": fixture.pin}
        kwargs.update(changes)
        return api.build_scalar_record_pipeline_object(_program() if document is None else document, fixture.output, **kwargs)

    def recording_child(self, fixture):
        calls = []
        def run(command, **kwargs):
            raw = kwargs["input_text"].encode(); calls.append((command, kwargs))
            body = (json.dumps(_recorded_result(raw, fixture), sort_keys=True, separators=(",", ":")) + "\n").encode()
            return clang_capture.CaptureResult(0, body.decode(), "", body, b"")
        self.native_child.side_effect = run
        return calls

    def test_original_record_profile_and_legacy_boundary_are_explicit(self):
        original = (json.dumps(_program(), indent=2) + "\n").encode()
        self.assertEqual(source._input(original), original)
        self.assertEqual(source._profile(original)[0], _program())
        with self.assertRaises(custody.SelfhostBuildRejected):
            source._input(verify_program(_primitive()))
        with self.assertRaises(custody.SelfhostBuildRejected) as old:
            primitive._frame_core(_program(), ROOT, time.monotonic() + 20)
        self.assertEqual(old.exception.code, "E_HIA_SELFHOST_PROFILE")
        invalid = []
        for typ in ("buffer", "Pair", {"name": "Pair", "args": []}, "unit"):
            value = _program(); value["types"][0]["fields"][0]["type"] = typ; invalid.append(value)
        value = _program(); value["types"][0]["params"] = ["T"]; invalid.append(value)
        value = _program(); value["functions"][0]["effects"] = ["alloc"]; invalid.append(value)
        value = _program(); value["functions"][0]["returns"] = ["unit"]; invalid.append(value)
        value = _program(); value["functions"][0]["blocks"] *= 2; invalid.append(value)
        value = _program(); value["functions"][0]["blocks"][0]["ops"][0]["op"] = "call"; invalid.append(value)
        value = _program(); value["schema"] = SCHEMA_V8; invalid.append(value)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(custody.SelfhostBuildRejected):
                source._input(value)
        # This semantic error is inside the selected shape. The shape gate
        # does not impersonate the native field/type checker.
        wrong_field = _program(); wrong_field["functions"][0]["blocks"][0]["ops"][1]["attrs"]["field"] = "missing"
        self.assertEqual(source._profile(source._input(wrong_field))[0], wrong_field)
        self.native_child.assert_not_called(); self.native_pipeline.assert_not_called()

    def test_public_deadline_precedes_import_and_defaults_are_unchanged(self):
        now = [100.0]; original_import = builtins.__import__; observed = []
        def delayed(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_scalar_record_pipeline_source" and level == 1:
                observed.append(name); now[0] = 106.0
            return original_import(name, globals, locals, fromlist, level)
        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=delayed), \
                patch.object(source, "_build_scalar_record_pipeline_object", return_value="controlled") as call:
            self.assertEqual(api.build_scalar_record_pipeline_object(_program(), "/not-created",
                source_root=ROOT, manifest="/not-read", manifest_sha256="a" * 64), "controlled")
        self.assertEqual(observed, ["hia_scalar_record_pipeline_source"])
        self.assertEqual(call.call_args.kwargs["deadline"], 120.0)
        now[0] = 100.0
        def late(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "hia_scalar_record_pipeline_source" and level == 1:
                now[0] = 120.0
            return original_import(name, globals, locals, fromlist, level)
        with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(builtins, "__import__", side_effect=late), \
                patch.object(source, "_bundle", side_effect=AssertionError("late preparation")) as prepare:
            with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                api.build_scalar_record_pipeline_object(_program(), "/not-created", source_root=ROOT,
                    manifest="/not-read", manifest_sha256="a" * 64)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_TIMEOUT"); prepare.assert_not_called()
        for timeout in (False, 0, -1, 20.01, float("inf"), float("nan"), "20"):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                api.build_scalar_record_pipeline_object(_program(), "/not-created", source_root=ROOT,
                    manifest="/not-read", manifest_sha256="a" * 64, timeout_seconds=timeout)
        with patch.object(clang_capture.subprocess, "Popen", side_effect=AssertionError("no launch")) as spawn:
            for deadline, code in ((float("nan"), "E_CAPTURE_BUDGET"),
                                   (time.monotonic() - 1, "E_CAPTURE_TIMEOUT")):
                with self.subTest(deadline=deadline), self.assertRaises(clang_capture.CaptureRejected) as caught:
                    clang_capture.run_bounded(["never-execute"], _deadline=deadline)
                self.assertEqual(caught.exception.code, code)
            spawn.assert_not_called()
        self.assertEqual(api.BUILD_BACKENDS, ("native", "selfhost", "aarch64-direct",
            "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
            "ios-arm64-scalar-object-hosted", "complete-pipeline-source-object",
            "ios-simulator-arm64-scalar-object-hosted"))
        profiles = api.build_profiles()
        self.assertEqual([name for name, row in profiles.items() if row["default_selected"]],
                         ["native"])
        self.assertNotIn(source.PROFILE, api.BUILD_BACKENDS)
        with self.assertRaises(ValueError):
            api._validate_build_selection(backend=source.PROFILE)
        self.native_child.assert_not_called(); self.native_pipeline.assert_not_called()

    def test_operator_pin_and_complete_graph_fail_before_native(self):
        fixture = self.fixture()
        bundle = source._bundle(fixture.manifest, fixture.pin, time.monotonic() + 20)
        self.assertEqual(set(bundle.value["selectors"]), set(source.ROLES))
        self.assertEqual(sum(row["kind"] == "image" for row in bundle.value["files"]), 11)
        for pin in (None, "f" * 64, "F" * 64):
            with self.subTest(pin=pin), self.assertRaises(custody.SelfhostBuildRejected):
                self.invoke(fixture, manifest_sha256=pin)
        helper = next(row for row in bundle.value["files"] if row["kind"] == "image" and "/helpers/" in row["path"])
        path = Path(helper["path"]); original = path.read_bytes()
        path.write_bytes(original + b"changed")
        with self.assertRaises(custody.SelfhostBuildRejected):
            self.invoke(fixture)
        path.write_bytes(original)
        original_manifest = fixture.manifest.read_bytes()
        for change in ("missing-owner", "extra-file", "foreign-source"):
            value = json.loads(original_manifest)
            if change == "missing-owner":
                value["selectors"].pop("helpers")
            elif change == "extra-file":
                extra = _write(fixture.root / "unselected.raw", b"unused")
                value["files"].append({"path": str(extra), "kind": "image", "bytes": 6,
                                       "sha256": sha256(b"unused").hexdigest()})
            else:
                value["source_manifest"]["hepta/hia_scalar_record_pipeline_source.py"] = "0" * 64
            _write_json(fixture.manifest, value)
            with self.subTest(change=change), self.assertRaises((ValueError, custody.SelfhostBuildRejected)):
                self.invoke(fixture, manifest_sha256=sha256(fixture.manifest.read_bytes()).hexdigest())
        fixture.manifest.write_bytes(original_manifest)
        self.assertFalse(fixture.output.exists())
        self.native_child.assert_not_called(); self.native_pipeline.assert_not_called()

    def test_original_structured_input_and_complete_captures_join_publication(self):
        fixture = self.fixture(); child_calls = self.recording_child(fixture); pipeline_calls = []
        def compile_data(descriptor, wire, timeout, folder, *, deadline):
            pipeline_calls.append((wire, timeout, deadline))
            return fixture.obj, _capture(wire, fixture.obj)
        self.native_pipeline.side_effect = compile_data
        raw = (json.dumps(_program(), indent=2) + "\n").encode()
        image = self.invoke(fixture, raw)
        self.assertEqual(image.read_bytes(), fixture.obj)
        receipt = json.loads((fixture.output / "workspace.receipt.json").read_bytes())
        context = receipt["source_export"]["context"]; lowering = context["lowering"]
        self.assertEqual(lowering["original_structured_utf8"].encode(), raw)
        self.assertEqual(lowering["result"], _recorded_result(raw, fixture))
        self.assertEqual(lowering["operator_sha256"], fixture.pin)
        self.assertEqual(len(child_calls), 1); self.assertEqual(len(pipeline_calls), 1)
        command, request = child_calls[0]
        self.assertEqual(request["input_text"].encode(), raw)
        self.assertEqual(command[1:4], ["-I", "-S", "-B"])
        self.assertEqual(Path(command[4]), ROOT / source.CHILD)
        self.assertEqual(float(command[-1]), request["_deadline"])
        self.assertEqual(request["_deadline"], pipeline_calls[0][2])
        self.assertEqual(request["_deadline"], lowering["deadline"])
        self.assertGreater(request["timeout"], 0); self.assertLessEqual(request["timeout"], 20)
        self.assertFalse(any(k.startswith("HEPTA_HIA_") for k in request["env"]))
        if "HOME" in os.environ:
            self.assertEqual(request["env"]["HOME"], os.environ["HOME"])
        self.assertEqual(json.loads(base64.b64decode(lowering["capture"]["stdout_base64"])), lowering["result"])
        self.assertEqual(base64.b64decode(lowering["capture"]["stderr_base64"]), b"")
        self.assertEqual(lowering["capture"]["stdin_sha256"], sha256(raw).hexdigest())
        self.assertTrue(lowering["capture"]["capture_returned_successfully"])
        self.assertEqual(receipt["capture"], _capture(pipeline_calls[0][0], fixture.obj))
        self.assertEqual(receipt["binary_inventory"], {"defined": ["main"], "undefined": []})
        self.assertFalse(receipt["source_export"]["generated_object_executed"])
        self.assertFalse(lowering["result"]["machine_refinement_proved"])
        with self.assertRaises(custody.SelfhostBuildRejected):
            source._admit_context(source.bounded_json_wire(context, source.MAX_CONTEXT),
                pipeline_calls[0][0], fixture.sources, lowering["deadline"] + 0.25)

    def test_result_replay_and_object_inventory_refuse_before_publication(self):
        fixture = self.fixture(); raw = source._input(_program())
        bundle = source._bundle(fixture.manifest, fixture.pin, time.monotonic() + 20)
        good = _recorded_result(raw, fixture)
        for key, wrong in (("input_sha256", "0" * 64), ("operator_sha256", "0" * 64),
                           ("source_manifest_sha256", "0" * 64), ("hosted_lowering_calls", 1),
                           ("generated_object_executed", True), ("primitive_sha256", "0" * 64)):
            value = deepcopy(good); value[key] = wrong
            with self.subTest(key=key), self.assertRaises(custody.SelfhostBuildRejected):
                source._admit_result(value, raw, bundle)
        value = deepcopy(good); value["native_transport_calls"]["constructor"] = 0
        with self.assertRaises(custody.SelfhostBuildRejected):
            source._admit_result(value, raw, bundle)
        value = deepcopy(good); value["loaded_source_sha256"].pop(source.CHILD)
        with self.assertRaises(custody.SelfhostBuildRejected):
            source._admit_result(value, raw, bundle)
        value = deepcopy(good); changed = json.loads(value["primitive_core"])
        changed["module"] = "another_module"; changed_raw = verify_program(changed).canonical_bytes
        value["primitive_core"] = changed_raw.decode(); value["primitive_sha256"] = sha256(changed_raw).hexdigest()
        with self.assertRaises(custody.SelfhostBuildRejected):
            source._admit_result(value, raw, bundle)
        self.recording_child(fixture)
        bad_object = _object(export="other")
        self.native_pipeline.side_effect = lambda _fd, wire, *_args, **_kwargs: (bad_object, _capture(wire, bad_object))
        with self.assertRaises(custody.SelfhostBuildRejected) as caught:
            self.invoke(fixture)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_OBJECT")
        self.assertEqual(caught.exception.pipeline_capture["stdout_sha256"], sha256(bad_object).hexdigest())
        self.assertTrue(caught.exception.record_lowering_capture["capture_returned_successfully"])
        self.assertFalse(fixture.output.exists())

    def test_native_failure_retains_first_cause_and_partial_originals(self):
        fixture = self.fixture(); observations = []
        actual_tool_identity = source._tool_identity
        def tool(path):
            if observations:
                raise OSError("secondary tool observation failure")
            return actual_tool_identity(path)
        primary = clang_capture.CaptureRejected("E_CAPTURE_TIMEOUT", "controlled timeout")
        def failure(command, **kwargs):
            observations.append(command)
            primary.capture = clang_capture.CaptureFailure(tuple(command), -9, b"partial", b"diagnostic", 1000, 10)
            primary.capture_error = "controlled stream read error"
            raise primary
        self.native_child.side_effect = failure
        with patch.object(source, "_tool_identity", side_effect=tool), self.assertRaises(clang_capture.CaptureRejected) as caught:
            self.invoke(fixture)
        self.assertIs(caught.exception, primary)
        capture = primary.record_lowering_capture
        self.assertEqual(capture["returncode"], -9)
        self.assertEqual(capture["stdout_snapshot_bytes"], 1000)
        self.assertEqual(base64.b64decode(capture["stdout_base64"]), b"partial")
        self.assertFalse(capture["stdout_snapshot_complete"])
        self.assertTrue(capture["stderr_snapshot_complete"])
        self.assertEqual(capture["failure_code"], "E_CAPTURE_TIMEOUT")
        self.assertEqual(capture["capture_error"], "controlled stream read error")
        self.assertTrue(any("secondary tool observation failure" in item for item in primary.__notes__))
        self.assertEqual(source._profile(primary.record_lowering_input)[0], _program())
        self.native_pipeline.assert_not_called(); self.assertFalse(fixture.output.exists())

    def test_component_change_is_rejected_before_two_file_publication(self):
        fixture = self.fixture(); self.recording_child(fixture)
        component = fixture.root / "helpers" / "image.raw"
        def compile_data(_fd, wire, _timeout, _folder, *, deadline):
            component.write_bytes(component.read_bytes() + b"changed after native transport")
            return fixture.obj, _capture(wire, fixture.obj)
        self.native_pipeline.side_effect = compile_data
        with self.assertRaises(custody.SelfhostBuildRejected) as caught:
            self.invoke(fixture)
        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_STALE")
        self.assertEqual(caught.exception.pipeline_capture["stdout_sha256"], sha256(fixture.obj).hexdigest())
        self.assertTrue(caught.exception.record_lowering_capture["capture_returned_successfully"])
        self.assertFalse(fixture.output.exists())
        self.assertFalse((fixture.output / "workspace.receipt.json").exists())


class ScalarRecordPipelineNativeTests(unittest.TestCase):
    """Real same-cold owner images and object build; no generated-object run."""

    def test_actual_original_record_lowering_object_and_native_field_refusal(self):
        cold_name = os.environ.get("HEPTA_HIA_SCALAR_RECORD_PIPELINE_COLD_REPORT")
        evidence_name = os.environ.get("HEPTA_HIA_SCALAR_RECORD_PIPELINE_EVIDENCE")
        self.assertTrue(cold_name, "matching-source cold qualification is mandatory; no skip")
        self.assertTrue(evidence_name, "a new native record evidence directory is mandatory")
        evidence = Path(evidence_name).absolute()
        self.assertEqual(evidence.parent.resolve(strict=True), evidence.parent)
        self.assertFalse(evidence.exists()); evidence.mkdir(mode=0o700)
        result = {"schema": "hepta.hia.scalar-record-source-native-integration.v1", "status": "STARTED",
            "generated_object_executed": False, "machine_refinement_proved": False,
            "whole_Core_or_nominal_language_qualified": False, "Agent_MCP_integrated": False,
            "installed_worker_qualified": False, "hosted_transport_and_primitive_admission_remain": True}
        result_path = evidence / "native-result.json"
        def save_result():
            _write_json(result_path, result)
        def preserve_capture(prefix, capture):
            _write_json(evidence / (prefix + ".capture.json"), capture)
            for stream in ("stdout", "stderr"):
                value = capture.get(stream + "_base64")
                if value is not None:
                    _write(evidence / (prefix + "." + stream), base64.b64decode(value, validate=True))
        save_result()  # present even when the cold path or an original builder fails
        try:
            from tests.hia_composite_function_fixture import configuration, composite_function_fixture
            from hepta.hia_program import execute_program
            cold = Path(cold_name).resolve(strict=True)
            self.assertEqual(configuration(), ("MATCHING_SOURCE_COLD_BUILD", (str(cold),)))
            self.assertEqual(Path(os.environ["HEPTA_HIA_COMPOSITE_FIXTURE_EVIDENCE"]).absolute(),
                             evidence / "native-owner-builds")
            before_sources = builder.current_sources()
            cold_raw = cold.read_bytes(); cold_report = json.loads(cold_raw)
            nested_path = Path(cold_report["nested_report"])
            nested_raw = nested_path.read_bytes(); nested = json.loads(nested_raw)
            compiler = Path(nested["generations"][-1]["produced_image"])
            compiler_raw = compiler.read_bytes()
            _write(evidence / "cold-report.json", cold_raw)
            _write(evidence / "nested-report.json", nested_raw)
            _write(evidence / "compiler.raw", compiler_raw)
            result.update(source_manifest=before_sources,
                cold_report_sha256=sha256(cold_raw).hexdigest(),
                nested_report_sha256=sha256(nested_raw).hexdigest(),
                compiler_sha256=sha256(compiler_raw).hexdigest())
            save_result()
            # The existing fixture builds all eleven actual HIA images from
            # this exact compiler/cold source. It preserves partial failures.
            owners = composite_function_fixture()
            self.assertEqual(owners.scope, "MATCHING_SOURCE_COLD_BUILD")
            owners.check_custody()
            executable = builder.build(evidence / "primitive-pipeline", compiler, cold)
            pipeline_manifest = executable.parent / "build.json"
            manifest = package(evidence / "operator.json", compiler=compiler, cold_report=cold,
                pipeline=pipeline_manifest, selectors={"types": owners.type_manifest,
                    "helpers": owners.helper_manifest, "functions": owners.manifest,
                    "constructor": owners.constructor_manifest, "outer": owners.outer_manifest})
            manifest_raw = manifest.read_bytes(); pin = sha256(manifest_raw).hexdigest()
            graph = source._bundle(manifest, pin, time.monotonic() + 20)
            self.assertEqual(graph.value["source_manifest"], before_sources)
            # Full exact operator dependencies, including all image bytes,
            # survive fixture-temporary cleanup as ordinary evidence files.
            copied = []
            for number, item in enumerate(graph.snapshots):
                name = "operator-inputs/" + str(number).zfill(2) + ".bin"
                _write(evidence / name, item.raw)
                copied.append({"evidence_path": name, "original_path": str(item.path),
                    "bytes": len(item.raw), "sha256": sha256(item.raw).hexdigest()})
            _write_json(evidence / "operator-inputs.json", copied)
            raw = (json.dumps(_program(), indent=2) + "\n").encode()
            _write(evidence / "original-structured.json", raw)
            _write(evidence / "canonical-structured.json", source._profile(raw)[1])
            started = time.monotonic()
            image = api.build_scalar_record_pipeline_object(raw, evidence / "public-output",
                source_root=ROOT, manifest=manifest, manifest_sha256=pin)
            elapsed = time.monotonic() - started
            object_raw = image.read_bytes(); receipt_raw = (image.parent / "workspace.receipt.json").read_bytes()
            receipt = json.loads(receipt_raw); context = receipt["source_export"]["context"]
            lowering = context["lowering"]; lowered = lowering["result"]
            preserve_capture("positive-lowering", lowering["capture"])
            _write_json(evidence / "positive-lowering.result.json", lowered)
            _write_json(evidence / "positive-pipeline.capture.json", receipt["capture"])
            _write(evidence / "positive-pipeline.stdout", object_raw)
            self.assertEqual(receipt["capture"]["stderr_bytes"], 0)
            _write(evidence / "positive-pipeline.stderr", b"")  # actual capture explicitly confirmed zero bytes
            self.assertNotIn("source_control_observation", receipt["capture"])
            primitive_raw = lowered["primitive_core"].encode()
            _write(evidence / "native-lowered-primitive.json", primitive_raw)
            self.assertEqual(lowering["original_structured_utf8"].encode(), raw)
            self.assertEqual(lowering["operator_sha256"], pin)
            self.assertEqual(source._admit_result(lowered, raw, graph), primitive_raw)
            self.assertTrue(all(type(n) is int and n > 0 for n in lowered["native_transport_calls"].values()))
            self.assertEqual(lowered["hosted_lowering_calls"], 0)
            self.assertEqual(receipt["binary_inventory"], {"defined": ["main"], "undefined": []})
            self.assertEqual(receipt["output_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual(receipt["capture"]["stdout_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual(receipt["capture"]["returncode"], 0)
            self.assertTrue(all(receipt["capture"][key] is True for key in
                ("stdout_complete", "stderr_complete", "leader_reaped")))
            # Independent arithmetic oracle over the returned primitive Core;
            # this VM observation is separate from native object generation.
            oracle = []
            for a, b in ((0, 0), (1, 2), (0xffffffff, 1), (0xffffffff, 0xffffffff),
                         (0x80000000, 0x80000000), (0x40000000, 1), (17, 99), (123456789, 987654321)):
                report = execute_program(primitive_raw, "main", [a, b])
                expected = (a + b) & 0xffffffff
                self.assertEqual(report["result"], expected)
                oracle.append({"arguments": [a, b], "expected": expected, "actual_VM_report": report})
            _write_json(evidence / "primitive-vm-oracle.json", oracle)
            # A real semantic negative retains the original structured form.
            # It passes the shape gate and must fail in the native record owner.
            negative = _program()
            negative["functions"][0]["blocks"][0]["ops"][1]["attrs"]["field"] = "missing"
            negative_raw = source._input(negative)
            _write(evidence / "negative-original-structured.json", negative_raw)
            with self.assertRaises(custody.SelfhostBuildRejected) as refused:
                api.build_scalar_record_pipeline_object(negative_raw, evidence / "refused-output",
                    source_root=ROOT, manifest=manifest, manifest_sha256=pin)
            error = refused.exception; self.assertEqual(error.code, "E_HIA_SCALAR_RECORD_NATIVE")
            capture = error.record_lowering_capture
            preserve_capture("negative-lowering", capture)
            failure = json.loads(base64.b64decode(capture["stdout_base64"]))
            self.assertEqual(capture["returncode"], 2)
            self.assertTrue(capture["stdout_snapshot_complete"] and capture["stderr_snapshot_complete"])
            self.assertEqual(failure["error_code"], "E_HIA_TYPE")
            self.assertIn("unknown nominal field", failure["error"])
            self.assertEqual(failure["hosted_lowering_calls"], 0)
            self.assertGreater(failure["native_transport_calls"]["functions"], 0)
            self.assertEqual(failure["input_sha256"], sha256(negative_raw).hexdigest())
            self.assertFalse(failure["primitive_output_accepted"])
            self.assertFalse((evidence / "refused-output").exists())
            self.assertFalse(hasattr(error, "pipeline_capture"))
            owners.check_custody()
            self.assertEqual(manifest.read_bytes(), manifest_raw)
            self.assertEqual(source._bundle(manifest, pin, time.monotonic() + 20), graph)
            self.assertEqual(cold.read_bytes(), cold_raw); self.assertEqual(nested_path.read_bytes(), nested_raw)
            self.assertEqual(compiler.read_bytes(), compiler_raw)
            self.assertEqual(builder.current_sources(), before_sources)
            result.update(status="ACTUAL_NATIVE_RECORD_OBJECT_AND_FIELD_REFUSAL_PASS",
                operator_sha256=pin, public_call_wall_seconds=elapsed,
                object_sha256=sha256(object_raw).hexdigest(), receipt_sha256=sha256(receipt_raw).hexdigest(),
                native_transport_calls=lowered["native_transport_calls"], hosted_lowering_calls=0,
                primitive_vm_cases=len(oracle), negative_native_error=failure,
                public_call_deadline_seconds=20, negative_call_is_separate_same_budget=True)
            save_result()
        except BaseException as error:
            result.update(status="FAILURE", error_type=type(error).__name__, error=str(error))
            try:
                capture = getattr(error, "record_lowering_capture", None)
                if capture is not None:
                    preserve_capture("failure-lowering", capture)
                original = getattr(error, "record_lowering_input", None)
                if type(original) is bytes:
                    _write(evidence / "failure-original-structured.json", original)
                capture = getattr(error, "pipeline_capture", None)
                if capture is not None:
                    _write_json(evidence / "failure-pipeline.capture.json", capture)
                save_result()
            except BaseException as preserve_error:
                error.add_note("native record evidence preservation failed: " + str(preserve_error))
            raise


if __name__ == "__main__":
    unittest.main()
