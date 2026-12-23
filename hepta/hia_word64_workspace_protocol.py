# Derived by generate_word64_workspace.py; complete original checks retained.
# Derived by generate_bool_workspace.py; original V5 source remains unchanged.
"""Finite explicit v5 workspace protocol; no implicit partition or native entry.

The caller must obtain graph_result from its selected HIA graph owner and retain
that actual observation. Binding supplied bytes here is not evidence that an
owner ran. Whole Core admission always precedes preparation of module inputs.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import re
import struct

from hepta.hia_core_module_graph_native import (
    encode_workspace, encode_workspace_reference, RESULT, NONE,
)
from hepta.hia_program import verify_program

PROFILE = "hia.explicit-recursive-bool-word64-workspace.v1-linux-x86_64-development"
INPUT_SCHEMA = "hepta.hia.comp-json.v5"
CORE_SCHEMAS = frozenset({"hepta.hia.program.v8", "hepta.hia.program.v9"})
MAX_WORKSPACE_BYTES = 8 << 20
MAX_MODULES = 64
MAX_FUNCTION_RECORDS = 128
MAX_IMPORTS = 127
MAX_EXPORTS = 128
MAX_BLOCKS = 1536
MAX_OPERATIONS = 8192
MAX_FUNCTION_BLOCKS = 256
MAX_PARAMETERS = 16
MAX_FUNCTION_SSA = 2048
TYPES = frozenset({"u64", "usize", "u32", "u8", "bool", "readbuf", "mutbuf"})
EFFECTS = frozenset({"read", "write", "trap"})
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")
PUBLIC_IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,63}\Z")


class WorkspaceRejected(ValueError):
    pass


def require(value, message):
    if not value:
        raise WorkspaceRejected(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(raw):
    return sha256(raw).hexdigest()


def name(value):
    require(type(value) is str and IDENT.fullmatch(value) is not None, "bounded identifier required")
    return value


def parameters(value):
    require(type(value) is list and len(value) <= MAX_PARAMETERS, "parameter count exceeds v5")
    for row in value:
        require(type(row) is dict and set(row) == {"name", "type"}, "invalid parameter record")
        name(row["name"])
        require(type(row["type"]) is str and row["type"] in TYPES, "parameter type outside v5")
    return tuple(row["type"] for row in value)


def function_budget(function):
    require(type(function) is dict and set(function) == {
        "name", "params", "returns", "effects", "entry", "blocks"}, "finite primitive function required")
    name(function["name"])
    signature = parameters(function["params"])
    require(signature.count("readbuf") <= 1 and signature.count("mutbuf") <= 2,
            "v5 permits at most one readbuf and two distinct mutbuf formals")
    require(type(function["returns"]) is list and len(function["returns"]) == 1
            and type(function["returns"][0]) is str and function["returns"][0] in {"u64", "u32", "bool"},
            "explicit bool profile requires one u64, u32 or bool result")
    effects = function["effects"]
    require(type(effects) is list and all(type(v) is str and v in EFFECTS for v in effects)
            and len(set(effects)) == len(effects), "effect declaration outside v5")
    blocks = function["blocks"]
    require(type(blocks) is list and 1 <= len(blocks) <= MAX_FUNCTION_BLOCKS,
            "function block count exceeds unchanged v5 limit")
    slots, operation_count = set(), 0
    for block in blocks:
        require(type(block) is dict and set(block) == {"id", "params", "ops", "term"},
                "invalid primitive block")
        parameters(block["params"])
        slots.update(p["name"] for p in block["params"])
        require(type(block["ops"]) is list, "invalid operation inventory")
        operation_count += len(block["ops"])
        for operation in block["ops"]:
            require(type(operation) is dict and type(operation.get("out")) is list,
                    "invalid operation result inventory")
            parameters(operation["out"])
            slots.update(p["name"] for p in operation["out"])
    require(len(slots) <= MAX_FUNCTION_SSA, "function SSA inventory exceeds unchanged v5 limit")
    return {"functions": 1, "blocks": len(blocks), "ops": operation_count,
            "max_function_blocks": len(blocks), "max_function_ssa": len(slots)}


@dataclass(frozen=True)
class WorkspaceCapture:
    raw: bytes
    entry: str
    facts: bytes
    budgets_json: bytes


@dataclass(frozen=True)
class ModuleInput:
    source_index: int
    module: str
    public: bool
    wire: bytes
    budget_json: bytes


@dataclass(frozen=True)
class WorkspacePlan:
    workspace: bytes
    entry: str
    facts: bytes
    graph_result: bytes
    canonical_core: bytes
    modules: tuple[ModuleInput, ...]
    binding_json: bytes


def capture_workspace(raw, *, entry, reference_json=False):
    require(type(reference_json) is bool, "reference_json must be an explicit bool")
    require(type(raw) is bytes and 0 < len(raw) <= MAX_WORKSPACE_BYTES, "immutable workspace bytes required")
    require(type(entry) is str and PUBLIC_IDENT.fullmatch(entry) is not None,
            "entry must fit the existing one-to-64-byte public symbol profile")
    encoder = encode_workspace_reference if reference_json else encode_workspace
    facts, document, definitions, _callsites, frozen_raw = encoder(raw)
    require(frozen_raw == raw, "workspace transport changed original bytes")
    modules = document["modules"]
    require(1 <= len(modules) <= MAX_MODULES, "workspace exceeds unchanged 64-object linker capacity")
    module_names = [name(m["core"]["module"]) for m in modules]
    require(len(set(module_names)) == len(module_names), "duplicate module identity")
    require(document["entry"] in module_names, "entry module does not exist")
    entry_index = module_names.index(document["entry"])
    function_names = [name(fn["name"]) for fn in definitions]
    require(len(set(function_names)) == len(function_names), "this profile requires globally unique function names")
    budgets = []
    for index, module in enumerate(modules):
        core, imports, exports = module["core"], module["imports"], module["exports"]
        require(type(core["schema"]) is str and core["schema"] in CORE_SCHEMAS
                and core["schema"] == modules[0]["core"]["schema"],
                "one explicit primitive Core v8 or v9 schema required")
        require(1 <= len(core["functions"]) and len(core["functions"]) + len(imports) <= MAX_FUNCTION_RECORDS,
                "module definitions plus typed imports exceed unchanged 128 records")
        require(len(imports) <= MAX_IMPORTS and len(exports) <= MAX_EXPORTS, "module visibility inventory exceeds v5")
        aliases = []
        for item in imports:
            aliases.append(name(item["alias"]))
            name(item["module"])
            name(item["symbol"])
            require(item["alias"] == item["symbol"], "this profile requires import alias equal to target symbol")
        local_names = {fn["name"] for fn in core["functions"]}
        require(len(aliases) == len(set(aliases)) and not local_names.intersection(aliases), "ambiguous local/import name")
        for symbol in exports:
            name(symbol)
        require(len(exports) == len(set(exports)), "duplicate visibility export")
        rows = [function_budget(fn) for fn in core["functions"]]
        blocks = sum(row["blocks"] for row in rows)
        operations = sum(row["ops"] for row in rows)
        require(blocks <= MAX_BLOCKS and operations <= MAX_OPERATIONS, "module block or operation capacity exceeded")
        relocation_bound = operations + 2 * blocks + 2 * len(rows) + 2
        require(relocation_bound <= 12000, "module conservative relocation bound exceeds unchanged capacity")
        budget = {"module": core["module"], "functions": len(rows), "imports": len(imports),
                  "function_records_including_imports": len(rows) + len(imports),
                  "blocks": blocks, "ops": operations, "conservative_relocation_bound": relocation_bound,
                  "max_function_blocks": max(row["max_function_blocks"] for row in rows),
                  "max_function_ssa": max(row["max_function_ssa"] for row in rows)}
        budgets.append(budget)
        if index == entry_index:
            require(exports == [entry], "entry module must expose exactly the selected public slot entry")
            public = next((fn for fn in core["functions"] if fn["name"] == entry), None)
            require(public is not None and parameters(public["params"]) == ("readbuf", "mutbuf", "mutbuf")
                    and public["returns"] == ["u32"] and frozenset(public["effects"]) == EFFECTS,
                    "public v5 entry requires (readbuf,mutbuf,mutbuf)->u32 with read/write/trap")
    return WorkspaceCapture(raw, entry, facts, wire(budgets))


def bind_graph_result(capture, result):
    """Bind supplied graph bytes and whole Core; does not attest a native call."""
    require(type(capture) is WorkspaceCapture, "exact immutable workspace capture required")
    repeated = capture_workspace(capture.raw, entry=capture.entry)
    require(repeated == capture, "workspace capture was not derived from its original bytes")
    require(type(result) is bytes, "immutable actual graph result required")
    facts, doc, definitions, callsites, _ = encode_workspace(capture.raw)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", facts)
    require(len(result) == 64 + 8 * (nm + ni + nc + nx), "graph result extent differs")
    entry_index = next(i for i, m in enumerate(doc["modules"]) if m["core"]["module"] == doc["entry"])
    require(struct.unpack_from("<8Q", result) == (RESULT, nm, nf, ni, nc, nx, entry_index, 0),
            "graph result header differs")
    order = struct.unpack_from("<" + str(nm) + "Q", result, 64)
    targets = struct.unpack_from("<" + str(ni + nc) + "Q", result, 64 + 8 * nm)
    public = struct.unpack_from("<" + str(nx) + "Q", result, 64 + 8 * (nm + ni + nc))
    require(sorted(order) == list(range(nm)) and all(t < nf for t in targets)
            and all(t == NONE or t < nf for t in public), "graph result indexes differ")
    owners = [mi for mi, m in enumerate(doc["modules"]) for _fn in m["core"]["functions"]]
    by_name = {fn["name"]: i for i, fn in enumerate(definitions)}
    positions = {mi: index for index, mi in enumerate(order)}
    imports = [(mi, item) for mi, m in enumerate(doc["modules"]) for item in m["imports"]]
    imported_targets = {}
    for (source_index, item), target in zip(imports, targets[:ni], strict=True):
        target_module = doc["modules"][owners[target]]
        require(definitions[target]["name"] == item["symbol"]
                and target_module["core"]["module"] == item["module"]
                and item["symbol"] in target_module["exports"]
                and positions[owners[target]] < positions[source_index], "graph imported target/order differs")
        imported_targets[(source_index, item["alias"])] = target
    for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
        target_name = definitions[fi]["blocks"][bi]["ops"][oi]["attrs"]["function"]
        source_index = owners[fi]
        require(definitions[target]["name"] == target_name, "graph changed an original call target")
        require(owners[target] == source_index or imported_targets.get((source_index, target_name)) == target,
                "graph cross-module call lacks its original imported target")
    visibility = [(mi, symbol) for mi, m in enumerate(doc["modules"]) for symbol in m["exports"]]
    for (mi, symbol), target in zip(visibility, public, strict=True):
        require(symbol in by_name and owners[by_name[symbol]] == mi, "graph visibility export differs")
        require(target == (by_name[symbol] if mi == entry_index else NONE), "graph public entry mapping differs")
    require([definitions[t]["name"] for t in public if t != NONE] == [capture.entry], "graph public inventory differs")

    # Resource slot exports are separate from Core's scalar exports. No callee
    # stub, function rename or fallback resolver is used by this finite profile.
    checked = verify_program({"schema": doc["modules"][0]["core"]["schema"], "module": "module_workspace_v5",
                              "functions": deepcopy(definitions)})
    budgets = json.loads(capture.budgets_json)
    module_inputs = []
    offsets, at = [], 0
    for module in doc["modules"]:
        offsets.append(at)
        at += len(module["imports"])
    for mi in order:
        module = doc["modules"][mi]
        core = deepcopy(module["core"])
        if mi == entry_index:
            core["exports"] = [capture.entry]
        declarations = []
        for item, target in zip(module["imports"], targets[offsets[mi]:offsets[mi] + len(module["imports"])], strict=True):
            fn = definitions[target]
            declarations.append(dict(item, params=[p["type"] for p in fn["params"]],
                                     returns=list(fn["returns"]), effects=list(fn["effects"])))
        raw = wire({"schema": INPUT_SCHEMA, "core": core, "imports": declarations,
                    "exports": [{"local": symbol, "symbol": symbol} for symbol in module["exports"]]})
        require(len(raw) <= MAX_WORKSPACE_BYTES, "module JSON exceeds unchanged frontend extent")
        module_inputs.append(ModuleInput(mi, core["module"], mi == entry_index, raw, wire(budgets[mi])))
    binding = {"schema": "hepta.audit.explicit-recursive-bool-word64-workspace-binding.v1", "profile": PROFILE,
               "workspace_sha256": digest(capture.raw), "facts_sha256": digest(facts),
               "graph_result_sha256": digest(result), "canonical_core_sha256": checked.sha256,
               "entry": capture.entry, "entry_module_index": entry_index, "module_order": list(order),
               "functions": nf, "calls": nc, "modules": nm, "imports": ni,
               "whole_Core_admitted_before_module_inputs": True, "automatic_partitioning": False,
               "supplied_result_binding_is_native_execution_evidence": False,
               "native_operation_and_output_admission_pending": True}
    return WorkspacePlan(capture.raw, capture.entry, facts, result, checked.canonical_bytes,
                         tuple(module_inputs), wire(binding))
