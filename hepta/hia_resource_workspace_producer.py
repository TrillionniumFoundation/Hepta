"""Explicit compile-only resource workspace producer for the one-request worker.

The operator selects the four fixed HIA owners. Tool callers provide data,
not manifests or executable paths. Workspace admission and ELF production
retain separate raw bytes and identities; neither selection nor a build
receipt claims target execution or independent machine-code refinement.
Resource types describe only the compilation ABI. No live buffers or pointers
enter this producer, and selection does not establish storage ownership.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from hashlib import sha256
import json
import re

from .hia_arm64_scalar import _package_source_snapshot
from .hia_native_helpers import (
    native_helpers_identity, require_resource_workspace_composition,
    resource_workspace_composition_selected,
)

PROFILE = "hepta.hia.agent.resource-workspace-elf.v1"
IDENTITY_SCHEMA = "hepta.hia.agent.resource-workspace-producer.v1"
INSTALLED_BINDING_SCHEMA = "hepta.hia.resource-workspace-installed-source.v1"
INSTALLED_BUILD_SCHEMA = "hepta.hia.resource-module-installed-build.v1"
SOURCE_SCOPE = "installed-worker-and-four-resource-module-owners.v1"
MODULE_OBJECT_PROFILE = "hia.resource-module-kernel.v1-linux-x86_64"
BUILD_PROFILE = "hia.resource-module-native.v1-linux-x86_64"
KERNEL_POLICY = "borrowed-u64-original-cfg-origin-checks.v1"
MEMORY_AUTHORITY_REQUIRED = "owned-disjoint-resource-slots.v1"
TARGET = "x86_64-unknown-linux-gnu"
MAX_WORKSPACE_BYTES = 8 << 20
_ACTIVE = ContextVar("hia_operator_resource_workspace_producer", default=None)


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


@dataclass(frozen=True)
class ResourceWorkspaceProducer:
    profile: str
    graph_manifest: str
    graph_manifest_sha256: str
    object_manifest: str
    object_manifest_sha256: str
    linker_manifest: str
    linker_manifest_sha256: str
    frontend_manifest: str
    frontend_manifest_sha256: str
    composition: object = field(default=None, init=False, repr=False, compare=False)
    _source_sha256: str = field(default="", init=False, repr=False, compare=False)

    def __post_init__(self):
        values = self._selection()
        if (any(type(value) is not str or not value for value in values)
                or self.profile != PROFILE
                or any(not _digest(values[index]) for index in (2, 4, 6, 8))):
            raise ValueError("resource workspace producer requires its exact nine-field selection")
        binding = require_resource_workspace_composition(values)
        object.__setattr__(self, "composition", binding)
        object.__setattr__(self, "_source_sha256", _package_source_snapshot())
        self.check_selection()

    @property
    def codegen_backend(self):
        return "hia-native-resource-modules"

    def _selection(self):
        return (self.profile, self.graph_manifest, self.graph_manifest_sha256,
                self.object_manifest, self.object_manifest_sha256,
                self.linker_manifest, self.linker_manifest_sha256,
                self.frontend_manifest, self.frontend_manifest_sha256)

    def check_selection(self):
        # installation_manifest() calls backend_identity(); do not call it from
        # this selection check, description(), or backend_identity().
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
        from .hia_typed_workspace_producer import selected_typed_workspace_producer
        current = require_resource_workspace_composition(self._selection())
        if (current is not self.composition or current.profile != PROFILE
                or self.profile != PROFILE
                or selected_compiler_producer() is not None
                or selected_hosted_scalar_producer() is not None
                or selected_typed_workspace_producer() is not None
                or native_helpers_identity()
                or (_ACTIVE.get() is not None and _ACTIVE.get() is not self)):
            raise ValueError("resource workspace producer differs from its exclusive worker composition")
        if _package_source_snapshot() != self._source_sha256:
            raise ValueError("resource workspace installed Python source changed")
        current.check()

    def description(self):
        """Describe the selected owners; no graph, object, or linker entry runs."""
        self.check_selection()
        selected = self.composition.identity()
        return {
            "schema": IDENTITY_SCHEMA,
            "kind": "resource-workspace-elf",
            "profile": self.profile,
            "codegen_backend": self.codegen_backend,
            "administrator_selected": True,
            "workspace_schema": "hepta.hia.core-workspace.v1",
            "module_object_profile": MODULE_OBJECT_PROFILE,
            "build_profile": BUILD_PROFILE,
            "kernel_policy": KERNEL_POLICY,
            "memory_authority_required": MEMORY_AUTHORITY_REQUIRED,
            "source_scope": SOURCE_SCOPE,
            "target_triple": TARGET,
            "object_format": "elf",
            "output_kind": "executable",
            "lowering_selection": "canonical",
            "verification_claims": ["core_admission"],
            "native_images": selected["native_images"],
            "compiler_sha256": selected["compiler_sha256"],
            "source_snapshot_sha256": self._source_sha256,
            "selection_implies_native_entry": False,
            "selection_is_correctness_proof": False,
            "encoding_check_supported": False,
            "behavior_equivalence_supported": False,
            "lowering_refinement_supported": False,
            "evaluate_supported": False,
            "adopt_supported": False,
            "rollback_supported": False,
            "slot_invocation_supported": False,
            "generated_program_executed": False,
            "resource_execution_supported": False,
            "resource_pointer_ownership_established": False,
            "memory_authority_established_by_build": False,
            "live_resource_inputs_accepted": False,
            "os_entry_action": "trap",
            "whole_worker_native": False,
        }

    def backend_identity(self, worker_source_sha256):
        if not _digest(worker_source_sha256):
            raise ValueError("an exact actual installed worker SHA256 is required")
        return sha256(_wire({
            "producer": self.description(),
            "worker_source_sha256": worker_source_sha256,
        })).hexdigest()

    def _check_current_request(self, raw, entry):
        self.check_selection()
        if _ACTIVE.get() is not self:
            raise ValueError("resource workspace entry requires the current selected producer")
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_WORKSPACE_BYTES:
            raise ValueError("resource workspace exceeds the original 8 MiB input limit")
        if type(entry) is not str or not entry:
            raise ValueError("resource workspace requires an explicit entry symbol")

    def admit_workspace(self, raw: bytes, *, entry: str):
        """Call the fixed graph/Core admission path, with no object or linker."""
        self._check_current_request(raw, entry)
        from .hia_resource_modules import admit_installed_resource_workspace
        result = admit_installed_resource_workspace(raw, entry=entry)
        self._check_current_request(raw, entry)
        return result

    def build_workspace(self, raw: bytes, destination, *, entry: str,
                        expected_canonical_core: bytes):
        """Build a new unexecuted ELF only after a fresh exact Core comparison."""
        self._check_current_request(raw, entry)
        if type(expected_canonical_core) is not bytes or not expected_canonical_core:
            raise ValueError("resource workspace build requires the original canonical Core bytes")
        from .hia_resource_modules import build_installed_resource_workspace
        path = build_installed_resource_workspace(
            raw, destination, entry=entry, expected_canonical_core=expected_canonical_core)
        self._check_current_request(raw, entry)
        return path


def selected_resource_workspace_producer():
    return _ACTIVE.get()


@contextmanager
def resource_workspace_producer_scope(profile=None, *, graph_manifest=None,
        graph_manifest_sha256=None, object_manifest=None, object_manifest_sha256=None,
        linker_manifest=None, linker_manifest_sha256=None,
        frontend_manifest=None, frontend_manifest_sha256=None):
    """Nine operator fields, all present or all omitted; no caller selection."""
    if _ACTIVE.get() is not None:
        raise ValueError("a resource workspace producer is already selected")
    fields = (graph_manifest, graph_manifest_sha256, object_manifest,
              object_manifest_sha256, linker_manifest, linker_manifest_sha256,
              frontend_manifest, frontend_manifest_sha256)
    if profile is None:
        if any(value is not None for value in fields):
            raise ValueError("resource workspace manifests require the explicit producer profile")
        if resource_workspace_composition_selected():
            raise ValueError("resource workspace owners require their matching producer profile")
        producer = None
    else:
        producer = ResourceWorkspaceProducer(profile, *fields)
    token = _ACTIVE.set(producer)
    try:
        yield producer
        if producer is not None:
            producer.check_selection()
    finally:
        _ACTIVE.reset(token)
