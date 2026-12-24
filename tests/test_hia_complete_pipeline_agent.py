"""Actual source-export Agent controls with only the process edge observed.

Current sources, cold/manifest byte joins, Core admission, store/replay,
public API, object parsing and publication remain real. The ELF and cold
records below are labelled Source data; no compiler or generated object runs.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from contextvars import copy_context
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_complete_pipeline_agent as bridge
from hepta import hia_complete_pipeline_producer as producer
from hepta import hia_complete_pipeline_source as public_source
from hepta import hia_core_api as api
from hepta import hia_program_selfhost as custody
from hepta import artifact_publication as publication
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_typed_workspace_producer import PROFILE as TYPED_PROFILE
from hepta.hia_agent_store import AgentRejected, wire, decode_data, digest
from hepta.hia_program import verify_program
from hepta.hia_core_module_graph_native import CoreModuleRejected
from tests import test_hia_complete_pipeline_source as public_controls
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes
from tools import build_hia_core_workspace_pipeline as builder

OPERATOR_FIELDS = (
    "complete_pipeline_source_profile", "complete_pipeline_source_root",
    "complete_pipeline_source_manifest", "complete_pipeline_source_manifest_sha256",
    "complete_pipeline_source_cold_report", "complete_pipeline_source_cold_report_sha256",
)
INPUT_SCHEMAS_SHA256 = "e884d4386a44616cf52dec97f249dadee252200f43c6d73dfce486d357eb2c70"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def _write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o600)


class CompletePipelineAgentSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with no_target_processes():
            cls.object_raw = public_controls._object()
            cls.public_profiles = api.build_profiles()
            public_source._pipeline(ROOT)
            cls.sources = builder.current_sources()
        # Positive controls require the real newly generated source authority.
        # Never mock current_sources or substitute an older SUPPORT snapshot.
        for name in producer.REQUIRED_SOURCES:
            if cls.sources.get(name) != sha256((ROOT / name).read_bytes()).hexdigest():
                raise AssertionError("actual official source authority required: " + name)

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(no_target_processes())
        self.process_guard = self.stack.enter_context(patch.object(
            custody, "_run", side_effect=AssertionError("unconfigured native process edge")))
        public_source._unselected()

    def tearDown(self):
        self.assertIsNone(producer.selected_complete_pipeline_producer())

    def fixture(self, directory):
        code = bytearray(64)
        code[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<HH", code, 16, 2, 62)
        code = bytes(code)
        images = {name: sha256(("controlled Source image: " + name).encode()).hexdigest()
                  for name in ("workspace", "admission", "frontend", "packer", "compiler")}
        cold = {
            "schema": "hepta.hia.selfhost-cold-replay.v1", "status": "COLD_SELFHOST_REPLAY_PASS",
            "returncode": 0, "profile": builder.PROFILE, "source_manifest": self.sources,
            "checks": {name: True for name in producer.COLD_CHECKS},
            "generation_sha256": [images["compiler"]] * 3,
            "source_control_observation": True,
        }
        cold_raw = _canonical(cold)
        manifest = {
            "schema": builder.SCHEMA, "status": "NATIVE_WORKSPACE_PIPELINE_BUILT",
            "profile": builder.PROFILE, "source_manifest": self.sources,
            "source_sha256": {name: self.sources[name] for name in builder.SOURCES},
            "executable_path": "hia-workspace-compile", "executable_sha256": sha256(code).hexdigest(),
            "mandatory_complete_primitive_Core_admission": True,
            "cold_report_sha256": sha256(cold_raw).hexdigest(),
            "bundle_profile_bytes": builder.BUNDLE_LIMIT, "image_sha256": images,
            "source_control_observation": True,
        }
        manifest_raw = _canonical(manifest)
        _write(directory / "cold.json", cold_raw)
        _write(directory / "build.json", manifest_raw)
        _write(directory / "hia-workspace-compile", code)
        kwargs = {
            "source_root": str(ROOT), "manifest": str(directory / "build.json"),
            "manifest_sha256": sha256(manifest_raw).hexdigest(),
            "cold_report": str(directory / "cold.json"),
            "cold_report_sha256": sha256(cold_raw).hexdigest(),
        }
        return SimpleNamespace(directory=directory, kwargs=kwargs, code=code, manifest=manifest,
                               manifest_raw=manifest_raw, cold=cold, cold_raw=cold_raw)

    @contextmanager
    def selected_service(self):
        with tempfile.TemporaryDirectory(prefix="complete-agent-source-") as temporary:
            fixture = self.fixture(Path(temporary))
            with producer.complete_pipeline_producer_scope(producer.PROFILE, **fixture.kwargs) as selected:
                service = HIAAgentService(fixture.directory / "state", artifact_roots=(fixture.directory,))
                try:
                    yield service, selected, fixture
                finally:
                    service.close()

    def call(self, service, name, args, status="completed"):
        response = service.call(name, deepcopy(args))
        self.assertEqual(response["status"], status, response)
        return response

    def context_request(self, service, key="pipeline-context", entry="main", *, total_wall_ms=60000):
        example, _ = service.store.get_json(service.resources["examples"])
        return {
            "catalog_sha256": service.catalog_sha256, "request_key": key,
            "compiler_profile": service.profiles["compiler"], "target_profile": service.profiles["target"],
            "baseline_program": None,
            "workload": service.store.put(wire({
                "schema": "hepta.hia.agent.compile-only-workload.v1", "entry": entry}), "input"),
            "objective": service.store.put(wire(example["objective"]), "input"),
            "budget": {"max_candidates": 16, "max_model_tokens": 0,
                "max_total_wall_ms": total_wall_ms, "max_native_wall_ms": 10000,
                "max_memory_bytes": str(256 << 20),
                "cost_policy": service.store.put(wire(example["cost_policy"]), "input")},
        }

    def requests(self, service, *, key="pipeline", document=None, total_wall_ms=60000):
        context = self.call(service, "hia_context", self.context_request(
            service, key + "-context", total_wall_ms=total_wall_ms))["result"]["context"]
        raw = _canonical(public_controls._program() if document is None else document)
        candidate_args = {
            "catalog_sha256": service.catalog_sha256, "request_key": key + "-candidate", "context": context,
            "change": {"kind": "import", "format": "core-json", "source": service.store.put(raw, "input")}}
        candidate_response = self.call(service, "hia_candidate", candidate_args)
        candidate = candidate_response["result"]["candidate"]
        verify_args = {
            "catalog_sha256": service.catalog_sha256, "request_key": key + "-verify",
            "context": context, "candidate": candidate, "base_program": None,
            "validation_profile": service.profiles["validation"],
            "subject": {"kind": "core"}, "claims": ["core_admission"]}
        verify_response = self.call(service, "hia_verify", verify_args)
        emit_args = {
            "catalog_sha256": service.catalog_sha256, "request_key": key + "-emit",
            "context": context, "candidate": candidate, "backend_profile": service.profiles["backend"],
            "output_kind": "object", "codegen": {
                "kind": "canonical", "lowering_profile": service.profiles["lowering"]},
            "verification_receipts": [verify_response["result"]["verification_receipt"]]}
        return SimpleNamespace(context=context, raw=raw, candidate=candidate,
            candidate_args=candidate_args, candidate_response=candidate_response,
            verify_args=verify_args, verify_response=verify_response, emit_args=emit_args)

    def observed_process(self, fixture, calls):
        def observed(fd, raw, timeout, cwd, *, deadline):
            self.assertEqual(os.pread(fd, len(fixture.code) + 1, 0), fixture.code)
            self.assertTrue(0 < timeout <= 20)
            self.assertGreater(deadline, time.monotonic())
            self.assertTrue(Path(cwd).is_dir())
            calls.append({"wire": bytes(raw), "timeout": timeout, "deadline": deadline})
            return self.object_raw, public_controls._capture(raw, self.object_raw)
        return observed

    def test_public_profiles_and_twelve_caller_schemas_are_preserved(self):
        self.assertEqual(set(self.public_profiles), {
            "native", "selfhost", "aarch64-direct",
            "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
            "macos-arm64-scalar-module-object-hosted", "android-arm64-scalar-module-object-hosted",
            api.COMPLETE_PIPELINE_BACKEND})
        self.assertEqual(api.build_profiles(), self.public_profiles)
        source_profile = self.public_profiles[api.COMPLETE_PIPELINE_BACKEND]
        self.assertTrue(source_profile["source_export_only"])
        self.assertFalse(source_profile["mcp_producer_available"])
        with tempfile.TemporaryDirectory(prefix="complete-agent-default-") as temporary:
            service = HIAAgentService(Path(temporary) / "state")
            try:
                self.assertIsNone(service.complete_pipeline_source)
                self.assertEqual(bridge.selection_fields(service), {})
                self.assertEqual(len(service.tools), 12)
                schemas = {name: item["inputSchema"] for name, item in service.tools.items()}
                from hepta.hia_language_registry import assembly_input_formats
                # Check the complete current enum, then project only the reviewed
                # assembly-v2 and module-workspace spellings back out. The
                # historical hash continues to bind all twelve original schemas.
                assembly_formats = assembly_input_formats()
                self.assertEqual(assembly_formats, ["hia-asm.v1", "hia-asm.v2"])
                formats = schemas["hia_candidate"]["properties"]["change"]["oneOf"][0]["properties"]["format"]
                self.assertEqual(formats, {"type": "string", "enum": [
                    *assembly_formats, "core-json", "core-workspace-json.v1", "module-workspace-json.v1"]})
                historical = deepcopy(schemas)
                # The keyed discovery extension adds only this optional input.
                # Check it completely before applying the original historical hash.
                describe = historical["hia_describe"]
                self.assertNotIn("observation_key", describe.get("required", ()))
                self.assertEqual(describe["properties"].pop("observation_key"), {
                    "type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$",
                    "description": "One explicit read-only observation. ASCII identifier, "
                                   "1-192 characters; no whitespace. Reuse only for an identical retry.",
                })
                historical["hia_candidate"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"].remove(
                    "hia-asm.v2")
                historical["hia_candidate"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"].remove(
                    "module-workspace-json.v1")
                # The separate selected x64 scalar module plan adds exactly
                # another spelling of the closed explicit-plan input shape.
                # Compare the entire branch before projecting just this addition.
                codegen = historical["hia_emit"]["properties"]["codegen"]["oneOf"]
                self.assertEqual(len(codegen), 4)
                expected = deepcopy(codegen[2])
                self.assertEqual(expected["properties"]["kind"], {"const": "explicit_scalar_leaf"})
                expected["properties"]["kind"] = {"const": "explicit_x64_scalar_leaf_module_plan"}
                self.assertEqual(codegen.pop(), expected)
                self.assertEqual(sha256(_canonical(historical)).hexdigest(), INPUT_SCHEMAS_SHA256)
                with self.assertRaises(AgentRejected):
                    bridge.check_current(service)
            finally:
                service.close()
        self.process_guard.assert_not_called()

    def test_actual_core_refusals_keep_details_without_entering_the_pipeline_process(self):
        from tests.test_hia_rejection_diagnostics import actual_core_refusal, core_refusal_documents
        for name, document in core_refusal_documents():
            with self.subTest(context=name), self.selected_service() as (service, selected, fixture):
                expected = actual_core_refusal(document)
                context = self.call(service, "hia_context", self.context_request(
                    service, "core-details-" + name, entry="calculate"))["result"]["context"]
                raw = _canonical(document)
                source = service.store.put(raw, "input")
                request = {"catalog_sha256": service.catalog_sha256,
                    "request_key": "core-details-import-" + name, "context": context,
                    "change": {"kind": "import", "format": "core-json", "source": source}}
                response = self.call(service, "hia_candidate", request, status="rejected")
                contract.validate(response, service.tools["hia_candidate"]["outputSchema"])
                self.assertEqual(response["error"]["code"], expected.code)
                self.assertEqual(response["error"]["message"], str(expected))
                self.assertEqual(response["error"]["phase"], "admission")
                reference = response["error"]["details_artifact"]
                details, _ = service.store.get_json(reference)
                readback = self.call(service, "hia_read", {
                    "catalog_sha256": service.catalog_sha256, "artifact": reference,
                    "max_bytes": 65536})
                self.assertEqual(json.loads(readback["result"]["content"]), details)
                self.assertEqual(details["schema"], "hepta.hia.core-diagnostic.v1")
                self.assertEqual(details["source_artifact"], source)
                self.assertEqual(details["diagnostic"]["core_location"], expected.location)
                self.assertEqual(details["diagnostic"]["core_related_values"], list(expected.related_values))
                # These canonical, single-line fixtures retain their exact
                # original JSON tokens, including the earlier declarations
                # related to duplicate names and outstanding loans.
                expected_tokens = {
                    "function": [
                        ("function", "/functions/1", "/functions/1/name",
                         366, b'"calculate"', {}),
                        ("function", "/functions/0", "/functions/0/name",
                         157, b'"calculate"', {}),
                    ],
                    "value": [
                        ("value_definition", "/functions/0/blocks/0/ops/0/out/0",
                         "/functions/0/blocks/0/ops/0/out/0/name", 105, b'"x"',
                         {"block": "entry", "value": "x"}),
                        ("value_definition", "/functions/0/params/0",
                         "/functions/0/params/0/name", 264, b'"x"', {"value": "x"}),
                        ("value_definition", "/functions/0/blocks/0/params/0",
                         "/functions/0/blocks/0/params/0/name", 143, b'"x"',
                         {"block": "entry", "value": "x"}),
                    ],
                    "loan": [
                        ("instruction", "/functions/0/blocks/0/ops/2",
                         "/functions/0/blocks/0/ops/2", 223,
                         b'{"args":["owner"],"attrs":{},"op":"owner.drop","out":[]}',
                         {"block": "entry"}),
                        ("value_definition", "/functions/0/blocks/0/ops/0/out/0",
                         "/functions/0/blocks/0/ops/0/out/0/name", 104, b'"owner"',
                         {"block": "entry", "value": "owner"}),
                        ("value_definition", "/functions/0/blocks/0/ops/1/out/0",
                         "/functions/0/blocks/0/ops/1/out/0/name", 194, b'"reader"',
                         {"block": "entry", "value": "reader"}),
                    ],
                }[name]
                self.assertTrue(raw.isascii())
                self.assertNotIn(b"\n", raw)
                locations = []
                for kind, path, source_path, begin, token, fields in expected_tokens:
                    end = begin + len(token)
                    self.assertEqual(raw[begin:end], token)
                    locations.append({
                        "kind": kind, "path": path, "source_path": source_path,
                        "function": "calculate", "byte_start": begin, "byte_end": end,
                        "line": 1, "column": begin + 1,
                        "end_line": 1, "end_column": end + 1, **fields})
                diagnostic = details["diagnostic"]
                self.assertEqual(details["source_format"], "core-json")
                self.assertEqual(diagnostic["source_name"], source["uri"])
                self.assertEqual(diagnostic["source_sha256"], sha256(raw).hexdigest())
                self.assertEqual(diagnostic["source_bytes"], len(raw))
                self.assertEqual(diagnostic["source_mapping"],
                                 {"status": "located", "source_format": "core-json"})
                self.assertEqual(diagnostic["span"], locations[0])
                self.assertEqual(diagnostic["related"], locations[1:])
                self.assertEqual((diagnostic["line"], diagnostic["column"]),
                                 (locations[0]["line"], locations[0]["column"]))
                self.assertFalse(details["accepted"])
                self.assertFalse(details["native_artifact_created"])
                self.assertEqual(self.call(service, "hia_candidate", deepcopy(request),
                                           status="rejected"), response)
                self.assertEqual(service.store.get_json(reference)[0], details)
        self.process_guard.assert_not_called()

    def test_installation_identity_rejects_original_changes_during_worker_hash(self):
        # The returned backend identity must bind fresh originals after worker
        # identity encoding. An earlier successful check cannot authorize it.
        for filename in ("build.json", "cold.json", "hia-workspace-compile"):
            changed = []
            with self.subTest(filename=filename):
                with self.assertRaisesRegex(ValueError, "original input custody changed"):
                    with self.selected_service() as (service, selected, fixture):
                        self.assertEqual(contract.installation_manifest(), service.identities)
                        original_wire = contract.wire

                        def encode_then_change(entries):
                            encoded = original_wire(entries)
                            self.assertIn("hepta/hia_agent_worker.py", entries)
                            with (fixture.directory / filename).open("ab") as stream:
                                stream.write(b" ")
                            changed.append(filename)
                            return encoded

                        with patch.object(contract, "wire", side_effect=encode_then_change):
                            contract.installation_manifest()
                        self.fail("changed original returned an installation identity")
                self.assertEqual(changed, [filename])
        self.process_guard.assert_not_called()

    def test_installation_identity_rejects_late_helpers_before_encoding(self):
        from hepta.hia_native_helpers import native_helpers_scope
        selectors = ("HEPTA_HIA_JSON_WIRE_MANIFEST",
                     "HEPTA_HIA_AGENT_BINARY64_FORMAT_MANIFEST")
        with self.selected_service() as (service, selected, fixture):
            for selector in selectors:
                for value in ("/not-read/mixed-helper.json", ""):
                    with self.subTest(selector=selector, value=value), \
                            patch.dict(os.environ, {selector: value}), \
                            patch.object(contract, "wire", side_effect=AssertionError(
                                "mixed native selector reached encoding")) as encode:
                        with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                            contract.installation_manifest()
                        self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")
                        encode.assert_not_called()
            with native_helpers_scope(), \
                    patch.object(contract, "wire", side_effect=AssertionError(
                        "empty helper scope reached encoding")) as encode:
                with self.assertRaises(custody.SelfhostBuildRejected) as caught:
                    contract.installation_manifest()
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_PROFILE")
                encode.assert_not_called()
            self.assertEqual(contract.installation_manifest(), service.identities)
        self.process_guard.assert_not_called()

    def test_installation_identity_rejects_expired_context_before_encoding(self):
        with self.selected_service() as (service, selected, fixture):
            captured = copy_context()
        with patch.object(contract, "wire", side_effect=AssertionError(
                "expired producer reached encoding")) as encode:
            with self.assertRaisesRegex(ValueError, "lifetime"):
                captured.run(contract.installation_manifest)
            encode.assert_not_called()
        self.process_guard.assert_not_called()

    def test_installation_identity_rejects_other_thread_before_encoding(self):
        with self.selected_service() as (service, selected, fixture):
            captured = copy_context()
            observed = []

            def call_in_other_thread():
                try:
                    captured.run(contract.installation_manifest)
                except BaseException as error:
                    observed.append(error)

            with patch.object(contract, "wire", side_effect=AssertionError(
                    "another producer owner reached encoding")) as encode:
                thread = threading.Thread(target=call_in_other_thread)
                thread.start()
                thread.join()
                self.assertEqual(len(observed), 1)
                self.assertIsInstance(observed[0], ValueError)
                self.assertIn("process selection changed", str(observed[0]))
                encode.assert_not_called()
            self.assertEqual(contract.installation_manifest(), service.identities)
        self.process_guard.assert_not_called()

    def test_closed_operator_cli_and_actual_worker_forwarding_preserve_guards(self):
        values = (producer.PROFILE, str(ROOT), "/missing/build.json", "1" * 64,
                  "/missing/cold.json", "2" * 64)
        with patch.object(producer, "complete_pipeline_producer_scope",
                          side_effect=AssertionError("partial CLI entered a producer")), \
                patch.object(worker.sys, "stderr", io.StringIO()):
            for mask in range(1, 63):
                argv = []
                for number, (field, value) in enumerate(zip(OPERATOR_FIELDS, values)):
                    if mask & (1 << number):
                        argv.extend(("--" + field.replace("_", "-"), value))
                with self.subTest(mask=mask):
                    self.assertEqual(worker.main(argv), 2)
            full = [item for field, value in zip(OPERATOR_FIELDS, values)
                    for item in ("--" + field.replace("_", "-"), value)]
            for extra in (
                ["--native-helpers-manifest", "/missing/native.json"],
                ["--selfhost-module-profile", "module-built-classic-object-development-v1"],
                ["--selfhost-compiler-manifest", "/missing/selfhost.json"],
                ["--typed-scalar-workspace-profile", TYPED_PROFILE],
                ["--hosted-scalar-object-profile", "hepta.hia.program.macos-arm64-scalar-object-hosted.v1"],
            ):
                with self.subTest(extra=extra):
                    self.assertEqual(worker.main(full + extra), 2)
        with tempfile.TemporaryDirectory(prefix="complete-agent-env-") as temporary:
            fixture = self.fixture(Path(temporary))
            with patch.dict(os.environ, {"HEPTA_HIA_CONTROL_MANIFEST": "/not-read/control.json"}):
                with self.assertRaises(ValueError):
                    with producer.complete_pipeline_producer_scope(producer.PROFILE, **fixture.kwargs):
                        self.fail("ambient manifest was accepted")
                self.assertEqual(os.environ["HEPTA_HIA_CONTROL_MANIFEST"], "/not-read/control.json")
        with self.selected_service() as (service, selected, fixture):
            identities = contract.installation_manifest()
            request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_describe",
                "arguments": {"section": "manifest"}, "profile_sha256": "a" * 64,
                "catalog_sha256": identities["catalog_sha256"]}
            request["request_sha256"] = sha256(wire(request)).hexdigest()
            argv = ["--complete-pipeline-source-profile", producer.PROFILE,
                    "--state-root", str(fixture.directory / "worker-state"), "--request-json-stdin"]
            for name, value in fixture.kwargs.items():
                argv.extend(("--complete-pipeline-" + name.replace("_", "-"), value)
                            if name == "source_root" else
                            ("--complete-pipeline-source-" + name.replace("_", "-"), value))
            for name in ("worker", "backend", "catalog"):
                argv.extend(("--expected-" + name + "-sha256", identities[name + "_sha256"]))
            entered = []

            @contextmanager
            def already_selected(profile, **actual):
                self.assertEqual((profile, actual), (producer.PROFILE, fixture.kwargs))
                self.assertIs(producer.selected_complete_pipeline_producer(), selected)
                entered.append(actual)
                yield selected

            output, errors = io.BytesIO(), io.StringIO()
            with patch.object(producer, "complete_pipeline_producer_scope", already_selected), \
                    patch("hepta.hia_native_helpers.native_helpers_scope",
                          side_effect=AssertionError("new route entered old native selection")), \
                    patch.object(worker.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(wire(request)))), \
                    patch.object(worker.sys, "stdout", SimpleNamespace(buffer=output)), \
                    patch.object(worker.sys, "stderr", errors):
                result = worker.main(argv)
            self.assertEqual(result, 0, errors.getvalue())
            self.assertEqual(len(entered), 1)
            report = decode_data(output.getvalue())
            self.assertIs(report["complete"], True)
            self.assertEqual(report["response"]["status"], "completed")
            for field in ("request_sha256", "profile_sha256", "catalog_sha256"):
                self.assertEqual(report[field], request[field])
            for field in ("worker_sha256", "backend_sha256"):
                self.assertEqual(report[field], identities[field])
        self.process_guard.assert_not_called()

    def test_actual_structured_origin_and_unsupported_requests_never_enter_native(self):
        document = public_controls._program()
        structured = deepcopy(document)
        structured.pop("exports")
        structured["schema"] = "hepta.hia.composite.v4"
        structured["types"] = [{"name": "Tag", "params": [], "kind": "record",
                                "fields": [{"name": "word", "type": "u32"}]}]
        checked = verify_program(_canonical(structured))
        self.assertIsNotNone(checked.structured_bytes)
        self.assertEqual(checked.as_dict()["schema"], "hepta.hia.program.v8")
        # This is a real admitted composite which could otherwise be laundered
        # by re-reading only its primitive canonical bytes. No admission mock.
        from tools.hia_word_memory_cases import acyclic_program
        word_memory = acyclic_program()
        self.assertEqual(verify_program(_canonical(word_memory)).as_dict()["schema"],
                         "hepta.hia.program.v9")
        with self.selected_service() as (service, selected, fixture):
            context = self.call(service, "hia_context", self.context_request(service))["result"]["context"]
            for number, value in enumerate((structured, {**document, "schema": "hepta.hia.program.v7"},
                                            word_memory)):
                with self.subTest(number=number):
                    response = self.call(service, "hia_candidate", {
                        "catalog_sha256": service.catalog_sha256, "request_key": "domain-" + str(number),
                        "context": context, "change": {"kind": "import", "format": "core-json",
                            "source": service.store.put(_canonical(value), "input")}}, "rejected")
                    self.assertIsNone(response["error"]["details_artifact"])
            for format_ in ("core-workspace-json.v1", "hia-asm.v1"):
                self.call(service, "hia_candidate", {
                    "catalog_sha256": service.catalog_sha256, "request_key": "format-" + format_,
                    "context": context, "change": {"kind": "import", "format": format_,
                        "source": service.store.put(_canonical(document), "input")}}, "rejected")
            with self.assertRaisesRegex(AgentRejected, "complete source pipeline"):
                service._reject_hosted_execution()
            with patch.object(service, "_slot_status_snapshot",
                              side_effect=AssertionError("compile-only profile observed a slot")):
                rejected = self.call(service, "hia_slot_status", {
                    "catalog_sha256": service.catalog_sha256,
                    "request_key": "pipeline-slot-refusal", "target_slot": "unused"}, "rejected")
                self.assertEqual(rejected["error"]["code"], "E_HIA_COMPLETE_PIPELINE_PROFILE")
            self.assertNotIn("validation_scalar_calls", service.profiles)
            description = selected.description()
            self.assertFalse(description["default_backend_changed"])
            self.assertFalse(description["MCP_transport_qualification_claimed"])
            self.assertNotIn("default_or_MCP_activated", description)
        self.process_guard.assert_not_called()

    def test_real_service_public_object_route_retains_originals_and_replays_after_restart(self):
        with self.selected_service() as (service, selected, fixture):
            # Several complete readbacks share one caller context. Its explicit
            # lifetime leaves room for the enlarged current source inventory;
            # the producer's original 20-second per-call limit is unchanged.
            requests = self.requests(service, total_wall_ms=120000)
            calls = []
            with patch.object(custody, "_run", side_effect=self.observed_process(fixture, calls)):
                emitted = self.call(service, "hia_emit", requests.emit_args)
                self.assertEqual(len(calls), 1)
                for name, args, response in (
                    ("hia_candidate", requests.candidate_args, requests.candidate_response),
                    ("hia_verify", requests.verify_args, requests.verify_response),
                    ("hia_emit", requests.emit_args, emitted),
                ):
                    self.assertEqual(self.call(service, name, args), response)
                service.close()
                restarted = HIAAgentService(fixture.directory / "state", artifact_roots=(fixture.directory,))
                try:
                    for name, args, response in (
                        ("hia_candidate", requests.candidate_args, requests.candidate_response),
                        ("hia_verify", requests.verify_args, requests.verify_response),
                        ("hia_emit", requests.emit_args, emitted),
                    ):
                        self.assertEqual(self.call(restarted, name, args), response)
                    self.assertEqual(len(calls), 1)
                    result = emitted["result"]
                    record, data, objects, checked = bridge.read_build(
                        restarted, result["build_receipt"], requests.context,
                        result["native_artifact"], requests.candidate)
                    self.assertEqual(data, self.object_raw)
                    self.assertEqual(objects, (self.object_raw,))
                    self.assertEqual(checked.canonical_bytes, verify_program(requests.raw).canonical_bytes)
                    self.assertEqual(result["complete_pipeline_source_profile"], producer.PROFILE)
                    self.assertEqual(result["codegen_backend"], selected.codegen_backend)
                    self.assertFalse(result["native_execution_observed"])
                    self.assertFalse(result["adopted"])
                    info = bridge.candidate_inputs(
                        restarted, requests.candidate, requests.context, fresh_admission=False)
                    self.assertEqual(len(info["record"]["observations"]), 7)
                    self.assertEqual(info["original_raw"], requests.raw)
                    files, inventory = bridge._load_files(restarted, record["raw_build_files"])
                    self.assertEqual(set(files), {"core.o", "workspace.receipt.json"})
                    self.assertEqual(files["core.o"], self.object_raw)
                    self.assertEqual(record["producer_receipt"], decode_data(files["workspace.receipt.json"]))
                    self.assertEqual(record["producer_receipt_artifact"],
                                     inventory["files"]["workspace.receipt.json"]["artifact"])
                    inner = record["producer_receipt"]
                    self.assertEqual(inner["operator_manifest"], fixture.manifest)
                    self.assertTrue(inner["capture"]["source_control_observation"])
                    for flag in ("generated_object_executed", "operator_pin_is_correctness_proof",
                                 "machine_refinement_proved", "installed_worker_qualified",
                                 "Agent_MCP_integrated"):
                        self.assertIs(inner["source_export"][flag], False)
                    self.assertIs(record["inner_stream_bodies_retained"], False)
                    self.assertNotIn("stderr", inner["capture"])
                    self.assertEqual(inner["capture"]["stderr_sha256"], sha256(b"").hexdigest())
                    self.assertEqual(calls[0]["wire"], info["admission"].workspace_raw)
                    self.assertEqual(len(calls), 1)
                finally:
                    restarted.close()
        self.process_guard.assert_not_called()

    @contextmanager
    def retained_build_fixture(self):
        """One real admission and emitted receipt per independent refusal."""
        with self.selected_service() as (service, selected, fixture):
            requests = self.requests(service, total_wall_ms=120000)
            context = service._context(requests.context)
            self.assertEqual(context["budget"]["max_total_wall_ms"], 120000)
            calls = []
            with patch.object(custody, "_run", side_effect=self.observed_process(fixture, calls)):
                result = self.call(service, "hia_emit", requests.emit_args)["result"]

            def read(receipt_ref):
                return bridge.read_build(service, receipt_ref, requests.context,
                                         result["native_artifact"], requests.candidate)

            # emit_candidate already consumes this exact original through
            # read_build before publishing it. The separate restart/readback
            # test covers the positive consumer again. Do not charge every
            # independent refusal for a duplicate full positive readback.
            record, _ = service.store.get_json(result["build_receipt"], kind="build-receipt")
            yield SimpleNamespace(service=service, requests=requests, result=result,
                                  record=record, read=read)
            self.assertEqual(len(calls), 1)
            # A deadline error must never substitute for the named refusal.
            # Keep the original clock and the same per-context 120-second limit.
            service._budget(context)
        self.process_guard.assert_not_called()

    @contextmanager
    def pipeline_rejection(self, code, message, *, phase="admission"):
        with self.assertRaises(AgentRejected) as caught:
            yield
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(caught.exception.phase, phase)
        self.assertEqual(str(caught.exception), message)

    def test_cached_response_cannot_promote_compile_only_qualification(self):
        with self.retained_build_fixture() as case:
            service, requests = case.service, case.requests

            def refuse(tool, args, changes, message):
                key = digest({"tool": tool, "key": args["request_key"]})
                row = service.store.db.execute(
                    "SELECT response FROM requests WHERE key=?", (key,)).fetchone()
                original = row["response"]
                altered = decode_data(original)
                altered["result"].update(changes)
                try:
                    service.store.db.execute("UPDATE requests SET response=? WHERE key=?",
                                             (wire(altered).decode(), key))
                    response = self.call(service, tool, args, "rejected")
                    self.assertEqual(response["error"]["code"], "E_HIA_RECEIPT_BINDING")
                    self.assertEqual(response["error"]["message"], message)
                finally:
                    service.store.db.execute("UPDATE requests SET response=? WHERE key=?",
                                             (original, key))

            for flags in ({"adopted": True}, {"behavior_equivalence_proved": True},
                          {"core_admitted": False}, {"base_program": requests.candidate},
                          {"core_admitted": 1}, {"new_qualification": True}):
                with self.subTest(candidate=flags):
                    refuse("hia_candidate", requests.candidate_args, flags,
                           "cached pipeline candidate result differs")

            original_diagnostic = requests.candidate_response["result"]["diagnostics"]
            diagnostic, _ = service.store.get_json(original_diagnostic, kind="candidate-diagnostic")
            diagnostic["target_executed"] = True
            altered = service.store.json(diagnostic, "candidate-diagnostic")
            refuse("hia_candidate", requests.candidate_args, {"diagnostics": altered},
                   "cached pipeline candidate diagnostic differs")

            for flag in ("adopted", "native_execution_observed", "llvm_codegen_used",
                         "external_assembler_used", "linker_used"):
                with self.subTest(emit=flag):
                    refuse("hia_emit", requests.emit_args, {flag: True},
                           "cached pipeline object differs from the selected producer")

            self.assertEqual(self.call(service, "hia_candidate", requests.candidate_args),
                             requests.candidate_response)
            self.assertEqual(self.call(service, "hia_emit", requests.emit_args)["result"], case.result)

    def test_retained_build_rejects_empty_admission_receipts(self):
        with self.retained_build_fixture() as case:
            altered = deepcopy(case.record)
            altered["verification_receipts"] = []
            altered_ref = case.service.store.json(altered, "build-receipt")
            with self.pipeline_rejection("E_HIA_CLAIM_REQUIRED",
                    "object emission requires the retained Core-admission receipt"):
                case.read(altered_ref)

    def test_retained_build_rejects_missing_admission_receipts(self):
        with self.retained_build_fixture() as case:
            altered = deepcopy(case.record)
            altered.pop("verification_receipts")
            altered_ref = case.service.store.json(altered, "build-receipt")
            with self.pipeline_rejection("E_HIA_CLAIM_REQUIRED",
                    "object emission requires the retained Core-admission receipt"):
                case.read(altered_ref)

    def test_retained_build_rejects_cross_context_admission_receipt(self):
        with self.retained_build_fixture() as case:
            service, requests = case.service, case.requests
            other = self.call(service, "hia_context", self.context_request(
                service, "other-context", total_wall_ms=120000))["result"]["context"]
            receipt, _ = service.store.get_json(requests.emit_args["verification_receipts"][0])
            receipt["context"] = other
            altered = deepcopy(case.record)
            altered["verification_receipts"] = [service.store.json(receipt, "verification-receipt")]
            altered_ref = service.store.json(altered, "build-receipt")
            with self.pipeline_rejection("E_HIA_RECEIPT_BINDING",
                    "verification receipt belongs to a different context, candidate or implementation",
                    phase="verification"):
                case.read(altered_ref)

    def test_retained_build_rejects_nonproved_core_admission(self):
        with self.retained_build_fixture() as case:
            service, requests = case.service, case.requests
            receipt, _ = service.store.get_json(requests.emit_args["verification_receipts"][0])
            receipt["checks"][0]["status"] = "refuted"
            altered = deepcopy(case.record)
            altered["verification_receipts"] = [service.store.json(receipt, "verification-receipt")]
            altered_ref = service.store.json(altered, "build-receipt")
            # The enum is valid. The retained proof consumer must reject its
            # contradictory Core conclusion before the outer acceptance gate.
            with self.pipeline_rejection("E_HIA_PROOF_SCOPE",
                    "Core admission evidence differs", phase="verification"):
                case.read(altered_ref)

    def test_retained_build_rejects_promoted_inner_qualification(self):
        with self.retained_build_fixture() as case:
            info = bridge.candidate_inputs(case.service, case.requests.candidate,
                                          case.requests.context, fresh_admission=False)
            files, _ = bridge._load_files(case.service, case.record["raw_build_files"])
            changed = dict(files)
            inner = decode_data(changed["workspace.receipt.json"])
            inner["source_export"]["Agent_MCP_integrated"] = True
            changed["workspace.receipt.json"] = _canonical(inner)
            with self.pipeline_rejection("E_HIA_RECEIPT_BINDING",
                    "original pipeline receipt or its limitations differ"):
                bridge._validate_files(case.service, info, changed)

    def test_retained_build_rejects_incomplete_original_inventory(self):
        with self.retained_build_fixture() as case:
            files, _ = bridge._load_files(case.service, case.record["raw_build_files"])
            incomplete = bridge._retain_files(case.service, files, complete=False)
            with self.pipeline_rejection("E_HIA_RECEIPT_BINDING",
                    "complete current pipeline output originals are required"):
                bridge._load_files(case.service, incomplete)

    def test_retained_build_rejects_changed_object_bytes(self):
        with self.retained_build_fixture() as case:
            info = bridge.candidate_inputs(case.service, case.requests.candidate,
                                          case.requests.context, fresh_admission=False)
            files, _ = bridge._load_files(case.service, case.record["raw_build_files"])
            changed = dict(files, **{"core.o": public_controls._object(export="another")})
            with self.pipeline_rejection("E_HIA_RECEIPT_BINDING",
                    "original pipeline receipt or its limitations differ"):
                bridge._validate_files(case.service, info, changed)

    def test_caller_cannot_supply_operator_fields_to_emission(self):
        with self.selected_service() as (service, selected, fixture):
            requests = self.requests(service, total_wall_ms=120000)
            for field in OPERATOR_FIELDS:
                with self.subTest(field=field):
                    args = {**requests.emit_args, "request_key": "caller-" + field, field: "forbidden"}
                    response = self.call(service, "hia_emit", args, "rejected")
                    self.assertEqual(response["error"]["code"], "E_HIA_SCHEMA")
                    self.assertEqual(response["error"]["phase"], "admission")
                    self.assertEqual(response["error"]["message"], "arguments: unknown field " + field)
            service._budget(service._context(requests.context))
        self.process_guard.assert_not_called()

    def test_refusals_and_publication_failure_retain_actual_capture_and_first_cause(self):
        for returncode, expected in ((2, CoreModuleRejected), (3, OverflowError)):
            with self.subTest(returncode=returncode), self.selected_service() as (service, selected, fixture):
                requests = self.requests(service)
                capture = {"returncode": returncode, "stdin_written_bytes": 0,
                    "stdout_bytes_retained": 2, "stdout_sha256": sha256(b"\x7fE").hexdigest(),
                    "stderr_bytes_retained": 4, "stderr_sha256": sha256(b"fail").hexdigest(),
                    "stdout_complete": False, "stderr_complete": False, "leader_reaped": True}
                original = custody.SelfhostBuildRejected("E_HIA_SELFHOST_COMPILE", "controlled refusal")
                original.capture = capture
                with patch.object(custody, "_run", side_effect=original):
                    with self.assertRaises(expected) as caught:
                        bridge.emit_candidate(service, requests.emit_args)
                self.assertIs(caught.exception.__cause__, original)
                self.assertIs(caught.exception.pipeline_capture, capture)
                diagnostic, _ = service.store.get_json(caught.exception.details_artifact)
                self.assertEqual(diagnostic["pipeline_capture"], capture)
                self.assertEqual(diagnostic["error"]["type"], expected.__name__)
                self.assertFalse(diagnostic["inner_stream_bodies_retained"])
                self.assertNotIn("stderr", diagnostic)
                self.assertFalse((Path(diagnostic["retained_private_directory"]) / "payload").exists())
        with self.selected_service() as (service, selected, fixture):
            requests = self.requests(service)
            actual_publish = publication.publish_verified
            original = OSError("controlled second publication failure")
            publications, calls = [], []

            def publish(*args, **kwargs):
                publications.append((args, kwargs))
                if len(publications) == 2:
                    raise original
                return actual_publish(*args, **kwargs)

            with patch.object(custody, "_run", side_effect=self.observed_process(fixture, calls)), \
                    patch.object(publication, "publish_verified", side_effect=publish):
                with self.assertRaises(OSError) as caught:
                    bridge.emit_candidate(service, requests.emit_args)
            self.assertIs(caught.exception, original)
            self.assertEqual(len(publications), 2)
            self.assertEqual(len(calls), 1)
            diagnostic, _ = service.store.get_json(original.details_artifact)
            self.assertFalse((Path(diagnostic["retained_private_directory"]) / "payload").exists())
            self.assertTrue(diagnostic["pipeline_capture"]["source_control_observation"])
            self.assertFalse(diagnostic["inner_stream_bodies_retained"])
        self.process_guard.assert_not_called()

    def test_preparation_time_is_charged_and_expiry_precedes_public_api(self):
        with self.selected_service() as (service, selected, fixture):
            raw = _canonical(public_controls._program())
            original_check = producer.CompletePipelineProducer.check_selection
            now = [100.0]

            def six_seconds(instance):
                original_check(instance)
                now[0] += 6.0

            with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                    patch.object(producer.CompletePipelineProducer, "check_selection", new=six_seconds), \
                    patch.object(api, "build_core_pipeline_object", return_value="controlled") as public:
                self.assertEqual(selected.build_core(raw, fixture.directory / "not-created",
                                                     timeout_seconds=20), "controlled")
                self.assertEqual(public.call_count, 1)
                self.assertEqual(public.call_args.kwargs["timeout_seconds"], 14.0)
            now[0] = 100.0

            def exhausted(instance):
                original_check(instance)
                now[0] += 20.0

            with patch.object(time, "monotonic", side_effect=lambda: now[0]), \
                    patch.object(producer.CompletePipelineProducer, "check_selection", new=exhausted), \
                    patch.object(api, "build_core_pipeline_object",
                                 side_effect=AssertionError("expired work reached public API")) as public:
                with self.assertRaises(TimeoutError):
                    selected.build_core(raw, fixture.directory / "not-created", timeout_seconds=20)
                now[0] = 100.0
                with self.assertRaises(TimeoutError):
                    selected.admit_core(raw, entry="main", timeout_seconds=20)
                public.assert_not_called()
            for value in (0, -1, 20.001, float("inf"), float("nan"), True):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    selected.build_core(raw, fixture.directory / "not-created", timeout_seconds=value)
            context = self.call(service, "hia_context", self.context_request(
                service, "expired-context"))["result"]["context"]
            service.store.db.execute("UPDATE contexts SET created_ns=? WHERE id=?",
                                     ("0", context["id"]))
            source_ref = service.store.put(raw, "input")
            with patch.object(producer.CompletePipelineProducer, "admit_core",
                              side_effect=AssertionError("expired context reached admission")), \
                    patch.object(api, "build_core_pipeline_object",
                                 side_effect=AssertionError("expired context reached public API")):
                response = self.call(service, "hia_candidate", {
                    "catalog_sha256": service.catalog_sha256, "request_key": "expired-candidate",
                    "context": context, "change": {
                        "kind": "import", "format": "core-json", "source": source_ref}}, "rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
        self.process_guard.assert_not_called()

    def test_fresh_originals_lifetime_and_bounded_failure_inventory_are_required(self):
        with self.selected_service() as (service, selected, fixture):
            captured = copy_context()
            with self.assertRaises(ValueError):
                with producer.complete_pipeline_producer_scope(producer.PROFILE, **fixture.kwargs):
                    self.fail("nested selection accepted")
        with self.assertRaisesRegex(ValueError, "lifetime"):
            captured.run(selected.check_selection)
        with self.assertRaises(ValueError):
            with self.selected_service() as (service, selected, fixture):
                # Keep the same path but change one original byte. Fresh source
                # authority and original owner snapshots must reject the file.
                with Path(fixture.kwargs["cold_report"]).open("ab") as stream:
                    stream.write(b" ")
                selected.check_selection()
        with tempfile.TemporaryDirectory(prefix="complete-agent-cold-refusal-") as temporary:
            fixture = self.fixture(Path(temporary))
            report = deepcopy(fixture.cold)
            report["checks"]["nested_full_qualification_pass"] = False
            raw = _canonical(report)
            Path(fixture.kwargs["cold_report"]).write_bytes(raw)
            manifest = deepcopy(fixture.manifest)
            manifest["cold_report_sha256"] = sha256(raw).hexdigest()
            manifest_raw = _canonical(manifest)
            Path(fixture.kwargs["manifest"]).write_bytes(manifest_raw)
            kwargs = {**fixture.kwargs, "cold_report_sha256": sha256(raw).hexdigest(),
                      "manifest_sha256": sha256(manifest_raw).hexdigest()}
            with self.assertRaisesRegex(ValueError, "cold qualification"):
                with producer.complete_pipeline_producer_scope(producer.PROFILE, **kwargs):
                    self.fail("incomplete cold report accepted")
        observed = []

        def entries():
            for name in ("core.o", "workspace.receipt.json", "unexpected-third", "must-not-read"):
                observed.append(name)
                if len(observed) > 3:
                    raise AssertionError("failure inventory exceeded its bounded extra name")
                yield SimpleNamespace(name=name)

        with patch.object(bridge, "stable_read", side_effect=AssertionError("oversized inventory read a file")):
            with self.assertRaises(AgentRejected):
                bridge._read_files(SimpleNamespace(iterdir=entries), complete=False)
        self.assertEqual(observed, ["core.o", "workspace.receipt.json", "unexpected-third"])
        self.process_guard.assert_not_called()


class CompletePipelineAgentNativeTests(unittest.TestCase):
    """Actual isolated workers and native compilation; no controlled process edge."""

    def test_actual_cold_bound_worker_object_and_fresh_process_replay(self):
        from hepta.hia_agent_store import AgentStore

        cold_name = os.environ.get("HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT")
        evidence_name = os.environ.get("HEPTA_HIA_COMPLETE_PIPELINE_AGENT_EVIDENCE")
        self.assertTrue(cold_name, "completed matching-source cold report required; no skip/fallback")
        self.assertTrue(evidence_name, "new explicit native Agent evidence directory required")
        tracer = shutil.which("strace")
        self.assertTrue(tracer, "strace must observe actual compiler exec and replay without exec")
        self.assertFalse([name for name, value in os.environ.items()
                          if name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST") and value],
                         "the explicit source route refuses ambient producer/helper selectors")
        cold = Path(cold_name).resolve(strict=True)
        evidence = Path(evidence_name).absolute()
        self.assertEqual(evidence.parent.resolve(strict=True), evidence.parent)
        self.assertFalse(evidence.exists())
        evidence.mkdir(mode=0o700)
        sources = builder.current_sources()
        cold_raw = cold.read_bytes()
        cold_value = json.loads(cold_raw)
        nested_path = Path(cold_value["nested_report"])
        nested_raw = nested_path.read_bytes()
        compiler = Path(json.loads(nested_raw)["generations"][-1]["produced_image"])
        compiler_raw = compiler.read_bytes()
        result = {
            "schema": "hepta.hia.complete-pipeline-agent-native-integration.v1",
            "status": "STARTED", "source_manifest": sources,
            "cold_report_sha256": sha256(cold_raw).hexdigest(),
            "nested_report_sha256": sha256(nested_raw).hexdigest(),
            "compiler_sha256": sha256(compiler_raw).hexdigest(),
            "generated_object_executed": False, "machine_refinement_proved": False,
            "MCP_transport_qualified": False, "whole_worker_self_hosted": False,
            "worker_observations": [],
        }
        result_path = evidence / "native-result.json"
        for name, raw in (("cold-report.json", cold_raw), ("nested-report.json", nested_raw)):
            _write(evidence / name, raw)

        def preserve_result():
            result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")

        preserve_result()
        try:
            executable = builder.build(evidence / "pipeline", compiler, cold)
            manifest = executable.parent / "build.json"
            manifest_raw, executable_raw = manifest.read_bytes(), executable.read_bytes()
            manifest_pin = sha256(manifest_raw).hexdigest()
            selection = [
                "--complete-pipeline-source-profile", producer.PROFILE,
                "--complete-pipeline-source-root", str(ROOT),
                "--complete-pipeline-source-manifest", str(manifest),
                "--complete-pipeline-source-manifest-sha256", manifest_pin,
                "--complete-pipeline-source-cold-report", str(cold),
                "--complete-pipeline-source-cold-report-sha256", sha256(cold_raw).hexdigest(),
            ]
            launcher = ROOT / "tools/run_hia_complete_pipeline_source_worker.py"
            base = [sys.executable, "-I", "-B", str(launcher), *selection]
            observations = result["worker_observations"]

            def run_worker(label, options, raw=b"", *, compiler_entries=0):
                prefix = evidence / (str(len(observations)).zfill(2) + "-" + label)
                trace_path = prefix.with_suffix(".execve")
                command = [tracer, "-f", "-qq", "-e", "trace=execve,execveat",
                           "-o", str(trace_path), *base, *options]
                _write(prefix.with_suffix(".request.json"), raw)
                started = time.monotonic()
                child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.PIPE, cwd=evidence, start_new_session=True)
                try:
                    stdout, stderr = child.communicate(raw, timeout=90)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    stdout, stderr = child.communicate()
                    _write(prefix.with_suffix(".stdout"), stdout)
                    _write(prefix.with_suffix(".stderr"), stderr)
                    raise
                _write(prefix.with_suffix(".stdout"), stdout)
                _write(prefix.with_suffix(".stderr"), stderr)
                trace_raw = trace_path.read_bytes()
                trace = trace_raw.decode("utf-8", "strict")
                entries = [line for line in trace.splitlines()
                           if re.search(r'execve\("/proc/self/fd/[0-9]+"', line)]
                observation = {
                    "label": label, "command": command, "pid": child.pid,
                    "returncode": child.returncode, "wall_seconds": time.monotonic() - started,
                    "request_sha256": sha256(raw).hexdigest(),
                    "stdout_sha256": sha256(stdout).hexdigest(),
                    "stderr_sha256": sha256(stderr).hexdigest(),
                    "trace_sha256": sha256(trace_raw).hexdigest(),
                    "native_compiler_exec_count": len(entries),
                }
                observations.append(observation)
                preserve_result()
                self.assertEqual(child.returncode, 0, (label, stdout[-4096:], stderr[-4096:]))
                self.assertEqual(stderr, b"", label)
                self.assertEqual(len(entries), compiler_entries, (label, trace))
                self.assertTrue(all(line.rstrip().endswith("= 0") for line in entries), trace)
                self.assertLessEqual(len(stdout), 8 << 20)
                return decode_data(stdout)

            identities = run_worker("installation", ["--installation-manifest"])
            self.assertEqual(identities["catalog_sha256"], contract.catalog()[1])
            pins = [item for name in ("worker", "backend", "catalog")
                    for item in ("--expected-" + name + "-sha256", identities[name + "_sha256"])]
            state = evidence / "state"
            profile_pin = sha256(_canonical(dict(zip(OPERATOR_FIELDS, selection[1::2])))).hexdigest()
            requests = []

            def call(label, tool, arguments, *, compiler_entries=0):
                request = {"schema": "hia-agent-worker-request-v1", "tool": tool,
                           "arguments": arguments, "profile_sha256": profile_pin,
                           "catalog_sha256": identities["catalog_sha256"]}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                report = run_worker(label, ["--state-root", str(state), "--request-json-stdin", *pins],
                                    wire(request), compiler_entries=compiler_entries)
                self.assertEqual(report["schema"], "hia-agent-worker-report-v1")
                self.assertIs(report["complete"], True)
                for name in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"):
                    self.assertEqual(report[name], request[name], (label, name))
                for name in ("worker_sha256", "backend_sha256"):
                    self.assertEqual(report[name], identities[name], (label, name))
                self.assertEqual(report["response"]["status"], "completed", report)
                requests.append((tool, deepcopy(arguments), deepcopy(report["response"])))
                return report["response"]

            described = call("describe", "hia_describe", {"section": "manifest"})
            store = AgentStore(state)
            try:
                issued, _ = store.get_json(described["result"]["manifest"])
                examples, _ = store.get_json(issued["resources"]["examples"])
            finally:
                store.close()
            profiles = issued["profiles"]
            common = {"catalog_sha256": identities["catalog_sha256"]}

            def artifact(label, value):
                response = call(label, "hia_artifact", {**common, "request_key": label,
                    "artifact_profile": profiles["artifact"],
                    "source": {"kind": "utf8", "text": _canonical(value).decode()}})
                return response["result"]["artifact"]

            workload = artifact("workload", {"schema": "hepta.hia.agent.compile-only-workload.v1", "entry": "main"})
            objective = artifact("objective", examples["objective"])
            costs = artifact("costs", examples["cost_policy"])
            original_core = _canonical(public_controls._program())
            core = artifact("core", json.loads(original_core))
            context = call("context", "hia_context", {**common, "request_key": "native-context",
                "compiler_profile": profiles["compiler"], "target_profile": profiles["target"],
                "baseline_program": None, "workload": workload, "objective": objective,
                "budget": {"max_candidates": 16, "max_model_tokens": 0,
                    "max_total_wall_ms": 600000, "max_native_wall_ms": 20000,
                    "max_memory_bytes": str(256 << 20), "cost_policy": costs}})["result"]["context"]
            candidate_args = {**common, "request_key": "native-candidate", "context": context,
                              "change": {"kind": "import", "format": "core-json", "source": core}}
            candidate_response = call("candidate", "hia_candidate", candidate_args)
            candidate = candidate_response["result"]["candidate"]
            verify_args = {**common, "request_key": "native-verify", "context": context,
                "candidate": candidate, "base_program": None, "validation_profile": profiles["validation"],
                "subject": {"kind": "core"}, "claims": ["core_admission"]}
            verified = call("verify", "hia_verify", verify_args)
            emit_args = {**common, "request_key": "native-emit", "context": context, "candidate": candidate,
                "backend_profile": profiles["backend"], "output_kind": "object",
                "codegen": {"kind": "canonical", "lowering_profile": profiles["lowering"]},
                "verification_receipts": [verified["result"]["verification_receipt"]]}
            emitted = call("emit", "hia_emit", emit_args, compiler_entries=1)
            for label, tool, arguments, original in (
                    ("candidate-replay", "hia_candidate", candidate_args, candidate_response),
                    ("verify-replay", "hia_verify", verify_args, verified),
                    ("emit-replay", "hia_emit", emit_args, emitted)):
                self.assertEqual(call(label, tool, arguments), original)
            store = AgentStore(state)
            try:
                retained, _ = store.get_json(emitted["result"]["build_receipt"], kind="build-receipt")
                object_raw, _ = store.get(emitted["result"]["native_artifact"], kind="native")
                receipt_raw, _ = store.get(retained["producer_receipt_artifact"], kind="complete-pipeline-build-raw")
            finally:
                store.close()
            receipt = decode_data(receipt_raw)
            self.assertEqual(retained["producer_receipt"], receipt)
            self.assertEqual(receipt["operator_manifest"], json.loads(manifest_raw))
            self.assertEqual(receipt["output_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual(receipt["manifest_sha256"], manifest_pin)
            self.assertEqual(receipt["binary_inventory"], {"defined": ["main"], "undefined": []})
            capture = receipt["capture"]
            self.assertEqual(capture["execution"], "sealed-memfd-exec")
            self.assertEqual(capture["returncode"], 0)
            self.assertEqual(capture["stdout_sha256"], sha256(object_raw).hexdigest())
            self.assertEqual(capture["runtime_executable_dependencies"], [])
            self.assertTrue(all(capture[name] is True for name in ("stdout_complete", "stderr_complete", "leader_reaped")))
            self.assertNotIn("source_control_observation", capture)
            self.assertTrue(object_raw.startswith(b"\x7fELF\x02\x01\x01"))
            self.assertEqual(sum(item["native_compiler_exec_count"] for item in observations), 1)
            self.assertEqual(len({item["pid"] for item in observations}), len(observations))
            self.assertEqual(builder.current_sources(), sources)
            for path, raw in ((cold, cold_raw), (nested_path, nested_raw), (compiler, compiler_raw),
                              (manifest, manifest_raw), (executable, executable_raw)):
                self.assertEqual(path.read_bytes(), raw)
            _write(evidence / "core.o", object_raw)
            _write(evidence / "workspace.receipt.json", receipt_raw)
            result.update(status="ACTUAL_NATIVE_AGENT_OBJECT_AND_RESTART_REPLAY_PASS",
                          identities=identities, manifest_sha256=manifest_pin,
                          executable_sha256=sha256(executable_raw).hexdigest(),
                          object_sha256=sha256(object_raw).hexdigest(),
                          receipt_sha256=sha256(receipt_raw).hexdigest(),
                          compiler_exec_count=1, fresh_worker_replays=3,
                          capture=capture)
            preserve_result()
        except BaseException as error:
            result.update(status="FAILURE", error_type=type(error).__name__, error=str(error))
            try:
                preserve_result()
            except BaseException as preserve_error:
                error.add_note("native Agent result preservation failed: " + str(preserve_error))
            raise


if __name__ == "__main__":
    unittest.main()
