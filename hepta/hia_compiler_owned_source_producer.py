"""Fixed original-f0 compilation from an explicit source export.

This producer calls the unchanged public compiler-owned builder. Four trusted
operator-selected owners may compile code; neither their manifests nor the
independent three-buffer policy establish live storage ownership. No generated
program, compiler-owned adapter, evaluation, adoption or rollback runs here.

This module is a producer seam, not an installed-worker alias or an Agent route.
The caller supplies the complete canonical workspace returned by the original
fixed historical constructor. Changing that complete corpus requires a different
reviewed profile. The active compiler is a separate current-source member.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from hashlib import sha256
from itertools import islice
import os
from pathlib import Path
import re
import stat
import threading

from .hia_compiler_owned_profile import (
    CODE_AUTHORITY, COMPILER_SOURCE_BYTES, COMPILER_SOURCE_SHA256,
    EFFECT_MASK, MEMORY_AUTHORITY, PARAMETERS, RETURN_TYPE, SOURCE_PATHS,
    policy, require_compiler_provenance, require_policy_record, require_signature,
)
from .hia_native_helpers import _decode, _path, _read, native_helpers_scope_active
from .hia_program_tools import bounded_json_wire

PROFILE = "hepta.hia.agent.compiler-owned-rww-source.v1"
IDENTITY_SCHEMA = "hepta.hia.agent.compiler-owned-source-producer.v1"
BINDING_SCHEMA = "hepta.hia.agent.compiler-owned-source-binding.v1"
SOURCE_SCOPE = "explicit-source-export-and-four-original-resource-v2-owners.v1"
ROOT = Path(__file__).resolve().parents[1]
SELFHOST_PATH = "tests/fixtures/hia_selfhost_original_afe63724.hepta"
ACTIVE_SELFHOST_PATH = "examples/hia_bootstrap/selfhost.hepta"
REQUIRED_SOURCES = frozenset((*SOURCE_PATHS, SELFHOST_PATH, ACTIVE_SELFHOST_PATH,
    "hepta/hia_compiler_owned_source_producer.py",
    "tests/test_hia_compiler_owned_source_producer.py",
    "tools/hia_compiler_resource_workspace_v2.py",
    "hepta/hia_resource_modules_v2.py", "hepta/hia_resource_module_native_v2.py",
    "tools/generate_hia_resource_module_object_v2.py",
    "tools/generate_hia_resource_module_frontend_v2.py",
    "tools/generate_hia_resource_module_linker_v2.py",
    "examples/hia_bootstrap/resource_module_object_v2.hepta",
    "examples/hia_bootstrap/resource_module_frontend_v2.hepta",
    "examples/hia_bootstrap/resource_module_linker_v2.hepta",
))
ROLES = ("graph", "resource-object-v2", "resource-linker-v2",
         "resource-module-frontend-v2")
MAX_WORKSPACE_BYTES = 8 << 20
MAX_RETAINED_BYTES = 64 << 20
FILE_LIMITS = {
    "workspace.json": 8 << 20, "linked-core.json": 8 << 20,
    "build.json": 2 << 20, "linked.elf": 8 << 20,
    "linked.resource.bin": 8 << 20, "entry-abi.bin": 256,
    "compiler-provenance.json": 2 << 20, "compiler-owned-policy.json": 2 << 20,
    "module-0.hepta": 1 << 20, "module-0.packet.bin": 1 << 20,
    "module-0.packet.json": 8 << 20, "module-0.o": 1 << 20,
}
_ACTIVE = ContextVar("hia_operator_compiler_owned_source_producer", default=None)
_PURE_REQUEST = ContextVar("hia_compiler_owned_source_pure_request", default=None)


@dataclass(slots=True)
class _RequestLifetime:
    # Only lifecycle is mutable: copied contexts cannot revive an ended request.
    live: bool = True


@dataclass(frozen=True, slots=True)
class _RequestPureValues:
    producer: object
    owner: tuple
    lifetime: _RequestLifetime
    fixed: tuple | None = None
    core: tuple | None = None


@contextmanager
def compiler_owned_source_request_scope(selected):
    """Fresh pure-value scope for one service call, including every replay.

    This grants no authority and caches no files, selections or owner results.
    Context-local immutable values isolate nested calls and concurrent contexts.
    """
    lifetime = _RequestLifetime()
    state = (_RequestPureValues(selected, (os.getpid(), threading.get_ident()), lifetime)
             if selected is not None and selected is _ACTIVE.get() else None)
    token = _PURE_REQUEST.set(state)
    try:
        yield
    finally:
        lifetime.live = False
        _PURE_REQUEST.reset(token)


def _request_values():
    state = _PURE_REQUEST.get()
    if (state is None or state.lifetime.live is not True
            or state.producer is not _ACTIVE.get()
            or state.owner != (os.getpid(), threading.get_ident())):
        return None
    return state


def _verify_core_for_request(raw):
    """Reuse only exact immutable Core bytes verified within this service call."""
    from .hia_program import VerifiedProgram, verify_program
    state = _request_values()
    if (state is not None and type(raw) is bytes and state.core is not None
            and raw == state.core[0]):
        return VerifiedProgram(state.core[1], state.core[2])
    checked = verify_program(raw)
    state = _request_values()
    if (state is not None and type(raw) is bytes and raw == checked.canonical_bytes
            and len(raw) <= MAX_WORKSPACE_BYTES):
        # Keep bytes only; no caller-owned dictionaries or returned object alias.
        _PURE_REQUEST.set(replace(state, core=(
            raw, checked.canonical_bytes, checked.structured_bytes)))
    return checked


def _wire(value, limit=8 << 20):
    return bounded_json_wire(value, limit)


def _digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def _sources():
    # The existing public builder requires these real source-export tools.
    # An installed hepta-only worker is not an equivalent source authority.
    from tools import build_hia_json_preflight as original
    from tools import hia_compiler_resource_workspace_v2 as fixture
    if (Path(original.__file__).resolve() != ROOT / "tools/build_hia_json_preflight.py"
            or Path(fixture.__file__).resolve() !=
               ROOT / "tools/hia_compiler_resource_workspace_v2.py"
            or original.ROOT != ROOT or fixture.COMPILER_SOURCE != ROOT / SELFHOST_PATH):
        raise ValueError("compiler-owned producer requires its same explicit source export")
    actual = original.current_sources()
    if (type(actual) is not dict or not REQUIRED_SOURCES <= actual.keys()
            or actual.get(SELFHOST_PATH) != COMPILER_SOURCE_SHA256
            or any(type(name) is not str or not _digest(value)
                   for name, value in actual.items())):
        raise ValueError("registered complete original-f0 source authority is required")
    compiler = _read(ROOT / SELFHOST_PATH, COMPILER_SOURCE_BYTES)
    if (len(compiler.raw) != COMPILER_SOURCE_BYTES
            or sha256(compiler.raw).hexdigest() != COMPILER_SOURCE_SHA256):
        raise ValueError("the fixed original selfhost source bytes differ")
    return _wire(actual)


def fixed_candidate(raw: bytes, *, entry: str):
    """Compare full actual constructor output, without selecting or calling owners."""
    if (type(entry) is not str or entry != "f0" or type(raw) is not bytes
            or not 0 < len(raw) <= MAX_WORKSPACE_BYTES):
        raise ValueError("only the complete original canonical f0 workspace is accepted")
    before = _sources()
    state = _request_values()
    cached = state.fixed if state is not None else None
    if cached is None or cached[0] != before:
        from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace
        workspace, provenance = compiler_resource_workspace(entry="f0")
        require_compiler_provenance(provenance)
        wire = _wire(workspace, MAX_WORKSPACE_BYTES)
        provenance_raw = _wire(provenance, 2 << 20)
    else:
        # Both complete fresh source reads still bracket every comparison.
        _, wire, provenance_raw = cached
        provenance = _decode(provenance_raw)
        require_compiler_provenance(provenance)
    if (raw != wire or provenance.get("workspace_sha256") != sha256(wire).hexdigest()
            or _sources() != before):
        raise ValueError("complete caller workspace or original compiler provenance differs")
    state = _request_values()
    if state is not None:
        _PURE_REQUEST.set(replace(state, fixed=(before, wire, provenance_raw)))
    return provenance_raw, before


def _exclusive():
    from .hia_compiler_producer import selected_compiler_producer
    from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
    from .hia_typed_workspace_producer import selected_typed_workspace_producer
    from .hia_resource_workspace_producer import selected_resource_workspace_producer
    if (native_helpers_scope_active()
            or any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")
                   for key in os.environ)
            or any(item() is not None for item in (
                selected_compiler_producer, selected_hosted_scalar_producer,
                selected_typed_workspace_producer, selected_resource_workspace_producer))):
        raise ValueError("compiler-owned source producer requires exclusive explicit selection")


def _capture_owners(values):
    """Read all four original manifests/sources/images before mapping any owner."""
    from .hia_scalar_module_object_native import GRAPH_SOURCE, GRAPH_SCHEMA
    from .hia_resource_module_native_v2 import (
        SOURCE, SCHEMA, LINK_SOURCE, LINK_SCHEMA, FRONTEND_SOURCE, FRONTEND_SCHEMA,
    )
    specs = ((GRAPH_SOURCE, GRAPH_SCHEMA), (SOURCE, SCHEMA),
             (LINK_SOURCE, LINK_SCHEMA), (FRONTEND_SOURCE, FRONTEND_SCHEMA))
    identities, snapshots, names = [], [], set()
    for role, (source_path, schema), (path, expected) in zip(
            ROLES, specs, zip(values[1::2], values[2::2]), strict=True):
        manifest_path = _path(path)
        if manifest_path.resolve(strict=True) != manifest_path or path in names:
            raise ValueError("four distinct canonical original owner manifests are required")
        names.add(path)
        manifest = _read(manifest_path, 16384)
        value = _decode(manifest.raw)
        if (sha256(manifest.raw).hexdigest() != expected
                or type(value) is not dict or set(value) != {
                    "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
                or value["schema"] != schema
                or any(not _digest(value[name]) for name in (
                    "source_sha256", "image_sha256", "compiler_sha256"))):
            raise ValueError("original compiler-owned code owner role or identity differs")
        source = _read(source_path, 1 << 20)
        image_path = _path(value["image_path"], manifest_path.parent)
        if image_path.resolve(strict=True) != image_path:
            raise ValueError("code owner image must have its canonical original path")
        image = _read(image_path, 1 << 20)
        if (sha256(source.raw).hexdigest() != value["source_sha256"]
                or sha256(image.raw).hexdigest() != value["image_sha256"]):
            raise ValueError("original code owner source or complete image differs")
        snapshots.extend(((manifest, 16384), (source, 1 << 20), (image, 1 << 20)))
        identities.append({
            "role": role, "schema": schema, "host": "linux-x86_64-lp64",
            "manifest_path": str(manifest_path), "manifest_sha256": expected,
            "source_sha256": value["source_sha256"], "image_path": str(image_path),
            "image_sha256": value["image_sha256"], "compiler_sha256": value["compiler_sha256"],
        })
    if len({row["compiler_sha256"] for row in identities}) != 1:
        raise ValueError("all four original owners require one exact compiler identity")
    return _wire(identities), tuple(snapshots)


@dataclass(frozen=True)
class CompilerWorkspaceAdmission:
    """Complete retained observations, never live pointers or executable authority."""
    workspace_raw: bytes
    provenance_raw: bytes
    canonical_core: bytes
    graph_receipt_raw: bytes
    source_binding_raw: bytes


@dataclass(frozen=True)
class CompilerOwnedSourceProducer:
    profile: str
    graph_manifest: str
    graph_manifest_sha256: str
    object_manifest: str
    object_manifest_sha256: str
    linker_manifest: str
    linker_manifest_sha256: str
    frontend_manifest: str
    frontend_manifest_sha256: str
    _source_raw: bytes = field(default=b"", init=False, repr=False, compare=False)
    _owners_raw: bytes = field(default=b"", init=False, repr=False, compare=False)
    _snapshots: tuple = field(default=(), init=False, repr=False, compare=False)
    _selections: tuple = field(default=(), init=False, repr=False, compare=False)
    _owner: tuple = field(default=(), init=False, repr=False, compare=False)

    def _selection(self):
        return (self.profile, self.graph_manifest, self.graph_manifest_sha256,
                self.object_manifest, self.object_manifest_sha256,
                self.linker_manifest, self.linker_manifest_sha256,
                self.frontend_manifest, self.frontend_manifest_sha256)

    def __post_init__(self):
        values = self._selection()
        if (values[0] != PROFILE or any(type(value) is not str or not value for value in values)
                or any(not _digest(values[index]) for index in (2, 4, 6, 8))):
            raise ValueError("exact compiler-owned source profile and all nine fields are required")
        _exclusive()
        if _ACTIVE.get() is not None:
            raise ValueError("a compiler-owned source producer is already selected")
        source_raw = _sources()
        owners_raw, snapshots = _capture_owners(values)
        # Mapping happens only after all explicit input identities have passed.
        from .hia_scalar_module_object_native import ModuleImageSelection
        from .hia_resource_module_native_v2 import ResourceModuleImageSelection
        selections = (
            ModuleImageSelection(ROLES[0], values[1], values[2]),
            *(ResourceModuleImageSelection(role, values[2 * index + 1], values[2 * index + 2])
              for index, role in enumerate(ROLES[1:], 1)),
        )
        if _wire([dict(item.identity) for item in selections]) != owners_raw:
            raise ValueError("selected original owners differ from their complete captured inputs")
        object.__setattr__(self, "_source_raw", source_raw)
        object.__setattr__(self, "_owners_raw", owners_raw)
        object.__setattr__(self, "_snapshots", snapshots)
        object.__setattr__(self, "_selections", selections)
        object.__setattr__(self, "_owner", (os.getpid(), threading.get_ident()))
        self.check_selection()

    @property
    def codegen_backend(self):
        return "hia-native-compiler-owned-source"

    def check_selection(self):
        _exclusive()
        if (self.profile != PROFILE or self._owner != (os.getpid(), threading.get_ident())
                or (_ACTIVE.get() is not None and _ACTIVE.get() is not self)
                or _sources() != self._source_raw):
            raise ValueError("compiler-owned source or original process/thread selection changed")
        for original, maximum in self._snapshots:
            if _read(original.path, maximum) != original:
                raise ValueError("captured original code owner file changed")
        for selected in self._selections:
            selected.check()
        if _wire([dict(item.identity) for item in self._selections]) != self._owners_raw:
            raise ValueError("selected original code owner identity changed")

    def source_binding(self):
        self.check_selection()
        return {
            "schema": BINDING_SCHEMA, "producer_profile": PROFILE, "source_scope": SOURCE_SCOPE,
            "source_manifest": _decode(self._source_raw),
            "source_manifest_sha256": sha256(self._source_raw).hexdigest(),
            "native_images": _decode(self._owners_raw),
            "compiler_source_sha256": COMPILER_SOURCE_SHA256,
            "compiler_source_bytes": COMPILER_SOURCE_BYTES,
            "memory_authority_requested": MEMORY_AUTHORITY,
            "ownership_established": False, "target_executed": False,
        }

    def description(self):
        """Describe only; no graph, frontend, object, linker or target entry runs."""
        binding = self.source_binding()
        return {
            "schema": IDENTITY_SCHEMA, "profile": PROFILE,
            "codegen_backend": self.codegen_backend, "administrator_selected": True,
            "source_scope": SOURCE_SCOPE, "source_export_required": True,
            "installed_worker_alias": False, "entry": "f0",
            "workspace_schema": "hepta.hia.core-workspace.v1",
            "canonical_workspace_bytes_required": True,
            "native_images": binding["native_images"],
            "source_manifest_sha256": binding["source_manifest_sha256"],
            "compiler_source_sha256": COMPILER_SOURCE_SHA256,
            "compiler_source_bytes": COMPILER_SOURCE_BYTES,
            "independent_policy": policy(), "compile_only": True,
            "selection_maps_trusted_owner_images": True,
            "selection_implies_native_entry": False,
            "evaluate_supported": False, "adopt_supported": False, "rollback_supported": False,
            "live_resource_inputs_accepted": False, "memory_authority_established_by_build": False,
            "target_executed": False, "whole_f0_execution_or_bootstrap_qualified": False,
            "cold_qualification_inferred_from_manifest": False, "default_or_MCP_activated": False,
        }

    def backend_identity(self, worker_source_sha256):
        if not _digest(worker_source_sha256):
            raise ValueError("an exact actual source worker SHA256 is required")
        return sha256(_wire({"producer": self.description(),
                             "worker_source_sha256": worker_source_sha256})).hexdigest()

    def _request(self, raw, entry):
        self.check_selection()
        if _ACTIVE.get() is not self:
            raise ValueError("compiler-owned entry requires its current explicit producer")
        provenance_raw, source_raw = fixed_candidate(raw, entry=entry)
        if source_raw != self._source_raw:
            raise ValueError("fixed compiler request source differs from selected source")
        self.check_selection()
        return provenance_raw

    def admit_workspace(self, raw: bytes, *, entry: str):
        provenance_raw = self._request(raw, entry)
        from .hia_borrowed_modules import _link_borrowed_internal_core
        from .hia_resource_modules_v2 import _resource_profile_source
        program, graph = _link_borrowed_internal_core(raw, native=self._selections[0].native)
        linked = _resource_profile_source(program)
        rows = graph.get("function_names")
        if (graph.get("schema") != "hepta.hia.borrowed-workspace-internal-core.v1"
                or graph.get("status") != "VERIFIED_INTERNAL_UNPUBLISHED"
                or graph.get("workspace_sha256") != sha256(raw).hexdigest()
                or graph.get("linked_core_sha256") != program.sha256
                or graph.get("native_image_sha256") != _decode(self._owners_raw)[0]["image_sha256"]
                or type(graph.get("entry_module_index")) is not int
                or graph["entry_module_index"] != 0 or _wire(graph.get("module_order")) != _wire([0])
                or type(rows) is not list
                or len(rows) != 125 or any(type(row) is not dict for row in rows)
                or [row.get("source_name") for row in rows] != ["f" + str(n) for n in range(125)]
                or any(type(row.get("module_index")) is not int or row["module_index"] != 0
                       for row in rows)
                or [row.get("linked_name") for row in rows] !=
                   [fn["name"] for fn in linked["functions"]]
                or graph.get("logical_entry_export_names") != [rows[0]["linked_name"]]
                or graph.get("core_scalar_exports") != []
                or graph.get("core_scalar_export_eligibility_claimed") is not False
                or graph.get("external_borrowed_ABI_issued") is not False
                or graph.get("original_logical_entry_names_preserved") is not True
                or graph.get("whole_native_workspace_qualified") is not False
                or graph.get("production_activated") is not False):
            raise ValueError("actual graph receipt differs from the complete fixed f0 workspace")
        first = linked["functions"][0]
        from .hia_scalar_modules import _declared_effect_mask
        require_signature(tuple(param["type"] for param in first["params"]),
                          first["returns"][0], _declared_effect_mask(first["effects"]))
        self.check_selection()
        return CompilerWorkspaceAdmission(
            raw, provenance_raw, program.canonical_bytes, _wire(graph), _wire(self.source_binding()))

    def build_workspace(self, raw, destination, *, entry, expected_admission):
        if type(expected_admission) is not CompilerWorkspaceAdmission:
            raise ValueError("the complete original compiler admission is required")
        fresh = self.admit_workspace(raw, entry=entry)
        if fresh != expected_admission:
            raise ValueError("fresh complete compiler admission differs before any byte producer")
        from .hia_compiler_owned_modules import build_compiler_workspace
        output = Path(destination)
        if (not output.is_absolute() or output.exists() or output.is_symlink()
                or output.parent.resolve(strict=True) != output.parent):
            raise ValueError("a new absolute compiler output under a real parent is required")
        image = build_compiler_workspace(
            output, memory_authority=MEMORY_AUTHORITY,
            graph_manifest=self.graph_manifest, graph_manifest_sha256=self.graph_manifest_sha256,
            object_manifest=self.object_manifest, object_manifest_sha256=self.object_manifest_sha256,
            linker_manifest=self.linker_manifest, linker_manifest_sha256=self.linker_manifest_sha256,
            frontend_manifest=self.frontend_manifest,
            frontend_manifest_sha256=self.frontend_manifest_sha256)
        if image != output / "linked.elf":
            raise ValueError("original compiler builder returned a different retained image")
        # Recheck complete source/provenance after the real builder; only this
        # request's immutable constructor result may be reused, never custody.
        if self._request(raw, entry) != fresh.provenance_raw:
            raise ValueError("fixed original compiler provenance changed after build")
        self.read_retained_build(output, expected_admission=fresh)
        self.check_selection()
        return image

    def read_retained_build(self, directory, *, expected_admission):
        """Read all twelve original files; no owner entry or produced target runs."""
        self.check_selection()
        if (type(expected_admission) is not CompilerWorkspaceAdmission
                or expected_admission.source_binding_raw != _wire(self.source_binding())):
            raise ValueError("retained compiler admission has a different source/owner binding")
        directory = Path(directory)
        before = directory.lstat()
        if (not stat.S_ISDIR(before.st_mode) or before.st_mode & 0o022
                or before.st_uid not in (0, os.getuid())
                or not directory.is_absolute() or directory.resolve(strict=True) != directory):
            raise ValueError("retained compiler output must be its owned canonical directory")
        with os.scandir(directory) as iterator:
            names = [item.name for item in islice(iterator, len(FILE_LIMITS) + 1)]
        if len(names) != len(FILE_LIMITS) or set(names) != set(FILE_LIMITS):
            raise ValueError("all twelve and only original compiler build files are required")
        files, snapshots, total = {}, [], 0
        for name, limit in FILE_LIMITS.items():
            captured = _read(directory / name, limit)
            total += len(captured.raw)
            if total > MAX_RETAINED_BYTES:
                raise ValueError("compiler retained bytes exceed the existing 64 MiB bound")
            files[name] = captured.raw
            snapshots.append((captured, limit))
        record = _validate_retained(files, expected_admission, _decode(self._owners_raw),
                                    _decode(self._source_raw))
        for captured, limit in snapshots:
            if _read(captured.path, limit) != captured:
                raise ValueError("complete retained compiler output changed during verification")
        after = directory.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_mtime_ns", "st_ctime_ns")
        if tuple(getattr(before, k) for k in fields) != tuple(getattr(after, k) for k in fields):
            raise ValueError("retained compiler directory changed during verification")
        self.check_selection()
        return files, record


def _validate_retained(files, admission, owners, sources):
    """Check raw joins with the original representation consumers, without mapping."""
    from .hia_resource_module_native_v2 import (
        INPUT_SCHEMA, packet_assembly, public_entry_symbol, unpack_linked,
    )
    from .hia_resource_modules_v2 import _resource_profile_source
    if type(files) is not dict or set(files) != set(FILE_LIMITS):
        raise ValueError("complete twelve-file compiler payload required")
    graph = _decode(admission.graph_receipt_raw)
    provenance = _decode(admission.provenance_raw)
    require_compiler_provenance(provenance)
    record = _decode(files["build.json"])
    if (files["workspace.json"] != admission.workspace_raw
            or files["linked-core.json"] != admission.canonical_core
            or files["compiler-provenance.json"] != admission.provenance_raw
            or type(record) is not dict
            or record.get("source_manifest") != sources
            or _wire(record.get("native_images")) != _wire(owners)
            or record.get("compiler_sha256") != owners[0]["compiler_sha256"]
            or record.get("native_graph_receipt") != graph
            or record.get("core_sha256") != sha256(admission.canonical_core).hexdigest()
            or record.get("workspace_sha256") != sha256(admission.workspace_raw).hexdigest()
            or record.get("executable_sha256") != sha256(files["linked.elf"]).hexdigest()
            or record.get("logical_entry_source_name") != "f0"):
        raise ValueError("retained complete compiler inputs/source/owner joins differ")
    retained_claims = {
        "core_scope": "complete-internal-resource-core-without-scalar-exports",
        "host_JSON_Core_admission_module_slicing_and_filesystem_custody": True,
        "host_assembly_or_packet_rendering": False,
        "host_instruction_or_relocation_emission": False,
        "frontend_grants_semantic_admission": False,
        "mutation_semantics": "ordered-byte-stores-prefix-visible-on-trap",
        "os_entry_is_borrowed_C_ABI": False, "os_entry_action": "trap",
        "all_input_refinement_proved": False, "intraprocedural_backedges_admitted": True,
        "general_call_recursion_admitted": False,
        "checked_direct_self_tail_source_shape_admitted": True,
        "native_recursive_stack_growth_admitted": False,
        "allocation_or_returned_loan_admitted": False,
        "general_Core_or_selfhost_compiler_closed": False,
        "ordinary_SysV_ELF_object_compatibility": False,
        "default_MCP_or_compiler_activated": False,
    }
    if _wire({key: record.get(key) for key in retained_claims}) != _wire(retained_claims):
        raise ValueError("original unexecuted code scope or qualification claims differ")
    checked = _verify_core_for_request(admission.canonical_core)
    if checked.canonical_bytes != admission.canonical_core:
        raise ValueError("retained compiler Core is not its exact canonical form")
    linked = _resource_profile_source(checked)
    entry = graph["function_names"][0]["linked_name"]
    symbol = public_entry_symbol(entry, PARAMETERS, RETURN_TYPE, EFFECT_MASK)
    workspace = _decode(admission.workspace_raw)
    module = workspace["modules"][0]
    exports = [{"local": entry, "symbol": "f0"}]
    packet_json = _wire({
        "schema": INPUT_SCHEMA, "imports": [], "exports": exports,
        "core": {"schema": linked["schema"], "module": module["core"]["module"],
                 "functions": linked["functions"], "exports": graph["logical_entry_export_names"]},
    })
    rows = record.get("modules")
    if (record.get("entry") != entry or record.get("entry_symbol") != symbol.decode("ascii")
            or record.get("logical_entry_export_names") != graph["logical_entry_export_names"]
            or type(rows) is not list or len(rows) != 1 or type(rows[0]) is not dict
            or files["module-0.packet.json"] != packet_json):
        raise ValueError("retained fixed compiler module or actual frontend input differs")
    row = rows[0]
    expected_row = {
        "module_index": 0, "module": module["core"]["module"], "imports": [], "exports": exports,
        "source_sha256": sha256(files["module-0.hepta"]).hexdigest(),
        "packet_sha256": sha256(files["module-0.packet.bin"]).hexdigest(),
        "object_path": "module-0.o", "object_bytes": len(files["module-0.o"]),
        "object_sha256": sha256(files["module-0.o"]).hexdigest(),
        "native_module_frontend_input": {
            "path": "module-0.packet.json", "bytes": len(packet_json),
            "sha256": sha256(packet_json).hexdigest(), "output_profile": "elf",
            "output_assembly_sha256": sha256(files["module-0.hepta"]).hexdigest(),
            "output_packet_sha256": sha256(files["module-0.packet.bin"]).hexdigest(),
        },
    }
    if (_wire(row) != _wire(expected_row)
            or packet_assembly(files["module-0.packet.bin"]) != files["module-0.hepta"]
            or _wire(record.get("native_entries")) !=
               _wire({"graph": 1, "module_frontend": 1, "module_object": 1, "resource_linker": 1})):
        raise ValueError("retained compiler module originals or owner-entry counts differ")
    for key, name in (("linked_payload", "linked.resource.bin"), ("entry_descriptor", "entry-abi.bin")):
        if _wire(record.get(key)) != _wire({
                "path": name, "bytes": len(files[name]), "sha256": sha256(files[name]).hexdigest()}):
            raise ValueError("retained compiler linked-payload or descriptor identity differs")
    image, descriptor, abi = unpack_linked(
        files["linked.resource.bin"], (files["module-0.o"],), symbol,
        PARAMETERS, RETURN_TYPE, EFFECT_MASK)
    if (image != files["linked.elf"] or descriptor != files["entry-abi.bin"]
            or _wire(record.get("entry_abi")) != _wire(abi)
            or abi["object_index"] != graph["entry_module_index"]):
        raise ValueError("original compiler object/image/descriptor/signature join differs")
    require_policy_record(
        _decode(files["compiler-owned-policy.json"]), record,
        sha256(files["build.json"]).hexdigest(), provenance,
        sha256(files["compiler-provenance.json"]).hexdigest())
    return record


def selected_compiler_owned_source_producer():
    return _ACTIVE.get()


@contextmanager
def compiler_owned_source_producer_scope(profile=None, *, graph_manifest=None,
        graph_manifest_sha256=None, object_manifest=None, object_manifest_sha256=None,
        linker_manifest=None, linker_manifest_sha256=None,
        frontend_manifest=None, frontend_manifest_sha256=None):
    if _ACTIVE.get() is not None:
        raise ValueError("a compiler-owned source producer is already selected")
    fields = (graph_manifest, graph_manifest_sha256, object_manifest, object_manifest_sha256,
              linker_manifest, linker_manifest_sha256, frontend_manifest, frontend_manifest_sha256)
    if profile is None:
        if any(value is not None for value in fields):
            raise ValueError("compiler-owned manifests require their explicit producer profile")
        selected = None
    else:
        selected = CompilerOwnedSourceProducer(profile, *fields)
    token = _ACTIVE.set(selected)
    try:
        yield selected
        if selected is not None:
            selected.check_selection()
    finally:
        _ACTIVE.reset(token)
