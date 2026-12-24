"""Model and source controls for the explicit installed assembly envelope.

These controls never map an image, create an owner, or claim native qualification.
The existing installed Word64 MCP qualifier separately consumes the issued
assembly example and retains the real assembly/graph/compile owners.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct
import types
import unittest
from unittest.mock import patch

from hepta import hia_installed_word64_assembly as assembly
from hepta import hia_installed_word64_workspace_agent as agent
from hepta import hia_installed_word64_workspace_bridge as bridge
from hepta import hia_installed_word64_workspace_owner as native
from hepta.hia_installed_word64_workspace_selection import InstalledWord64Selection, PROFILE
from tests import test_hia_assembly_workspace_native as representation

ROOT = Path(__file__).resolve().parents[1]


def wire(value):
    return assembly.wire(value)


def model_producer_binding():
    """Declared fixture values only; never an installed or qualified producer."""
    loader = {"manifest_sha256": "2" * 64, "source_sha256": "1" * 64, "image_sha256": "3" * 64}
    result = {"schema": assembly.PRODUCER_SCHEMA, "manifest_member": assembly.MANIFEST_MEMBER,
        "source_member": assembly.SOURCE_MEMBER,
        "image_member": "originals/helpers/assembly-core/model.image.bin",
        "producer": loader, "compiler_sha256": "4" * 64, "original_m3_manifest_sha256": "5" * 64}
    for index, field in enumerate(("manifest", "source", "image")):
        result[field] = {"bytes": 1, "sha256": loader[field + "_sha256"],
            "identity": [7, 100 + index, stat.S_IFREG | 0o600, 1000, 1, 1, 10, 11]}
    return result


def reference(raw, label="fixture"):
    digest = sha256(raw).hexdigest()
    return {"id": label, "sha256": digest, "uri": "hia://artifacts/" + label}


class AssemblyEnvelopeControls(unittest.TestCase):
    def admit(self, value=None, *, raw=None, entry="entry", target="x86_64-unknown-linux-gnu"):
        return assembly.capture_input(wire(assembly.input_example() if value is None else value)
                                      if raw is None else raw, entry=entry, target=target)

    def test_complete_issued_example_preserves_source_bytes_and_visibility(self):
        original = assembly.input_example()
        raw = json.dumps(original, indent=2, ensure_ascii=False).encode() + b"\n"
        submitted = self.admit(raw=raw)
        self.assertEqual(submitted.raw, raw)
        self.assertNotEqual(sha256(raw).hexdigest(), sha256(wire(original)).hexdigest())
        self.assertEqual([item.source for item in submitted.modules], [representation.APP, representation.WORD])
        self.assertEqual([item.namespace for item in submitted.modules], ["app", "word"])
        self.assertEqual(json.loads(submitted.modules[0].imports_json),
                         [{"alias": "copy_word", "module": "word", "symbol": "copy_word"}])
        self.assertEqual(json.loads(submitted.modules[1].exports_json), ["copy_word"])

    def test_CRLF_and_unicode_source_labels_are_retained_without_normalization(self):
        value = assembly.input_example()
        for index, item in enumerate(value["modules"]):
            item["source_utf8"] = item["source_utf8"].replace("\n", "\r\n")
            item["source_name"] = "original-\u00e9-%d.hepta" % index
        captured = self.admit(value)
        self.assertEqual(captured.modules[0].source, representation.APP.replace(b"\n", b"\r\n"))
        self.assertEqual(captured.modules[1].source_name, "original-\u00e9-1.hepta")

    def test_envelope_and_module_authority_fields_are_closed(self):
        for field in ("target", "entry", "manifest", "image", "owner", "budget", "producer"):
            value = assembly.input_example()
            value[field] = "/caller/cannot/select"
            with self.subTest(envelope=field), self.assertRaises(ValueError):
                self.admit(value)
            value = assembly.input_example()
            value["modules"][0][field] = "/caller/cannot/select"
            with self.subTest(module=field), self.assertRaises(ValueError):
                self.admit(value)
        for field in ("schema", "entry_module", "modules"):
            value = assembly.input_example()
            del value[field]
            with self.subTest(missing=field), self.assertRaises(ValueError):
                self.admit(value)

    def test_duplicate_JSON_keys_and_nonUTF8_or_nonbytes_are_refused(self):
        raw = wire(assembly.input_example())
        duplicate = raw.replace(b'"entry_module":"app"', b'"entry_module":"app","entry_module":"app"', 1)
        self.assertNotEqual(duplicate, raw)
        for candidate in (duplicate, b"\xff", raw.decode(), bytearray(raw)):
            with self.subTest(kind=type(candidate).__name__), self.assertRaises((ValueError, UnicodeError)):
                self.admit(raw=candidate)

    def test_real_source_and_envelope_bounds_are_not_raised(self):
        for candidate in (b"", b" " * (assembly.MAX_SOURCE_BYTES + 1)):
            with self.subTest(size=len(candidate)), self.assertRaises(ValueError):
                self.admit(raw=candidate)
        value = assembly.input_example()
        value["modules"][0]["source_utf8"] += " " * (1 << 20)
        with self.assertRaises(ValueError):
            self.admit(value)
        value = assembly.input_example()
        value["modules"] = value["modules"][:1] * 65
        with self.assertRaises(ValueError):
            self.admit(value)

    def test_explicit_headers_versions_entry_and_namespace_cannot_drift(self):
        changes = [
            lambda value: value.update(schema="unknown"),
            lambda value: value.update(entry_module="missing"),
            lambda value: value["modules"][0].update(source_format="hia-asm.v1"),
            lambda value: value["modules"][0].update(core_schema="hepta.hia.program.v8"),
            lambda value: value["modules"][0].update(source_name=""),
            lambda value: value["modules"][0].update(source_utf8=7),
            lambda value: value["modules"][1].update(namespace="app"),
            lambda value: value.update(modules=[]),
        ]
        for change in changes:
            value = assembly.input_example()
            change(value)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.admit(value)
        for kwargs in ({"entry": "../entry"}, {"target": "aarch64-linux-android"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.admit(**kwargs)

    def test_visibility_keeps_exact_Word64_domain(self):
        cases = [
            {"alias": "other", "module": "word", "symbol": "copy_word"},
            {"alias": "copy_word", "module": "word", "symbol": "copy_word", "effects": ["read"]},
            {"alias": "copy_word", "module": "word", "symbol": "copy_word", "return_loans": [0]},
        ]
        for imported in cases:
            value = assembly.input_example()
            value["modules"][0]["imports"] = [imported]
            with self.subTest(imported=imported), self.assertRaises(ValueError):
                self.admit(value)
        value = assembly.input_example()
        value["modules"][0]["exports"] = [{"symbol": "entry", "target": "x86_64"}]
        with self.assertRaises(ValueError):
            self.admit(value)

    def test_descriptor_has_no_native_execution_or_qualification_claim(self):
        profile = assembly.input_profile()
        self.assertEqual(profile["source_byte_limit"], 8 << 20)
        self.assertEqual(profile["retained_original_byte_limit"], 64 << 20)
        self.assertEqual(profile["module_count_graph_syntax_limit"], 64)
        for field in ("ambient_native_helpers_required", "host_assembly_expansion",
                      "module_interface_wrapper_supported", "return_loans_supported",
                      "generated_target_execution", "installed_MCP_profile_qualified",
                      "all_module_counts_and_lengths_fit_capture_limit"):
            self.assertIs(profile[field], False)

    def test_native_allocation_and_positions_selector_remain_exact(self):
        output, workspace = assembly.native_initials(representation.APP)
        self.assertEqual(len(output), 8 << 20)
        self.assertEqual(output, bytes(8 << 20))
        self.assertEqual(len(workspace), 65536 + 128 * (len(representation.APP) + 1))
        self.assertEqual(struct.unpack_from("<Q", workspace, 136)[0], 1)
        self.assertEqual(struct.unpack_from("<Q", workspace, 144)[0], 0)
        with self.assertRaises(ValueError):
            assembly.native_initials(b"x" * (1 << 20))

    def test_owned_adapter_rejects_arbitrary_callback_without_calling_it(self):
        with representation.model_producer() as (frontend, calls):
            with self.assertRaises(ValueError):
                representation.represent(frontend, _owned=types.SimpleNamespace(
                    check=lambda _: None, render_with_positions=lambda *_: (b"{}", b"")))
        self.assertEqual(calls, [])

    def test_closed_owner_extension_and_output_inventory_reject_bad_counts(self):
        extension = {"source_format": assembly.FORMAT, "module_count": 2, "producer": model_producer_binding()}
        self.assertIs(assembly.validate_extension(extension), extension)
        for count in (True, 0, 65, 2.0, "2"):
            changed = deepcopy(extension)
            changed["module_count"] = count
            with self.subTest(count=count), self.assertRaises(ValueError):
                assembly.validate_extension(changed)
        changed = deepcopy(extension)
        changed["producer"]["image_member"] = "/foreign/image.bin"
        with self.assertRaises(ValueError):
            assembly.validate_extension(changed)
        request = {"schema": native.OPERATION_SCHEMA, "operation": assembly.OPERATION, "assembly": extension}
        names = native.operation_output_names(request, 2, 3)
        self.assertTrue(assembly.output_names(2) <= names)
        self.assertIn("call-000.observation.json", names)
        self.assertIn("owned-workspace-002-output.bin", names)
        self.assertNotIn("compiled.elf", names)
        for modules, calls in ((1, 3), (2, 1), (2, 4), (True, 3)):
            with self.subTest(modules=modules, calls=calls), self.assertRaises(ValueError):
                native.operation_output_names(request, modules, calls)

    def test_bridge_binds_full_original_artifact_and_only_candidate_operation(self):
        context = {"id": "ctx-model", "sha256": "a" * 64}
        raw = json.dumps(assembly.input_example(), indent=2).encode() + b"\n"
        arguments = {"context": context, "change": {"kind": "import", "format": assembly.FORMAT,
                                                   "source": reference(raw)}}
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_candidate",
                   "arguments": arguments, "profile_sha256": "b" * 64, "catalog_sha256": "c" * 64}
        request["request_sha256"] = sha256(bridge.agent_wire(request)).hexdigest()
        checked = bridge._original_worker(native.wire(request), context, assembly.OPERATION)
        bridge._payload_binding(checked, raw)
        with self.assertRaises(ValueError):
            bridge._payload_binding(checked, wire(assembly.input_example()))
        with self.assertRaises(ValueError):
            bridge._original_worker(native.wire(request), context, "graph_admit")
        request["tool"] = "hia_verify"
        request["arguments"] = {"context": context, "candidate": reference(b"Core"),
                                "subject": {"kind": "core"}, "claims": ["core_admission"]}
        request.pop("request_sha256")
        request["request_sha256"] = sha256(bridge.agent_wire(request)).hexdigest()
        with self.assertRaises(ValueError):
            bridge._original_worker(native.wire(request), context, assembly.OPERATION)

    def test_unselected_service_refuses_before_any_host_or_Core_fallback(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected
        service = types.SimpleNamespace(word64_workspace=None, complete_pipeline_source=None,
                                        typed_workspace=None)
        args = {"change": {"kind": "import", "format": assembly.FORMAT,
                          "source": reference(b"unread")}}
        with patch("hepta.hia_agent_assembly.assemble_program_with_map",
                   side_effect=AssertionError("host assembly fallback")), \
             patch("hepta.hia_agent_service._admit_raw_core_artifact",
                   side_effect=AssertionError("Core import fallback")):
            with self.assertRaises(AgentRejected) as caught:
                HIAAgentService._hia_candidate(service, args)
        self.assertEqual(caught.exception.code, "E_HIA_WORD64_WORKSPACE_PROFILE")


class ModelOriginalFiles:
    """In-memory retained witnesses, explicitly without current kernel custody."""
    path = Path("/inert/model-native-originals")

    def __init__(self, files, identities):
        self.files, self.identities = files, identities
        self.read_names = []

    def capture_file(self, path, limit):
        path = Path(path)
        if path.parent != self.path or path.name not in self.files:
            raise ValueError("model read escaped its closed fixture")
        raw = self.files[path.name]
        if type(raw) is not bytes or not 0 < len(raw) <= limit:
            raise ValueError("model fixture byte bound differs")
        self.read_names.append(path.name)
        identity = self.identities.get(path.name,
            (7, 9999, stat.S_IFREG | 0o400, 1000, 1000, 1, len(raw), 10, 11))
        return native._Capture(path, raw, identity)


def model_originals():
    raw = wire(assembly.input_example())
    producer = model_producer_binding()
    source = assembly.capture_input(raw, entry="entry", target="x86_64-unknown-linux-gnu")
    with representation.model_producer() as (frontend, calls):
        represented = representation.represent(frontend)
    if calls != [item.source for item in source.modules]:
        raise AssertionError("model source fixture differs from issued example")
    binding = {"schema": "model-only-not-an-owner-receipt", "child": {"pid": 200, "start_ticks": 10}}
    request = {"operation": assembly.OPERATION, "entry": "entry", "selection": {"model": True},
        "assembly": {"source_format": assembly.FORMAT, "module_count": 2, "producer": producer},
        "workspace": {"name": "workspace.json", **assembly.pin(raw)}}
    files = {"workspace.json": raw,
        "assembly-producer.before.json": wire(producer), "assembly-producer.after.json": wire(producer),
        "assembly-manifest.json": represented.manifest_json,
        "assembly-facts.bin": represented.facts, "assembly-budgets.json": represented.budgets_json,
        "represented-workspace.json": represented.workspace}
    identities, observations = {}, []
    for index, captured in enumerate(represented.modules):
        stem = "assembly-%03d" % index
        for suffix, content in (
                (".source.bin", captured.submitted.source),
                (".imports.json", captured.submitted.imports_json),
                (".exports.json", captured.submitted.exports_json),
                (".core.json", captured.core), (".positions.bin", captured.positions),
                (".producer-before.json", captured.producer_before),
                (".producer-after.json", captured.producer_after)):
            files[stem + suffix] = content
        initial_output, initial_workspace = assembly.native_initials(captured.submitted.source)
        output = captured.core + initial_output[len(captured.core):]
        scratch = bytearray(initial_workspace)
        struct.pack_into("<Q", scratch, 144, len(captured.positions) // 128)
        scratch[65536:65536 + len(captured.positions)] = captured.positions
        bodies = {"output": output, "workspace": bytes(scratch)}
        before = {"schema": "hepta.audit.installed-word64-assembly-call.v1",
            "sequence": index, "role": "assembly-core", "ABI": "classic-six-C-arguments",
            "producer": producer["producer"], "owner_binding_sha256": assembly.owner_binding_digest(binding),
            "source_sha256": sha256(captured.submitted.source).hexdigest(),
            "source_bytes": len(captured.submitted.source), "output_bytes": len(initial_output),
            "workspace_bytes": len(initial_workspace),
            "output_initial_sha256": sha256(initial_output).hexdigest(),
            "workspace_initial_sha256": sha256(initial_workspace).hexdigest(),
            "actual_backings_disjoint": True}
        for role in ("output", "workspace"):
            name = "owned-workspace-%03d-%s.bin" % (index + 1, role)
            files[name] = b"\xa7" * 16 + bodies[role] + b"\x7a" * 16
            identity = (7, 2000 + index * 2 + int(role == "workspace"), stat.S_IFREG | 0o600,
                        1000, 1000, 1, len(files[name]), 10, 11)
            identities[name] = identity
            before[role + "_storage"] = name
            before[role + "_identity"] = dict(zip(
                ("dev", "ino", "mode", "uid", "gid", "nlink", "size"), identity[:7], strict=True))
        row = {**before, "core_u32": len(captured.core), "full_RAX_zero_extended_u32": True,
            "source_unchanged": True, "guards_unchanged": True, "RX_bytes_unchanged": True,
            "native_started_ns": 2 + 2 * index, "native_finished_ns": 3 + 2 * index,
            "output_sha256": sha256(bodies["output"]).hexdigest(),
            "workspace_sha256": sha256(bodies["workspace"]).hexdigest()}
        files[stem + ".request.json"] = wire(before)
        files[stem + ".observation.json"] = wire(row)
        observations.append(row)
    assembly_report = {"schema": assembly.REPORT_SCHEMA, "operation": assembly.OPERATION,
        "source": assembly.pin(raw), "workspace": assembly.pin(represented.workspace),
        "manifest": assembly.pin(represented.manifest_json), "producer": producer,
        "owner_binding_sha256": assembly.owner_binding_digest(binding),
        "completed_native_calls": 2, "observations": observations,
        "whole_Core_admission_checked": False, "target_executed": False,
        "machine_refinement_proved": False, "historical_owner_qualification_transferred": False}
    files["assembly-report.json"] = wire(assembly_report)
    compiler = {"schema": native.NATIVE_SCHEMA, "status": "RETURNED_AWAITING_PARENT_ADMISSION",
        "request_sha256": "a" * 64, "process_binding_sha256": assembly.owner_binding_digest(binding),
        "selection": request["selection"], "source_unchanged": True, "target_executed": False,
        "ordinary_Worker_or_MCP_admission": False, "completed_native_calls": 1,
        "observations": [{"model_graph_record": "not a qualified native call"}],
        "events": [], "result": {"started_ns": 10, "completed_ns": 11, "module_count": 2}}
    combined = assembly.wrap_native_result(compiler, assembly_report)
    return {"files": files, "identities": identities, "request": request, "native_report": combined,
            "binding": binding, "process": {"started_ns": 1}, "exit_ns": 12, "source": raw,
            "producer": producer, "workspace": represented.workspace}


class AssemblyRetainedRelationControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Full-sized 8 MiB backing fixtures are allocated once, never mmap'ed.
        cls.original = model_originals()

    def fixture(self):
        return deepcopy(self.original)

    def review(self, fixture):
        originals = ModelOriginalFiles(fixture["files"], fixture["identities"])
        result = assembly.reconcile_representation(originals, fixture["request"], fixture["native_report"],
            fixture["binding"], fixture["process"], fixture["exit_ns"], fixture["source"],
            expected_producer=fixture["producer"], retained=True)
        return result, originals

    def update_observation(self, fixture, index, field, value):
        row = fixture["native_report"]["assembly"]["observations"][index]
        row[field] = value
        fixture["files"]["assembly-%03d.observation.json" % index] = wire(row)
        fixture["files"]["assembly-report.json"] = wire(fixture["native_report"]["assembly"])

    def test_complete_native_byte_relation_reads_every_full_assembly_backing(self):
        fixture = self.fixture()
        result, originals = self.review(fixture)
        self.assertEqual(result["workspace"], fixture["workspace"])
        self.assertEqual(result["assembly_calls"], 2)
        self.assertIs(result["retained_originals_only"], True)
        self.assertTrue(assembly.output_names(2) <= set(originals.read_names))
        self.assertEqual(result["compiler"], fixture["native_report"]["compiler"])
        self.assertFalse(result["manifest"]["claims"]["whole_Core_admission_checked"])
        self.assertFalse(result["manifest"]["claims"]["native_process_custody_proved"])
        self.assertFalse(result["manifest"]["claims"]["installed_MCP_profile_qualified"])


    def test_changed_full_backing_tail_guard_or_physical_identity_is_refused(self):
        name = "owned-workspace-001-output.bin"
        for change in ("unused-tail", "guard", "physical-owner", "physical-size"):
            fixture = self.fixture()
            if change in ("unused-tail", "guard"):
                raw = fixture["files"][name]
                if change == "unused-tail":
                    fixture["files"][name] = raw[:-17] + bytes([raw[-17] ^ 1]) + raw[-16:]
                else:
                    fixture["files"][name] = raw[:-1] + b"\x00"
            else:
                identity = list(fixture["identities"][name])
                identity[3 if change == "physical-owner" else 6] += 1
                fixture["identities"][name] = tuple(identity)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.review(fixture)

    def test_module_source_visibility_positions_and_Core_originals_are_bound(self):
        for name in ("assembly-000.source.bin", "assembly-000.imports.json",
                     "assembly-001.exports.json", "assembly-000.positions.bin",
                     "assembly-000.core.json"):
            fixture = self.fixture()
            raw = fixture["files"][name]
            fixture["files"][name] = raw[:-1] + bytes([raw[-1] ^ 1])
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.review(fixture)

    def test_original_envelope_whitespace_cannot_be_replaced_by_canonical_JSON(self):
        fixture = self.fixture()
        original = fixture["source"]
        fixture["files"]["workspace.json"] = json.dumps(json.loads(original), indent=2).encode()
        self.assertNotEqual(fixture["files"]["workspace.json"], original)
        with self.assertRaisesRegex(ValueError, "original assembly envelope bytes changed"):
            self.review(fixture)

    def test_derived_workspace_requires_exact_original_representation(self):
        fixture = self.fixture()
        raw = fixture["files"]["represented-workspace.json"]
        fixture["files"]["represented-workspace.json"] = json.dumps(json.loads(raw), indent=2).encode()
        self.assertNotEqual(fixture["files"]["represented-workspace.json"], raw)
        with self.assertRaisesRegex(ValueError, "exact representation"):
            self.review(fixture)

    def test_manifest_cannot_promote_representation_to_admission_or_qualification(self):
        for field in ("native_graph_resolution_performed", "whole_Core_admission_checked",
                      "machine_refinement_proved", "generated_target_executed",
                      "native_process_custody_proved", "installed_MCP_profile_qualified"):
            fixture = self.fixture()
            manifest = json.loads(fixture["files"]["assembly-manifest.json"])
            manifest["claims"][field] = True
            fixture["files"]["assembly-manifest.json"] = wire(manifest)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "manifest differs"):
                self.review(fixture)


    def test_installed_frontend_source_image_and_original_producer_bytes_are_bound(self):
        fixture = self.fixture()
        fixture["request"]["assembly"]["producer"] = deepcopy(fixture["request"]["assembly"]["producer"])
        fixture["request"]["assembly"]["producer"]["producer"]["image_sha256"] = "f" * 64
        with self.assertRaises(ValueError):
            self.review(fixture)
        for name in ("assembly-producer.before.json", "assembly-producer.after.json",
                     "assembly-000.producer-before.json", "assembly-001.producer-after.json"):
            fixture = self.fixture()
            value = json.loads(fixture["files"][name])
            if "producer" in value:
                value["producer"]["source_sha256"] = "e" * 64
            else:
                value["source_sha256"] = "e" * 64
            fixture["files"][name] = wire(value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.review(fixture)

    def test_combined_result_cannot_change_graph_request_selection_or_call_counts(self):
        for field, value in (("request_sha256", "0" * 64), ("process_binding_sha256", "0" * 64),
                             ("selection", {"another": True}), ("completed_native_calls", 2),
                             ("completed_native_calls", True), ("target_executed", True)):
            fixture = self.fixture()
            fixture["native_report"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.review(fixture)
        fixture = self.fixture()
        fixture["native_report"]["compiler"]["completed_native_calls"] = True
        with self.assertRaises(ValueError):
            self.review(fixture)

    def test_all_assembly_calls_must_precede_the_original_graph_in_the_owner_interval(self):
        for index, field, value in ((0, "native_started_ns", 0),
                                    (0, "native_finished_ns", 11),
                                    (1, "native_started_ns", 2),
                                    (1, "native_finished_ns", True)):
            fixture = self.fixture()
            self.update_observation(fixture, index, field, value)
            with self.subTest(index=index, field=field, value=value), self.assertRaises(ValueError):
                self.review(fixture)
        fixture = self.fixture()
        fixture["process"]["started_ns"] = 4
        with self.assertRaises(ValueError):
            self.review(fixture)

    def test_omitted_reordered_or_open_call_records_are_refused(self):
        for change in ("missing", "reordered", "extra-field"):
            fixture = self.fixture()
            report = fixture["native_report"]["assembly"]
            if change == "missing":
                report["observations"].pop()
            elif change == "reordered":
                report["observations"].reverse()
            else:
                report["observations"][0]["claimed_qualification"] = True
            fixture["files"]["assembly-report.json"] = wire(report)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.review(fixture)
        fixture = self.fixture()
        del fixture["files"]["assembly-001.observation.json"]
        with self.assertRaises(ValueError):
            self.review(fixture)

    def test_retained_reader_is_inert_even_when_native_and_owner_entries_are_forbidden(self):
        fixture = self.fixture()
        with patch.object(assembly, "represent_in_owner", side_effect=AssertionError("new assembly entry")), \
             patch.object(native, "admit_assembly_in_owned_process", side_effect=AssertionError("new owner")), \
             patch("hepta.hia_assembly_core_native.NativeAssemblyCoreFrontend.render_with_positions",
                   side_effect=AssertionError("native image")), \
             representation.forbidden_implicit_paths():
            checked, _ = self.review(fixture)
        self.assertIs(checked["retained_originals_only"], True)
        self.assertEqual(checked["workspace"], fixture["workspace"])


class AssemblyCandidateBindingControls(unittest.TestCase):
    """Real artifact-kind/hash custody; native owner results are explicit models."""

    def setUp(self):
        import tempfile
        from contextlib import ExitStack
        from hepta.hia_agent_store import AgentStore
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-assembly-binding-")
        self.addCleanup(self.temporary.cleanup)
        self.store = AgentStore(Path(self.temporary.name) / "state")
        self.addCleanup(self.store.close)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.canonical = b"model-canonical-Core-not-a-native-qualification"
        self.original = json.dumps(assembly.input_example(), indent=2).encode() + b"\n"
        self.workspace = wire(representation.WORKSPACE)
        self.context_ref = {"id": "model-context", "sha256": "a" * 64}
        self.context = {"word64_workspace_entry": "entry"}
        self.producer = model_producer_binding()
        self.installed = {"model": "not-installed-owner-custody"}
        self.service = types.SimpleNamespace(store=self.store, identities={"model": "installation"},
            word64_workspace=types.SimpleNamespace(original=object()))
        self.source_ref = self.store.put(self.original, "input")
        self.graph_ref = self.store.json({"model": "not-an-owner-receipt"}, "model-observation")
        self.manifest = b"model-representation-manifest"
        self.record = {"schema": assembly.BINDING_SCHEMA, "context": self.context_ref,
            "source_format": assembly.FORMAT, "source": self.source_ref,
            "source_sha256": sha256(self.original).hexdigest(),
            "workspace_sha256": sha256(self.workspace).hexdigest(), "entry": "entry",
            "canonical_core_sha256": sha256(self.canonical).hexdigest(),
            "graph_receipt": self.graph_ref, "assembly_producer": self.producer,
            "representation_manifest_sha256": sha256(self.manifest).hexdigest(),
            "installed_binding": self.installed, "installation": self.service.identities,
            "producer_profile": PROFILE, "target_executed": False, "independent_refinement_proved": False}
        self.record["workspace"] = self.store.put(self.workspace, "installed-word64-derived-workspace",
            agent._assembly_workspace_metadata(self.service, self.context_ref, self.record))
        self.observation = {"original_worker_request": {"tool": "hia_candidate", "arguments": {
            "change": {"kind": "import", "format": assembly.FORMAT, "source": self.source_ref}}},
            "checked": {"workspace_raw": self.workspace, "assembly_producer": self.producer,
                        "program": "model program, not an admitted result"},
            "files": {"native/assembly-manifest.json": self.manifest},
            "record": {"model": "not-an-owner-receipt"}}
        self.stack.enter_context(patch.object(agent, "current_binding", return_value=self.installed))
        self.stack.enter_context(patch.object(agent, "check_current", return_value=None))
        self.stack.enter_context(patch.object(agent, "_context", return_value=self.context))
        self.stack.enter_context(patch.object(assembly, "producer_binding", return_value=self.producer))
        self.reader = self.stack.enter_context(patch.object(agent, "_read_observation",
            side_effect=lambda *args, **kwargs: deepcopy(self.observation)))
        self.owner = self.stack.enter_context(patch.object(agent, "_operation",
            side_effect=AssertionError("read-only binding test launched an owner")))

    def issue(self, record=None):
        value = self.record if record is None else record
        binding = self.store.json(value, "installed-word64-binding")
        return self.store.put(self.canonical, "core", {"schema": agent.CANDIDATE_SCHEMA,
            "context": self.context_ref, "word64_workspace_binding": binding,
            "installation": self.service.identities})

    def inspect(self, record=None):
        return agent.candidate_inputs(self.service, self.issue(record),
            self.context_ref, fresh_admission=False)

    def metadata_for(self, record):
        return agent._assembly_workspace_metadata(self.service, self.context_ref, record)

    def test_issued_original_artifact_and_special_derived_kind_rejoin_exactly(self):
        info = self.inspect()
        self.assertEqual(info["workspace_raw"], self.workspace)
        self.assertEqual(info["record"]["source"], self.source_ref)
        self.assertEqual(info["record"]["source_sha256"], sha256(self.original).hexdigest())
        self.assertNotEqual(sha256(self.original).hexdigest(), sha256(wire(assembly.input_example())).hexdigest())
        self.assertEqual(info["record"]["workspace_sha256"], sha256(self.workspace).hexdigest())
        self.assertIsNone(info["fresh_graph_receipt"])
        self.owner.assert_not_called()
        self.reader.assert_called_once_with(self.service, self.graph_ref, self.context_ref,
            self.original, "entry", assembly.OPERATION, canonical=self.canonical)

    def test_same_Core_different_original_JSON_ref_or_source_SHA_is_not_interchangeable(self):
        alternate = wire(assembly.input_example())
        self.assertEqual(json.loads(alternate), json.loads(self.original))
        alternate_ref = self.store.put(alternate, "input")
        for mode in ("ref-only", "hash-only", "ref-and-hash"):
            record = deepcopy(self.record)
            if mode != "hash-only":
                record["source"] = alternate_ref
            if mode != "ref-only":
                record["source_sha256"] = sha256(alternate).hexdigest()
            record["workspace"] = self.store.put(self.workspace, "installed-word64-derived-workspace",
                                                 self.metadata_for(record))
            self.reader.reset_mock()
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.inspect(record)
            if mode != "ref-and-hash":
                self.reader.assert_not_called()
        self.owner.assert_not_called()

    def test_derived_workspace_cannot_be_substituted_by_input_or_foreign_metadata(self):
        for kind, metadata in (("input", {}), ("installed-word64-derived-workspace", {}),
                               ("installed-word64-derived-workspace", {
                                   **self.metadata_for(self.record), "installation": {"foreign": True}})):
            record = deepcopy(self.record)
            record["workspace"] = self.store.put(self.workspace, kind, metadata)
            self.reader.reset_mock()
            with self.subTest(kind=kind, metadata=metadata), self.assertRaises(ValueError):
                self.inspect(record)
            self.reader.assert_not_called()

    def test_source_hash_is_not_the_derived_workspace_hash(self):
        record = deepcopy(self.record)
        record["source_sha256"] = record["workspace_sha256"]
        record["workspace"] = self.store.put(self.workspace, "installed-word64-derived-workspace",
                                             self.metadata_for(record))
        self.assertNotEqual(record["source_sha256"], self.record["source_sha256"])
        with self.assertRaises(ValueError):
            self.inspect(record)
        self.reader.assert_not_called()

    def test_binding_fields_and_proof_flags_cannot_change(self):
        changes = (("target_executed", True), ("independent_refinement_proved", True),
            ("source_format", "core-workspace-json.v1"), ("entry", "another"),
            ("canonical_core_sha256", "f" * 64), ("installation", {"another": True}),
            ("installed_binding", {"another": True}), ("producer_profile", "other-profile"),
            ("extra_authority", True))
        for field, value in changes:
            record = deepcopy(self.record)
            record[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.inspect(record)
        record = deepcopy(self.record)
        record["assembly_producer"]["producer"]["image_sha256"] = "f" * 64
        with self.assertRaises(ValueError):
            self.inspect(record)

    def test_original_request_and_retained_manifest_must_match_the_binding(self):
        for change in ("tool", "format", "source-ref", "workspace-bytes", "manifest", "producer"):
            original = deepcopy(self.observation)
            if change == "tool":
                self.observation["original_worker_request"]["tool"] = "hia_verify"
            elif change == "format":
                self.observation["original_worker_request"]["arguments"]["change"]["format"] = "core-workspace-json.v1"
            elif change == "source-ref":
                self.observation["original_worker_request"]["arguments"]["change"]["source"] = self.store.put(
                    self.original + b" ", "input")
            elif change == "workspace-bytes":
                self.observation["checked"]["workspace_raw"] += b"\n"
            elif change == "manifest":
                self.observation["files"]["native/assembly-manifest.json"] += b"\n"
            else:
                self.observation["checked"]["assembly_producer"] = {"foreign": True}
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.inspect()
            self.observation = original

    def test_candidate_replay_rechecks_diagnostic_relation_and_exact_original_source(self):
        candidate = self.issue()
        binding = self.store.get(candidate, kind="core")[1]["word64_workspace_binding"]
        diagnostic = {"assembly_derived_relation": agent._assembly_relation(self.record),
            "word64_workspace_binding": binding, "core_sha256": sha256(self.canonical).hexdigest(),
            "core_admitted": True, "target_executed": False, "behavior_equivalence_proved": False}
        result = {"candidate": candidate, "diagnostics": self.store.json(diagnostic, "candidate-diagnostic")}
        args = {"context": self.context_ref, "change": {"kind": "import", "format": assembly.FORMAT,
                                                        "source": self.source_ref}}
        agent.replay(self.service, "hia_candidate", result, args)
        bad = deepcopy(diagnostic)
        bad["assembly_derived_relation"]["source_sha256"] = "f" * 64
        result["diagnostics"] = self.store.json(bad, "candidate-diagnostic")
        with self.assertRaises(ValueError):
            agent.replay(self.service, "hia_candidate", result, args)
        result["diagnostics"] = self.store.json(diagnostic, "candidate-diagnostic")
        args["change"]["source"] = self.store.put(wire(assembly.input_example()), "input")
        with self.assertRaises(ValueError):
            agent.replay(self.service, "hia_candidate", result, args)
        self.owner.assert_not_called()


    def test_same_Core_content_keeps_old_and_assembly_candidate_metadata_separate(self):
        assembly_candidate = self.issue()
        old_source = self.store.put(self.workspace, "input")
        old_record = {key: deepcopy(self.record[key]) for key in (
            "context", "entry", "canonical_core_sha256", "graph_receipt", "installed_binding",
            "installation", "producer_profile", "target_executed", "independent_refinement_proved")}
        old_record.update(schema=agent.BINDING_SCHEMA, workspace=old_source,
                          workspace_sha256=sha256(self.workspace).hexdigest())
        old_binding = self.store.json(old_record, "installed-word64-binding")
        old_candidate = self.store.put(self.canonical, "core", {"schema": agent.CANDIDATE_SCHEMA,
            "context": self.context_ref, "word64_workspace_binding": old_binding,
            "installation": self.service.identities})
        self.assertEqual(assembly_candidate["sha256"], old_candidate["sha256"])
        self.assertNotEqual(assembly_candidate["id"], old_candidate["id"])
        self.assertNotEqual(assembly_candidate["uri"], old_candidate["uri"])
        assembly_metadata = self.store.get(assembly_candidate, kind="core")[1]
        old_metadata = self.store.get(old_candidate, kind="core")[1]
        self.assertNotEqual(assembly_metadata["word64_workspace_binding"], old_binding)
        self.assertEqual(old_metadata["word64_workspace_binding"], old_binding)
        self.assertEqual(self.store.get_json(old_binding, kind="installed-word64-binding")[0], old_record)
        self.assertEqual(self.inspect()["record"], self.record)


class AssemblySelectedDiscoveryControls(unittest.TestCase):
    def setUp(self):
        from contextlib import ExitStack
        from hepta.hia_language_registry import language_registry
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.selected = object.__new__(InstalledWord64Selection)
        self.checks = []
        self.selected.check_selection = lambda: self.checks.append("model-selection-checked")
        self.description = {"codegen_backend": "model-installed-word64-not-qualified",
            "assembly_workspace_frontend": {**assembly.input_profile(), "producer": model_producer_binding()}}
        self.selected.description = lambda: deepcopy(self.description)
        self.stack.enter_context(patch.object(agent, "check_current", return_value=self.selected))
        self.stack.enter_context(patch("hepta.hia_installed_word64_workspace_selection.selected_word64_workspace",
                                      return_value=self.selected))
        self.stack.enter_context(patch("hepta.hia_agent_assembly._native_assembly_selection", return_value=None))
        self.stack.enter_context(patch("hepta.hia_agent_assembly._native_assembly_renderer_selection", return_value=None))
        self.stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("discovery launched an owner")))
        self.registry = language_registry()
        self.bodies = agent.profile_bodies(types.SimpleNamespace(identities={"model": True},
                                                               catalog_sha256="a" * 64))
        self.profiles = {name: "model-profile-" + name for name in self.bodies}
        self.artifacts = {name: reference(wire(body), "model-" + name) for name, body in self.bodies.items()}

    def project(self, bodies=None):
        from hepta.hia_language_registry import selected_capabilities
        return selected_capabilities(registry=self.registry, bodies=self.bodies if bodies is None else bodies,
            profiles=self.profiles, profile_artifacts=self.artifacts, target_execution_permitted=False)

    def test_issued_frontend_describes_exact_installed_source_and_both_import_formats(self):
        result = self.project()
        self.assertEqual(result["frontend"]["source_formats"], ["core-workspace-json.v1", assembly.FORMAT])
        self.assertEqual(result["frontend"]["assembly_core_schemas"],
                         ["hepta.hia.program.v8", "hepta.hia.program.v9"])
        self.assertEqual(result["frontend"]["native_assembly_binding"],
                         self.description["assembly_workspace_frontend"]["producer"]["producer"])
        self.assertIs(result["frontend"]["native_assembly_core_selected"], True)
        self.assertEqual(result["frontend"]["assembly_source_positions_owner"], "hia-native")
        self.assertIs(result["frontend"]["native_assembly_renderer_selected"], False)
        self.assertIs(result["execution"]["selected_profile_permits_target_execution"], False)
        self.assertIs(result["execution"]["execution_authority_granted"], False)
        self.assertEqual(self.checks, ["model-selection-checked"])
        self.assertEqual(self.registry["capability_layers"]["frontend"]["native_assembly_workspace"],
                         assembly.input_profile())

    def test_forged_profile_format_order_or_installed_image_is_refused(self):
        for field, value in (("profile", "other-profile"),
                            ("candidate_import_formats", [assembly.FORMAT, "core-workspace-json.v1"]),
                            ("candidate_import_format", assembly.FORMAT),
                            ("assembly_workspace_frontend", {"producer": "claimed"})):
            bodies = deepcopy(self.bodies)
            bodies["backend"][field] = value
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                self.project(bodies)
        for selected in (None, types.SimpleNamespace(description=lambda: self.description)):
            with patch("hepta.hia_installed_word64_workspace_selection.selected_word64_workspace",
                       return_value=selected), self.assertRaises(RuntimeError):
                self.project()

    def test_assembly_scope_cannot_borrow_an_ambient_frontend_or_renderer(self):
        for name in ("_native_assembly_selection", "_native_assembly_renderer_selection"):
            with patch("hepta.hia_agent_assembly." + name, return_value=object()), \
                 self.assertRaisesRegex(RuntimeError, "ambient helper"):
                self.project()

    def test_issued_assembly_example_is_complete_fresh_and_not_an_admission(self):
        first = agent.discovery_examples()
        self.assertEqual(first["assembly_workspace"], assembly.input_example())
        self.assertEqual(first["assembly_change_format"], assembly.FORMAT)
        self.assertIs(first["assembly_import_retains_source_to_derived_workspace_relation"], True)
        self.assertFalse(first["examples_admitted_or_executed"])
        self.assertFalse(first["generated_target_execution"])
        first["assembly_workspace"]["modules"].clear()
        self.assertEqual(len(agent.discovery_examples()["assembly_workspace"]["modules"]), 2)


class AssemblyExistingBoundaryControls(unittest.TestCase):
    def test_original_Core_graph_and_full_compile_keep_distinct_complete_output_inventories(self):
        request = {"schema": native.OPERATION_SCHEMA, "operation": "graph_admit"}
        graph = native.operation_output_names(request, 2, 1)
        self.assertIn("graph.result.bin", graph)
        self.assertIn("call-000.observation.json", graph)
        self.assertNotIn("assembly-report.json", graph)
        self.assertNotIn("expected-core.json", graph)
        self.assertNotIn("compiled.elf", graph)
        request["operation"] = "full_compile"
        compiled = native.operation_output_names(request, 2, 6)
        self.assertEqual(compiled, native.closed_output_names(2, 6) | {"expected-core.json"})
        self.assertIn("compiled.elf", compiled)
        self.assertNotIn("assembly-report.json", compiled)
        for index in range(6):
            self.assertIn("call-%03d.observation.json" % index, compiled)
        for operation, count in (("graph_admit", 3), ("full_compile", 3)):
            request["operation"] = operation
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                native.operation_output_names(request, 2, count)

    def test_new_source_is_bound_by_both_package_and_native_implementation_rosters(self):
        from hepta.hia_installed_word64_workspace_selection import PACKAGE_FILES
        required = {"hepta/hia_installed_word64_assembly.py", "hepta/hia_assembly_workspace_native.py",
                    "hepta/hia_assembly_core_native.py", "hepta/hia_assembly_source_positions.py"}
        self.assertTrue(required <= set(PACKAGE_FILES))
        self.assertTrue(required <= set(native.IMPLEMENTATION_FILES))
        for relative in required:
            self.assertTrue((ROOT / relative).is_file(), relative)
        roster = ast.parse((ROOT / "tools/hia_selfhost_contract.py").read_text(encoding="utf-8"))
        literals = {node.value for node in ast.walk(roster) if isinstance(node, ast.Constant)
                    and type(node.value) is str}
        self.assertIn("tests/test_hia_installed_word64_assembly.py", literals)

    def test_existing_child_limits_and_empty_helper_scope_are_not_expanded(self):
        from hepta.hia_installed_word64_workspace_selection import BUDGETS, ENTRY_PROTOCOL, SCOPE
        self.assertEqual((native.QUALIFICATION_SECONDS, native.CLEANUP_SECONDS,
                          native.MAX_OUTPUT_FILES, native.MAX_CALLS), (20, 3, 1024, 192))
        self.assertEqual(BUDGETS, {"native_stage_seconds": 20, "native_cleanup_seconds": 3,
            "native_cpu_seconds": 10, "native_address_space_bytes": 256 << 20,
            "native_stack_bytes": 8 << 20, "native_core_bytes": 0,
            "external_Worker_seconds": 120, "external_transport_seconds": 180})
        self.assertEqual(ENTRY_PROTOCOL["source_format"], "core-workspace-json.v1")
        self.assertEqual(ENTRY_PROTOCOL["parameters"], ["readbuf", "mutbuf", "mutbuf"])
        self.assertEqual(ENTRY_PROTOCOL["returns"], ["u32"])
        self.assertFalse(SCOPE["generated_target_execution"])
        selection = ast.parse((ROOT / "hepta/hia_installed_word64_workspace_selection.py").read_text())
        chosen = next(node for node in selection.body
                      if isinstance(node, ast.ClassDef) and node.name == "InstalledWord64Selection")
        checked = next(node for node in chosen.body
                       if isinstance(node, ast.FunctionDef) and node.name == "check_selection")
        original_empty = ast.parse("native_helpers_identity() == {}", mode="eval").body
        self.assertTrue(any(ast.dump(node) == ast.dump(original_empty) for node in ast.walk(checked)))


if __name__ == "__main__":
    unittest.main()
