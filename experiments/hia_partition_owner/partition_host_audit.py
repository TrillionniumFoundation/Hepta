"""Capture finite Core graph facts and audit a supplied HIA partition result.

No image loading, native invocation, producer selection or installation occurs
here. A successful result binding is not evidence of a native execution. The
future qualification harness must retain the real owner request, guarded
buffers, returned length, owner receipt and the full source/tool guard itself.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct

MAGIC = int.from_bytes(b"HIAPAR01", "little")
RESULT = int.from_bytes(b"HIAPAO01", "little")
MAX_FUNCTIONS = 160
MAX_BLOCKS = 1600
MAX_OPERATIONS = 10240
MAX_SOURCE_BYTES = 1 << 20
MAX_CORE_BYTES = 8 << 20
PARTS = 4
NAMESPACE = "compiler"
SCRATCH_BYTES = 65536
OUTPUT_SENTINEL = 0xA5
OUTPUT_BYTES = 64 + 16 * MAX_FUNCTIONS + 64
WORKSPACE_BYTES = SCRATCH_BYTES + 64
BASE_HEAD = "2f8e55e77fb12ba8011dd49affb3422886b31520"
BASE_TREE = "5ca068aa936afaef4c99228b78e44cd280f50dd7"
CONTRACT_PINS = {
    "experiments/hia_word64_consumers/word64_consumer_partition.py":
        "3b511a8915caf256356096c86c379998b99adf9178e278eb3766aa5f44ae17af",
    "experiments/hia_compiler_owners_modular/owner_partition.py":
        "a214621b113fb9f7156a16f97ea1ebbd067afc02692a5d1349609039a37bb4c8",
    "experiments/hia_word64_consumers/word64_partition_binding.py":
        "46281df13e1bc8aea3efb0b46e9d2843a80f478a6f2d449a7c01b449c542e1ae",
    "experiments/hia_word64_consumers/word64_workspace_protocol.py":
        "34b1c5484eeec1e9367186532218f9eeb936522266d3a628160d25861bdabd1a",
}


class PartitionRejected(ValueError):
    pass


class OwnerRefused(PartitionRejected):
    """Keep the complete returned buffers available to the enclosing recorder."""
    def __init__(self, returned, output, workspace):
        super().__init__("partition owner returned an exact refusal: " + str(returned))
        self.returned = returned
        self.output = output
        self.workspace = workspace


def require(value, message):
    if not value:
        raise PartitionRejected(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(raw):
    return sha256(raw).hexdigest()


def _contract_modules():
    # These imports are a host audit dependency, never the implementation of
    # the candidate's SCC/group decision. The enclosing harness must guard the
    # complete 4555-file 2f8 checkout before and after using this interface.
    from experiments.hia_word64_consumers import word64_consumer_partition as partition
    from experiments.hia_word64_consumers import word64_partition_binding as binding
    from experiments.hia_word64_consumers import word64_workspace_protocol as protocol
    from experiments.hia_compiler_owners_modular import owner_partition as helpers
    root = Path(partition.__file__).resolve().parents[2]
    modules = (partition, binding, protocol, helpers)
    for module in modules:
        path = Path(module.__file__).resolve()
        relative = path.relative_to(root).as_posix()
        require(relative in CONTRACT_PINS and digest(path.read_bytes()) == CONTRACT_PINS[relative],
                "host reference is not the pinned 2f8 contract")
    return partition, binding, protocol, helpers


@dataclass(frozen=True)
class PartitionCapture:
    canonical_core: bytes
    graph_input: bytes
    function_names: tuple[str, ...]
    body_sha256: tuple[str, ...]
    counts_json: bytes


@dataclass(frozen=True)
class BoundPartition:
    capture: PartitionCapture
    supplied_result: bytes
    workspace: bytes
    facts: bytes
    audit: bytes


def capture_document(document):
    """Host-verify whole Core, then encode only original facts for the owner."""
    from hepta.hia_program import verify_program

    _contract_modules()
    checked = verify_program(document)
    require(checked.structured_bytes is None, "primitive Core required")
    data = checked.as_dict()
    require(data["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"},
            "explicit v8/v9 Core required")
    canonical = wire(data)
    require(len(canonical) <= MAX_CORE_BYTES, "complete Core byte limit")
    functions = data["functions"]
    require(PARTS <= len(functions) <= MAX_FUNCTIONS, "complete function capacity")
    names = tuple(fn["name"] for fn in functions)
    ranks = {name: index for index, name in enumerate(names)}
    require(len(ranks) == len(names) and "f0" in ranks, "unique names and f0 required")
    weights, block_counts, calls = [], [], []
    for caller, function in enumerate(functions):
        blocks = function["blocks"]
        require(1 <= len(blocks) <= 256, "per-function block capacity")
        weights.append(sum(len(block["ops"]) for block in blocks))
        block_counts.append(len(blocks))
        for block in blocks:
            for op in block["ops"]:
                if op["op"] == "call":
                    target = op["attrs"]["function"]
                    require(target in ranks, "closed function graph required")
                    require(target != "f0", "f0 cannot be an internal callee")
                    calls.append((caller, ranks[target]))
    require(sum(weights) <= MAX_OPERATIONS and sum(block_counts) <= MAX_BLOCKS,
            "complete current-profile operation/block capacity")
    edges = sorted(set(calls))
    header = (MAGIC, len(functions), len(edges), PARTS, ranks["f0"],
              sum(weights), sum(block_counts), 0)
    raw = bytearray(struct.pack("<8Q", *header))
    for weight, blocks in zip(weights, block_counts, strict=True):
        raw.extend(struct.pack("<2Q", weight, blocks))
    for caller, target in edges:
        raw.extend(struct.pack("<2Q", caller, target))
    require(len(raw) == 64 + 16 * (len(functions) + len(edges)) and len(raw) <= 166464,
            "finite graph input extent")
    counts = {"functions": len(functions), "blocks": sum(block_counts),
              "ops": sum(weights), "calls": len(calls)}
    return PartitionCapture(canonical, bytes(raw), names,
                            tuple(digest(wire(fn)) for fn in functions), wire(counts))


def capture_source(raw):
    """The assembly parser is still hosted; this interface records that fact."""
    from hepta.hia_agent_assembly import assemble_program

    require(type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE_BYTES,
            "bounded immutable assembly bytes required")
    return capture_document(assemble_program(raw).as_dict())


def _decode_result(capture, result):
    require(type(result) is bytes, "immutable supplied result required")
    n = len(capture.function_names)
    require(len(result) == 64 + 16 * n, "partition result exact extent")
    header = struct.unpack_from("<8Q", capture.graph_input)
    magic, count, edges, parts, root, components, operations, blocks = struct.unpack_from("<8Q", result)
    require((magic, count, edges, parts, root, operations, blocks) ==
            (RESULT, header[1], header[2], PARTS, header[4], header[5], header[6]),
            "partition result header differs from its original graph facts")
    require(PARTS <= components <= n, "component count outside protocol")
    owners = struct.unpack_from("<" + str(n) + "Q", result, 64)
    component_ids = struct.unpack_from("<" + str(n) + "Q", result, 64 + 8 * n)
    require(set(owners) == set(range(PARTS)) and set(component_ids) == set(range(components)),
            "nonempty exact owner/component inventories required")
    for component in range(components):
        require(len({owners[i] for i, c in enumerate(component_ids) if c == component}) == 1,
                "component split between modules")
    require(component_ids[root] == components - 1 and owners[root] == PARTS - 1,
            "f0 component and module must be last")
    require(sum(c == components - 1 for c in component_ids) == 1,
            "f0 must retain its singleton component")
    edge_offset = 64 + n * 16
    for index in range(header[2]):
        caller, target = struct.unpack_from("<2Q", capture.graph_input, edge_offset + index * 16)
        require(owners[caller] == owners[target] or owners[target] < owners[caller],
                "native partition introduced a module cycle")
    return owners, component_ids, components


def bind_candidate_result(capture, supplied_result):
    """Audit actual supplied decision bytes; this alone attests no execution."""
    require(type(capture) is PartitionCapture, "exact immutable capture required")
    data = json.loads(capture.canonical_core)
    require(capture_document(data) == capture, "capture is not derived from its canonical Core")
    owners, component_ids, count = _decode_result(capture, supplied_result)
    partition, binding, protocol, helpers = _contract_modules()
    original = data["functions"]
    rank = {name: index for index, name in enumerate(capture.function_names)}
    graph = {fn["name"]: {op["attrs"]["function"] for block in fn["blocks"]
                         for op in block["ops"] if op["op"] == "call"} for fn in original}
    groups = [[i for i in range(len(original)) if owners[i] == group] for group in range(PARTS)]
    module_names = [NAMESPACE + "_part_" + str(group) for group in range(PARTS)]
    imports = [{target for i in group for target in graph[capture.function_names[i]]
                if owners[rank[target]] != ordinal} for ordinal, group in enumerate(groups)]
    modules = []
    for ordinal, group in enumerate(groups):
        visible = {name for targets in imports for name in targets if owners[rank[name]] == ordinal}
        if rank["f0"] in group:
            visible.add("f0")
            require(visible == {"f0"}, "public module would expose an extra entry")
        modules.append({"core": {"schema": data["schema"], "module": module_names[ordinal],
                                  "functions": [deepcopy(original[i]) for i in group]},
                        "imports": [{"alias": name, "module": module_names[owners[rank[name]]], "symbol": name}
                                    for name in sorted(imports[ordinal], key=rank.__getitem__)],
                        "exports": sorted(visible, key=rank.__getitem__)})
    workspace = {"schema": "hepta.hia.core-workspace.v1", "entry": module_names[owners[rank["f0"]]],
                 "modules": modules}
    workspace_raw = wire(workspace)
    # Existing per-module 128/1536/8192/12000 constraints still apply here.
    captured = protocol.capture_workspace(workspace_raw, entry="f0")
    components = [[capture.function_names[i] for i, c in enumerate(component_ids) if c == component]
                  for component in range(count)]
    facts = {"schema": "hepta.audit.explicit-consumer-partition.v1", "namespace": NAMESPACE,
             "parts": PARTS, "complete_core_sha256": digest(capture.canonical_core),
             "counts": json.loads(capture.counts_json), "SCCs": components,
             "budgets": json.loads(captured.budgets_json),
             "body_sha256": dict(zip(capture.function_names, capture.body_sha256, strict=True)),
             "cast_inventory": helpers.cast_inventory(data),
             "original_function_bodies_changed": False, "unreachable_functions_removed": False,
             "native_graph_executed": False, "automatic_default_partitioning_added": False}
    facts_raw = wire(facts)
    binding.bind_partition(workspace_raw, facts_raw, NAMESPACE, PARTS)
    # Independent old implementation is an audit oracle. It does not supply
    # the new owner's decisions or replace its result on a mismatch.
    reference_workspace, reference_facts = partition.partition_document(data, namespace=NAMESPACE, parts=PARTS)
    require(workspace_raw == wire(reference_workspace), "native-decided workspace differs from the original oracle")
    require(facts_raw == wire(reference_facts), "native SCC/group order differs from the original oracle")
    require({fn["name"]: digest(wire(fn)) for module in modules for fn in module["core"]["functions"]}
            == dict(zip(capture.function_names, capture.body_sha256, strict=True)),
            "function body custody changed")
    _contract_modules()
    audit = {"schema": "hepta.audit.partition-owner-candidate-binding.v1",
             "status": "SUPPLIED_RESULT_BOUND_NOT_EXECUTION_ATTESTATION", "base_head": BASE_HEAD,
             "base_tree": BASE_TREE, "input_sha256": digest(capture.graph_input),
             "result_sha256": digest(supplied_result), "workspace_sha256": digest(workspace_raw),
             "facts_sha256": digest(facts_raw), "contract_pins": CONTRACT_PINS,
             "native_execution_attested": False, "target_compiler_executed": False,
             "whole_toolchain_self_hosted": False, "automatic_production_selection": False,
             "hosted_assembly_parse": True, "hosted_whole_core_admission": True,
             "hosted_fact_encoding": True, "hosted_workspace_json_serialization": True,
             "independent_host_partition_oracle_retained": True,
             "whole_source_and_tool_guard_required_from_caller": True}
    return BoundPartition(capture, supplied_result, workspace_raw, facts_raw, wire(audit))


def consume_owner_call(capture, returned, output, workspace):
    """Consume the real three-value owner return, with no host fallback.

    This matches the *return shape* of OwnedFlatCompiler.invoke; it deliberately
    does not construct that class or widen its closed four-role allocation
    policy. A separately reviewed partition transport must retain actual
    input/RX/guard bytes and its run_owned receipt before this binding is used
    as qualification evidence. Here the output is data, not attested authority.
    """
    require(type(capture) is PartitionCapture, "exact capture required")
    require(type(returned) is int and 0 <= returned <= 0xffffffff,
            "full-width zero-extended u32 return required")
    require(type(output) is bytes and len(output) == OUTPUT_BYTES,
            "complete fixed output storage required")
    require(type(workspace) is bytes and len(workspace) == WORKSPACE_BYTES,
            "complete fixed workspace storage required")
    require(workspace[SCRATCH_BYTES:] == bytes([OUTPUT_SENTINEL]) * 64,
            "owner wrote beyond its private scratch extent")
    if returned >= 0xfffffffa:
        require(output == bytes([OUTPUT_SENTINEL]) * OUTPUT_BYTES,
                "refusal changed public output")
        raise OwnerRefused(returned, output, workspace)
    expected = 64 + len(capture.function_names) * 16
    require(returned == expected, "successful owner result extent differs")
    require(output[returned:] == bytes([OUTPUT_SENTINEL]) * (OUTPUT_BYTES - returned),
            "owner wrote beyond its returned public extent")
    return bind_candidate_result(capture, output[:returned])
