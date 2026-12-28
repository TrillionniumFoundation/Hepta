"""Complete fixed HIA sources and bounded independent target-byte oracles."""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
import random
import signal
import struct

KINDS = ("word64", "self-u64", "self-u32", "mutual-u64", "mutual-u32", "self-bool", "mutual-bool")
MAX_GROUP_CALLS = 128
MASK = (1 << 64) - 1
WORD_SIZES = (8, 9, 15, 16, 31, 64, 4095, 4096, 4097)
WORD_VALUES = tuple(sorted({0, 1, 0xffffffff, 0x100000000, 0x7fffffffffffffff,
    0x8000000000000000, 0x8000000000000001, 0xfedcba9876543210, MASK, *(1 << bit for bit in range(64))}))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def forward_source(blocks):
    """Keep the original read-only buffer on every borrowed CFG edge."""
    by_id = {block["id"]: block for block in blocks}
    pending = {"bad_command", *(f"select{i}" for i in range(4)), *(f"operation{i}" for i in range(4))}
    require(len(by_id) == len(blocks) and pending <= by_id.keys(), "fixed command blocks required")
    for name in sorted(pending):
        params = by_id[name]["params"]
        require([p["type"] for p in params] == ["mutbuf", "mutbuf", "usize", "u64", "u8"],
                "command block signature changed")
        params.insert(0, {"name": name + "_source", "type": "readbuf"})
    count = 0
    for block in blocks:
        term = block["term"]
        edges = ([term] if term["op"] == "jump" else
                 [term["then"], term["else"]] if term["op"] == "branch" else [])
        for edge in edges:
            if edge["target"] in pending:
                param = block["params"][0]
                require(param["type"] == "readbuf" and len(edge["args"]) == 5, "source must be forwarded once")
                edge["args"].insert(0, param["name"])
                count += 1
    require(count == len(pending), "incomplete borrowed edge inventory")
    return count


def document(kind):
    require(kind in KINDS, "fixed complete word64 behavior source required")
    if kind != "word64":
        from experiments.hia_compiler_owners_modular import recursive_bool_cases as original
        require(original.PROBES == KINDS[1:], "all six original recursive/bool probes required")
        raw, core, metadata = original.document(kind)
        return raw, core, {**metadata, "parts": 4}
    from tools.hia_word_memory_cases import foreign_program
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import render_assembly
    core = foreign_program()
    # This independently named fixture uses the current owner's arithmetic
    # profile. The only additions here are fixed framing indices 1..16, after
    # f0 has checked a complete 17-byte header; wrapping is therefore exact.
    # Keep every function and all four word operations. Do not reinterpret
    # unsupported checked-add support as qualified by this fixture.
    changed, put_calls = 0, 0
    for function in core["functions"]:
        for block in function["blocks"]:
            for operation in block["ops"]:
                if operation["op"] == "int.add.checked":
                    require(function["name"] == "get", "only known framing index additions may differ")
                    operation["op"] = "int.add.wrap"
                    changed += 1
                if operation["op"] == "call" and operation["attrs"].get("function") == "put":
                    require(function["name"] == "f0" and operation["out"] == [], "fixed framing result writer required")
                    operation["out"] = [{"name": "put_status_" + str(put_calls), "type": "u64"}]
                    put_calls += 1
        if function["name"] == "put":
            require(function["returns"] == [] and len(function["blocks"]) == 1
                and function["blocks"][0]["term"] == {"op": "ret", "values": []}, "complete original byte writer required")
            function["returns"] = ["u64"]
            function["blocks"][0]["ops"].append({"op": "const", "args": [],
                "out": [{"name": "put_status", "type": "u64"}], "attrs": {"value": 0}})
            function["blocks"][0]["term"] = {"op": "ret", "values": ["put_status"]}
    require(changed == 8 and put_calls == 2 and [f["name"] for f in core["functions"]] == ["f0", "get", "put"],
            "complete original three-function word framing required")
    forwarded = forward_source(core["functions"][0]["blocks"])
    core["module"] = "finite_word64_classic"
    checked = verify_program(core).as_dict()
    raw = render_assembly(checked).encode()
    return raw, checked, {"schema": "hepta.audit.word64-classic-behavior-source.v1", "case": kind,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw), "parts": 3,
        "complete_functions": ["f0", "get", "put"], "framing_index_additions": changed,
        "forwarded_readonly_edges": forwarded,
        "framing_indices_proved_within_1_to_16": True, "checked_add_support_claimed": False,
        "byte_writer_result": "unused u64 zero, matching the current borrowed-call profile",
        "void_callee_support_claimed": False,
        "word_operations": ["buffer.load.u64.le", "buffer.load.u64.be", "buffer.store.u64.le", "buffer.store.u64.be"],
        "target_functions_removed_or_added": False, "word_operations_lowered_through_helpers": False}


@dataclass(frozen=True)
class Case:
    name: str
    source: bytes
    output: bytes
    workspace: bytes
    expected: tuple[int, bytes, bytes] | None
    expected_signal: int | None = None

    def wire(self):
        return {"name": self.name, "source_hex": self.source.hex(), "output_initial_hex": self.output.hex(),
            "workspace_initial_hex": self.workspace.hex(), "expected_signal": self.expected_signal,
            "expected": None if self.expected is None else {
                "core_u32": self.expected[0], "output_hex": self.expected[1].hex(), "workspace_hex": self.expected[2].hex()}}


