"""Source-prepared controls for the explicit upstream representation adapter.

Model tests exercise host framing, provenance and refusals without mapping a
native image. They are not native qualification. Actual native controls live in
the already gated AssemblyCoreNativeTests and reuse its original cold fixture.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import struct
import unittest
from unittest.mock import patch

from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_assembly_workspace_native import (
    AssemblyModuleSource, AssemblyWorkspaceRejected, represent_assembly_workspace,
    MAX_RETAINED_BYTES,
)
from hepta.hia_program_tools import decode_json_reference, HIAEditRejected
from hepta import hia_core_module_graph_native as graph
from hepta import hia_word64_workspace_protocol as protocol

APP = "hia-asm.v2 hepta.hia.program.v9 app\nfn entry(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)\nblock start(*)\n  copied:u32 = call copy_word(source,target,result)\n  ret(copied)\nend\n".encode()
WORD = "hia-asm.v2 hepta.hia.program.v9 word\nfn copy_word(source:readbuf,target:mutbuf,result:mutbuf) -> (u32) effects(read,write,trap) entry(start)\nblock start(*)\n  zero:usize = const 0\n  word:u64 = buffer.load.u64.le(source,zero)\n  _ = buffer.store.u64.le(target,zero,word)\n  _ = buffer.store.u64.be(result,zero,word)\n  copied:u32 = const 8\n  ret(copied)\nend\n".encode()
WORKSPACE = json.loads("{\"schema\":\"hepta.hia.core-workspace.v1\",\"entry\":\"app\",\"modules\":[{\"core\":{\"schema\":\"hepta.hia.program.v9\",\"module\":\"app\",\"functions\":[{\"name\":\"entry\",\"params\":[{\"name\":\"source\",\"type\":\"readbuf\"},{\"name\":\"target\",\"type\":\"mutbuf\"},{\"name\":\"result\",\"type\":\"mutbuf\"}],\"returns\":[\"u32\"],\"effects\":[\"read\",\"write\",\"trap\"],\"entry\":\"start\",\"blocks\":[{\"id\":\"start\",\"params\":[{\"name\":\"source\",\"type\":\"readbuf\"},{\"name\":\"target\",\"type\":\"mutbuf\"},{\"name\":\"result\",\"type\":\"mutbuf\"}],\"ops\":[{\"op\":\"call\",\"args\":[\"source\",\"target\",\"result\"],\"out\":[{\"name\":\"copied\",\"type\":\"u32\"}],\"attrs\":{\"function\":\"copy_word\"}}],\"term\":{\"op\":\"ret\",\"values\":[\"copied\"]}}]}]},\"imports\":[{\"alias\":\"copy_word\",\"module\":\"word\",\"symbol\":\"copy_word\"}],\"exports\":[\"entry\"]},{\"core\":{\"schema\":\"hepta.hia.program.v9\",\"module\":\"word\",\"functions\":[{\"name\":\"copy_word\",\"params\":[{\"name\":\"source\",\"type\":\"readbuf\"},{\"name\":\"target\",\"type\":\"mutbuf\"},{\"name\":\"result\",\"type\":\"mutbuf\"}],\"returns\":[\"u32\"],\"effects\":[\"read\",\"write\",\"trap\"],\"entry\":\"start\",\"blocks\":[{\"id\":\"start\",\"params\":[{\"name\":\"source\",\"type\":\"readbuf\"},{\"name\":\"target\",\"type\":\"mutbuf\"},{\"name\":\"result\",\"type\":\"mutbuf\"}],\"ops\":[{\"op\":\"const\",\"args\":[],\"out\":[{\"name\":\"zero\",\"type\":\"usize\"}],\"attrs\":{\"value\":0}},{\"op\":\"buffer.load.u64.le\",\"args\":[\"source\",\"zero\"],\"out\":[{\"name\":\"word\",\"type\":\"u64\"}],\"attrs\":{}},{\"op\":\"buffer.store.u64.le\",\"args\":[\"target\",\"zero\",\"word\"],\"out\":[],\"attrs\":{}},{\"op\":\"buffer.store.u64.be\",\"args\":[\"result\",\"zero\",\"word\"],\"out\":[],\"attrs\":{}},{\"op\":\"const\",\"args\":[],\"out\":[{\"name\":\"copied\",\"type\":\"u32\"}],\"attrs\":{\"value\":8}}],\"term\":{\"op\":\"ret\",\"values\":[\"copied\"]}}]}]},\"imports\":[],\"exports\":[\"copy_word\"]}]}")
TARGET = "x86_64-unknown-linux-gnu"


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def modules():
    return (
        AssemblyModuleSource("app", "hia-asm.v2", "hepta.hia.program.v9", "app.hepta", APP,
            wire(WORKSPACE["modules"][0]["imports"]), wire(["entry"])),
        AssemblyModuleSource("word", "hia-asm.v2", "hepta.hia.program.v9", "word.hepta", WORD,
            wire([]), wire(["copy_word"])),
    )


def producer_identity(frontend):
    return wire(NativeHiaJsonImage._observation_identity(frontend))


def module_record(raw, namespace):
    # Model fixture only: one module-name record with an exact original span.
    # Production receives all original records from the real HIA frontend.
    start = raw.index(namespace.encode(), raw.index(b"program.v9") + len(b"program.v9"))
    end = start + len(namespace)
    missing = (1 << 64) - 1
    return struct.pack("<16Q", 1, 1, missing, missing, missing, 0,
        start, end, start, end, 1, 0, missing, missing, missing, missing)


@contextmanager
def forbidden_implicit_paths():
    with ExitStack() as stack:
        for target in (
            "hepta.hia_agent_assembly._parse_assembly_document",
            "hepta.hia_agent_assembly.assemble_program",
            "hepta.hia_program.verify_program",
            "hepta.hia_core_module_graph_native.verify_program",
            "hepta.hia_word64_workspace_protocol.verify_program",
            "hepta.hia_core_module_graph_native.decode_json",
            "hepta.hia_core_module_graph_native.bounded_json_wire",
            "hepta.hia_json_decode.decode_hia_json",
            "hepta.hia_json_preflight.preflight_hia_json",
            "hepta.hia_core_module_graph_native.NativeCoreModuleGraph.run",
        ):
            stack.enter_context(patch(target, side_effect=AssertionError("implicit path entered: " + target)))
        yield


@contextmanager
def model_producer(transform=None):
    frontend = object.__new__(NativeAssemblyCoreFrontend)
    frontend._admitted_source_sha256 = "1" * 64
    frontend.admitted_manifest_sha256 = "2" * 64
    frontend.image_sha256 = "3" * 64
    calls = []

    def render(owner, raw):
        if owner is not frontend:
            raise AssertionError("representation owner changed")
        index = len(calls)
        calls.append(raw)
        core = deepcopy(WORKSPACE["modules"][index]["core"])
        namespace = ("app", "word")[index]
        core_raw, records = wire(core), module_record(raw, namespace)
        if transform is not None:
            core_raw, records = transform(index, core, core_raw, records, frontend)
        return core_raw, records

    with patch.object(NativeAssemblyCoreFrontend, "render_with_positions", render):
        with forbidden_implicit_paths():
            yield frontend, calls


def represent(selected_frontend, inputs=None, **changes):
    arguments = {"entry_module": "app", "entry": "entry", "target": TARGET,
                 "frontend": selected_frontend, "expected_producer": producer_identity(selected_frontend)}
    arguments.update(changes)
    return represent_assembly_workspace(modules() if inputs is None else inputs, **arguments)


class AssemblyWorkspaceRepresentationTests(unittest.TestCase):
    def test_complete_two_module_representation_retains_every_original(self):
        with model_producer() as (frontend, calls):
            result = represent(frontend)
            identity = producer_identity(frontend)
        self.assertEqual(calls, [APP, WORD])
        self.assertEqual(json.loads(result.workspace), WORKSPACE)
        for capture, submitted in zip(result.modules, modules(), strict=True):
            self.assertEqual(capture.submitted, submitted)
            self.assertEqual(capture.producer_before, identity)
            self.assertEqual(capture.producer_after, identity)
            self.assertEqual(capture.positions, module_record(submitted.source, submitted.namespace))
            self.assertEqual(capture.position_records, 1)
        manifest = json.loads(result.manifest_json)
        self.assertEqual(manifest["workspace"]["sha256"], sha256(result.workspace).hexdigest())
        self.assertEqual(manifest["position_record_schema"], "hepta.hia.assembly-position-record.v2")
        self.assertEqual(manifest["representation_invocations_returned"], 2)
        for field in ("whole_Core_admission_checked", "native_graph_resolution_performed",
                      "machine_refinement_proved", "generated_target_executed",
                      "typed_consumer_requirements_checked", "installed_MCP_profile_qualified",
                      "native_process_custody_proved", "default_selection_changed"):
            self.assertIs(manifest["claims"][field], False)

    def reject_before_entry(self, inputs=None, **changes):
        with model_producer() as (frontend, calls):
            with self.assertRaises(AssemblyWorkspaceRejected) as caught:
                represent(frontend, inputs, **changes)
            self.assertEqual(calls, [])
            self.assertEqual(caught.exception.captures, ())
            return caught.exception

    def test_requires_actual_frontend_class_before_entry(self):
        self.reject_before_entry(frontend=object())

    def test_operator_identity_mismatch_before_entry(self):
        self.reject_before_entry(expected_producer=wire({
            "manifest_sha256": "0" * 64, "source_sha256": "1" * 64, "image_sha256": "3" * 64,
        }))

    def test_invalid_operator_identity_fields_before_entry(self):
        self.reject_before_entry(expected_producer=b'{"image_sha256":"0"}')

    def test_explicit_target_refusal_before_entry(self):
        error = self.reject_before_entry(target="aarch64-unknown-linux-gnu")
        self.assertEqual(error.code, "E_HIA_ASSEMBLY_WORKSPACE_TARGET")

    def test_mutable_or_empty_module_inventory_before_entry(self):
        self.reject_before_entry(list(modules()))
        self.reject_before_entry(())

    def test_format_header_mismatch_before_entry(self):
        inputs = (replace(modules()[0], source_format="hia-asm.v1"), modules()[1])
        self.reject_before_entry(inputs)

    def test_unknown_source_version_before_entry(self):
        inputs = (replace(modules()[0], source_format="hia-asm.v3"), modules()[1])
        self.reject_before_entry(inputs)

    def test_duplicate_module_namespace_before_entry(self):
        self.reject_before_entry((modules()[0], modules()[0]))

    def test_missing_entry_module_before_entry(self):
        self.reject_before_entry(entry_module="absent")

    def test_typed_consumer_contract_is_refused_without_erasure(self):
        row = dict(WORKSPACE["modules"][0]["imports"][0], params=["readbuf"])
        inputs = (replace(modules()[0], imports_json=wire([row])), modules()[1])
        error = self.reject_before_entry(inputs)
        self.assertEqual(error.code, "E_HIA_ASSEMBLY_WORKSPACE_INTERFACE")

    def test_alias_renaming_remains_outside_word64_profile(self):
        row = dict(WORKSPACE["modules"][0]["imports"][0], alias="renamed")
        inputs = (replace(modules()[0], imports_json=wire([row])), modules()[1])
        self.reject_before_entry(inputs)

    def test_duplicate_json_visibility_keys_before_entry(self):
        raw = b'[{"alias":"copy_word","alias":"x","module":"word","symbol":"copy_word"}]'
        self.reject_before_entry((replace(modules()[0], imports_json=raw), modules()[1]))

    def test_original_source_byte_bound_before_entry(self):
        inputs = (replace(modules()[0], source=APP + b" " * (1 << 20)), modules()[1])
        self.reject_before_entry(inputs)

    def test_worst_case_position_reservation_precedes_native_call(self):
        inputs = (replace(modules()[0], source=APP + b"#" + b"x" * (512 << 10)), modules()[1])
        self.reject_before_entry(inputs)


    def test_aggregate_input_exact_bound_reaches_original_field_checks(self):
        from hepta import hia_assembly_workspace_native as adapter
        inputs = modules()
        with model_producer() as (frontend, calls):
            bound = len(producer_identity(frontend)) + sum(
                len(raw) for item in inputs
                for raw in (item.source, item.imports_json, item.exports_json))
            # A small input-sized budget reaches every original _input check;
            # the separate full native-output reservation then refuses it.
            with patch.object(adapter, "MAX_RETAINED_BYTES", bound), \
                 patch.object(adapter, "_input", wraps=adapter._input) as checked:
                with self.assertRaises(AssemblyWorkspaceRejected) as caught:
                    represent(frontend, inputs)
            self.assertEqual(checked.call_count, len(inputs))
            self.assertIn("native output reservation", str(caught.exception))
            self.assertEqual(calls, [])
            self.assertEqual(caught.exception.captures, ())

    def test_aggregate_input_one_byte_over_refuses_before_field_decode(self):
        from hepta import hia_assembly_workspace_native as adapter
        inputs = modules()
        with model_producer() as (frontend, calls):
            bound = len(producer_identity(frontend)) + sum(
                len(raw) for item in inputs
                for raw in (item.source, item.imports_json, item.exports_json))
            over = (replace(inputs[0], exports_json=inputs[0].exports_json + b" "), inputs[1])
            with patch.object(adapter, "MAX_RETAINED_BYTES", bound), \
                 patch.object(adapter, "_input",
                     side_effect=AssertionError("field parser entered before aggregate bound")) as checked:
                with self.assertRaises(AssemblyWorkspaceRejected) as caught:
                    represent(frontend, over)
            self.assertFalse(checked.called)
            self.assertEqual(calls, [])
            self.assertEqual(caught.exception.captures, ())
            self.assertEqual(caught.exception.submitted, over)
            self.assertIn("submitted byte fields exceed", str(caught.exception))

    def test_aggregate_input_requires_each_exact_immutable_byte_field(self):
        from hepta import hia_assembly_workspace_native as adapter
        for field in ("source", "imports_json", "exports_json"):
            with self.subTest(field=field):
                inputs = (modules()[0], replace(modules()[1],
                    **{field: bytearray(getattr(modules()[1], field))}))
                with patch.object(adapter, "_input",
                        side_effect=AssertionError("field parser entered before bytes check")) as checked:
                    error = self.reject_before_entry(inputs)
                self.assertFalse(checked.called)
                self.assertEqual(error.submitted, inputs)
                self.assertIn("exact immutable source/visibility bytes", str(error))

    def test_aggregate_input_checks_later_record_before_parsing_first(self):
        from hepta import hia_assembly_workspace_native as adapter
        inputs = (modules()[0], object())
        with patch.object(adapter, "_input",
                side_effect=AssertionError("field parser entered before record check")) as checked:
            error = self.reject_before_entry(inputs)
        self.assertFalse(checked.called)
        self.assertEqual(error.submitted, inputs)
        self.assertIn("exact immutable module source", str(error))

    def test_mixed_explicit_Core_versions_before_entry(self):
        self.reject_before_entry((replace(modules()[0], core_schema="hepta.hia.program.v8"), modules()[1]))

    def reject_returned(self, transform, *, expected_calls=1, inputs=None, code=None):
        with model_producer(transform) as (frontend, calls):
            with self.assertRaises(AssemblyWorkspaceRejected) as caught:
                represent(frontend, inputs)
            self.assertEqual(len(calls), expected_calls)
            self.assertEqual(len(caught.exception.captures), expected_calls)
            if code is not None:
                self.assertEqual(caught.exception.code, code)
            return caught.exception

    def test_producer_change_retains_both_original_identities(self):
        def changed(index, core, raw, positions, frontend):
            frontend.image_sha256 = "4" * 64
            return raw, positions
        error = self.reject_returned(changed, code="E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
        capture = error.captures[0]
        self.assertNotEqual(capture.producer_before, capture.producer_after)
        self.assertEqual(json.loads(capture.core), WORKSPACE["modules"][0]["core"])
        self.assertEqual(capture.positions, module_record(APP, "app"))

    def test_text_exports_cannot_be_silently_treated_as_module_visibility(self):
        def changed(index, core, raw, positions, frontend):
            core["exports"] = ["entry"]
            return wire(core), positions
        self.reject_returned(changed, code="E_HIA_ASSEMBLY_WORKSPACE_INTERFACE")

    def test_return_loans_field_refused_even_when_all_entries_null(self):
        def changed(index, core, raw, positions, frontend):
            core["functions"][0]["return_loans"] = [None]
            return wire(core), positions
        error = self.reject_returned(changed, code="E_HIA_ASSEMBLY_WORKSPACE_LOANS")
        self.assertIn("return_loans", json.loads(error.captures[0].core)["functions"][0])

    def test_borrowed_result_refused(self):
        def changed(index, core, raw, positions, frontend):
            core["functions"][0]["returns"] = ["readbuf"]
            return wire(core), positions
        self.reject_returned(changed, code="E_HIA_ASSEMBLY_WORKSPACE_LOANS")

    def test_native_Core_feature_version_must_match_explicit_request(self):
        def changed(index, core, raw, positions, frontend):
            core["schema"] = "hepta.hia.program.v8"
            return wire(core), positions
        self.reject_returned(changed)

    def test_native_Core_namespace_must_match_explicit_request(self):
        def changed(index, core, raw, positions, frontend):
            core["module"] = "other"
            return wire(core), positions
        self.reject_returned(changed)

    def test_duplicate_native_Core_JSON_keys_refused(self):
        def changed(index, core, raw, positions, frontend):
            duplicate = raw[:-1] + b',"module":"another"}'
            return duplicate, positions
        error = self.reject_returned(changed)
        self.assertTrue(error.captures[0].core.endswith(b',"module":"another"}'))

    def test_malformed_native_positions_retained_and_refused(self):
        def changed(index, core, raw, positions, frontend):
            return raw, positions[:-1]
        error = self.reject_returned(changed)
        self.assertEqual(error.captures[0].positions, module_record(APP, "app")[:-1])

    def test_original_entry_ABI_gate_is_reused(self):
        def changed(index, core, raw, positions, frontend):
            if index == 0:
                core["functions"][0]["params"][0]["type"] = "u64"
            return wire(core), positions
        self.reject_returned(changed, expected_calls=2)

    def test_original_entry_effects_gate_is_reused(self):
        def changed(index, core, raw, positions, frontend):
            if index == 0:
                core["functions"][0]["effects"] = ["read", "write"]
            return wire(core), positions
        self.reject_returned(changed, expected_calls=2)

    def test_original_entry_visibility_gate_is_reused(self):
        inputs = (replace(modules()[0], exports_json=wire(["entry", "extra"])), modules()[1])
        self.reject_returned(lambda i, c, r, p, f: (r, p), inputs=inputs, expected_calls=2)

    def test_original_global_function_uniqueness_gate_is_reused(self):
        def changed(index, core, raw, positions, frontend):
            if index == 1:
                core["functions"][0]["name"] = "entry"
            return wire(core), positions
        self.reject_returned(changed, expected_calls=2)

    def test_failure_retains_completed_and_incomplete_original_attempts(self):
        def fail_second(index, core, raw, positions, frontend):
            if index == 1:
                raise RuntimeError("original native representation failed")
            return raw, positions
        error = self.reject_returned(fail_second, expected_calls=2)
        self.assertEqual(error.submitted, modules())
        self.assertIsNotNone(error.captures[0].core)
        self.assertIsNone(error.captures[1].core)
        self.assertIsNone(error.captures[1].producer_after)
        self.assertEqual(error.captures[1].submitted.source, WORD)

    def test_semantic_invalidity_is_not_promoted_to_Core_admission(self):
        def changed(index, core, raw, positions, frontend):
            if index == 1:
                core["functions"][0]["blocks"][0]["ops"][1]["op"] = "unknown_opcode"
            return wire(core), positions
        with model_producer(changed) as (frontend, calls):
            result = represent(frontend)
        self.assertEqual(len(calls), 2)
        self.assertEqual(json.loads(result.workspace)["modules"][1]["core"]
            ["functions"][0]["blocks"][0]["ops"][1]["op"], "unknown_opcode")
        self.assertEqual(json.loads(result.manifest_json)["status"],
                         "REPRESENTED_PENDING_GRAPH_AND_CORE_ADMISSION")
        self.assertIs(json.loads(result.manifest_json)["claims"]["whole_Core_admission_checked"], False)

    def test_reference_JSON_is_bounded_and_never_selects_an_ambient_decoder(self):
        with forbidden_implicit_paths():
            self.assertEqual(decode_json_reference(b'{"x":[1,true,null]}'),
                             {"x": [1, True, None]})
            for raw in (b'{"x":1,"x":2}', b'{"x":1.5}', b'{"x":NaN}',
                        b'{"x":1e2}', b"[" * 130 + b"0" + b"]" * 130,
                        b'{"x":"\\ud800"}', b'{"x":0} trailing'):
                with self.subTest(raw=raw[:40]), self.assertRaises(HIAEditRejected):
                    decode_json_reference(raw)

    def test_default_graph_encoder_keeps_ordinary_dispatch(self):
        with patch.object(graph, "decode_json", side_effect=lambda raw: json.loads(raw)) as ordinary:
            default = graph.encode_workspace(wire(WORKSPACE))
        self.assertEqual(ordinary.call_count, 1)
        with forbidden_implicit_paths():
            reference = graph.encode_workspace_reference(wire(WORKSPACE))
        self.assertEqual(default, reference)
        with self.assertRaises(graph.CoreModuleRejected):
            graph.encode_workspace_reference(WORKSPACE)

    def test_reference_capture_boolean_is_not_truthiness_selection(self):
        with self.assertRaises(protocol.WorkspaceRejected):
            protocol.capture_workspace(wire(WORKSPACE), entry="entry", reference_json=1)


if __name__ == "__main__":
    unittest.main()
