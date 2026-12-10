"""Independent state observations for the retained-product alias operation.

These are explicit policy component fixtures. They do not stand in for the
ordinary complete Worker installation or its final physical file readback.
"""
from __future__ import annotations

import ast
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import struct

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Owner, _View
from tests.hia_independent_vm import IndependentMachine
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_worker_install_owner import policy_source

STATE_BYTES = 4 << 20
ARGS = (2 << 20) + 64
PAYLOAD = (2 << 20) + 128
HANDLE = 1048576 + 64
DIGEST_HANDLE = 1048576 + 128
ALIAS_PREFIX = b"@mcp-file/"
# An independent specification, not imported from the production mapping.
MAPPINGS = (
    ("hia-mcp-service-jobs-v1", "hia-mcp-service", 0o500),
    ("hia-mcp-service", "hia-mcp-service-legacy14", 0o500),
    ("hia-mcp-job-control-v1.json", "hia-mcp-job-control-v1.json", 0o400),
    ("HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json",
     "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", 0o400),
)
RETAINED = (
    ("hia-mcp-service", 101, 9415990),
    ("hia-mcp-service-jobs-v1", 102, 9839443),
    ("hia-mcp-job-control-v1.json", 103, 10588),
    ("HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", 104, 4673),
)
ORIGINAL_PATH_SHA256 = "e59de14d2aeca5caa310ed54b5af0318c2e44488dc94cd823175668b94a4b4c1"
ORIGINAL_DAG_SHA256 = "e77176e6c4ccccf3088947386766c17285286adb641bea4b8d514bff7aa70145"


def put(buffer, offset, value):
    struct.pack_into("<Q", buffer, offset, value)


def word(buffer, offset):
    return struct.unpack_from("<Q", buffer, offset)[0]


def registry(buffer, rows):
    put(buffer, 1599904, len(rows))
    for index, (name, fd, size) in enumerate(rows):
        encoded = name.encode("ascii") if isinstance(name, str) else name
        start = 1600000 + index * 160
        put(buffer, start, fd)
        put(buffer, start + 8, size)
        put(buffer, start + 16, len(encoded))
        buffer[start + 32:start + 32 + len(encoded)] = encoded


def fixture(index=0):
    source, destination, mode = MAPPINGS[index]
    selected = next(row for row in RETAINED if row[0] == source)
    state = bytearray(STATE_BYTES)
    registry(state, RETAINED)
    raw = source.encode() + b"\0" + destination.encode()
    state[PAYLOAD:PAYLOAD + len(raw)] = raw
    for offset, value in (
        (0, 5900), (1500048, 23), (1500064, 3), (1500072, PAYLOAD),
        (1500080, len(raw)), (1500088, PAYLOAD + len(raw)), (1500096, ARGS),
        (ARGS, 1), (ARGS + 8, mode), (ARGS + 16, 2),
        (HANDLE, selected[1]), (HANDLE + 8, 0), (HANDLE + 16, selected[2]),
        (DIGEST_HANDLE, 900), (DIGEST_HANDLE + 16, 32),
    ):
        put(state, offset, value)
    # Neighbours outside both publication buffers are observable sentinels.
    for offset in (1820399, 1820528, 1820999, 1821138):
        state[offset] = 0xA5
    return state

# Initial release members use fd/size/name-pointer/name-length records.
# This independent fixture keeps the real complete member roster and distinct
# descriptors, without claiming physical files or whole-Worker qualification.
WORKSPACE_MAPPING = ("hia-workspace-compile", "hia-workspace-compile", 0o500)


@lru_cache(maxsize=1)
def initial_rows():
    root = Path(__file__).resolve().parents[1]
    lines = (root/"examples/hia_bootstrap/release_member_sources.tsv").read_text().splitlines()
    names = [line.split("\t")[0] for line in lines[1:]]
    assert lines[0] == "members\t" + str(len(names))
    assert names.count(WORKSPACE_MAPPING[0]) == 1
    return tuple((name, 2000 + index, 4096 + index)
                 for index, name in enumerate(names))


