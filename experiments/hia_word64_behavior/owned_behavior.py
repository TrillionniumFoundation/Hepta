"""A fixed admitted classic probe using the existing guarded-storage helpers."""
from __future__ import annotations
import ctypes
import time

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from experiments.hia_compiler_modules_v5_workspace.owned_native import (
    OwnedRegion, disjoint, require, digest, write_json)
from . import behavior_cases as cases


class AdmittedClassicProbe:
    def __init__(self, folder, kind, group, image, origin, request_sha, group_sha):
        rows, raw = cases.group_document(kind, group)
        require(type(image) is bytes and 0 < len(image) <= 1 << 20
            and origin["image_sha256"] == digest(image) and origin["classic_entry_offset"] == 0
            and origin["classic_parameters"] == ["pointer", "u64", "pointer", "u64", "pointer", "u64"]
            and origin["original_f0_ABI"]["parameters"] == ["readbuf", "mutbuf", "mutbuf"]
            and origin["original_f0_ABI"]["returns"] == ["u32"]
            and origin["original_f0_ABI"]["effects"] == ["read", "write", "trap"]
            and group_sha == digest(raw), "actual complete classic bridge and complete fixed behavior group required")
        self.folder, self.kind, self.rows, self.image = folder, kind, rows, image
        self.request_sha, self.group_sha = request_sha, group_sha
        self.loaded = NativeHiaJsonImage(image, digest(image))
        self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
        require(self.address and ctypes.string_at(self.address, len(image)) == image,
                "classic target RX mapping differs from admitted bytes")

    def invoke(self, index):
        require(type(index) is int and 0 <= index < len(self.rows) <= cases.MAX_GROUP_CALLS,
                "one complete fixed finite target group required")
        case = self.rows[index]
        raw, output_initial, workspace_initial = case.source, case.output, case.workspace
        require(len(raw) <= 17 and len(output_initial) <= 4097 and len(workspace_initial) <= 32,
                "fixed finite behavior buffers exceed their original small bounds")
        source = ctypes.create_string_buffer(b"\x73" * 16 + raw + b"\x37" * 16, len(raw) + 32)
        source_before = source.raw
        stem = "call-" + str(index).zfill(3)
        with (self.folder / (stem + ".input.bin")).open("xb") as stream:
            stream.write(raw)
        with OwnedRegion(self.folder, "owned-workspace-" + str(index).zfill(3) + "-output.bin",
                         output_initial, 1 << 20) as output:
            with OwnedRegion(self.folder, "owned-workspace-" + str(index).zfill(3) + "-workspace.bin",
                             workspace_initial, 1 << 20) as workspace:
                disjoint([(ctypes.addressof(source), len(source), "source"),
                    (output.pointer - 16, output.size, "output"),
                    (workspace.pointer - 16, workspace.size, "workspace"),
                    (self.address, len(self.image), "RX_classic_target")])
                before = {"schema": "hepta.audit.word64-classic-target-call.v1", "sequence": index,
                    "role": self.kind, "case": case.name, "ABI": "classic-six-C-arguments",
                    "entry_offset": 0, "request_sha256": self.request_sha, "group_sha256": self.group_sha,
                    "image_sha256": digest(self.image), "source_sha256": digest(raw), "source_bytes": len(raw),
                    "output_bytes": len(output_initial), "workspace_bytes": len(workspace_initial),
                    "output_initial_sha256": digest(output_initial), "workspace_initial_sha256": digest(workspace_initial),
                    "output_storage": output.path.name, "workspace_storage": workspace.path.name,
                    "output_identity": output.identity, "workspace_identity": workspace.identity,
                    "actual_backings_disjoint": True, "expected_signal": case.expected_signal}
                # An expected signal has a real pre-entry request and persistent
                # guarded files; it cannot produce a successful return record.
                write_json(self.folder / (stem + ".request.json"), before)
                started = time.monotonic_ns()
                value = self.loaded._entry(ctypes.addressof(source) + 16, len(raw),
                    output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
                finished = time.monotonic_ns()
                require(type(value) is int and 0 <= value <= 0xffffffff,
                        "classic probe full RAX is not a canonical u32")
                out, work = output.bytes(), workspace.bytes()
                require(source.raw == source_before and ctypes.string_at(self.address, len(self.image)) == self.image
                    and out[:16] == work[:16] == b"\xa7" * 16 and out[-16:] == work[-16:] == b"\x7a" * 16,
                    "classic probe source, RX or physical guards changed")
                output.flush()
                workspace.flush()
                row = {**before, "core_u32": value, "full_RAX_zero_extended_u32": True,
                    "source_unchanged": True, "guards_unchanged": True, "RX_bytes_unchanged": True,
                    "native_started_ns": started, "native_finished_ns": finished,
                    "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(work[16:-16])}
                write_json(self.folder / (stem + ".observation.json"), row)
                return row, out[16:-16], work[16:-16]
