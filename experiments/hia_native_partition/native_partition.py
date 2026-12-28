"""Consume a native graph and four-way cut for a fully verified assembly program."""
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess

ASSEMBLY = "6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8"
IMAGE = "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def pin(data):
    return sha256(data).hexdigest()


def attempt(tool, raw, refused=False):
    need(tool.resolve(strict=True) == tool and pin(tool.read_bytes()) == IMAGE, "selected partitioner")
    p = subprocess.run([tool], input=raw, cwd=tool.parent, env={"PATH": "", "LANG": "C"},
                       capture_output=True, timeout=20)
    need(p.returncode == (2 if refused else 0) and bool(p.stdout) != refused
         and not p.stderr and pin(tool.read_bytes()) == IMAGE, "partition status " + str(p.returncode))
    return p.stdout


def decode(raw, core, data, parts):
    need(len(data) >= 24, "truncated header")
    n, count, p = unpack_from("<3Q", data)
    fs = core["functions"]
    need(2 <= parts == p <= count <= n == len(fs) <= 256 and len(data) == 24 + n*40 + n*n,
         "rank or component domain")
    records = [unpack_from("<5Q", data, 24 + 40*i) for i in range(n)]
    groups = [[] for _ in range(count)]
    owner = []
    matrix = data[24 + 40*n:]
    graph = []
    last = raw.index(b"\n") + 1
    for i, (weight, begin, end, component, part) in enumerate(records):
        name = "f" + str(i)
        need(fs[i]["name"] == name and component < count and part < parts and last <= begin < end <= len(raw)
             and not raw[last:begin].strip() and raw[begin:end].startswith(("fn " + name + "(").encode())
             and raw[begin:end].endswith(b"\nend\n") and raw[begin:end].count(b"\nend\n") == 1, "function range")
        last = end
        ops = [op for b in fs[i]["blocks"] for op in b["ops"]]
        targets = {op["attrs"]["function"] for op in ops if op["op"] == "call"}
        edges = matrix[i*n:(i+1)*n]
        need(weight == len(ops) and set(edges) <= {0, 1} and "f0" not in targets
             and targets == {"f" + str(j) for j, v in enumerate(edges) if v}, "call inventory " + name)
        graph.append([j for j, v in enumerate(edges) if v])
        groups[component].append(name)
        owner.append(part)
    need(not raw[last:].strip() and groups[-1] == ["f0"] and owner[0] == parts - 1 and
         set(owner) == set(range(parts)), "entry or omitted group")
    for group in groups:
        need(group and len({owner[int(name[1:])] for name in group}) == 1, "split component")
    return graph, groups, owner


def partition(tool, raw, namespace, parts=4):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular.owner_partition import counts, cast_inventory
    from experiments.hia_word64_consumers.word64_workspace_protocol import capture_workspace, wire
    from experiments.hia_word64_consumers.word64_partition_binding import bind_partition
    need(type(namespace) is str and re.fullmatch(r"[a-z][a-z0-9_]{0,47}", namespace)
         and type(parts) is int and 2 <= parts <= 64 and 0 < len(raw) < (1 << 20), "request")
    core = assemble_program(raw).as_dict()
    need(core["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "Core version")
    data = attempt(tool, bytes([parts]) + raw)
    graph, components, owner = decode(raw, core, data, parts)
    fs = core["functions"]
    names = [f"{namespace}_part_{p}" for p in range(parts)]
    imports = [set() for _ in names]
    exports = [set() for _ in names]
    exports[-1].add(0)
    for i, targets in enumerate(graph):
        for j in targets:
            if owner[i] != owner[j]:
                need(owner[j] < owner[i], "non-topological cut")
                imports[owner[i]].add(j)
                exports[owner[j]].add(j)
    modules = []
    for p, name in enumerate(names):
        modules.append({"core": {"schema": core["schema"], "module": name,
                                 "functions": [f for i, f in enumerate(fs) if owner[i] == p]},
                        "imports": [{"alias": fs[j]["name"], "module": names[owner[j]], "symbol": fs[j]["name"]}
                                    for j in sorted(imports[p])],
                        "exports": [fs[j]["name"] for j in sorted(exports[p])]})
    workspace = wire({"schema": "hepta.hia.core-workspace.v1", "entry": names[-1], "modules": modules})
    captured = capture_workspace(workspace, entry="f0")
    facts = wire({"schema": "hepta.audit.explicit-consumer-partition.v1", "namespace": namespace,
                  "parts": parts, "complete_core_sha256": pin(wire(core)), "counts": counts(fs),
                  "SCCs": components, "budgets": json.loads(captured.budgets_json),
                  "body_sha256": {f["name"]: pin(wire(f)) for f in fs},
                  "cast_inventory": cast_inventory(core), "original_function_bodies_changed": False,
                  "unreachable_functions_removed": False, "native_graph_executed": False,
                  "automatic_default_partitioning_added": False})
    bind_partition(workspace, facts, namespace, parts)
    return workspace, facts, data
