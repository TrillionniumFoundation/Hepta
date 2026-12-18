# Derived by generate_word64_workspace.py; complete original checks retained.
# Derived by generate_bool_workspace.py; original V5 source remains unchanged.
"""Explicit SCC partition of a complete consumer Core program.

This source-to-source host adapter retains every function body, including
unreachable functions. It changes no ordinary compiler selection or limit.
"""
from __future__ import annotations
from copy import deepcopy
import json
import re
from experiments.hia_compiler_owners_modular.owner_partition import (
    require, digest, counts, strongly_connected_components, cast_inventory)
from .word64_workspace_protocol import capture_workspace, wire

def partition_document(document, *, namespace="consumer", parts=4):
    require(type(namespace) is str and re.fullmatch(r"[a-z][a-z0-9_]{0,47}", namespace),
            "explicit bounded ASCII module namespace required")
    require(type(parts) is int and 2 <= parts <= 64, "explicit module count required")
    require(document["schema"] in {"hepta.hia.program.v8", "hepta.hia.program.v9"},
            "complete Core v8 or v9 required")
    original = document["functions"]
    rank = {function["name"]: index for index, function in enumerate(original)}
    require(len(rank) == len(original) and "f0" in rank, "unique functions and f0 required")
    by_name = {function["name"]: function for function in original}
    graph = {function["name"]: {op["attrs"]["function"] for block in function["blocks"]
             for op in block["ops"] if op["op"] == "call"} for function in original}
    require(all(target in rank for targets in graph.values() for target in targets),
            "complete closed consumer program required")
    components = strongly_connected_components(graph, rank)
    require(len(components) >= parts, "too few SCCs for requested modules")
    require(not any("f0" in targets for targets in graph.values()),
            "public f0 cannot be an internal callee in this explicit partition")
    root = next(group for group in components if "f0" in group)
    require(root == ["f0"], "public f0 SCC must be a singleton")
    components.remove(root)
    components.append(root)
    weights = {name: sum(len(block["ops"]) for block in function["blocks"])
               for name, function in by_name.items()}
    remaining, at, groups = sum(weights.values()), 0, []
    for ordinal in range(parts):
        if ordinal + 1 == parts:
            group = [name for component in components[at:] for name in component]
        else:
            target = (remaining + parts - ordinal - 1) // (parts - ordinal)
            group, used = [], 0
            last = len(components) - (parts - ordinal - 1)
            while at < last and (not group or used < target):
                component = components[at]
                group.extend(component)
                used += sum(weights[name] for name in component)
                at += 1
        require(group, "empty consumer module")
        groups.append(group)
        remaining -= sum(weights[name] for name in group)
    owner = {name: index for index, group in enumerate(groups) for name in group}
    module_names = [namespace + "_part_" + str(index) for index in range(parts)]
    imports = [{target for name in group for target in graph[name] if owner[target] != index}
               for index, group in enumerate(groups)]
    modules = []
    for index, group in enumerate(groups):
        visible = {name for targets in imports for name in targets if owner[name] == index}
        if "f0" in group:
            visible.add("f0")
            require(visible == {"f0"}, "public module would expose another entry")
        require(all(owner[target] < index for target in imports[index]),
                "SCC partition introduced a module cycle")
        modules.append({"core": {"schema": document["schema"], "module": module_names[index],
                "functions": [deepcopy(by_name[name]) for name in sorted(group, key=rank.__getitem__)]},
            "imports": [{"alias": name, "module": module_names[owner[name]], "symbol": name}
                        for name in sorted(imports[index], key=rank.__getitem__)],
            "exports": sorted(visible, key=rank.__getitem__)})
    workspace = {"schema": "hepta.hia.core-workspace.v1",
                 "entry": module_names[owner["f0"]], "modules": modules}
    require({function["name"]: wire(function) for module in modules
             for function in module["core"]["functions"]}
            == {function["name"]: wire(function) for function in original},
            "partition changed, duplicated or omitted a function")
    captured = capture_workspace(wire(workspace), entry="f0")
    facts = {"schema": "hepta.audit.explicit-consumer-partition.v1", "namespace": namespace,
        "parts": parts, "complete_core_sha256": digest(wire(document)), "counts": counts(original),
        "SCCs": components, "budgets": json.loads(captured.budgets_json),
        "body_sha256": {name: digest(wire(function)) for name, function in by_name.items()},
        "cast_inventory": cast_inventory(document), "original_function_bodies_changed": False,
        "unreachable_functions_removed": False, "native_graph_executed": False,
        "automatic_default_partitioning_added": False}
    return workspace, facts
