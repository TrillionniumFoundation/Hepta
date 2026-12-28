"""Produce canonical Core workspace bytes with a native planner and native segment writer."""
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "hia_native_partition"
sys.path.insert(0, str(PLAN))
import native_partition as planner

ASSEMBLY = "58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c"
WRITER = "f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9"
LIMIT = 900_000
need = planner.need


def digest(raw):
    return sha256(raw).hexdigest()


def invoke(tool, data, *, refuse=False):
    need(tool.resolve(strict=True) == tool and digest(tool.read_bytes()) == WRITER, "writer input")
    reply = subprocess.run([tool], input=data, capture_output=True, env={"PATH": "", "LANG": "C"},
                           cwd=tool.parent, timeout=20)
    need(not reply.stderr and digest(tool.read_bytes()) == WRITER, "writer changed")
    if refuse:
        need(reply.returncode == 2 and not reply.stdout, "bad request accepted")
        return
    need(reply.returncode == 0 and reply.stdout.startswith(b"\x01"), "writer status " + str(reply.returncode))
    return reply.stdout[1:]


def batches(core, plan, namespace, cap, wire):
    need(type(cap) is int and 0 < cap <= LIMIT, "segment bound")
    reserve = len(plan) + 33 + len(namespace)
    start = 0
    pending = bytearray()
    for i, body in enumerate(core["functions"]):
        item = wire(body)
        size = len(item) + 8
        need(reserve + size <= cap, "function too large for the admitted command")
        if reserve + len(pending) + size > cap:
            yield start, i, bytes(pending)
            pending.clear()
            start = i
        pending += pack("<Q", len(item)) + item
    if pending:
        yield start, len(core["functions"]), bytes(pending)


def write(tool, core, plan, namespace, parts, cap=LIMIT, *, wire=None):
    if wire is None:
        from experiments.hia_word64_consumers.word64_workspace_protocol import wire
    need(type(parts) is int and 2 <= parts <= 64 and type(namespace) is str and
         re.fullmatch(r"[a-z][a-z0-9_]{0,47}", namespace) and
         core["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "profile")
    version = int(core["schema"][-1])
    name = namespace.encode("ascii")
    frames = tuple(batches(core, plan, namespace, cap, wire))
    result = bytearray()
    records = []
    for module in range(parts):
        for first, stop, batch in frames:
            request = plan + pack("<4QB", module, first, stop, len(name), version) + name + batch
            need(len(request) <= cap, "frame too large")
            fragment = invoke(tool, request)
            result.extend(fragment)
            need(len(result) <= 8 << 20, "workspace bound")
            records.append([module, first, stop, digest(request), digest(fragment), len(fragment)])
    return bytes(result), records


def partition(graph, tool, raw, namespace, parts=4, cap=LIMIT, *, protocol=None, binding=None):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular.owner_partition import counts, cast_inventory
    if protocol is None:
        from experiments.hia_word64_consumers import word64_workspace_protocol as protocol
    if binding is None:
        from experiments.hia_word64_consumers import word64_partition_binding as binding
    wire = protocol.wire
    need(type(parts) is int and 2 <= parts <= 64 and type(raw) is bytes and 0 < len(raw) < (1 << 20), "input")
    core = assemble_program(raw).as_dict()
    plan = planner.attempt(graph, bytes([parts]) + raw)
    edges, groups, owners = planner.decode(raw, core, plan, parts)
    workspace, records = write(tool, core, plan, namespace, parts, cap, wire=wire)
    captured = protocol.capture_workspace(workspace, entry="f0")
    # Verify exact module membership, order and visibility independently
    # from the segment writer. No body or punctuation is added here.
    doc = json.loads(workspace)
    need(wire(doc) == workspace and doc["entry"] == f"{namespace}_part_{parts-1}", "workspace encoding")
    for i, module in enumerate(doc["modules"]):
        expected = [f for f, m in zip(core["functions"], owners, strict=True) if m == i]
        need(module["core"]["functions"] == expected and module["core"]["schema"] == core["schema"],
             "module bodies")
        incoming = sorted({j for src, row in enumerate(edges) if owners[src] == i
                           for j in row if owners[j] != i})
        exported = sorted(({0} if i == parts-1 else set()) |
                          {j for src, row in enumerate(edges) if owners[src] != i
                           for j in row if owners[j] == i})
        need(all(owners[j] < i for j in incoming) and
             module["imports"] == [{"alias": f"f{j}", "module": f"{namespace}_part_{owners[j]}", "symbol": f"f{j}"}
                                   for j in incoming] and module["exports"] == [f"f{j}" for j in exported],
             "binding")
    fs = core["functions"]
    facts = wire({"schema": "hepta.audit.explicit-consumer-partition.v1", "namespace": namespace,
                  "parts": parts, "complete_core_sha256": digest(wire(core)), "counts": counts(fs),
                  "SCCs": groups, "budgets": json.loads(captured.budgets_json),
                  "body_sha256": {f["name"]: digest(wire(f)) for f in fs},
                  "cast_inventory": cast_inventory(core), "original_function_bodies_changed": False,
                  "unreachable_functions_removed": False, "native_graph_executed": False,
                  "automatic_default_partitioning_added": False})
    binding.bind_partition(workspace, facts, namespace, parts)
    return workspace, facts, plan, records
