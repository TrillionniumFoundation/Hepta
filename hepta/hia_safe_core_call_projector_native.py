"""Byte transport for the separately selected HIA pure-call machine projector.

This component owns actual machine symbolic execution and frame admission.
Its decoded instruction input must come from the pinned native decoder over
independently bound bytes. Core/ELF custody and proof/adoption remain separate.
"""
from __future__ import annotations

from collections import Counter
import ctypes
import os
import struct

from .hia_cnf_native import CIRCUIT_NODES
from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_safe_core_x64_decode_native import (
    MACHINE_VALUES_BRANCHES, MACHINE_VALUES_INDEX, MACHINE_VALUES_WORKSPACE,
    MACHINE_VALUES_HEADER, MACHINE_VALUES_NODE, MAX_INSTRUCTIONS, MAX_TEXT,
)

SOURCE = _source_resource_path("examples/hia_bootstrap/safe_core_call_projector.hepta")
SCHEMA = "hepta.hia.safe-core-call-projector-native.v1"
SELECTOR = "HEPTA_HIA_SAFE_CORE_CALL_PROJECTOR_MANIFEST"
REQUEST = int.from_bytes(b"HIACMQ01", "little")
REPLY = int.from_bytes(b"HIACMR01", "little")
FUNCTIONS = 9
INTERNAL_FUNCTIONS = 8
FUNCTION_ROW = 144
FRAME_ROW = 192
CALL_DEPTH = 9
BRANCH_DEPTH = 4
MAX_STEPS = 65536
STACK_BYTES = 16384
ABOVE_STACK_BYTES = 128
STATE = MACHINE_VALUES_WORKSPACE + ABOVE_STACK_BYTES
METADATA = STATE + 256
ACTUAL_CALLS = METADATA + FUNCTIONS * FUNCTION_ROW
INDEGREES = ACTUAL_CALLS + FUNCTIONS * INTERNAL_FUNCTIONS * 8
QUEUE = INDEGREES + MAX_INSTRUCTIONS * 8
FRAMES = QUEUE + MAX_INSTRUCTIONS * 8
VISITS = FRAMES + CALL_DEPTH * FRAME_ROW
MASKS = VISITS + CALL_DEPTH * (MAX_INSTRUCTIONS // 8)
WORKSPACE = MASKS + CIRCUIT_NODES * 8
OUTPUT = MACHINE_VALUES_HEADER.size + CIRCUIT_NODES * MACHINE_VALUES_NODE.size
WIDTHS = {"bool": 1, "u8": 8, "u16": 16, "u32": 32, "u64": 64, "usize": 64}


def _require(value, message):
    if not value:
        raise ValueError("E_HIA_NATIVE_CALL_PROJECTOR: " + message)


def machine_call_frame(decoder, binding, functions, edges, root_symbol):
    """Transport native-decoded rows and an independently checked closure.

    This does not construct any machine formula, invoke the reference decoder
    or infer a semantic summary. The native component still checks every row,
    complete function partition, call multiplicity, DAG and return frame.
    """
    names = tuple(functions)
    export = binding["binding"]["entry_symbol"]
    symbols = ["__hia_native_fn_" + str(i) for i in range(len(names))] + [export]
    _require(2 <= len(names) <= INTERNAL_FUNCTIONS and root_symbol in symbols,
             "bounded complete closure and exact root required")
    root = symbols.index(root_symbol)
    selected = dict(binding, entry=binding["functions"][root_symbol]["value"])
    root_function = functions[export if root_symbol == export else names[root]]
    raw, count = decoder.machine_scalar_frame(selected, len(root_function["params"]))
    _require(len(raw) == 32 + count * 48 and 0 < count <= MAX_INSTRUCTIONS,
             "native decoder frame extent differs")
    request = bytearray(raw)
    struct.pack_into("<Q", request, 0, REQUEST)
    request.extend(struct.pack("<4Q", len(symbols), names.index(export), root, 0))
    for symbol in symbols:
        span = binding["functions"][symbol]
        name = span["core_function"]
        function = functions[name]
        widths = [WIDTHS[param["type"]] for param in function["params"]]
        widths.extend([0] * (6 - len(widths)))
        targets = Counter([export] if symbol == export else edges[name])
        expected = [targets[n] for n in names]
        expected.extend([0] * (INTERNAL_FUNCTIONS - len(expected)))
        request.extend(struct.pack("<18Q", span["value"], span["size"], len(function["params"]),
                                   WIDTHS[function["returns"][0]], *widths, *expected))
    return bytes(request), count


class NativeCallProjector(NativeHiaJsonImage):
    def project(self, frame):
        _require(type(frame) is bytes and 32 < len(frame) <= 32 + MAX_INSTRUCTIONS * 48 + 32 + FUNCTIONS * FUNCTION_ROW,
                 "bounded immutable call frame required")
        source = ctypes.create_string_buffer(frame, len(frame))
        output = ctypes.create_string_buffer(OUTPUT)
        scratch = ctypes.create_string_buffer(WORKSPACE)
        size = self._checked_default_entry(source, len(source), output, len(output), scratch, len(scratch))
        _require(source.raw == frame, "projector changed its read-only request")
        if size == 0:
            return None
        _require(MACHINE_VALUES_HEADER.size <= size <= len(output) and not any(output.raw[size:]),
                 "projection result extent or zero tail differs")
        magic, count, value, steps, depth, paths, aborted = MACHINE_VALUES_HEADER.unpack_from(output)
        _require(magic == REPLY and 0 <= value < count <= CIRCUIT_NODES and 0 <= aborted < count
                 and 0 < steps <= MAX_STEPS and 0 < paths <= 1 << BRANCH_DEPTH and depth <= STACK_BYTES
                 and size == MACHINE_VALUES_HEADER.size + count * MACHINE_VALUES_NODE.size,
                 "projection counters or closed node extent differ")
        nodes = tuple(MACHINE_VALUES_NODE.iter_unpack(output.raw[MACHINE_VALUES_HEADER.size:size]))
        return {"nodes": nodes, "value": value, "aborted": aborted,
                "machine_steps": steps, "machine_paths": paths, "maximum_stack_bytes": depth,
                "native_frame_authority_checked": True,
                "hosted_machine_executor_used": False,
                "installed_native_service_qualified": False,
                "execution_authority_granted": False}


def selected_call_projector():
    manifest = os.environ.get(SELECTOR)
    if manifest is None:
        return None
    _require(bool(manifest), "selector must not be empty")
    return _installed_json_image(manifest, SOURCE, SCHEMA, NativeCallProjector)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
