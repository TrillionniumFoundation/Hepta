"""The original guarded compiler-role I/O for an explicitly owned child.

Only the closed installed M3 role view supplies executable bytes. The old V5
constructor and pins remain in their original module. No ordinary Worker or
MCP selector imports this module. Its private composition returns an unadmitted
child result; fresh process ownership and post-ECHILD reconciliation remain
mandatory responsibilities of the separate parent before accepting output.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import re
import stat
import struct
import time

from .hia_json_preflight_native import NativeHiaJsonImage, MAX_NODES, MAX_DEPTH
from .hia_json_decode_native import arena_sizes
from .hia_installed_word64_owner_view import InstalledM3FourRoleView, ROLES


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")


def identity(info):
    return {"dev": info.st_dev, "ino": info.st_ino, "mode": info.st_mode,
            "uid": info.st_uid, "gid": info.st_gid, "nlink": info.st_nlink, "size": info.st_size}


def disjoint(regions):
    for address, size, _name in regions:
        require(type(address) is int and type(size) is int
                and 0 < address < 1 << 64 and 0 < size <= (1 << 64) - address,
                "invalid actual live backing extent")
    for i, (left, size, name) in enumerate(regions):
        for right, other_size, other_name in regions[i + 1:]:
            require(left + size <= right or right + other_size <= left,
                    "owned backing overlap: " + name + "/" + other_name)


class OwnedRegion:
    """Separate profile for existing frontend/linker scratch sizes, not v4 widening."""
    def __init__(self, folder, name, initial, maximum):
        require(type(initial) is bytes and type(maximum) is int
                and 0 <= len(initial) <= maximum <= (64 << 20) + 64,
                "workspace owner allocation exceeds its existing role bound")
        require(re.fullmatch(r"owned-workspace-[0-9]{3}-(output|workspace)[.]bin", name) is not None,
                "fixed owned storage name required")
        info = folder.lstat()
        require(folder.resolve(strict=True) == folder and stat.S_ISDIR(info.st_mode)
                and info.st_uid == os.geteuid() and not info.st_mode & 0o077,
                "private owned directory required")
        self.folder, self.path = folder, folder / name
        self.directory = (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
        self.fd, self.mapping, self.view = None, None, None
        self.size = len(initial) + 32
        try:
            self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            guarded = b"\xa7" * 16 + initial + b"\x7a" * 16
            offset = 0
            while offset < len(guarded):
                size = os.write(self.fd, guarded[offset:offset + 65536])
                require(size > 0, "owned region initialization did not complete")
                offset += size
            actual = os.fstat(self.fd)
            require(stat.S_ISREG(actual.st_mode) and stat.S_IMODE(actual.st_mode) == 0o600
                    and actual.st_nlink == 1 and actual.st_uid == os.geteuid()
                    and actual.st_size == self.size, "fresh owned storage custody differs")
            self.identity = identity(actual)
            self.mapping = mmap.mmap(self.fd, self.size, flags=mmap.MAP_SHARED,
                                     prot=mmap.PROT_READ | mmap.PROT_WRITE)
            require(self.mapping[:] == guarded, "owned region initial bytes differ")
            self.view = (ctypes.c_ubyte * self.size).from_buffer(self.mapping)
            self.pointer = ctypes.addressof(self.view) + 16
            self.check()
        except BaseException:
            self.close()
            raise

    def check(self):
        actual = os.fstat(self.fd)
        named = self.path.lstat()
        folder = self.folder.lstat()
        require(identity(actual) == self.identity and identity(named) == self.identity
                and self.path.resolve(strict=True) == self.path
                and self.directory == (folder.st_dev, folder.st_ino, folder.st_mode,
                                       folder.st_uid, folder.st_gid),
                "owned storage identity changed")

    def bytes(self):
        self.check()
        return self.mapping[:]

    def flush(self):
        self.mapping.flush()
        self.check()

    def close(self):
        self.view = None
        if self.mapping is not None:
            self.mapping.close()
            self.mapping = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


class SourceBuiltOwner:
    """A fixed M3 compiler role inside an already-owned disposable process.

    Construction requires the live, single-use context issued by the dedicated
    installed child entry. The original guarded invocation body remains below;
    only the separate parent can admit output after real cleanup and ECHILD.
    """
    def __init__(self, folder, role, view, observations, context):
        from .hia_installed_word64_workspace_owner import _OwnedInvocationContext
        require(type(context) is _OwnedInvocationContext,
                "dedicated live installed child context required")
        context.check(view, folder, role)
        self.context, self.view = context, view
        require(type(view) is InstalledM3FourRoleView and type(role) is str and role in ROLES,
                "closed installed four-role view required")
        require(type(observations) is list, "original mutable observation list required")
        image = view._image_for_owner(role)
        self.folder, self.role, self.image, self.observations = folder, role, image, observations
        self.loaded = NativeHiaJsonImage(image, digest(image))
        self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
        require(self.address and ctypes.string_at(self.address, len(image)) == image,
                "actual new owner RX bytes differ")
        context.check(view, folder, role)

    def invoke(self, source_raw, output_initial, workspace_initial, *, output_limit, workspace_limit):
        self.context.check(self.view, self.folder, self.role)
        try:
            return self._invoke_guarded_original(source_raw, output_initial, workspace_initial,
                output_limit=output_limit, workspace_limit=workspace_limit)
        finally:
            self.context.check(self.view, self.folder, self.role)

    def _invoke_guarded_original(self, source_raw, output_initial, workspace_initial, *, output_limit, workspace_limit):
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
                disjoint([
                    (ctypes.addressof(source), len(source_before), "source"),
                    (output.pointer - 16, output.size, "output"),
                    (workspace.pointer - 16, workspace.size, "workspace"),
                    (self.address, len(self.image), "RX_owner"),
                ])
                before = {
                    "schema": "hepta.audit.explicit-workspace-native-call.v1", "sequence": index,
                    "role": self.role, "ABI": "classic-six-C-arguments",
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
                result = self.loaded._entry(
                    ctypes.addressof(source) + 16, len(source_raw),
                    output.pointer, len(output_initial), workspace.pointer, len(workspace_initial))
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
                       "guards_unchanged": True, "RX_bytes_unchanged": True,
                       "native_started_ns": started, "native_finished_ns": finished,
                       "output_sha256": digest(out[16:-16]), "workspace_sha256": digest(work[16:-16])}
                write_json(self.folder / (stem + ".observation.json"), row)
                self.observations.append(row)
                return result, out[16:-16], work[16:-16]


def _compile_in_owner(raw, entry, view, folder, observations, events, context):
    """Private child-side composition; no Worker selector or process launcher.

    The caller must already be the dedicated bounded owner child. Its parent
    must retain the new actual request/owner/native records, confirm terminal
    cleanup/ECHILD, and reconcile every guarded mutable file before admitting
    the compiled payload. This function deliberately returns no qualified or
    installation status and does not execute the resulting target.
    """
    from . import hia_word64_workspace_transport as transport
    from .hia_word64_workspace_pipeline import _compile_with_owner_factory
    from .hia_installed_m3_core_producer import canonical

    require(type(view) is InstalledM3FourRoleView and type(raw) is bytes,
            "closed installed view and original workspace bytes required")
    require(type(observations) is list and observations == [] and type(events) is list and events == [],
            "fresh per-call observation and event lists required")
    folder = Path(folder)
    info = folder.lstat()
    require(folder.is_absolute() and folder.resolve(strict=True) == folder
            and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o700,
            "fresh private owned output directory required")
    from .hia_installed_word64_workspace_owner import _OwnedInvocationContext
    require(type(context) is _OwnedInvocationContext, "fresh dedicated child context required")
    context.check(view, folder)
    before = view.identity()
    write_json(folder / "installed-word64-selection.before.json", before)
    returned = False
    try:
        compiled = _compile_with_owner_factory(raw, entry, folder, transport, observations, events,
            lambda: {role: SourceBuiltOwner(folder, role, view, observations, context) for role in ROLES},
            expected_canonical_core=context.expected_canonical_core())
        returned = True
        return {"schema": "hepta.audit.installed-word64-composition-return.v1",
            "status": "RETURNED_AWAITING_NEW_PROCESS_OWNER_ADMISSION",
            "workspace_sha256": digest(raw), "selection": before, "compiled": compiled,
            "fresh_process_owner_verified": False, "guarded_mutable_outputs_reconciled_by_parent": False,
            "target_execution_authority": False, "ordinary_Worker_or_MCP_admission": False}
    finally:
        context.check(view, folder)
        after = view.identity()
        require(canonical(after) == canonical(before), "installed selection changed during its owned composition")
        write_json(folder / "installed-word64-selection.after.json", {
            "composition_returned": returned, "selection": after,
            "fresh_process_owner_verified": False, "guarded_mutable_outputs_reconciled_by_parent": False})


def _admit_graph_in_owner(raw, entry, view, folder, observations, events, context):
    """Private child-side composition; no Worker selector or process launcher.

    The caller must already be the dedicated bounded owner child. Its parent
    must retain the new actual request/owner/native records, confirm terminal
    cleanup/ECHILD, and reconcile every guarded mutable file before admitting
    the compiled payload. This function deliberately returns no qualified or
    installation status and does not execute the resulting target.
    """
    from . import hia_word64_workspace_transport as transport
    from .hia_word64_workspace_pipeline import _admit_graph_with_owner_factory
    from .hia_installed_m3_core_producer import canonical

    require(type(view) is InstalledM3FourRoleView and type(raw) is bytes,
            "closed installed view and original workspace bytes required")
    require(type(observations) is list and observations == [] and type(events) is list and events == [],
            "fresh per-call observation and event lists required")
    folder = Path(folder)
    info = folder.lstat()
    require(folder.is_absolute() and folder.resolve(strict=True) == folder
            and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o700,
            "fresh private owned output directory required")
    from .hia_installed_word64_workspace_owner import _OwnedInvocationContext
    require(type(context) is _OwnedInvocationContext, "fresh dedicated child context required")
    context.check(view, folder)
    before = view.identity()
    write_json(folder / "installed-word64-selection.before.json", before)
    returned = False
    try:
        compiled = _admit_graph_with_owner_factory(raw, entry, folder, observations, events,
            lambda: {"graph": SourceBuiltOwner(folder, "graph", view, observations, context)})
        returned = True
        return {"schema": "hepta.audit.installed-word64-composition-return.v1",
            "status": "RETURNED_AWAITING_NEW_PROCESS_OWNER_ADMISSION",
            "workspace_sha256": digest(raw), "selection": before, "compiled": compiled,
            "fresh_process_owner_verified": False, "guarded_mutable_outputs_reconciled_by_parent": False,
            "target_execution_authority": False, "ordinary_Worker_or_MCP_admission": False}
    finally:
        context.check(view, folder)
        after = view.identity()
        require(canonical(after) == canonical(before), "installed selection changed during its owned composition")
        write_json(folder / "installed-word64-selection.after.json", {
            "composition_returned": returned, "selection": after,
            "fresh_process_owner_verified": False, "guarded_mutable_outputs_reconciled_by_parent": False})
