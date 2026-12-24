"""Explicit native assembly representation for the installed Word64 workspace.

This upstream API translates explicit v1/v2 modules with an already admitted
NativeAssemblyCoreFrontend. It does not select a helper, mutate an environment,
invoke a graph, verify whole Core, build an object or execute a generated target.
The result is immutable input for the existing core-workspace-json.v1 route.

The current Word64 domain rejects return_loans, borrowed results and independent
typed import contracts. Module visibility is the existing alias/module/symbol
and export-name wire; it is not an inferred target ABI or consumer contract.
Source, native position records and captured loader identities remain complete.
Those records are representation evidence, not a native-process custody proof.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256

from .hia_agent_assembly import declared_assembly_header
from .hia_assembly_core_native import (
    NativeAssemblyCoreFrontend, MAX_SOURCE_BYTES, MAX_OUTPUT_BYTES,
)
from .hia_assembly_source_positions import decode_positions, POSITION_RECORD_SCHEMA
from .hia_json_preflight_native import NativeHiaJsonImage
from .hia_program_tools import decode_json_reference, _reference_bounded_json_wire
from .hia_word64_workspace_protocol import (
    capture_workspace, name, PUBLIC_IDENT, CORE_SCHEMAS, MAX_MODULES,
    MAX_WORKSPACE_BYTES, MAX_IMPORTS, MAX_EXPORTS,
)

SCHEMA = "hepta.hia.assembly-workspace-representation.v1"
SOURCE_FORMAT = "core-workspace-json.v1"
WORKSPACE_SCHEMA = "hepta.hia.core-workspace.v1"
TARGET = "x86_64-unknown-linux-gnu"
PROFILE = "installed-module-m3-word64-workspace-elf-v1"
MAX_RETAINED_BYTES = 64 << 20
IDENTITY_FIELDS = frozenset({"manifest_sha256", "source_sha256", "image_sha256"})


@dataclass(frozen=True)
class AssemblyModuleSource:
    namespace: str
    source_format: str
    core_schema: str
    source_name: str
    source: bytes
    imports_json: bytes
    exports_json: bytes


@dataclass(frozen=True)
class ModuleRepresentationCapture:
    submitted: AssemblyModuleSource
    producer_before: bytes
    core: bytes | None = None
    positions: bytes | None = None
    producer_after: bytes | None = None
    position_records: int | None = None


@dataclass(frozen=True)
class AssemblyWorkspaceRepresentation:
    workspace: bytes
    facts: bytes
    budgets_json: bytes
    manifest_json: bytes
    modules: tuple[ModuleRepresentationCapture, ...]


class AssemblyWorkspaceRejected(ValueError):
    """A refusal retaining the original submitted data and returned bytes."""
    def __init__(self, code, message, *, submitted=(), captures=()):
        self.code = code
        self.submitted = tuple(submitted)
        self.captures = tuple(captures)
        super().__init__(code + ": " + message)


def _require(condition, message, code="E_HIA_ASSEMBLY_WORKSPACE"):
    if not condition:
        raise AssemblyWorkspaceRejected(code, message)


def _wire(value):
    # Deliberately bypass selected JSON wire owners; do not alter their state.
    return _reference_bounded_json_wire(
        value, MAX_WORKSPACE_BYTES, ensure_ascii=False, sort_keys=True)


def _hash(raw):
    return sha256(raw).hexdigest()


def _pin(raw):
    return {"bytes": len(raw), "sha256": _hash(raw)}


def _identity(frontend):
    # Use the actual loader-captured identity, not a JSON-selected executable.
    return _wire(NativeHiaJsonImage._observation_identity(frontend))


def _expected_identity(raw):
    _require(type(raw) is bytes and 0 < len(raw) <= 1024,
             "immutable bounded operator producer identity required")
    value = decode_json_reference(raw)
    _require(type(value) is dict and set(value) == IDENTITY_FIELDS,
             "exact captured loader identity fields required")
    _require(all(type(v) is str and len(v) == 64
                 and all(c in "0123456789abcdef" for c in v)
                 for v in value.values()), "lowercase producer SHA256 fields required")
    return _wire(value)


def _input(item):
    _require(type(item) is AssemblyModuleSource, "exact immutable module source required")
    name(item.namespace)
    _require(type(item.source_format) is str
             and item.source_format in ("hia-asm.v1", "hia-asm.v2"), "explicit v1/v2 format required")
    _require(type(item.core_schema) is str and item.core_schema in CORE_SCHEMAS,
             "explicit Word64 Core v8/v9 feature version required")
    _require(type(item.source_name) is str and item.source_name
             and len(item.source_name) <= 1024 and "\x00" not in item.source_name,
             "bounded nonempty source label required")
    _require(len(item.source_name.encode("utf-8")) <= 4096, "source label exceeds byte bound")
    _require(type(item.source) is bytes and 0 < len(item.source) <= MAX_SOURCE_BYTES,
             "immutable source exceeds the original native frontend bound")
    item.source.decode("utf-8")
    _require(declared_assembly_header(item.source) == item.source_format,
             "declared source format differs from its explicit header")
    for raw in (item.imports_json, item.exports_json):
        _require(type(raw) is bytes and 0 < len(raw) <= MAX_WORKSPACE_BYTES,
                 "visibility must be bounded immutable JSON")
    imports = decode_json_reference(item.imports_json)
    exports = decode_json_reference(item.exports_json)
    _require(type(imports) is list and len(imports) <= MAX_IMPORTS,
             "imports exceed the existing profile")
    for row in imports:
        _require(type(row) is dict and set(row) == {"alias", "module", "symbol"},
                 "only alias/module/symbol imports are representable; typed consumer contracts are unsupported",
                 "E_HIA_ASSEMBLY_WORKSPACE_INTERFACE")
        for key in ("alias", "module", "symbol"):
            name(row[key])
        _require(row["alias"] == row["symbol"], "Word64 import alias must equal symbol")
    _require(type(exports) is list and len(exports) <= MAX_EXPORTS,
             "exports exceed the existing profile")
    for symbol in exports:
        name(symbol)
    return imports, exports


def represent_assembly_workspace(modules, *, entry_module, entry, target,
                                 frontend, expected_producer, _owned=None):
    """Return representation and original records; semantic admission is pending.

    Callers provide an already installed, explicitly admitted native frontend
    and its independently observed three loader hashes. No manifest pathname
    or image bytes are accepted from source data. Reference JSON transport is
    selected explicitly and never changes the ordinary runtime selection.

    MAX_RETAINED_BYTES bounds retained byte fields, not hard process memory or
    wall time. The in-process native frontend keeps its original source, output
    and scratch bounds. A caller needing durable process custody must use a
    separately qualified owner; this API does not invent such a receipt.
    """
    submitted = ()
    captures = []
    try:
        _require(type(modules) is tuple and 1 <= len(modules) <= MAX_MODULES,
                 "one through 64 explicit immutable module inputs required")
        submitted = modules
        _require(type(frontend) is NativeAssemblyCoreFrontend,
                 "one exact already admitted native assembly frontend required",
                 "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
        if _owned is not None:
            from .hia_installed_word64_assembly import OwnedAssemblyInvocation
            _require(type(_owned) is OwnedAssemblyInvocation,
                     "the exact live installed assembly owner is required",
                     "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
            _owned.check(frontend)
        _require(type(target) is str and target == TARGET,
                 "only the current Linux x86-64 Word64 target is representable",
                 "E_HIA_ASSEMBLY_WORKSPACE_TARGET")
        name(entry_module)
        _require(type(entry) is str and PUBLIC_IDENT.fullmatch(entry) is not None,
                 "explicit existing public entry identifier required")
        expected = _expected_identity(expected_producer)
        _require(_identity(frontend) == expected, "operator and captured producer identity differ",
                 "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
        # Bound the complete immutable input before parsing any module's
        # visibility JSON. Lengths are counted without copying or joining data.
        retained = len(expected)
        for item in submitted:
            _require(type(item) is AssemblyModuleSource,
                     "exact immutable module source required")
            for raw in (item.source, item.imports_json, item.exports_json):
                _require(type(raw) is bytes, "exact immutable source/visibility bytes required")
                retained += len(raw)
                _require(retained <= MAX_RETAINED_BYTES,
                         "submitted byte fields exceed representation budget")
        visibility = [_input(item) for item in submitted]
        namespaces = [item.namespace for item in submitted]
        _require(len({item.core_schema for item in submitted}) == 1,
                 "one explicit Core feature version is required across modules")
        _require(len(set(namespaces)) == len(namespaces) and entry_module in namespaces,
                 "duplicate namespace or missing entry module")
        document = {"schema": WORKSPACE_SCHEMA, "entry": entry_module, "modules": []}

        for item, (imports, exports) in zip(submitted, visibility, strict=True):
            # Reserve the original native output bound and worst-case position
            # record extent before this call; do not widen the frontend bound.
            possible = MAX_OUTPUT_BYTES + 128 * (len(item.source) + 1) + 2 * len(expected)
            _require(retained + possible <= MAX_RETAINED_BYTES,
                     "native output reservation exceeds remaining representation byte budget")
            before = _identity(frontend)
            _require(before == expected, "producer identity changed before representation",
                     "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
            captures.append(ModuleRepresentationCapture(item, before))
            if _owned is None:
                returned = NativeAssemblyCoreFrontend.render_with_positions(frontend, item.source)
            else:
                returned = _owned.render_with_positions(frontend, item.source)
            _require(type(returned) is tuple and len(returned) == 2
                     and all(type(raw) is bytes for raw in returned),
                     "native representation must return exact Core/position bytes")
            core_raw, records = returned
            captures[-1] = replace(captures[-1], core=core_raw, positions=records)
            after = _identity(frontend)
            captures[-1] = replace(captures[-1], producer_after=after)
            _require(after == expected, "producer identity changed during representation",
                     "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
            _require(0 < len(core_raw) <= MAX_OUTPUT_BYTES
                     and len(records) <= 128 * (len(item.source) + 1),
                     "native representation exceeded its original output bounds")
            retained += len(core_raw) + len(records) + len(before) + len(after)
            _require(retained <= MAX_RETAINED_BYTES, "returned representation exceeded byte budget")
            positions = decode_positions(item.source, records)
            _require(any(row["path"] == "/module" and row.get("value") == item.namespace
                         for row in positions), "native module position is missing or inconsistent")
            captures[-1] = replace(captures[-1], position_records=len(positions))
            # Position records are protocol-checked and retained verbatim.
            # This is not an admitted whole-Core source-map inventory.
            del positions
            core = decode_json_reference(core_raw)
            _require(type(core) is dict and set(core) == {"schema", "module", "functions"},
                     "Core must have only schema/module/functions; text-level exports would conflate ABI and module visibility",
                     "E_HIA_ASSEMBLY_WORKSPACE_INTERFACE")
            _require(type(core["schema"]) is str and core["schema"] == item.core_schema
                     and core["module"] == item.namespace and type(core["functions"]) is list,
                     "native Core schema or namespace differs from the explicit module")
            for function in core["functions"]:
                _require(type(function) is dict and "return_loans" not in function,
                         "the current Word64 function wire cannot represent return_loans",
                         "E_HIA_ASSEMBLY_WORKSPACE_LOANS")
                results = function.get("returns")
                _require(type(results) is list and not any(
                    type(value) is str and value in ("readbuf", "mutbuf") for value in results),
                    "the current Word64 profile does not support borrowed results",
                    "E_HIA_ASSEMBLY_WORKSPACE_LOANS")
            document["modules"].append({"core": core, "imports": imports, "exports": exports})

        workspace_raw = _wire(document)
        # Fixed explicit reference transport reuses every original Word64
        # framing/type/effect/entry/budget check. It never binds a graph result.
        capture = capture_workspace(workspace_raw, entry=entry, reference_json=True)
        _require(capture.raw == workspace_raw and capture.entry == entry,
                 "original structural capture changed its input")
        _require(_identity(frontend) == expected, "producer identity changed before completion",
                 "E_HIA_ASSEMBLY_WORKSPACE_PRODUCER")
        manifest = {
            "schema": SCHEMA, "status": "REPRESENTED_PENDING_GRAPH_AND_CORE_ADMISSION",
            "target": target, "intended_profile": PROFILE,
            "source_format": SOURCE_FORMAT, "workspace_schema": WORKSPACE_SCHEMA,
            "entry_module": entry_module, "entry": entry,
            "entry_protocol": {
                "parameters": ["readbuf", "mutbuf", "mutbuf"],
                "returns": ["u32"], "effects": ["read", "write", "trap"],
                "native_owner_ABI": "classic-six-C-arguments",
            },
            "producer": decode_json_reference(expected),
            "workspace": _pin(workspace_raw), "facts": _pin(capture.facts),
            "budgets": _pin(capture.budgets_json),
            "position_record_schema": POSITION_RECORD_SCHEMA,
            "retained_byte_limit": MAX_RETAINED_BYTES,
            "representation_invocations_returned": len(captures),
            "modules": [{
                "namespace": row.submitted.namespace,
                "source_format": row.submitted.source_format,
                "core_schema": row.submitted.core_schema,
                "source_name": row.submitted.source_name,
                "source": _pin(row.submitted.source),
                "imports": _pin(row.submitted.imports_json),
                "exports": _pin(row.submitted.exports_json),
                "native_core": _pin(row.core),
                "native_positions": _pin(row.positions),
                "position_records": row.position_records,
                "producer_before": _pin(row.producer_before),
                "producer_after": _pin(row.producer_after),
            } for row in captures],
            "claims": {
                "explicit_native_representation_results_retained": True,
                "reference_JSON_transport_selected": True,
                "original_Word64_structural_gate_checked": True,
                "position_record_protocol_checked": True,
                "source_positions_checked_against_admitted_Core": False,
                "native_graph_resolution_performed": False,
                "whole_Core_admission_checked": False,
                "typed_consumer_requirements_checked": False,
                "return_loan_interfaces_supported": False,
                "machine_refinement_proved": False,
                "generated_target_executed": False,
                "execution_authority_granted": False,
                "native_process_custody_proved": False,
                "installed_MCP_profile_qualified": False,
                "default_selection_changed": False,
            },
            "pending": [
                "original selected native graph and exact whole-Core admission",
                "fresh Core-only verification receipt and native compilation",
                "independent actual installed Word64 qualification",
            ],
        }
        manifest_raw = _wire(manifest)
        retained += len(workspace_raw) + len(capture.facts) + len(capture.budgets_json) + len(manifest_raw)
        _require(retained <= MAX_RETAINED_BYTES, "complete representation evidence exceeds byte budget")
        return AssemblyWorkspaceRepresentation(workspace_raw, capture.facts,
            capture.budgets_json, manifest_raw, tuple(captures))
    except Exception as exc:
        if isinstance(exc, AssemblyWorkspaceRejected):
            code, message = exc.code, str(exc).removeprefix(exc.code + ": ")
        else:
            code, message = "E_HIA_ASSEMBLY_WORKSPACE_REPRESENTATION", type(exc).__name__ + ": " + str(exc)
        raise AssemblyWorkspaceRejected(code, message[:1024],
            submitted=submitted, captures=tuple(captures)) from exc