def initial_registry(buffer, rows):
    put(buffer, 104, len(rows))
    for index, (name, fd, size) in enumerate(rows):
        encoded = name.encode("ascii") if isinstance(name, str) else name
        assert len(encoded) < 128
        start = 294912 + index * 32
        name_at = 524288 + index * 128
        put(buffer, start, fd)
        put(buffer, start + 8, size)
        put(buffer, start + 16, name_at)
        put(buffer, start + 24, len(encoded))
        buffer[name_at:name_at + len(encoded)] = encoded


def workspace_row_offset():
    return 294912 + next(index for index, row in enumerate(initial_rows())
                         if row[0] == WORKSPACE_MAPPING[0]) * 32


def workspace_fixture():
    state = fixture()
    initial_registry(state, initial_rows())
    source, destination, mode = WORKSPACE_MAPPING
    selected = next(row for row in initial_rows() if row[0] == source)
    raw = source.encode() + b"\0" + destination.encode()
    state[PAYLOAD:PAYLOAD + len(raw)] = raw
    for offset, value in (
        (1500080, len(raw)), (1500088, PAYLOAD + len(raw)), (ARGS + 8, mode),
        (HANDLE, selected[1]), (HANDLE + 16, selected[2]),
    ):
        put(state, offset, value)
    return state


def workspace_refusals():
    for label, offset, value in (
        ("initial-registry-overflow", 104, 257),
        ("initial-registry-wraparound", 104, (1 << 64) - 1),
        ("initial-registry-empty", 104, 0),
        ("wrong-fd", HANDLE, 1001),
        ("slice-offset", HANDLE + 8, 1),
        ("empty-extent", HANDLE + 16, 0),
        ("short-extent", HANDLE + 16, word(workspace_fixture(), HANDLE + 16) - 1),
        ("long-extent", HANDLE + 16, word(workspace_fixture(), HANDLE + 16) + 1),
        ("missing-source-handle", ARGS, 0),
        ("wrong-mode", ARGS + 8, 0o400),
        ("writable-mode", ARGS + 8, 0o700),
        ("missing-digest", ARGS + 16, 0),
        ("closed-digest", DIGEST_HANDLE, 0),
        ("short-digest", DIGEST_HANDLE + 16, 31),
        ("long-digest", DIGEST_HANDLE + 16, 33),
    ):
        state = workspace_fixture()
        put(state, offset, value)
        yield label, state
    source = WORKSPACE_MAPPING[0]
    selected = next(row for row in initial_rows() if row[0] == source)
    state = workspace_fixture()
    initial_registry(state, [row for row in initial_rows() if row[0] != source])
    yield "missing-initial-source", state
    state = workspace_fixture()
    initial_registry(state, (*initial_rows(), selected))
    yield "ambiguous-initial-source", state
    state = workspace_fixture()
    registry(state, (*RETAINED, selected))
    yield "ambiguous-across-both-registries", state
    state = workspace_fixture()
    registry(state, (*RETAINED, ("@mcp-file/" + source, 1002, selected[2])))
    yield "duplicate-workspace-alias", state
    for label, payload in (
        ("unregistered-destination", source.encode() + b"\0elsewhere"),
        ("redirected-destination", source.encode() + b"\0../" + source.encode()),
        ("trailing-payload", source.encode() + b"\0" + source.encode() + b"\0"),
    ):
        state = workspace_fixture()
        state[PAYLOAD:PAYLOAD + len(payload)] = payload
        put(state, 1500080, len(payload))
        yield label, state


@lru_cache(maxsize=None)
def function_source(name, protocol="03", *, compact_header=True):
    source = policy_source(stage=True, protocol=protocol, compact_header=compact_header)
    functions = {node.name: node for node in ast.parse(source).body}
    needed, pending = {name}, [name]
    while pending:
        for node in ast.walk(functions[pending.pop()]):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in functions and node.func.id not in needed):
                needed.add(node.func.id)
                pending.append(node.func.id)
    return "\n\n".join(ast.get_source_segment(source, node)
                       for key, node in functions.items() if key in needed) + "\n"


