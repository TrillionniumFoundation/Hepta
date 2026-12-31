"""Exercise the five compiled read components without an installed Worker claim.

The current Core read method is a source-bound reference for page semantics.
The original three mapped-pager tests and all eleven Store codec tests are
executed with their original method ASTs. Additional controls exercise the
read-plan, request-id envelope and durable-cost acknowledgement boundaries.
"""
from __future__ import annotations

import argparse
import ast
import base64
import copy
import ctypes
from dataclasses import dataclass
from hashlib import sha256
import io
import json
from pathlib import Path
import random
import struct
import sys
import time
import types
import unittest

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author

HERE = Path(__file__).resolve().parent
CONTROL_FILES = (
    "hepta/hia_agent_read_page_native.py",
    "hepta/hia_agent_read_request_native.py",
    "hepta/hia_agent_store_transport_native.py",
    "hepta/hia_agent_store_native.py",
    "hepta/hia_release_image_custody.py",
    "tests/test_hia_agent_read_page_native.py",
    "tests/test_hia_agent_store_transport_native.py",
)
PAGE_TESTS = (
    "test_utf8_and_binary_compare_to_original_page_logic",
    "test_malformed_and_small_output_leave_bytes_untouched",
    "test_issued_cursor_matches_canonical_reference_and_exact_next_offset",
)
STORE_TESTS = (
    "test_command_matches_exact_existing_wire",
    "test_ack_checks_the_complete_request_order_and_version",
    "test_row_header_bounds_size_not_logical_row_offset",
    "test_query_continuation_orders_rows_and_terminal_summary",
    "test_native_values_preserve_typed_cells_and_wire_error_order",
    "test_transaction_requires_exact_durable_generation_and_matching_anchor",
    "test_parameters_match_query_insert_and_update_frames_exactly",
    "test_evaluate_reservation_requires_the_exact_tool_and_running_record",
    "test_evaluate_documents_keep_distinct_names_and_empty_store_metadata",
    "test_large_artifact_insert_carries_sealed_input_instead_of_copying_to_state",
    "test_evaluate_terminal_commit_requires_both_ordered_write_receipts",
)
FALSE_BOUNDARIES = (
    "whole_worker_release_qualified", "ordinary_mcp_worker_qualified",
    "subject_publication_authorized", "cold_qualified",
    "installed_worker_qualified", "release_or_recovery_qualified",
)
PROGRAM_PINS = {
    "agent_read_page": {
        "source": {"bytes": 108042, "sha256": "728bac2adc36baf8da75952b1a8e36de9cb8340cd7fe6640cb44775e1cca5e9b"},
        "image": {"bytes": 135026, "sha256": "86b9fac7982b0c3068ba27a3ad7a2a89f681729de2d7956c2e9b4280d9d8c5f8"}},
    "agent_read_request": {
        "source": {"bytes": 237540, "sha256": "bde2e773deacb9f612c54a5ed4a8e6dfbb29783b48af41d4c921eab39cb4d822"},
        "image": {"bytes": 318686, "sha256": "952508ad02f54c00cb66085702d7291cdf76a537cbb810baafde5f3caebf519a"}},
    "agent_journal_transport": {
        "source": {"bytes": 129964, "sha256": "d14ae78bb654a29a2730966316032bde34e7a34da799b488806862be7c9d2a74"},
        "image": {"bytes": 163183, "sha256": "7a144f4f5af2a998a682ad71639b5d452683f417910ee55140b50d29598155b7"}},
    "agent_store_transport": {
        "source": {"bytes": 328007, "sha256": "141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877"},
        "image": {"bytes": 430672, "sha256": "378b16f3085d66902a677791cc3c180395deb247e8d24b8f1d565af9ad4ff49c"}},
    "agent_journal": {
        "source": {"bytes": 423445, "sha256": "39f27a29adcc3aa203641a4d07b314182d1f3e258c517022bb871cbcc7acbfb6"},
        "image": {"bytes": 536888, "sha256": "bd6391b7e1fedcc0b540940d1a080e0482cb8a41d090d7c093e311502b73f0c6"}},
}


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def named_node(raw, name, *, owner=None):
    nodes = ast.parse(raw).body
    if owner is not None:
        parents = [node for node in nodes if isinstance(node, ast.ClassDef) and node.name == owner]
        require(len(parents) == 1, "control class is absent or ambiguous: " + owner)
        nodes = parents[0].body
    selected = [node for node in nodes if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                and node.name == name]
    require(len(selected) == 1, "control definition is absent or ambiguous: " + name)
    return selected[0]


