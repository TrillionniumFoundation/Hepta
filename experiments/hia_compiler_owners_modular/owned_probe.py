"""One known compiled probe, guarded slot ABI, and pre-entry physical custody."""
from __future__ import annotations

import ctypes
import struct
import time

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from experiments.hia_compiler_modules_v5_workspace.owned_native import (
    OwnedRegion, disjoint, require, digest, write_json)
from .behavior_cases import PROBES, normal_inputs, zero_inputs, initial_regions


class KnownProbe:
    def __init__(self, folder, kind, image, abi):
        require(kind in PROBES and type(image) is bytes and 0 < len(image) <= 8 << 20,
                "fixed finite probe image required")
        require(abi["image_sha256"] == digest(image)
                and abi["parameters"] == ["readbuf", "mutbuf", "mutbuf"]
                and abi["returns"] == ["u32"] and abi["effects"] == ["read", "write", "trap"],
                "exact already-bound probe descriptor required")
        offset = abi["callable_offset"]
        require(type(offset) is int and 256 <= offset <= len(image) - 13, "bound probe wrapper required")
        self.folder, self.kind, self.image, self.offset = folder, kind, image, offset
        self.loaded = NativeHiaJsonImage(image, digest(image))
        self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
        require(self.address and ctypes.string_at(self.address, len(image)) == image, "probe RX bytes differ")
        self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(self.address + offset)

    def invoke(self, index, raw):
        known = normal_inputs(self.kind)
        if self.kind != "u32-widen":
            known += zero_inputs(self.kind)
        require(type(index) is int and 0 <= index < 10 and type(raw) is bytes and raw in known,
                "only fixed finite probe operands are admitted")
        output_initial, workspace_initial = initial_regions(self.kind)
        source = ctypes.create_string_buffer(b"\x73" * 16 + raw + b"\x37" * 16, len(raw) + 32)
        source_before = source.raw
        stem = "call-" + str(index).zfill(3)
        with (self.folder / (stem + ".input.bin")).open("xb") as stream:
            stream.write(raw)
        with OwnedRegion(self.folder, "owned-workspace-" + str(index).zfill(3) + "-output.bin",
                         output_initial, 1 << 20) as output:
            with OwnedRegion(self.folder, "owned-workspace-" + str(index).zfill(3) + "-workspace.bin",
                             workspace_initial, 1 << 20) as workspace:
                slots = ctypes.create_string_buffer(b"\x53" * 16 + bytes(48) + b"\x35" * 16, 80)
                result = ctypes.create_string_buffer(b"\x93" * 8 + b"\xa5" * 8 + b"\x39" * 8, 24)
                struct.pack_into("<6Q", slots, 16, ctypes.addressof(source) + 16, len(raw),
                                 output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
                slots_before = slots.raw
                disjoint([(ctypes.addressof(source), len(source), "source"),
                          (output.pointer - 16, output.size, "output"),
                          (workspace.pointer - 16, workspace.size, "workspace"),
                          (ctypes.addressof(slots), len(slots), "argument_slots"),
                          (ctypes.addressof(result), len(result), "result_slot"),
                          (self.address, len(self.image), "RX_probe")])
                before = {"schema": "hepta.audit.complete-owner-probe-call.v1", "sequence": index,
                          "role": self.kind, "ABI": "three-logical-16-byte-slots-and-result",
                          "entry_offset": self.offset, "image_sha256": digest(self.image),
                          "source_sha256": digest(raw), "source_bytes": len(raw),
                          "output_bytes": len(output_initial), "workspace_bytes": len(workspace_initial),
                          "output_initial_sha256": digest(output_initial),
                          "workspace_initial_sha256": digest(workspace_initial),
                          "output_storage": output.path.name, "workspace_storage": workspace.path.name,
                          "output_identity": output.identity, "workspace_identity": workspace.identity,
                          "actual_backings_disjoint": True, "RAX_meaning": "C_wrapper_status"}
                # Also retained for a zero-divisor trap that cannot return an observation.
                write_json(self.folder / (stem + ".request.json"), before)
                started = time.monotonic_ns()
                status = self.entry(ctypes.addressof(slots) + 16, ctypes.addressof(result) + 8)
                finished = time.monotonic_ns()
                value = struct.unpack_from("<Q", result.raw, 8)[0]
                require(type(status) is int and status == 0, "probe wrapper full RAX is not zero")
                require(0 <= value <= 0xffffffff, "probe Core result is not canonical u32")
                out, scratch = output.bytes(), workspace.bytes()
                require(source.raw == source_before and slots.raw == slots_before
                        and result.raw[:8] == b"\x93" * 8 and result.raw[16:] == b"\x39" * 8
                        and out[:16] == scratch[:16] == b"\xa7" * 16
                        and out[-16:] == scratch[-16:] == b"\x7a" * 16
                        and ctypes.string_at(self.address, len(self.image)) == self.image,
                        "probe source, slots, guards or RX changed")
                output.flush()
                workspace.flush()
                row = {**before, "core_u32": value, "C_status": status,
                       "Core_result_zero_extended_u32": True, "full_RAX_zero_extended_u32": True,
                       "source_unchanged": True, "slots_unchanged": True, "guards_unchanged": True,
                       "result_slot_guards_unchanged": True, "RX_bytes_unchanged": True,
                       "native_started_ns": started, "native_finished_ns": finished,
                       "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(scratch[16:-16])}
                write_json(self.folder / (stem + ".observation.json"), row)
                return row, out[16:-16], scratch[16:-16]