def word_oracle(raw, output, workspace):
    # Independent byte slicing and Python integers; no HIA interpreter,
    # generated x86, word-load/store helper or compiled program is used here.
    if len(raw) < 17:
        return 0xffffffff, output, workspace
    if len(workspace) < 8:
        return 0xfffffffe, output, workspace
    tag, offset, value = raw[0], int.from_bytes(raw[1:9], "little"), int.from_bytes(raw[9:17], "little")
    if tag > 3:
        return 0xffffffff, output, workspace
    if offset > len(output) or 8 > len(output) - offset:
        return None
    endian = "little" if tag % 2 == 0 else "big"
    if tag < 2:
        result = int.from_bytes(output[offset:offset + 8], endian)
        return 8, output, result.to_bytes(8, "little") + workspace[8:]
    changed = output[:offset] + value.to_bytes(8, endian) + output[offset + 8:]
    return 8, changed, workspace


def word_cases():
    rows, rng = [], random.Random(0x48494139)
    def add(name, raw, target, result, expected_signal=None):
        expected = word_oracle(raw, target, result)
        require((expected is None) == (expected_signal == signal.SIGILL), "word input class disagrees with its byte oracle")
        rows.append(Case(name, raw, target, result, expected, None if expected_signal is None else int(expected_signal)))
    for size in WORD_SIZES:
        for offset in sorted(set(range(min(24, size - 7))) | {size - 8}):
            for tag in range(4):
                target = bytes(rng.randrange(256) for _ in range(size))
                value = rng.getrandbits(64)
                add("extent-" + str(size) + "-" + str(offset) + "-" + str(tag),
                    bytes([tag]) + struct.pack("<QQ", offset, value), target, b"\xd7" * 16)
    for value in WORD_VALUES:
        for tag in range(4):
            target = bytearray((index * 17 + 93) & 255 for index in range(17))
            if tag < 2:
                target[1:9] = value.to_bytes(8, "little")
            add("bits-" + str(value) + "-" + str(tag), bytes([tag]) + struct.pack("<QQ", 1, value),
                bytes(target), b"\xd7" * 16)
    for tag in range(4):
        raw = bytes([tag]) + struct.pack("<QQ", 1, 0xfedcba9876543210)
        for size in range(17):
            add("short-source-" + str(tag) + "-" + str(size), raw[:size], b"\xa5" * 31, b"\xd7" * 16)
        for size in range(8):
            add("short-result-" + str(tag) + "-" + str(size), raw, b"\xa5" * 31, b"\xd7" * size)
    for tag in (4, 128, 255):
        add("bad-command-" + str(tag), bytes([tag]) + struct.pack("<QQ", 1, MASK), b"\xa5" * 31, b"\xd7" * 16)
    invalid = [(size, 0) for size in range(8)] + [(8, 1), (9, 2), (31, 24), (31, 31), (31, 32),
        (31, 1 << 32), (31, (1 << 32) + 1), (31, 1 << 63), (31, MASK)]
    for size, offset in invalid:
        for tag in range(4):
            add("bounds-" + str(size) + "-" + str(offset) + "-" + str(tag),
                bytes([tag]) + struct.pack("<QQ", offset, 0x0123456789abcdef),
                b"\xa5" * size, b"\xd7" * 16, signal.SIGILL)
    require(len(rows) == 1027 and len({row.name for row in rows}) == len(rows), "complete fixed word64 input matrix required")
    return tuple(rows)


@lru_cache(maxsize=len(KINDS))
def cases(kind):
    require(kind in KINDS, "fixed word64 behavior case kind required")
    if kind == "word64":
        return word_cases()
    from experiments.hia_compiler_owners_modular import recursive_bool_cases as original
    output, workspace = original.initial_regions(kind)
    rows = [Case("finite-" + str(index).zfill(3), raw, output, workspace, original.oracle(kind, raw))
            for index, raw in enumerate(original.normal_inputs(kind))]
    rows += [Case("deep-" + str(index).zfill(3), raw, output, workspace, None, int(signal.SIGSEGV))
             for index, raw in enumerate(original.trap_inputs(kind))]
    require(len(rows) == 26 and all(row.expected is not None for row in rows[:25]),
            "all original 25 finite inputs and one separate deep recursion entry required")
    return tuple(rows)


@lru_cache(maxsize=len(KINDS))
def groups(kind):
    rows = cases(kind)
    normal = tuple(row for row in rows if row.expected_signal is None)
    result = [("returns-" + str(index // MAX_GROUP_CALLS).zfill(3), normal[index:index + MAX_GROUP_CALLS])
              for index in range(0, len(normal), MAX_GROUP_CALLS)]
    result += [("signal-" + str(index).zfill(3), (row,))
               for index, row in enumerate(row for row in rows if row.expected_signal is not None)]
    require(sum(len(group) for _, group in result) == len(rows), "every fixed target entry must occur once")
    return tuple(result)


def group_document(kind, name):
    matches = [rows for label, rows in groups(kind) if label == name]
    require(len(matches) == 1, "one complete fixed target group required")
    rows = matches[0]
    raw = canonical({"schema": "hepta.audit.word64-classic-behavior-group.v1", "kind": kind,
                     "group": name, "cases": [row.wire() for row in rows]})
    return rows, raw