def literal_node(raw, name):
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    require(len(nodes) == 1, "control constant is absent or ambiguous: " + name)
    return nodes[0]


def execute_nodes(nodes, scope, source):
    # No import node is admitted by this mechanism. Whole method bodies and
    # decorators are preserved; no native decision is replaced by this loader.
    require(all(isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.Assign)) for node in nodes),
            "unexpected control declaration")
    tree = ast.Module(body=copy.deepcopy(nodes), type_ignores=[])
    exec(compile(ast.fix_missing_locations(tree), source, "exec"), scope)


def ast_pin(node):
    return admission.pin(ast.dump(node, include_attributes=False).encode())


def admit_build(report):
    require(type(report) is dict
            and report.get("schema") == "hepta.hia.current-retained-read-development-build.v1"
            and report.get("status") == "CURRENT_READ_COMPONENTS_COMPILED"
            and report.get("core") == {"commit": admission.CORE_COMMIT, "tree": admission.CORE_TREE}
            and report.get("complete_core_source_files") == 4298
            and report.get("compiler_scope") == "retained-development-B3"
            and report.get("fresh_cold_campaign") is None
            and type(report.get("native_compiler_calls")) is int and report["native_compiler_calls"] == 5
            and type(report.get("business_functional_calls")) is int and report["business_functional_calls"] == 0
            and report.get("role_programs") == current_author.ROLE_PROGRAMS
            and set(report.get("programs", {})) == set(PROGRAM_PINS),
            "not the explicit five-component development build")
    require(all(report.get(key) is False for key in FALSE_BOUNDARIES),
            "component build promoted an unqualified boundary")
    require(report.get("compiler") == {
        "bytes": 628108, "sha256": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"},
        "development B3 differs")
    for name, pins in PROGRAM_PINS.items():
        row = report["programs"][name]
        require(row.get("source") == pins["source"] and row.get("image") == pins["image"]
                and row.get("image_path") == "compiles/" + name + ".flat"
                and type(row.get("original_compile_wall_limit_seconds")) is int
                and row["original_compile_wall_limit_seconds"] == 20,
                "component source, image or original compile budget differs")
        receipt = row.get("native_compile_receipt", {})
        require(receipt.get("status") == "returned" and type(receipt.get("abi_status")) is int
                and receipt["abi_status"] == 0 and receipt.get("source_unchanged") is True
                and receipt.get("forbidden_compiler_modules_loaded") == []
                and receipt.get("input_bytes") == pins["source"]["bytes"]
                and receipt.get("input_sha256") == pins["source"]["sha256"]
                and receipt.get("source_sha256") == pins["source"]["sha256"]
                and receipt.get("produced_bytes") == pins["image"]["bytes"]
                and receipt.get("produced_sha256") == pins["image"]["sha256"]
                and receipt.get("artifact_sha256") == report["compiler"]["sha256"]
                and receipt.get("format") == "flat-x86-64",
                "component native compiler receipt differs")


class CallLog:
    def __init__(self, output):
        self.output = output
        self.objects = output / "objects"
        self.objects.mkdir(mode=0o700)
        self.stream = (output / "calls.jsonl").open("x", encoding="utf-8")
        self.count = 0
        self.program_counts = {}
        self.group = "initialization"

    def keep(self, raw):
        pin = admission.pin(raw)
        path = self.objects / pin["sha256"]
        if path.exists():
            require(admission.read_regular(path) == raw, "retained call object changed")
        else:
            with path.open("xb") as stream:
                stream.write(raw)
        return pin

    def append(self, row):
        row.update({"index": self.count, "control": self.group})
        self.stream.write(json.dumps(row, sort_keys=True) + "\n")
        self.stream.flush()
        self.count += 1
        name = row["program"]
        self.program_counts[name] = self.program_counts.get(name, 0) + 1


class GuardedEntry:
    """Invoke the actual mapping with private guard bytes and retained buffers."""
    GUARD = bytes(range(32))
    LIMIT = 4 * 1024 * 1024

    def __init__(self, native, name, log):
        self.native, self.name, self.log = native, name, log

    @staticmethod
    def contents(pointer, extent):
        require(type(extent) is int and 0 <= extent <= GuardedEntry.LIMIT,
                "component call outside its bounded test extent")
        if not extent:
            return b""
        if isinstance(pointer, (bytes, bytearray)):
            require(len(pointer) >= extent, "short test input")
            return bytes(pointer[:extent])
        require(pointer is not None, "absent component buffer")
        return ctypes.string_at(pointer, extent)

    @classmethod
    def buffer(cls, raw):
        contents = cls.GUARD + raw + cls.GUARD
        return ctypes.create_string_buffer(contents, len(contents))

    @classmethod
    def checked(cls, memory, size):
        raw = memory.raw
        require(raw[:32] == cls.GUARD and raw[32 + size:] == cls.GUARD,
                "native component crossed a declared buffer extent")
        return raw[32:32 + size]

    def __call__(self, source, extent, output, capacity, state, workspace):
        before_s = self.contents(source, extent)
        before_o = self.contents(output, capacity)
        before_w = self.contents(state, workspace)
        s, o, w = (self.buffer(raw) for raw in (before_s, before_o, before_w))
        started = time.monotonic_ns()
        result = self.native(ctypes.byref(s, 32), extent, ctypes.byref(o, 32), capacity,
                             ctypes.byref(w, 32), workspace)
        buffers = ((s, extent), (o, capacity), (w, workspace))
        guards = all(memory.raw[:32] == self.GUARD and memory.raw[32 + size:] == self.GUARD
                     for memory, size in buffers)
        after_s, after_o, after_w = (memory.raw[32:32 + size] for memory, size in buffers)
        self.log.append({
            "program": self.name, "result_u64": result,
            "elapsed_ns": time.monotonic_ns() - started,
            "input": self.log.keep(before_s), "input_after": self.log.keep(after_s),
            "input_unchanged": after_s == before_s,
            "output_before": self.log.keep(before_o), "output_after": self.log.keep(after_o),
            "workspace_before": self.log.keep(before_w), "workspace_after": self.log.keep(after_w),
            "all_six_guards_unchanged": guards,
            "guard_failure_buffers": None if guards else [self.log.keep(memory.raw) for memory, _ in buffers],
        })
        require(guards, "native component crossed a declared buffer extent")
        require(after_s == before_s, "native read component mutated its source")
        if capacity:
            ctypes.memmove(output, after_o, capacity)
        if workspace:
            ctypes.memmove(state, after_w, workspace)
        return result


def captured_controls(core_root):
    _, _, baseline, _, _ = current_author.load_inputs(core_root)
    current = admission.capture_core(core_root, baseline)
    raw = admission.read_regular(HERE / "COMPONENT_CONTROL_PINS.json")
    manifest = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(manifest.get("schema") == "hepta.hia.current-retained-read-component-controls.v1"
            and manifest.get("core") == {"commit": admission.CORE_COMMIT, "tree": admission.CORE_TREE}
            and manifest.get("historical") == {
                "commit": admission.HISTORICAL_COMMIT, "tree": admission.HISTORICAL_TREE}
            and tuple(manifest.get("historical_files", {})) == CONTROL_FILES,
            "historical control source domain differs")
    captured = {name: admission.capture(HERE / "controls", name, manifest["historical_files"][name])
                for name in CONTROL_FILES}
    return raw, manifest, captured, baseline, current


def page_oracle(core_root, baseline, source_asts):
    source = admission.capture(core_root, "hepta/hia_agent_service.py", baseline["core_files"]["hepta/hia_agent_service.py"])
    node = named_node(source, "_hia_read", owner="HIAAgentService")
    from hepta.hia_agent_store import wire, digest, reject
    scope = {"base64": base64, "wire": wire, "digest": digest, "reject": reject}
    execute_nodes([node], scope, "current-Core7f:HIAAgentService._hia_read")
    source_asts["current_Core7f_HIAAgentService._hia_read"] = ast_pin(node)
    read = scope["_hia_read"]

    def reference(data, offset, limit):
        ref = {"id": "component-page", "sha256": sha256(data).hexdigest(),
               "uri": "hia://artifacts/component-page"}
        inserted = []
        class FixtureStore:
            db = None
            def get(self, observed):
                require(observed == ref, "reference fixture identity differs")
                return data, None
            def execute(self, sql, values):
                if sql == "SELECT * FROM cursors WHERE id=?":
                    require(values == ("fixture-original-offset",), "reference cursor differs")
                    return types.SimpleNamespace(fetchone=lambda: {
                        "artifact_id": ref["id"], "sha256": ref["sha256"], "offset": offset})
                require(sql == "INSERT OR IGNORE INTO cursors VALUES (?,?,?,?)"
                        and len(values) == 4, "reference fixture operation differs")
                inserted.append(values)
        store = FixtureStore()
        store.db = store
        value = read(types.SimpleNamespace(store=store),
                     {"artifact": ref, "cursor": "fixture-original-offset", "max_bytes": limit})
        require(len(inserted) <= 1, "reference created multiple cursors")
        next_offset = inserted[0][3] if inserted else None
        return value["encoding"], value["content"], next_offset
    return reference


def recovered_suite(captured, images, log, reference, source_asts):
    from hepta.hia_agent_store import wire
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    request_struct, cursor_struct, response_struct = (
        struct.Struct("<8s2Q"), struct.Struct("<8s3Q"), struct.Struct("<8s4Q"))
    scope = {
        "ctypes": ctypes, "struct": struct, "unittest": unittest, "random": random,
        "json": json, "sha256": sha256, "b64encode": base64.b64encode,
        "REQUEST": request_struct, "CURSOR_REQUEST": cursor_struct, "RESPONSE": response_struct,
        "END_OF_ARTIFACT": (1 << 64) - 1, "CURSOR_BYTES": 69,
        "canonical_digest": lambda value: type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value),
        "HIAAgentService": types.SimpleNamespace(_reference_read_page=reference),
    }
    decoder_node = named_node(captured["hepta/hia_agent_read_page_native.py"],
                              "_decode_page", owner="NativeAgentReadPage")
    execute_nodes([decoder_node], scope, "retained-original:NativeAgentReadPage._decode_page")
    decoder = scope["_decode_page"].__func__
    source_asts["original_page_decoder"] = ast_pin(decoder_node)

    class ExplicitMappedPage:
        _entry = images["agent_read_page"]._entry
        def read_page(self, data, offset, limit):
            return self._read(data, offset, limit, None)[:3]
        def read_issued_page(self, data, offset, limit, ref):
            return self._read(data, offset, limit, wire(ref))
        def _read(self, data, offset, limit, reference_bytes):
            reserved = 0 if reference_bytes is None else 69
            scratch_size = 0 if reference_bytes is None else len(reference_bytes) + 4128
            header = (request_struct.pack(b"HIAARP01", offset, limit) if reference_bytes is None else
                      cursor_struct.pack(b"HIAARC01", offset, limit, len(reference_bytes)) + reference_bytes)
            source = ctypes.create_string_buffer(header + data, len(header) + len(data))
            capacity = 40 + reserved + 4 * ((limit + 2) // 3)
            output = ctypes.create_string_buffer(capacity)
            scratch = ctypes.create_string_buffer(scratch_size) if scratch_size else None
            count = self._entry(source, len(source), output, capacity, scratch, scratch_size)
            return decoder(output.raw, count, len(data), offset, limit, reserved,
                           b"HIAARO01" if reference_bytes is None else b"HIAARO02")

    page_methods = {"setUp": lambda self: setattr(self, "native", ExplicitMappedPage())}
    page_source = captured["tests/test_hia_agent_read_page_native.py"]
    for name in PAGE_TESTS:
        node = named_node(page_source, name, owner="AgentReadPageNativeTests")
        execute_nodes([node], scope, "retained-original:" + name)
        page_methods[name] = scope[name]
        source_asts["original_page_test:" + name] = ast_pin(node)
    PageTests = type("OriginalMappedPagerControls", (unittest.TestCase,), page_methods)

    store_scope = {"ctypes": ctypes, "struct": struct, "json": json, "unittest": unittest,
                   "NativeHiaJsonImage": NativeHiaJsonImage, "UNIQUE_ACTION": struct.Struct("<4Q"),
                   "UNIQUE_OUTPUT": 8160, "UNIQUE_WORKSPACE": 128}
    exception = named_node(captured["hepta/hia_release_image_custody.py"], "StoreProtocolError")
    helpers = captured["hepta/hia_agent_store_native.py"]
    helper_nodes = [exception, literal_node(helpers, "_MAX_VALUE"),
                    literal_node(helpers, "_NATIVE_ROW_ERRORS")]
    helper_nodes += [named_node(helpers, name) for name in (
        "_parameter_cells", "_parameters", "_row", "_native_row")]
    codec_node = named_node(captured["hepta/hia_agent_store_transport_native.py"],
                            "NativeAgentStoreTransport")
    execute_nodes(helper_nodes + [codec_node], store_scope, "retained-original:Store-codec-controls")
    codec = store_scope["NativeAgentStoreTransport"].__new__(store_scope["NativeAgentStoreTransport"])
    codec._entry = images["agent_store_transport"]._entry
    for node in helper_nodes + [codec_node]:
        source_asts["original_store:" + (node.name if hasattr(node, "name") else node.targets[0].id)] = ast_pin(node)
    test_source = captured["tests/test_hia_agent_store_transport_native.py"]
    original_class = named_node(test_source, "StoreTransportTests")
    original_names = tuple(node.name for node in original_class.body
                           if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
    require(original_names == STORE_TESTS, "original eleven Store controls changed")
    methods = {"setUp": lambda self: setattr(self, "codec", codec)}
    for name in STORE_TESTS:
        node = named_node(test_source, name, owner="StoreTransportTests")
        execute_nodes([node], store_scope, "retained-original:" + name)
        methods[name] = store_scope[name]
        source_asts["original_store_test:" + name] = ast_pin(node)
    StoreTests = type("OriginalStoreCodecControls", (unittest.TestCase,), methods)

    request_scope = types.ModuleType("current_read_component_request_controls")
    sys.modules[request_scope.__name__] = request_scope
    request_scope.__dict__.update({"ctypes": ctypes, "struct": struct, "dataclass": dataclass,
        "wire": wire, "NativeHiaJsonImage": NativeHiaJsonImage})
    request_source = captured["hepta/hia_agent_read_request_native.py"]
    request_nodes = [literal_node(request_source, name) for name in (
        "HEADER", "BIND_PAGE", "BOUND_METADATA_BYTES", "PLAN_CAPACITY", "WORKSPACE_BYTES")]
    request_nodes += [named_node(request_source, name) for name in (
        "RetainedReadPlan", "NativeAgentReadRequest")]
    execute_nodes(request_nodes, request_scope.__dict__, "retained-original:Read-request-ABI")
    request = request_scope.NativeAgentReadRequest.__new__(request_scope.NativeAgentReadRequest)
    request._entry = images["agent_read_request"]._entry
    for node in request_nodes:
        source_asts["original_request:" + (node.name if hasattr(node, "name") else node.targets[0].id)] = ast_pin(node)
    return PageTests, StoreTests, request


def additional_controls(images, request):
    from hepta.hia_agent_store import wire
    from hepta.hia_agent_contract import VERSION

    class ReadPlanControls(unittest.TestCase):
        def test_exact_reference_queries_admission_and_catalog_binding(self):
            ref = {"id": "a-123", "sha256": "b" * 64, "uri": "hia://artifacts/a-123"}
            catalog = "c" * 64
            for extra in ({}, {"max_bytes": 512}, {"max_bytes": 65536},
                          {"cursor": "page-" + "d" * 64, "max_bytes": 512},
                          {"cursor": "𐀀" * 512}):
                args = {"artifact": ref, "catalog_sha256": catalog, **extra}
                plan = request.prepare(args, catalog)
                def lookup(value):
                    b = value.encode()
                    return struct.pack("<8s6Q", b"HIAQPA01", 1, 1, 56 + len(b), 3, 56, len(b)) + b
                self.assertEqual(plan.reference, wire(ref))
                self.assertEqual(plan.artifact_query, lookup(ref["id"]))
                self.assertEqual(plan.cursor_query, lookup(args["cursor"]) if "cursor" in args else b"")
                self.assertEqual(plan.admission, struct.pack("<8s2Q", b"HIAARR01",
                    len(ref["id"]), len(ref["uri"])) + ref["sha256"].encode() +
                    ref["id"].encode() + ref["uri"].encode())
                if "cursor" not in args:
                    prelude = request.page_prelude(plan, None)
                    self.assertEqual(prelude[:8], b"HIAARB01")
                    self.assertEqual(prelude[1024:], wire(ref))

        def test_invalid_identity_cursor_limit_and_unknown_fields_refused(self):
            ref = {"id": "a-123", "sha256": "b" * 64, "uri": "hia://artifacts/a-123"}
            good = {"artifact": ref, "catalog_sha256": "c" * 64}
            cases = [{**good, "unexpected": 1}, {**good, "catalog_sha256": "c" * 63},
                     {**good, "artifact": {**ref, "sha256": "B" * 64}},
                     {**good, "artifact": {**ref, "id": ""}},
                     {**good, "artifact": {**ref, "uri": "other://artifacts/a"}},
                     {**good, "artifact": {**ref, "extra": 1}}]
            cases += [{**good, "max_bytes": value} for value in (0, 511, 65537, True, "512", None)]
            cases += [{**good, "cursor": value} for value in ("", "x" * 513, "𐀀" * 513, 1, None)]
            for args in cases:
                with self.subTest(args=args):
                    with self.assertRaises(ValueError):
                        request.prepare(args, "c" * 64)
            with self.assertRaises(ValueError):
                request.prepare(good, "d" * 64)

        def test_frame_boundaries_are_refused_before_output_mutation(self):
            raw = wire({"artifact": {"id": "a", "sha256": "b" * 64,
                        "uri": "hia://artifacts/a"}, "catalog_sha256": "c" * 64})
            for source, cap, scratch in ((raw, 8191, 32768), (raw, 8192, 32767),
                                         (b"x" * 16385, 8192, 32768)):
                output = ctypes.create_string_buffer(b"\xa7" * cap, cap)
                state = ctypes.create_string_buffer(scratch)
                code = images["agent_read_request"]._entry(source, len(source), output, cap, state, scratch)
                self.assertEqual(code, 0xfffffffe)
                self.assertEqual(output.raw, b"\xa7" * cap)

        def test_page_binding_rejects_replaced_reference_identity(self):
            args = {"artifact": {"id": "a-123", "sha256": "b" * 64,
                    "uri": "hia://artifacts/a-123"}, "catalog_sha256": "c" * 64}
            plan = request.prepare(args, "c" * 64)
            broken = bytearray(plan.frame)
            # The identity in the typed lookup and in the admission must agree.
            lookup_at = 128 + len(plan.reference)
            broken[lookup_at + 56] ^= 1
            altered = type(plan)(bytes(broken), plan.reference, plan.artifact_query,
                                 plan.cursor_query, plan.admission)
            with self.assertRaises(ValueError):
                request.page_prelude(altered, None)

    class JournalEnvelopeControls(unittest.TestCase):
        def invoke(self, stage, request_id, *, phase=10, magic=b"HIAJRN02", source=b"", capacity=192):
            state = bytearray(520)
            struct.pack_into("<Q", state, 0, stage)
            state[8:16] = magic
            struct.pack_into("<Q", state, 16, phase)
            if request_id is not None:
                self.assertEqual(len(request_id), 66)
                state[200:266] = request_id
            scratch = ctypes.create_string_buffer(bytes(state), len(state))
            output = ctypes.create_string_buffer(b"\xa7" * capacity, capacity)
            result = images["agent_journal"]._entry(source, len(source), output, capacity, scratch, len(scratch))
            self.assertEqual(scratch.raw, bytes(state))
            return result, output.raw

        @staticmethod
        def recipe(request_id, completed):
            def field(key, value=None):
                key = key.encode()
                if value is None:
                    return bytes((1, len(key), 0)) + key
                value = value.encode()
                return bytes((0, len(key), len(value))) + key + value
            prefix = field("contract_version", VERSION)
            prefix += bytes((0, 10, len(request_id))) + b"request_id" + request_id
            return prefix + field("status", "completed" if completed else "rejected") + field(
                "result" if completed else "error")

        def test_completed_and_rejected_envelopes_preserve_the_original_request_id(self):
            for request_id in (b"r-" + b"0" * 64, b"r-" + b"a1" * 32):
                for stage in (13, 14):
                    count, output = self.invoke(stage, request_id)
                    expected = self.recipe(request_id, stage == 13)
                    self.assertEqual((count, output[:count]), (len(expected), expected))
                    self.assertEqual(output[count:], b"\xa7" * (192 - count))

        def test_unadmitted_rejection_keeps_its_distinct_identity(self):
            identity = b"unadmitted-" + b"0123456789abcdef" * 2
            count, output = self.invoke(14, None, phase=0, magic=bytes(8), source=identity)
            expected = self.recipe(identity, False)
            self.assertEqual((count, output[:count]), (len(expected), expected))
            for invalid in (identity[:-1], identity + b"x", b"x" + identity[1:], identity[:-1] + b"G"):
                code, rejected = self.invoke(14, None, phase=0, magic=bytes(8), source=invalid)
                self.assertEqual((code, rejected), (0xfffffffd, b"\xa7" * 192))

        def test_wrong_phase_magic_input_and_output_budget_do_not_publish(self):
            request_id = b"r-" + b"a" * 64
            for args in ({"phase": 9}, {"phase": 11}, {"magic": b"HIAJRN01"},
                         {"source": b"replacement"}, {"capacity": 191}):
                code, output = self.invoke(13, request_id, **args)
                self.assertEqual((code, output), (0xfffffffd, b"\xa7" * len(output)))

    class JournalCostControls(unittest.TestCase):
        def invoke(self, packet, capacity=40):
            scratch = ctypes.create_string_buffer(struct.pack("<3Q", 17, 0, 0), 24)
            output = ctypes.create_string_buffer(b"\xa7" * capacity, capacity)
            code = images["agent_journal_transport"]._entry(packet, len(packet), output, capacity, scratch, 24)
            self.assertEqual(scratch.raw, struct.pack("<3Q", 17, 0, 0))
            return code, output.raw

        def test_exact_cost_commit_preserves_the_observed_generation(self):
            for generation in (1, (1 << 40) + 5, (1 << 64) - 1):
                packet = b"HIAJWZ01HIASTCP1" + struct.pack("<6Q", 5, 8, 1, 0, 2, generation)
                self.assertEqual(self.invoke(packet),
                    (40, b"HIAJWG01" + struct.pack("<4Q", 1, 2, generation, 0)))

        def test_incomplete_reordered_and_wrong_generation_commit_cannot_attest(self):
            packet = b"HIAJWZ01HIASTCP1" + struct.pack("<6Q", 5, 8, 1, 0, 2, 9)
            cases = [packet[:-1], packet + b"x", b"badmagic" + packet[8:],
                     packet[:8] + b"badmagic" + packet[16:]]
            for index, invalid in ((0, 6), (1, 9), (2, 0), (3, 1), (4, 1), (5, 0)):
                values = [5, 8, 1, 0, 2, 9]
                values[index] = invalid
                cases.append(packet[:16] + struct.pack("<6Q", *values))
            for data in cases:
                self.assertEqual(self.invoke(data), (0, b"\xa7" * 40))
            self.assertEqual(self.invoke(packet, 39), (0, b"\xa7" * 39))
    return ReadPlanControls, JournalEnvelopeControls, JournalCostControls


def qualify(core_root, build_root, output):
    core_root, build_root, output = Path(core_root), Path(build_root), Path(output)
    manifest_raw, manifest, controls, baseline, current = captured_controls(core_root)
    build_raw = admission.read_regular(build_root / "BUILD.json")
    build = json.loads(build_raw, object_pairs_hook=admission.unique_object)
    admit_build(build)
    driver = admission.read_regular(HERE / "qualify_components.py")
    require(build["build_driver"] == admission.pin(admission.read_regular(HERE / "compile_programs.py"))
            and build["source_author_driver"] == admission.pin(admission.read_regular(HERE / "current_author.py")),
            "native build came from different source authors")
    author_report = admission.read_regular(build_root / "authored/REPORT.json")
    require(admission.pin(author_report) == build["source_author_report"], "source author report changed")
    sources, image_bytes = {}, {}
    for name, pins in PROGRAM_PINS.items():
        sources[name] = admission.read_regular(build_root / "authored" / (name + ".hepta"))
        image_bytes[name] = admission.read_regular(build_root / "compiles" / (name + ".flat"))
        require(admission.pin(sources[name]) == pins["source"]
                and admission.pin(image_bytes[name]) == pins["image"], "compiled component changed")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.current-retained-read-component-controls-result.v1",
              "core": build["core"], "build_report": admission.pin(build_raw),
              "driver": admission.pin(driver), "control_manifest": admission.pin(manifest_raw),
              "historical_controls": {name: admission.pin(raw) for name, raw in controls.items()},
              "programs": PROGRAM_PINS, "source_asts": {}, "passed": False,
              "native_compiler_calls": 0, "compiler_scope": "retained-development-B3",
              "fresh_cold_campaign": None, "reference_store_scope": "in-memory page semantics only",
              **{key: False for key in FALSE_BOUNDARIES}}
    images = {}
    log = CallLog(output)
    started = time.monotonic()
    try:
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        for name, data in image_bytes.items():
            image = NativeHiaJsonImage(data, PROGRAM_PINS[name]["image"]["sha256"])
            image.admitted_source_sha256 = PROGRAM_PINS[name]["source"]["sha256"]
            image._entry = GuardedEntry(image._entry, name, log)
            images[name] = image
        reference = page_oracle(core_root, baseline, report["source_asts"])
        page, store, request = recovered_suite(controls, images, log, reference, report["source_asts"])
        classes = (page, store, *additional_controls(images, request))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls) for cls in classes)
        expected = suite.countTestCases()
        require(expected == 23, "component control inventory changed")
        class ObservedResult(unittest.TextTestResult):
            def startTest(self, test):
                log.group = test.id()
                super().startTest(test)
        with (output / "tests.log").open("x", encoding="utf-8") as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=ObservedResult).run(suite)
        report["tests"] = {"expected": expected, "run": result.testsRun, "skipped": len(result.skipped),
                           "failures": len(result.failures), "errors": len(result.errors)}
        report["passed"] = result.wasSuccessful() and result.testsRun == expected and not result.skipped
    finally:
        log.stream.close()
        report["native_business_abi_calls"] = log.count
        report["calls_by_program"] = log.program_counts
        report["elapsed_seconds"] = time.monotonic() - started
        require(admission.capture_core(core_root, baseline) == current,
                "complete current Core changed during component controls")
        require(admission.read_regular(HERE / "qualify_components.py") == driver
                and admission.read_regular(HERE / "COMPONENT_CONTROL_PINS.json") == manifest_raw,
                "component control driver or inventory changed")
        for name, raw in controls.items():
            require(admission.capture(HERE / "controls", name, manifest["historical_files"][name]) == raw,
                    "historical control changed")
        require(admission.read_regular(build_root / "BUILD.json") == build_raw
                and admission.read_regular(build_root / "authored/REPORT.json") == author_report,
                "build/source report changed")
        for name in PROGRAM_PINS:
            require(admission.read_regular(build_root / "authored" / (name + ".hepta")) == sources[name]
                    and admission.read_regular(build_root / "compiles" / (name + ".flat")) == image_bytes[name],
                    "source or native component changed")
            if name in images:
                require(images[name]._mapping[:] == image_bytes[name], "mapped native code changed")
                images[name]._mapping.close()
        report["complete_core_source_files"] = len(current)
        report["complete_core_snapshot"] = admission.pin(current_author.json_bytes(current))
        report["source_after"] = True
        report["calls_log"] = admission.pin(admission.read_regular(output / "calls.jsonl"))
        if (output / "tests.log").exists():
            report["test_log"] = admission.pin(admission.read_regular(output / "tests.log"))
        with (output / "REPORT.json").open("xb") as stream:
            stream.write(current_author.json_bytes(report))
    require(report["passed"], "native component controls failed; original evidence retained")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.core_source_root, args.build, args.output)
    print(json.dumps({"passed": report["passed"], "tests": report["tests"],
                      "native_business_abi_calls": report["native_business_abi_calls"],
                      "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
