"""Partition a connected, acyclic scalar Core into actual typed HIA modules.

This host planner chooses only the module boundaries and declarations. The HIA
graph, object producer and linker retain responsibility for resolution, type
checks, instruction emission and relocations. There is no host linker fallback.
"""
from __future__ import annotations

import argparse
import heapq
import json
from pathlib import Path

from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from tools.hia_selfhost_limits import MAX_TYPED_MODULE_INSTRUCTIONS
from hepta.hia_scalar_modules import _finite_source, build_scalar_workspace


def partition(program, *, entry, budget=4096):
    """Keep the single public entry and issue only forward, declared imports."""
    if type(budget) is not int or not 1 <= budget <= MAX_TYPED_MODULE_INSTRUCTIONS:
        raise ValueError("typed scalar objects support 1..8192 operations")
    doc = _finite_source(program)
    bodies = {f["name"]: f for f in doc["functions"]}
    if doc.get("exports") != [entry] or entry not in bodies or bodies[entry]["params"]:
        raise ValueError("one explicit zero-argument scalar entry required")
    calls = {name: {op["attrs"]["function"] for op in fn["blocks"][0]["ops"]
                    if op["op"] == "call"} for name, fn in bodies.items()}
    reachable, todo = set(), [entry]
    while todo:
        current = todo.pop()
        if current not in reachable:
            reachable.add(current)
            todo.extend(calls[current])
    if reachable != set(bodies):
        raise ValueError("split unreachable functions into a separate project")
    # A depth-first cut can create cycles between modules when a callee is
    # shared. A caller-first topological order keeps all cross edges forward.
    incoming = dict.fromkeys(bodies, 0)
    for targets in calls.values():
        for target in targets:
            incoming[target] += 1
    queue = [n for n in incoming if not incoming[n]]
    heapq.heapify(queue)
    groups, owners = [], {}
    local, imports, total = set(), set(), 0
    while queue:
        name = heapq.heappop(queue)
        count = len(bodies[name]["blocks"][0]["ops"])
        if count > budget or len(calls[name]) + 1 > 128:
            raise ValueError(f"function {name} exceeds the per-object budget")
        proposed = (imports | calls[name]) - {name}
        if not groups or total + count > budget or len(local) + 1 + len(proposed) > 128:
            if len(groups) >= 64:
                raise ValueError("partition requires more than 64 typed objects")
            groups.append([])
            local, proposed, total = set(), set(calls[name]), 0
        groups[-1].append(name)
        owners[name] = len(groups) - 1
        local.add(name)
        imports = proposed
        total += count
        for target in calls[name]:
            incoming[target] -= 1
            if incoming[target] == 0:
                heapq.heappush(queue, target)
    if set(owners) != reachable:
        raise ValueError("recursive graphs cannot use the scalar module ABI")
    visible = [{entry}] + [set() for _ in groups[1:]]
    modules = []
    for i, names in enumerate(groups):
        targets = sorted({t for n in names for t in calls[n] if owners[t] != i})
        declarations = []
        for target in targets:
            j = owners[target]
            if j <= i:
                raise ValueError("partition created a non-forward dependency")
            visible[j].add(target)
            declarations.append({"alias": target, "module": f"part{j}", "symbol": target})
        modules.append({"core": {"schema": doc["schema"], "module": f"part{i}",
                                 "functions": [bodies[n] for n in names]},
                        "imports": declarations, "exports": sorted(visible[i])})
    return {"schema": WORKSPACE_SCHEMA, "entry": "part0", "modules": modules}


def build(program, output, *, entry, budget=4096, **selection):
    workspace = partition(program, entry=entry, budget=budget)
    return build_scalar_workspace(workspace, output, entry=entry, **selection)


def main():
    from hepta.cli import _admit_cli_input
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--entry", required=True)
    p.add_argument("--budget", type=int, default=4096)
    p.add_argument("--output", type=Path, required=True)
    for role in ("graph", "object", "linker"):
        p.add_argument("--" + role + "-manifest", required=True)
        p.add_argument("--" + role + "-manifest-sha256", required=True)
    args = vars(p.parse_args())
    with args.pop("source").open("rb") as stream:
        program = _admit_cli_input(stream.read((8 << 20) + 1))
    executable = build(program, **args)
    print(json.dumps({"executable": str(executable), "core_sha256": program.sha256}))


if __name__ == "__main__":
    main()
