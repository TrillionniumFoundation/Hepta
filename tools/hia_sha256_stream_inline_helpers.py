"""Explicit development profile for the original incremental SHA helper calls.

Only 27 get calls and ten fixed, pure scalar rotate calls are expanded in the
two original transition functions. The default author and generated source
are inputs, never rewritten. All five original functions remain present,
including put's eight ordered byte stores and their partial-write behavior.
This is a component candidate, not a cold/release/installation qualification.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_sha256_stream as original


PROFILE = "word-get-fixed-rotate-v1"
PARENT = "b0dd70ffeb9faf3190257f13b1ecac966e357c10"
ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = "2d75b0d2298c8ad0718c8389124f7fd92208c4d5a60ae280b4f2a1083ea7b87b"
PINS = {
    "tools/generate_hia_sha256_stream.py": (5173, "96beba869c4b7f692b3f79e41a68aa59771ada6af849240b60526968cdf7f58b"),
    "tools/generate_hia_sha256.py": (5986, "3e5e9995cef686b04ce3e94af24b8abcb3372e7c54b1d06a7ae4e7bc60ba5a7f"),
    "tools/generate_hia_selfhost.py": (91105, "87c9da8680311da05243e62e4652d006f6cbd89d862cf5b5319f0f5b4aff64d1"),
    "examples/hia_bootstrap/sha256_stream.hepta": (31728, "80df3148e5dc8df8ab4c43e5d1edd1b4057dcdcffe5a06c3635bfee17a779054"),
}
COUNTS = {"stream": {"get": 5}, "compress": {"get": 22, "rotate": 10}}
ROTATES = (("x", 7), ("x", 18), ("y", 17), ("y", 19),
           ("e", 6), ("e", 11), ("e", 25), ("a", 2), ("a", 13), ("a", 22))


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_SHA_STREAM_INLINE: " + message)


def checked_profile(profile):
    require(type(profile) is str and profile == PROFILE, "explicit registered profile required")


def original_source():
    for name, (size, checksum) in PINS.items():
        raw = (ROOT / name).read_bytes()
        require(len(raw) == size and sha256(raw).hexdigest() == checksum, "original whole input changed: " + name)
    require(Path(original.__file__).resolve(strict=True) == ROOT / "tools/generate_hia_sha256_stream.py",
            "original author was imported from another source tree")
    source = original.source_program()
    require(type(source) is str and source.isascii()
            and sha256(source.encode()).hexdigest() == SOURCE_SHA256, "original complete transition source changed")
    return source


def _pure_index(node):
    if isinstance(node, ast.Constant):
        return type(node.value) is int and 0 <= node.value < 1 << 64
    if isinstance(node, ast.Name):
        return node.id == "i"
    return (isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
            and _pure_index(node.left) and _pure_index(node.right))


def splices(source):
    require(type(source) is str and source.isascii()
            and sha256(source.encode()).hexdigest() == SOURCE_SHA256, "only the complete pinned original may be expanded")
    nodes = ast.parse(source).body
    require([node.name for node in nodes] == ["stream", "compress", "rotate", "get", "put"],
            "original function inventory changed")
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    edits, rotation_arguments = [], []
    for function in nodes[:2]:
        count = Counter()
        calls = sorted((node for node in ast.walk(function) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name) and node.func.id in {"get", "rotate"}),
            key=lambda node: (node.lineno, node.col_offset))
        for node in calls:
            kind = node.func.id
            require(not node.keywords and len(node.args) == 2, "original helper argument order changed")
            start = offsets[node.lineno - 1] + node.col_offset
            stop = offsets[node.end_lineno - 1] + node.end_col_offset
            before = source[start:stop]
            if kind == "get":
                require(isinstance(node.args[0], ast.Name) and node.args[0].id == "w"
                        and _pure_index(node.args[1]), "get must read the same view and pure original index once")
                require(before.startswith("get("), "exact original get call spelling changed")
                after = "word_load" + before[3:]
            else:
                value, shift = node.args
                require(isinstance(value, ast.Name) and value.id in {"x", "y", "e", "a"}
                        and isinstance(shift, ast.Constant) and type(shift.value) is int
                        and 0 < shift.value < 32, "only fixed pure scalar rotate arguments may be copied")
                rotation_arguments.append((value.id, shift.value))
                # This is the original u64 body, including upper input bits.
                # It is not a 32-bit rotate instruction or an extra input mask.
                after = (f"(({value.id} >> {shift.value}) | "
                         f"(({value.id} << (32 - {shift.value})) & 4294967295))")
            count[kind] += 1
            edits.append({"function": function.name, "kind": kind, "start": start,
                          "before": before, "after": after})
        require(dict(count) == COUNTS[function.name], "complete original helper call inventory differs")
    require(tuple(rotation_arguments) == ROTATES, "complete original rotate arguments changed")
    delta, previous_end = 0, 0
    for row in edits:
        require(row["start"] >= previous_end, "overlapping helper substitutions are not admitted")
        previous_end = row["start"] + len(row["before"])
        row["candidate_start"] = row["start"] + delta
        delta += len(row["after"]) - len(row["before"])
    return edits


def expand(source, *, profile):
    checked_profile(profile)
    result = source
    for row in reversed(splices(source)):
        first, last = row["start"], row["start"] + len(row["before"])
        require(result[first:last] == row["before"], "original call bytes changed")
        result = result[:first] + row["after"] + result[last:]
    return result


def inverse(candidate, *, profile):
    checked_profile(profile)
    source = original_source()
    require(type(candidate) is str and candidate == expand(source, profile=profile),
            "candidate is not the entire exact registered expansion")
    result = candidate
    for row in reversed(splices(source)):
        first, last = row["candidate_start"], row["candidate_start"] + len(row["after"])
        require(result[first:last] == row["after"], "candidate call bytes changed")
        result = result[:first] + row["before"] + result[last:]
    require(result == source, "complete source inverse failed")
    return result


def source_program(*, profile):
    checked_profile(profile)
    return expand(original_source(), profile=profile)


def document(*, profile):
    source = source_program(profile=profile)
    nodes = ast.parse(source).body
    names = {node.name: "f" + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total = original.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = original.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    return original.compact_authoring_cfg({"schema": "hepta.hia.program.v9",
        "module": "sha256_stream", "functions": functions})


def relationship(*, profile):
    source = original_source()
    candidate = expand(source, profile=profile)
    require(inverse(candidate, profile=profile) == source, "complete reversible source relation")
    return {"schema": "hepta.hia.sha-stream-inline-relationship.v1", "profile": profile,
        "parent": PARENT, "original_source_sha256": SOURCE_SHA256,
        "candidate_source_sha256": sha256(candidate.encode()).hexdigest(),
        "original_input_pins": {name: {"bytes": size, "sha256": checksum}
                                for name, (size, checksum) in PINS.items()},
        "splices": splices(source), "default_author_or_source_changed": False,
        "word_store_introduced": False, "state_bytes": 1184,
        "all_five_functions_retained": True, "cold_qualification_granted": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=(PROFILE,))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    relation = relationship(profile=args.profile)
    raw = render_assembly(document(profile=args.profile)).encode()
    with args.output.open("xb") as output:
        output.write(raw); output.flush(); os.fsync(output.fileno())
    require(args.output.read_bytes() == raw, "complete generated source readback differs")
    original_source()
    print(json.dumps({"profile": args.profile, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        "original_source_sha256": relation["original_source_sha256"], "cold_qualification_granted": False},
        sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
