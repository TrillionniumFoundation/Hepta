"""Author the two explicit SSE2 selector tokens in the original private dispatcher.

This is a development-time text author. The product executes the checked-in HIA
dispatcher; this Python file never executes a generated/native image.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import _parse_assembly_document, render_assembly
from hepta.hia_program import verify_program
from tools.generate_hia_selfhost import Builder, total_scalar_functions

BASE_GIT_BLOB = "7dc5c56e3521c1a53d939ec6eac6e3e02148cbd6"
SOURCE = """
def selected_private_unroll(s:readbuf, begin:u64, size:u64) -> u64:
    if begin > length(s) or size != 12 or size > length(s) - begin:
        return 0
    if byte(s, begin) != 115 or byte(s, begin + 1) != 115 or byte(s, begin + 2) != 101 or byte(s, begin + 3) != 50:
        return 0
    if byte(s, begin + 4) != 45 or byte(s, begin + 5) != 117 or byte(s, begin + 7) != 45:
        return 0
    if byte(s, begin + 8) != 98 or byte(s, begin + 9) != 121 or byte(s, begin + 10) != 116 or byte(s, begin + 11) != 101:
        return 0
    unroll = byte(s, begin + 6)
    if unroll == 49 or unroll == 52:
        return unroll - 48
    return 0

def verified_shared_kind(s:readbuf, begin:u64, size:u64, token:u64) -> u64:
    if token == 45 and selected_private_unroll(s, begin, size) != 0:
        return 1
    return legacy_verified_shared_kind(s, begin, size, token)

def verified_role_suffix(s:readbuf, begin:u64, size:u64) -> u64:
    unroll = selected_private_unroll(s, begin, size)
    if unroll == 1:
        return U1_SUFFIX
    if unroll == 4:
        return U4_SUFFIX
    return legacy_verified_role_suffix(s, begin, size)
"""


def document(original: bytes):
    from hashlib import sha1
    if type(original) is not bytes:
        raise TypeError("complete original dispatcher bytes required")
    if sha1(b"blob " + str(len(original)).encode() + b"\0" + original).hexdigest() != BASE_GIT_BLOB:
        raise ValueError("dispatcher differs from the frozen original 2a input")
    source = SOURCE.replace("U1_SUFFIX", str(int.from_bytes(b"ed1a", "little"))).replace(
        "U4_SUFFIX", str(int.from_bytes(b"ed1d", "little")))
    parsed = _parse_assembly_document(original)
    verify_program(parsed)
    result = deepcopy(parsed)
    renamed = {"verified_shared_kind": "legacy_verified_shared_kind",
               "verified_role_suffix": "legacy_verified_role_suffix"}
    counts = {name: 0 for name in renamed}
    for fn in result["functions"]:
        if fn["name"] in renamed:
            name = fn["name"]
            fn["name"] = renamed[name]
            counts[name] += 1
    if set(counts.values()) != {1}:
        raise ValueError("original selector function inventory differs")
    nodes = ast.parse(source).body
    names = {fn["name"]: fn["name"] for fn in result["functions"]}
    signatures = {fn["name"]: ([p["type"] for p in fn["params"]], fn["returns"][0])
                  for fn in result["functions"]}
    for node in nodes:
        if node.name in names:
            raise ValueError("new selector function already exists")
        names[node.name] = node.name
        signatures[node.name] = ([a.annotation.id for a in node.args.args], node.returns.id)
    total = total_scalar_functions(nodes)
    for node in nodes:
        b = Builder(node, names, signatures, total)
        b.statements(node.body)
        result["functions"].append({
            "name": names[node.name], "params": [b.param(p) for p in b.params],
            "returns": [b.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": b.blocks})
    verify_program(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dispatch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    text = render_assembly(document(args.base_dispatch.read_bytes()))
    args.output.write_text(text, encoding="utf-8")
    print(sha256(text.encode()).hexdigest(), len(text.encode()))


if __name__ == "__main__":
    main()
