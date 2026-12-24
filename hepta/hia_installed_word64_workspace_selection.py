"""Explicit installed word64 selection; no image is mapped by selection.

The wrapper names one unchanged installed-M3 payload and the actual package
implementation. The previous scalar object profile, Typed workspace profile
and source-export profiles remain distinct and retain their refusals.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import os
from pathlib import Path
import re
import threading

from .hia_installed_m3_core_producer import (
    InstalledM3Selection, canonical, decode, digest, same, relative, hash_value,
)
from .hia_installed_word64_owner_view import InstalledM3FourRoleView, owner_specs
from .hia_program_selfhost import _read, _open_directory

PROFILE = "installed-module-m3-word64-workspace-elf-v1"
SCHEMA = "hepta.hia.installed-word64-workspace.v1"
IDENTITY_SCHEMA = "hepta.hia.installed-word64-workspace-identity.v1"
TARGET = "x86_64-unknown-linux-gnu"
MAX_WORKSPACE_BYTES = 8 << 20
MAX_MANIFEST_BYTES = 1 << 20
_ACTIVE = ContextVar("hia_installed_word64_workspace", default=None)
_REQUEST = ContextVar("hia_installed_word64_original_worker_request", default=None)
PACKAGE_FILES = (
    "hepta/hia_installed_word64_workspace_selection.py",
    "hepta/hia_installed_word64_workspace_bridge.py",
    "hepta/hia_installed_word64_workspace_agent.py",
    "hepta/hia_installed_word64_workspace_owner.py",
    "hepta/hia_installed_word64_owner_view.py",
    "hepta/hia_word64_workspace_owned.py",
    "hepta/hia_word64_workspace_process_owner.py",
    "hepta/hia_word64_workspace_products.py",
    "hepta/hia_word64_workspace_protocol.py",
    "hepta/hia_word64_workspace_pipeline.py",
    "hepta/hia_word64_workspace_transport.py",
    "hepta/hia_agent_worker.py", "hepta/hia_agent_service.py", "hepta/hia_agent_contract.py",
    "hepta/hia_installed_word64_assembly.py", "hepta/hia_assembly_workspace_native.py",
    "hepta/hia_assembly_core_native.py", "hepta/hia_assembly_source_positions.py",
)
ENTRY_PROTOCOL = {
    "workspace_schema": "hepta.hia.core-workspace.v1",
    "source_format": "core-workspace-json.v1",
    "module_input_schema": "hepta.hia.comp-json.v5",
    "parameters": ["readbuf", "mutbuf", "mutbuf"], "returns": ["u32"],
    "effects": ["read", "write", "trap"],
    "native_owner_ABI": "classic-six-C-arguments",
    "entry_identifier": "[A-Za-z_][A-Za-z0-9_]{0,63}",
}
SCOPE = {
    "default_selected": False, "generated_target_execution": False,
    "evaluation": False, "adoption": False, "rollback": False, "slot_invocation": False,
    "encoding_check": False, "machine_refinement": False,
    "installed_cold_rebuild_verified": False, "release_qualified": False,
    "original_M3_qualification_transferred": False,
}
BUDGETS = {"native_stage_seconds": 20, "native_cleanup_seconds": 3,
    "native_cpu_seconds": 10, "native_address_space_bytes": 256 << 20,
    "native_stack_bytes": 8 << 20, "native_core_bytes": 0,
    "external_Worker_seconds": 120, "external_transport_seconds": 180}


def require(value, message):
    if not value:
        raise ValueError(message)


def implementation_projection(original):
    require(type(original) is InstalledM3Selection and original.installed is True,
            "one actual installed M3 payload required")
    original.check()
    root = Path(__file__).resolve(strict=True).parent.parent
    result = {}
    for name in PACKAGE_FILES:
        item = original.source_snapshots.get(name)
        require(item is not None and item.path == root / name
                and item.path.resolve(strict=True) == item.path,
                "installed word64 implementation is missing from the package source roster")
        result[name] = {"bytes": len(item.raw), "sha256": digest(item.raw)}
    original.check()
    return result


class InstalledWord64Selection:
    """Readonly wrapper admission; a later fresh child owns every native call."""
    profile = PROFILE
    codegen_backend = "hia-native-installed-m3-word64-workspace"

    def __init__(self, path, expected_sha256):
        require(hash_value(expected_sha256), "explicit wrapper manifest SHA256 required")
        self.path = Path(path)
        require(self.path.is_absolute() and self.path.resolve(strict=True) == self.path,
                "canonical installed wrapper path required")
        self.snapshot = _read(self.path, MAX_MANIFEST_BYTES)
        require(digest(self.snapshot.raw) == expected_sha256, "wrapper original bytes differ")
        self.sha256 = expected_sha256
        self.value = decode(self.snapshot.raw)
        require(type(self.value) is dict and set(self.value) == {
            "schema", "profile", "target", "original_m3", "implementation",
            "owner_roles", "entry_protocol", "budgets", "scope"},
            "closed installed word64 wrapper required")
        require(self.value["schema"] == SCHEMA and self.value["profile"] == PROFILE
                and self.value["target"] == TARGET
                and same(self.value["owner_roles"], owner_specs())
                and same(self.value["entry_protocol"], ENTRY_PROTOCOL)
                and same(self.value["budgets"], BUDGETS) and same(self.value["scope"], SCOPE),
                "word64 wrapper changes its fixed role, ABI, scope or budget")
        pin = self.value["original_m3"]
        require(type(pin) is dict and set(pin) == {"path", "sha256"}
                and hash_value(pin["sha256"]), "unchanged original M3 manifest pin required")
        relative(pin["path"])
        original_path = self.path.parent / pin["path"]
        require(original_path.resolve(strict=True) == original_path and original_path != self.path,
                "original M3 path escapes its canonical wrapper")
        self.original = InstalledM3Selection(original_path, pin["sha256"])
        self.view = InstalledM3FourRoleView(self.original)
        self.owner = (os.getpid(), threading.get_ident())
        self._implementation = implementation_projection(self.original)
        require(same(self._implementation, self.value["implementation"]),
                "wrapper implementation differs from the installed original source roster")
        self._view = self.view.identity()
        self.check()

    def check(self):
        require(self.owner == (os.getpid(), threading.get_ident()),
                "installed selection cannot cross an unadmitted process or thread")
        current = _read(self.path, MAX_MANIFEST_BYTES)
        require(current.raw == self.snapshot.raw and current.identity == self.snapshot.identity,
                "installed wrapper source or physical identity changed")
        self.original.check()
        require(same(implementation_projection(self.original), self._implementation)
                and same(self.view.identity(), self._view),
                "installed package or four original M3 roles changed")

    def check_selection(self):
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
        from .hia_typed_workspace_producer import selected_typed_workspace_producer
        from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
        from .hia_native_helpers import native_helpers_identity
        from .hia_scalar_call_execution_scope import selected_scalar_call_execution
        self.check()
        require(all(value is None for value in (
            selected_compiler_producer(), selected_hosted_scalar_producer(),
            selected_typed_workspace_producer(), selected_complete_pipeline_producer(), selected_scalar_call_execution()))
            and native_helpers_identity() == {}
            and _ACTIVE.get() in (None, self),
            "word64 selection is exclusive with existing producers and selected helpers")

    def identity(self):
        self.check()
        return decode(canonical({"schema": IDENTITY_SCHEMA, "profile": PROFILE,
            "wrapper_path": str(self.path), "wrapper_sha256": self.sha256,
            "wrapper_copy_identity": list(self.snapshot.identity),
            "implementation": self._implementation, "four_roles": self._view,
            "scope": SCOPE, "budgets": BUDGETS, "entry_protocol": ENTRY_PROTOCOL}))

    def description(self):
        self.check_selection()
        from .hia_installed_word64_assembly import input_profile, producer_binding
        assembly = {**input_profile(), "producer": producer_binding(self.original)}
        return {"schema": IDENTITY_SCHEMA, "profile": PROFILE,
            "kind": "installed-word64-workspace-elf", "codegen_backend": self.codegen_backend,
            "target_triple": TARGET, "object_format": "elf", "output_kind": "executable",
            "verification_claims": ["core_admission"], "lowering_selection": "canonical",
            "selection": self.identity(), "selection_implies_native_entry": False,
            "assembly_workspace_frontend": assembly,
            "compile_only": True, "scope": SCOPE}

    def backend_identity(self, worker_source_sha256):
        require(hash_value(worker_source_sha256), "actual Worker implementation digest required")
        return digest(canonical({"producer": self.description(), "worker_source_sha256": worker_source_sha256}))


def selected_word64_workspace():
    return _ACTIVE.get()


def original_worker_request():
    value = _REQUEST.get()
    require(type(value) is bytes and 0 < len(value) <= 8 << 20,
            "original validated Worker stdin bytes are unavailable")
    return value


@contextmanager
def worker_request_scope(raw):
    require(selected_word64_workspace() is not None and _REQUEST.get() is None
            and type(raw) is bytes and 0 < len(raw) <= 8 << 20,
            "one original selected Worker request required")
    token = _REQUEST.set(raw)
    try:
        yield
    finally:
        _REQUEST.reset(token)


@contextmanager
def installed_word64_scope(profile, manifest, manifest_sha256):
    from .hia_native_helpers import native_helpers_scope, native_helpers_scope_active
    require(profile == PROFILE and _ACTIVE.get() is None
            and not native_helpers_scope_active()
            and not any(name.startswith(("HEPTA_HIA_",)) for name in os.environ),
            "word64 selection cannot reuse an active or ambient helper scope")
    selected = InstalledWord64Selection(manifest, manifest_sha256)
    selected.check_selection()
    token = _ACTIVE.set(selected)
    try:
        # Preserve the ordinary Worker's empty helper scope. It cannot become
        # permission to call the native composition in this process.
        with native_helpers_scope(None, None):
            selected.check_selection()
            yield selected
            selected.check_selection()
    finally:
        _ACTIVE.reset(token)


def prepare_wrapper(original_manifest, original_sha256, destination):
    """Pure installation metadata preparation; no owner, native entry or qualification."""
    original = InstalledM3Selection(Path(original_manifest), original_sha256)
    view = InstalledM3FourRoleView(original)
    destination = Path(destination)
    require(destination.is_absolute() and destination.parent.resolve(strict=True) == destination.parent
            and not destination.exists(), "fresh canonical wrapper output required")
    rel = original.manifest_path.relative_to(destination.parent).as_posix()
    relative(rel)
    value = {"schema": SCHEMA, "profile": PROFILE, "target": TARGET,
        "original_m3": {"path": rel, "sha256": original.sha256},
        "implementation": implementation_projection(original), "owner_roles": owner_specs(),
        "entry_protocol": ENTRY_PROTOCOL, "budgets": BUDGETS, "scope": SCOPE}
    before = view.identity()
    raw = canonical(value)
    require(len(raw) <= MAX_MANIFEST_BYTES, "bounded installed wrapper manifest required")
    parent_fd = _open_directory(destination.parent)
    parent_identity = os.fstat(parent_fd)
    identity = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_uid, item.st_gid)
    try:
        descriptor = os.open(destination.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(parent_fd)
        named_parent = _open_directory(destination.parent)
        try:
            require(identity(os.fstat(named_parent)) == identity(os.fstat(parent_fd)) == identity(parent_identity),
                    "wrapper parent was replaced during preparation")
        finally:
            os.close(named_parent)
        checked = InstalledWord64Selection(destination, digest(raw))
        require(same(checked.view.identity(), before), "source changed during wrapper preparation")
        checked.check()
        return {"schema": SCHEMA, "status": "INSTALLED_WRAPPER_BYTES_ADMITTED_NOT_QUALIFIED",
            "profile": PROFILE, "manifest_path": str(destination), "manifest_sha256": digest(raw),
            "identity": checked.identity(), "default_selected": False, "installed_MCP_verified": False,
            "generated_target_execution": False}
    finally:
        # Keep any original partial output; do not replace or retry it.
        os.close(parent_fd)
