"""Explicit module graph to pinned selfhost object continuation.

Operator selection chooses executable authority, never correctness evidence.
Every request rereads the complete selected files. Emit repeats the original
module/interface/Core admission and compares all canonical bytes before the
unchanged selfhost builder may run. No inline, direct emitter or linker fallback.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import math
from pathlib import Path
import time

from .hia_arm64_scalar import _package_source_snapshot
from .hia_compiler_producer import SelfhostProducer, _wire
from .hia_core_module_graph_image import NativeCoreModuleGraph, SOURCE, SCHEMA
from .hia_core_module_graph_native import installed_module_graph
from .hia_json_preflight_native import MAX_IMAGE_BYTES
from .hia_module_interface import (
    MCP_FORMAT, WORKSPACE_SCHEMA, _link_module_workspace_with_projection,
    _build_linked_module_selfhost, _module_continuation_selection,
    check_module_workspace_receipt,
)
from .hia_program import VerifiedProgram, verify_program
from .hia_program_selfhost import (
    CORE_SCHEMAS, TARGET, MAX_MANIFEST_BYTES, MAX_SOURCE_BYTES,
    SelfhostBuildRejected, _decode, _digest, _path, _read,
)

PROFILE = "hepta.hia.agent.module-selfhost-object.v1"
BINDING_SCHEMA = "hepta.hia.agent.module-selfhost-selection.v1"
IDENTITY_SCHEMA = "hepta.hia.agent.module-selfhost-producer.v1"
MAX_WORKSPACE_BYTES = 8 << 20
_ACTIVE = ContextVar("hia_operator_module_selfhost_producer", default=None)


def module_selfhost_mcp_profile():
    """Data-only operator route declaration; no executable is selected here."""
    return {
        "profile": PROFILE, "candidate_import_format": MCP_FORMAT,
        "workspace_schemas": [WORKSPACE_SCHEMA], "core_schemas": sorted(CORE_SCHEMAS),
        "target": TARGET, "output_kinds": ["object"], "codegen_backend": "hia-selfhost-module",
        "operator_selection_required": True, "default_selected": False,
        "operator_flags": [
            "--module-selfhost-profile", "--module-selfhost-graph-manifest",
            "--module-selfhost-graph-manifest-sha256",
            "--selfhost-compiler-manifest", "--selfhost-compiler-sha256",
        ],
        "worker_entry": "python -m hepta.hia_agent_worker",
        "tools": ["hia_candidate", "hia_verify", "hia_emit", "hia_read"],
        "complete_canonical_core_required": True,
        "fresh_graph_and_interface_admission_before_compile": True,
        "compiler_pin_is_correctness_proof": False,
        "supported_claims": ["core_admission"],
        "complete_source_map": "same native graph; explicit availability in candidate diagnostics",
        "machine_map_available": False, "machine_refinement_proved": False,
        "module_adapter_inlining_used": False, "hosted_codegen_fallback": False,
        "target_execution_enabled": False, "slot_invocation_supported": False,
        "MCP_available": False, "Rust_MCP_transport_qualified": False,
        "whole_native_delivery_qualified": False,
    }


def _require(condition, message):
    if not condition:
        raise SelfhostBuildRejected("E_HIA_MODULE_SELFHOST_PROFILE", message)


def require_module_selfhost_core(program):
    # This route retains the ordinary selfhost API's explicit v8/v9 scope.
    # Do not widen the old Agent SelfhostProducer's primitive-v8-only selector.
    checked = verify_program(program)
    value = checked.as_dict()
    _require(checked.structured_bytes is None and value["schema"] in CORE_SCHEMAS,
             "module continuation requires complete explicit primitive Core v8/v9")
    return checked


class _ModuleCompiler(SelfhostProducer):
    require_core = staticmethod(require_module_selfhost_core)


class ModuleSelfhostProducer:
    profile = PROFILE
    codegen_backend = "hia-selfhost-module"
    core_schemas = tuple(sorted(CORE_SCHEMAS))

    def __init__(self, profile, *, graph_manifest, graph_manifest_sha256,
                 compiler_manifest, compiler_manifest_sha256):
        _require(profile == PROFILE and all(type(value) is str and value for value in (
            graph_manifest, graph_manifest_sha256, compiler_manifest, compiler_manifest_sha256)),
            "module selfhost selection requires all five explicit operator fields")
        _require(_digest(graph_manifest_sha256) and _digest(compiler_manifest_sha256),
                 "module graph and compiler require exact lowercase manifest SHA256 pins")
        _require(Path(graph_manifest).is_absolute() and Path(compiler_manifest).is_absolute(),
                 "operator module graph and compiler manifests must be absolute paths")
        self.graph_manifest = _path(graph_manifest)
        self.compiler_manifest = _path(compiler_manifest)
        _module_continuation_selection(TARGET, "object", None, backend="selfhost",
            manifest=self.compiler_manifest, manifest_sha256=compiler_manifest_sha256)
        graph = _read(self.graph_manifest, MAX_MANIFEST_BYTES)
        _require(sha256(graph.raw).hexdigest() == graph_manifest_sha256,
                 "module graph manifest differs from its operator pin")
        value = _decode(graph.raw)
        _require(type(value) is dict and set(value) == {
            "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
            and value["schema"] == SCHEMA
            and all(_digest(value[name]) for name in (
                "source_sha256", "image_sha256", "compiler_sha256"))
            and type(value["image_path"]) is str and bool(value["image_path"])
            and Path(value["image_path"]).name == value["image_path"]
            and value["image_path"] not in (".", ".."),
            "module graph requires the original closed manifest and adjacent image")
        source = _read(SOURCE, MAX_SOURCE_BYTES)
        image = _read(graph.path.parent / value["image_path"], MAX_IMAGE_BYTES)
        _require(sha256(source.raw).hexdigest() == value["source_sha256"]
                 and sha256(image.raw).hexdigest() == value["image_sha256"],
                 "module graph source or executable differs from the pinned manifest")
        self._graph_snapshots = ((graph, MAX_MANIFEST_BYTES),
                                 (source, MAX_SOURCE_BYTES), (image, MAX_IMAGE_BYTES))
        self.graph_manifest_sha256 = graph_manifest_sha256
        self.graph_value = value
        self.native = installed_module_graph(str(self.graph_manifest))
        _require(type(self.native) is NativeCoreModuleGraph
                 and self.native._observation_identity() == {
                     "manifest_sha256": graph_manifest_sha256,
                     "source_sha256": value["source_sha256"],
                     "image_sha256": value["image_sha256"]},
                 "loaded module graph does not bind the captured manifest/source/image")
        self.compiler = _ModuleCompiler(str(self.compiler_manifest), compiler_manifest_sha256)
        self._source_sha256 = _package_source_snapshot()
        self.check_selection()

    def check_selection(self):
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
        from .hia_typed_workspace_producer import selected_typed_workspace_producer
        from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
        from .hia_scalar_call_execution_scope import selected_scalar_call_execution
        from .hia_linux_owned_scope import selected_linux_owned_execution
        from .hia_macos_scalar_scope import selected_macos_scalar_execution
        from .hia_native_helpers import native_helpers_identity
        _require(all(value is None for value in (
            selected_compiler_producer(), selected_hosted_scalar_producer(),
            selected_typed_workspace_producer(), selected_complete_pipeline_producer(),
            selected_scalar_call_execution(), selected_linux_owned_execution(),
            selected_macos_scalar_execution()))
            and not native_helpers_identity()
            and (_ACTIVE.get() is None or _ACTIVE.get() is self),
            "module selfhost requires an exclusive worker producer selection")
        _require(_package_source_snapshot() == self._source_sha256,
                 "module selfhost installed Python sources changed")
        for original, limit in self._graph_snapshots:
            _require(_read(original.path, limit) == original,
                     "module graph manifest, source or image changed")
        _require(self.native._observation_identity() == {
            "manifest_sha256": self.graph_manifest_sha256,
            "source_sha256": self.graph_value["source_sha256"],
            "image_sha256": self.graph_value["image_sha256"]},
            "loaded graph identity changed")
        self.compiler.selection.check()

    def check_namespace(self, state_root):
        root = Path(state_root).absolute().resolve(strict=False)
        for snapshot, _limit in (*self._graph_snapshots, *self.compiler.selection.snapshots):
            _require(not snapshot.path.is_relative_to(root),
                     "pinned graph/compiler/source inputs must be outside mutable Agent state")
        self.check_selection()

    def description(self):
        self.check_selection()
        return {
            "schema": IDENTITY_SCHEMA, "kind": "module-selfhost-object",
            "profile": PROFILE, "target_triple": TARGET, "object_format": "elf",
            "candidate_import_formats": [MCP_FORMAT], "workspace_schemas": [WORKSPACE_SCHEMA],
            "core_schemas": list(self.core_schemas), "output_kinds": ["object"],
            "graph_manifest_sha256": self.graph_manifest_sha256,
            "graph": dict(self.graph_value), "compiler": self.compiler.description(),
            "python_source_sha256": self._source_sha256,
            "module_adapter_inlining_used": False, "fallback_used": False,
            "machine_map_available": False, "independent_backend_refinement_proved": False,
            "target_execution_enabled": False, "whole_worker_self_hosted": False,
        }

    def backend_identity(self, worker_source_sha256):
        return sha256(_wire({"producer": self.description(),
                             "worker_source_sha256": worker_source_sha256})).hexdigest()

    def binding(self):
        selected = self.description()
        return {"schema": BINDING_SCHEMA, "profile": PROFILE,
                "target_triple": TARGET, "object_format": "elf",
                "graph_manifest_sha256": self.graph_manifest_sha256,
                "graph_source_sha256": self.graph_value["source_sha256"],
                "graph_image_sha256": self.graph_value["image_sha256"],
                "graph_compiler_sha256": self.graph_value["compiler_sha256"],
                "compiler": selected["compiler"], "python_source_sha256": self._source_sha256}

    @staticmethod
    def _deadline(timeout_seconds):
        _require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
                 and 0 < timeout_seconds <= 300,
                 "module continuation requires a finite (0,300] seconds budget")
        return time.monotonic() + timeout_seconds

    @staticmethod
    def _remaining(deadline):
        if time.monotonic() >= deadline:
            raise SelfhostBuildRejected("E_HIA_SELFHOST_TIMEOUT",
                                       "module continuation exhausted its original deadline")

    def _admit_until(self, raw, *, entry, deadline):
        _require(_ACTIVE.get() is self, "the explicit module selfhost scope is not active")
        _require(type(raw) is bytes and 0 < len(raw) <= MAX_WORKSPACE_BYTES
                 and type(entry) is str and bool(entry),
                 "a bounded original module document and explicit entry are required")
        self.check_selection()
        self._remaining(deadline)
        try:
            checked, report, projection = _link_module_workspace_with_projection(
                raw, native=self.native, target=TARGET, include_provenance=True)
            # Provenance is retained separately: the original receipt checker
            # keeps its exact closed schema and proves no source-map authority.
            report = dict(report)
            origin = report.pop("structural_origin")
            checked = require_module_selfhost_core(checked)
            value = checked.as_dict()
            exports = value.get("exports", sorted(checked.scalar_entrypoints))
            _require(entry in exports and entry in checked.scalar_entrypoints,
                     "compile workload entry must be an actual scalar public export")
            self._remaining(deadline)
            graph = {key: value for key, value in report["graph"].items()
                     if key not in ("native_graph_input_sha256", "native_graph_result_sha256")}
            _require(check_module_workspace_receipt(
                raw, checked.canonical_bytes, graph, report, target=TARGET) == projection,
                "original module receipt differs from its deterministic projection")
            return {"program": checked, "interfaces": report, "projection": projection,
                    "origin": origin, "binding": self.binding()}
        finally:
            self.check_selection()
            self._remaining(deadline)

    def admit_workspace(self, raw, *, entry, timeout_seconds):
        return self._admit_until(raw, entry=entry,
                                 deadline=self._deadline(timeout_seconds))

    def build_workspace(self, raw, output, *, entry, expected_canonical_core,
                        expected_interfaces, expected_binding, timeout_seconds):
        deadline = self._deadline(timeout_seconds)
        _require(type(expected_canonical_core) is bytes,
                 "all canonical candidate bytes are required before compilation")
        admitted = self._admit_until(raw, entry=entry, deadline=deadline)
        _require(admitted["program"].canonical_bytes == expected_canonical_core
                 and _wire(admitted["interfaces"]) == _wire(expected_interfaces)
                 and _wire(admitted["binding"]) == _wire(expected_binding),
                 "fresh complete module admission differs from the issued candidate")
        self._remaining(deadline)
        try:
            result = _build_linked_module_selfhost(
                admitted["program"], admitted["interfaces"], output, target=TARGET,
                manifest=self.compiler_manifest, manifest_sha256=self.compiler.selection.sha256,
                deadline=deadline)
            self._remaining(deadline)
            return result
        finally:
            self.check_selection()
            self._remaining(deadline)

    def check_receipt(self, receipt, program, data):
        # The original complete compiler receipt checks remain in force; the
        # small subclass only keeps this separate route's explicit v8/v9 domain.
        self.check_selection()
        self.compiler.check_receipt(receipt, program, data)
        self.check_selection()


def selected_module_selfhost_producer():
    return _ACTIVE.get()


@contextmanager
def module_selfhost_producer_scope(profile=None, *, graph_manifest=None,
                                   graph_manifest_sha256=None, compiler_manifest=None,
                                   compiler_manifest_sha256=None):
    values = (profile, graph_manifest, graph_manifest_sha256,
              compiler_manifest, compiler_manifest_sha256)
    _require(_ACTIVE.get() is None, "a module selfhost producer is already selected")
    if all(value is None for value in values):
        yield None
        return
    _require(all(value is not None for value in values),
             "the complete module selfhost operator selection is required")
    producer = ModuleSelfhostProducer(profile, graph_manifest=graph_manifest,
        graph_manifest_sha256=graph_manifest_sha256, compiler_manifest=compiler_manifest,
        compiler_manifest_sha256=compiler_manifest_sha256)
    token = _ACTIVE.set(producer)
    primary = None
    try:
        producer.check_selection()
        yield producer
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            producer.check_selection()
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("module selfhost scope closure failed: " + str(error))
        finally:
            _ACTIVE.reset(token)