@lru_cache(maxsize=None)
def probe_program(name, protocol="03"):
    if name == "stage":
        text = render_assembly(document(policy_source(stage=True, protocol=protocol),
                                        "worker_alias_actual_stage"))
    else:
        arguments = "s, w" if name == "dag_import" else "w"
        wrapper = ("def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u64:\n"
                   "    return " + name + "(" + arguments + ")\n\n")
        text = render_assembly(document(wrapper + function_source(name, protocol),
                                        "worker_alias_" + name))
    return assemble_program(text)


def vm(name, state, *, protocol="03", request=bytes(128), output=bytes(128)):
    owners = [_Owner(index + 1, bytearray(value))
              for index, value in enumerate((request, output, state))]
    machine = IndependentMachine(probe_program(name, protocol), 2_000_000,
                                 16 << 20, None, 128)
    code = machine.invoke(machine.functions["f0"],
        [_View(owner, index != 0) for index, owner in enumerate(owners)])[0]
    assert bytes(owners[0].data) == request
    return code, bytes(owners[1].data), bytes(owners[2].data)


def expected_alias(state, index):
    return expected_destination(state, MAPPINGS[index][1])


def expected_destination(state, destination):
    result = bytearray(state)
    destination = destination.encode()
    result[1820400:1820400 + len(destination) + 1] = destination + b"\0"
    put(result, 1820032, 0)
    put(result, 1820040, len(destination))
    put(result, 1821000, int.from_bytes(ALIAS_PREFIX[:8], "little"))
    put(result, 1821008, int.from_bytes(ALIAS_PREFIX[8:], "little"))
    result[1821010:1821010 + len(destination)] = destination
    put(result, 1500072, 1821000)
    put(result, 1500080, len(ALIAS_PREFIX) + len(destination))
    return bytes(result)


def refusals():
    changes = (
        ("ordinary-opcode", 1500048, 20),
        ("unknown-opcode", 1500048, 24),
        ("argument-short", 1500064, 2),
        ("argument-long", 1500064, 4),
        ("registry-full", 1599904, 768),
        ("registry-overflow", 1599904, (1 << 64) - 1),
        ("wrong-mode", ARGS + 8, 0o400),
        ("writable-mode", ARGS + 8, 0o700),
        ("missing-source-handle", ARGS, 0),
        ("source-handle-range", ARGS, 2049),
        ("wrong-source-fd", HANDLE, 101),
        ("slice-offset", HANDLE + 8, 1),
        ("slice-extent", HANDLE + 16, 9839442),
        ("empty-extent", HANDLE + 16, 0),
        ("unsealed-unregistered-fd", HANDLE, 1001),
        ("missing-digest", ARGS + 16, 0),
        ("digest-handle-range", ARGS + 16, 2049),
        ("closed-digest-handle", DIGEST_HANDLE, 0),
        ("short-digest", DIGEST_HANDLE + 16, 31),
        ("long-digest", DIGEST_HANDLE + 16, 33),
    )
    for label, offset, value in changes:
        state = fixture()
        put(state, offset, value)
        yield label, state
    for label, payload in (
        ("changed-source", b"hia-mcp-service-jobs-v2\0hia-mcp-service"),
        ("redirected-destination", b"hia-mcp-service-jobs-v1\0../hia-mcp-service"),
        ("absolute-destination", b"hia-mcp-service-jobs-v1\0/hia-mcp-service"),
        ("source-destination-swapped", b"hia-mcp-service\0hia-mcp-service-jobs-v1"),
        ("wrong-source-same-destination", b"hia-mcp-service\0hia-mcp-service"),
        ("trailing-payload", b"hia-mcp-service-jobs-v1\0hia-mcp-service\0"),
    ):
        state = fixture()
        state[PAYLOAD:PAYLOAD + len(payload)] = payload
        put(state, 1500080, len(payload))
        yield label, state
    state = fixture()
    registry(state, [row for row in RETAINED if row[0] != "hia-mcp-service-jobs-v1"])
    yield "missing-retained-source", state
    state = fixture()
    registry(state, (*RETAINED, RETAINED[1]))
    yield "ambiguous-retained-source", state
    state = fixture()
    registry(state, (*RETAINED, ("@mcp-file/hia-mcp-service", 1002, 9839443)))
    yield "duplicate-alias", state


def fingerprint(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

