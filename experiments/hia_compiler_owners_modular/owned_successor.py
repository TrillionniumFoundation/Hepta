"""Guarded calls to the four closed owner lineages selected by run_chain.

This adapter is private to the modular-owner experiment. It preserves the
original graph/frontend/object/linker allocations, admitting a successor only
after its original guarded product and process cleanup have been reconciled.
Slot-wrapper status and the Core result are separate full-width observations.
"""
from __future__ import annotations

import ctypes
import struct
import time

from hepta.hia_json_preflight_native import NativeHiaJsonImage, MAX_NODES, MAX_DEPTH
from hepta.hia_json_decode_native import arena_sizes
from experiments.hia_compiler_modules_v5_workspace.owned_native import (
    OwnedRegion, digest, require, disjoint, write_json)
from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES


class AdmittedOwner:
    def __init__(self, folder, metadata, image, observations, selection_sha256):
        require(type(metadata) is dict and set(metadata) == {
            "role", "kind", "image_sha256", "image_bytes", "entry_offset",
            "source_sha256", "origin_report_sha256", "workspace_sha256"},
            "closed admitted owner metadata required")
        role = metadata["role"]
        require(role in ROLES and type(image) is bytes and 0 < len(image) <= 8 << 20
                and len(image) == metadata["image_bytes"] and digest(image) == metadata["image_sha256"]
                and type(selection_sha256) is str and len(selection_sha256) == 64,
                "admitted owner bytes or selected manifest differ")
        offset = metadata["entry_offset"]
        if metadata["kind"] == "classic_seed":
            require(offset is None and len(image) <= 1 << 20, "classic seed identity differs")
            self.abi = "classic-six-C-arguments"
        else:
            require(metadata["kind"] == "modular_successor" and type(offset) is int
                    and 256 <= offset <= len(image) - 13, "bound successor wrapper required")
            self.abi = "three-logical-16-byte-slots-and-result"
        self.folder, self.role, self.image, self.observations = folder, role, image, observations
        self.selection_sha256, self.entry_offset = selection_sha256, offset
        self.loaded = NativeHiaJsonImage(image, digest(image))
        self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
        require(self.address and ctypes.string_at(self.address, len(image)) == image,
                "RX owner mapping differs from selected bytes")
        self.entry = (self.loaded._entry if offset is None else
            ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(self.address + offset))

    def invoke(self, source_raw, output_initial, workspace_initial, *, output_limit, workspace_limit):
        require(type(source_raw) is bytes and len(source_raw) <= 8 << 20,
                "owned compiler input must be bounded bytes")
        require(type(output_initial) is bytes and type(workspace_initial) is bytes,
                "owned initial mutable bytes required")
        if self.role == "graph":
            require(len(source_raw) >= 80, "complete graph fact header required")
            _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", source_raw)
            require(nm <= 1024 and nf <= 1024 and ni <= 4096 and nc <= 16384 and nx <= 1024,
                    "graph allocation count exceeds its original bound")
            expected_output = 64 + 8 * (nm + ni + nc + nx)
            expected_workspace = expected_output + 8 * (nf + nm)
            require(output_initial == bytes(expected_output) and workspace_initial == bytes(expected_workspace),
                    "original graph zeroed allocation profile required")
        elif self.role == "frontend":
            expected_workspace, key_bytes = arena_sizes(len(source_raw), MAX_NODES, MAX_DEPTH)
            expected_output = max(1 << 20, key_bytes)
            require(output_initial == bytes(expected_output) and len(workspace_initial) == expected_workspace
                    and workspace_initial[:40] == bytes(40) and workspace_initial[64:] == bytes(expected_workspace - 64)
                    and struct.unpack_from("<3Q", workspace_initial, 40) in
                        ((0, MAX_NODES, MAX_DEPTH), (1, MAX_NODES, MAX_DEPTH)),
                    "original frontend output and arena profile required")
        elif self.role == "object":
            require(len(source_raw) <= 1 << 20, "original object packet bound exceeded")
            expected_output = expected_workspace = 1 << 20
            require(output_initial == b"\xa5" * expected_output and workspace_initial == bytes(expected_workspace),
                    "original object allocation profile required")
        else:
            expected_output, expected_workspace = 8 << 20, 16 << 20
            require(output_initial == b"\xa5" * expected_output and workspace_initial == bytes(expected_workspace),
                    "original linker allocation profile required")
        require(output_limit == expected_output and workspace_limit == expected_workspace,
                "caller cannot enlarge the existing role allocations")
        index = len(self.observations)
        require(index < 192, "bounded workspace owner call inventory exceeded")
        stem = "call-" + str(index).zfill(3)
        source = ctypes.create_string_buffer(b"\x73" * 16 + source_raw + b"\x37" * 16,
                                            len(source_raw) + 32)
        source_before = source.raw
        with (self.folder / (stem + ".input.bin")).open("xb") as stream:
            stream.write(source_raw)
        output_name = "owned-workspace-" + str(index).zfill(3) + "-output.bin"
        workspace_name = "owned-workspace-" + str(index).zfill(3) + "-workspace.bin"
        with OwnedRegion(self.folder, output_name, output_initial, output_limit) as output:
            with OwnedRegion(self.folder, workspace_name, workspace_initial, workspace_limit) as workspace:
                slots = ctypes.create_string_buffer(b"\x53" * 16 + bytes(48) + b"\x35" * 16, 80)
                result_slot = ctypes.create_string_buffer(b"\x93" * 8 + b"\xa5" * 8 + b"\x39" * 8, 24)
                struct.pack_into("<6Q", slots, 16, ctypes.addressof(source) + 16, len(source_raw),
                                 output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
                slots_before = slots.raw
                disjoint([
                    (ctypes.addressof(source), len(source_before), "source"),
                    (output.pointer - 16, output.size, "output"),
                    (workspace.pointer - 16, workspace.size, "workspace"),
                    (self.address, len(self.image), "RX_owner"),
                    (ctypes.addressof(slots), len(slots), "argument_slots"),
                    (ctypes.addressof(result_slot), len(result_slot), "result_slot"),
                ])
                before = {
                    "schema": "hepta.audit.explicit-workspace-native-call.v1", "sequence": index,
                    "role": self.role, "ABI": self.abi,
                    "owner_selection_sha256": self.selection_sha256, "entry_offset": self.entry_offset,
                    "image_sha256": digest(self.image), "source_sha256": digest(source_raw),
                    "source_bytes": len(source_raw), "output_bytes": len(output_initial),
                    "workspace_bytes": len(workspace_initial),
                    "output_initial_sha256": digest(output_initial),
                    "workspace_initial_sha256": digest(workspace_initial),
                    "output_storage": output_name, "workspace_storage": workspace_name,
                    "output_identity": output.identity, "workspace_identity": workspace.identity,
                    "actual_backings_disjoint": True}
                write_json(self.folder / (stem + ".request.json"), before)
                started = time.monotonic_ns()
                if self.entry_offset is None:
                    result = self.entry(ctypes.addressof(source) + 16, len(source_raw),
                                        output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
                    c_status = 0 if type(result) is int and 0 <= result <= 0xffffffff else None
                else:
                    c_status = self.entry(ctypes.addressof(slots) + 16, ctypes.addressof(result_slot) + 8)
                    result = struct.unpack_from("<Q", result_slot.raw, 8)[0]
                    require(type(c_status) is int and c_status == 0, "slot wrapper full RAX must equal zero")
                require(slots.raw == slots_before and result_slot.raw[:8] == b"\x93" * 8
                        and result_slot.raw[16:] == b"\x39" * 8,
                        "argument slots or result slot guards changed")
                finished = time.monotonic_ns()
                require(type(result) is int and 0 <= result <= 0xffffffff,
                        "compiler owner did not return a full-width zero-extended u32")
                out, work = output.bytes(), workspace.bytes()
                require(source.raw == source_before and ctypes.string_at(self.address, len(self.image)) == self.image,
                        "compiler owner changed source or RX bytes")
                require(out[:16] == work[:16] == b"\xa7" * 16
                        and out[-16:] == work[-16:] == b"\x7a" * 16, "compiler owner crossed guarded allocation")
                output.flush()
                workspace.flush()
                row = {**before, "core_u32": result,
                       "full_RAX_zero_extended_u32": True, "source_unchanged": True,
                       "Core_result_zero_extended_u32": True, "slots_unchanged": True,
                       "result_slot_guards_unchanged": True, "C_status": c_status,
                       "RAX_meaning": "Core_result" if self.entry_offset is None else "C_wrapper_status",
                       "guards_unchanged": True, "RX_bytes_unchanged": True,
                       "native_started_ns": started, "native_finished_ns": finished,
                       "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(work[16:-16])}
                write_json(self.folder / (stem + ".observation.json"), row)
                self.observations.append(row)
                return result, out[16:-16], work[16:-16]
