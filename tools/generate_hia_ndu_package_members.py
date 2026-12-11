"""Author native NDU package admission and the eight exact wheel resources.

The explicitly selected complete construction contracts are the authority. The
generated HIA hashes every complete product and every required package source,
then emits a closed eight-member package stream.  The author is not executed by
the installed runtime or by the HIA admission program.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
from os.path import commonprefix
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_sha256_stream import source_program as cold_sha_source
from tools.generate_hia_sha256 import INITIAL, ROUND
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_worker_config_json import ConfigBuilder as Builder

OUTPUT = "examples/hia_bootstrap/ndu_package_members.hepta"
CONTRACTS = (
    ("docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json",
     "9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2"),
    ("docs/HIA_NATIVE_NDU_RANK_BUILD.json",
     "d8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76"),
)
CURRENT_PROFILE = "constructor-identity-v98"
RANK_PROFILE_PINS = {
    "borrowed-u32-v95": CONTRACTS[1][1],
    "borrowed-u64-v96": "1ae0f205cec0fb78f74d27a3f04b7505044fba99d741071ed5a0a22a033c3044",
    "strict-response-v97": "d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1",
    "constructor-identity-v98": "6666b081cae7e9c6c0fedf9a70c4837e35ed104e0ab83c49105975632419a9db",
}


def contracts(profile):
    if profile not in RANK_PROFILE_PINS:
        raise ValueError("unknown exact NDU construction profile")
    return (CONTRACTS[0], (CONTRACTS[1][0], RANK_PROFILE_PINS[profile]))


MEMBERS = (
    ("evaluator", "hia-ndu-evaluator.elf", "_hia_ndu_evaluator.elf", 0o500),
    ("evaluator-contract", "hia-ndu-evaluator-native-build.json", "_hia_ndu_evaluator_build.json", 0o400),
    ("engine", "hia-ndu-rank-engine.bin", "_hia_ndu_rank_engine.bin", 0o400),
    ("context", "hia-ndu-rank-context.bin", "_hia_ndu_rank_context.bin", 0o400),
    ("normalizer", "hia-ndu-normalizer.elf", "_hia_ndu_normalizer.elf", 0o500),
    ("proof", "hia-ndu-public-proof.elf", "_hia_ndu_public_proof.elf", 0o500),
    ("threshold", "hia-ndu-threshold.hiadat", "_hia_ndu_threshold.hiadat", 0o400),
    ("rank-contract", "hia-ndu-rank-build.json", "_hia_ndu_rank_build.json", 0o400),
)
INPUT_MAGIC = b"HIANDUI1"
OUTPUT_MAGIC = b"HIANDUP1"
ZIP_MAGIC = b"HIANDUZ1"
WORK_BYTES = 16384


def inventory(root=ROOT, *, profile=CURRENT_PROFILE):
    selected = contracts(profile)
    raw_contracts = [(root / name).read_bytes() for name, _ in selected]
    for raw, (_, expected) in zip(raw_contracts, selected, strict=True):
        if sha256(raw).hexdigest() != expected:
            raise ValueError("the selected exact whole NDU contract changed")
    leaf, rank = map(json.loads, raw_contracts)
    if set(rank["products"]) != {"engine", "context", "normalizer", "proof", "threshold"}:
        raise ValueError("the original NDU product domain changed")
    rows = []
    for role, public, resource, mode in MEMBERS:
        if role == "evaluator":
            size, digest = leaf["binary_bytes"], leaf["binary_sha256"]
        elif role == "evaluator-contract":
            size, digest = len(raw_contracts[0]), selected[0][1]
        elif role == "rank-contract":
            size, digest = len(raw_contracts[1]), selected[1][1]
        else:
            item = rank["products"][role]
            if item["resource"] != resource:
                raise ValueError("the original private NDU resource changed")
            size, digest = item["bytes"], item["sha256"]
        rows.append({"name": public, "bytes": size, "sha256": digest,
                     "destination": "hepta/" + resource, "mode": mode})
    source_pins = {}
    for contract in (leaf, rank):
        for name, digest in contract["source_files"].items():
            if name in source_pins and source_pins[name] != digest:
                raise ValueError("the NDU source contracts disagree")
            source_pins[name] = digest
    if len(source_pins) != 89:
        raise ValueError("the fixed complete NDU source count changed")
    for (name, digest), raw in zip(selected, raw_contracts, strict=True):
        rows.append({"name": "hepta/_data/" + name, "bytes": len(raw),
                     "sha256": digest, "destination": "", "mode": 0})
    for name, digest in sorted(source_pins.items()):
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or str(relative) != name:
            raise ValueError("the fixed NDU source name is not canonical")
        raw = (root / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("the fixed NDU source changed: " + name)
        rows.append({"name": "hepta/_data/" + name, "bytes": len(raw),
                     "sha256": digest, "destination": "", "mode": 0})
    if len(rows) != 99 or any(len(r["name"].encode()) > 255 for r in rows):
        raise ValueError("the complete native package inventory changed")
    return rows


def _literal(where, raw, indent):
    lines = []
    for at in range(0, len(raw), 8):
        part = raw[at:at + 8]
        # Each literal owns a 256-byte scratch region; its padded tail is not
        # part of the admitted name.  A following suffix overwrites any pad.
        lines.append(f"{indent}word_store(w, {where + at}, {int.from_bytes(part, 'little')})")
    return lines


def table_source(rows):
    source = "def spec(index:u64, w:mutbuf) -> u64:\n    word_store(w, 2056, 0)\n    word_store(w, 2072, 0)\n"
    groups = [rows[n:n + 12] for n in range(0, len(rows), 12)]
    for group, values in enumerate(groups):
        source += f"    if index < {group * 12 + len(values)}:\n        return spec_{group}(index, w)\n"
    source += "    return 16\n"
    for group, values in enumerate(groups):
        source += f"\ndef spec_{group}(index:u64, w:mutbuf) -> u64:\n"
        prefix = commonprefix([row["name"] for row in values]).encode("ascii")
        source += "\n".join(_literal(2112, prefix, "    ")) + "\n"
        for position, row in enumerate(values, group * 12):
            name = row["name"].encode("ascii")
            destination = row["destination"].encode("ascii")
            source += f"    if index == {position}:\n"
            for at, value in ((2048, row["bytes"]), (2064, len(name))):
                source += f"        word_store(w, {at}, {value})\n"
            for at, value in ((2056, row["mode"]), (2072, len(destination))):
                if value:
                    source += f"        word_store(w, {at}, {value})\n"
            source += "\n".join(_literal(2080, bytes.fromhex(row["sha256"]), "        ")) + "\n"
            source += "\n".join(_literal(2112 + len(prefix), name[len(prefix):], "        ")) + "\n"
            if destination:
                source += "\n".join(_literal(2368, destination, "        ")) + "\n"
            source += "        return 0\n"
        source += "    return 16\n"
    return source


def digest_source():
    # Retain the already qualified compression and helper functions exactly.
    module = ast.parse(cold_sha_source())
    retained = [node for node in module.body if node.name != "stream"]
    source = "def digest_range(s:readbuf, start:u64, size:u64, w:mutbuf) -> u64:\n"
    source += "    if start > length(s) or size > length(s) - start:\n        return 16\n"
    for i, value in enumerate(ROUND):
        source += f"    word_store(w, {i * 8}, {value})\n"
    for i, value in enumerate(INITIAL):
        source += f"    word_store(w, {1024 + i * 8}, {value})\n"
    source += """    at = 0
    while size - at >= 64:
        j = 0
        while j < 64:
            word_store(w, 1112 + j, word_load(s, start + at + j))
            j = j + 8
        compress(w)
        at = at + 64
    used = size - at
    j = 0
    while j < used:
        store(w, 1112 + j, byte(s, start + at + j))
        j = j + 1
    store(w, 1112 + used, 128)
    used = used + 1
    while used != 56:
        if used == 64:
            compress(w)
            used = 0
        else:
            store(w, 1112 + used, 0)
            used = used + 1
    bits = size << 3
    j = 0
    while j < 8:
        store(w, 1168 + j, (bits >> ((7 - j) * 8)) & 255)
        j = j + 1
    compress(w)
    j = 0
    while j < 8:
        value = word_load(w, 1024 + j * 8)
        k = 0
        while k < 4:
            store(w, 1216 + j * 4 + k, (value >> ((3 - k) * 8)) & 255)
            k = k + 1
        j = j + 1
    return 0
"""
    return source + "\n\n" + "\n\n".join(ast.unparse(node) for node in retained) + "\n"


def source_program(root=ROOT, *, profile=CURRENT_PROFILE):
    rows = inventory(root, profile=profile)
    input_bytes = 32 + sum(24 + len(row["name"].encode()) + row["bytes"] for row in rows)
    output_bytes = 24 + sum(56 + len(row["destination"].encode()) + row["bytes"] for row in rows[:8])
    if not 0 < input_bytes < 64 << 20 or not 0 < output_bytes < 32 << 20:
        raise ValueError("the exact NDU package exceeds its independent bounded frame")
    source = f"""def policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 8 or length(w) < {WORK_BYTES}:
        return 16
    magic = word_load(s, 0)
    if magic == {int.from_bytes(INPUT_MAGIC, "little")}:
        return package(s, o, w)
    if magic == {int.from_bytes(ZIP_MAGIC, "little")}:
        return zip_mode(s, o, w)
    return 16

def package(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != {input_bytes} or length(o) < {output_bytes}:
        return 16
    if word_load(s, 8) != 1 or word_load(s, 16) != 99 or word_load(s, 24) != {input_bytes}:
        return 16
    at = 32
    index = 0
    while index < 99:
        if spec(index, w) != 0:
            return 16
        size = word_load(w, 2048)
        namesize = word_load(w, 2064)
        if at > length(s) or length(s) - at < 24 + namesize:
            return 16
        if word_load(s, at) != index or word_load(s, at + 8) != namesize or word_load(s, at + 16) != size:
            return 16
        begin = at + 24 + namesize
        if size > length(s) - begin:
            return 16
        j = 0
        while j < namesize:
            if byte(s, at + 24 + j) != byte(w, 2112 + j):
                return 16
            j = j + 1
        if digest_range(s, begin, size, w) != 0:
            return 16
        j = 0
        while j < 32:
            if byte(w, 1216 + j) != byte(w, 2080 + j):
                return 17
            j = j + 1
        if index < 8:
            word_store(w, 4096 + index * 16, begin)
            word_store(w, 4104 + index * 16, size)
        at = begin + size
        index = index + 1
    if at != length(s):
        return 16
    word_store(o, 0, {int.from_bytes(OUTPUT_MAGIC, "little")})
    word_store(o, 8, 8)
    word_store(o, 16, {output_bytes})
    at = 24
    index = 0
    while index < 8:
        if spec(index, w) != 0:
            return 16
        namesize = word_load(w, 2072)
        size = word_load(w, 2048)
        word_store(o, at, namesize)
        word_store(o, at + 8, word_load(w, 2056))
        word_store(o, at + 16, size)
        j = 0
        while j < 32:
            store(o, at + 24 + j, byte(w, 2080 + j))
            j = j + 1
        j = 0
        while j < namesize:
            store(o, at + 56 + j, byte(w, 2368 + j))
            j = j + 1
        copy_bytes(s, o, word_load(w, 4096 + index * 16), at + 56 + namesize, size)
        at = at + 56 + namesize + size
        index = index + 1
    return {output_bytes}

def zip_mode(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 78 or length(s) > 1024:
        return 16
    index = word_load(s, 8)
    size = word_load(s, 16)
    if index >= 8 or word_load(s, 24) != 0 or size != length(s) - 32 or length(o) < size:
        return 16
    if spec(index, w) != 0:
        return 16
    namesize = word_load(w, 2072)
    if size != 46 + namesize or uint(s, 32, 4) != 33639248:
        return 16
    if uint(s, 60, 2) != namesize or uint(s, 62, 2) != 0 or uint(s, 64, 2) != 0 or uint(s, 66, 2) != 0:
        return 16
    if uint(s, 70, 4) != 2175008768:
        return 16
    j = 0
    while j < namesize:
        if byte(s, 78 + j) != byte(w, 2368 + j):
            return 16
        j = j + 1
    copy_bytes(s, o, 32, 0, size)
    mode = (32768 | word_load(w, 2056)) << 16
    j = 0
    while j < 4:
        store(o, 38 + j, (mode >> (j * 8)) & 255)
        j = j + 1
    return size

def uint(s:readbuf, at:u64, size:u64) -> u64:
    value = 0
    i = 0
    while i < size:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def copy_bytes(s:readbuf, o:mutbuf, source:u64, target:u64, size:u64) -> u64:
    at = 0
    while size - at >= 8:
        word_store(o, target + at, word_load(s, source + at))
        at = at + 8
    while at < size:
        store(o, target + at, byte(s, source + at))
        at = at + 1
    return 0

"""
    return source + table_source(rows) + "\n" + digest_source()


def document(root=ROOT, *, profile=CURRENT_PROFILE):
    nodes = ast.parse(source_program(root, profile=profile)).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    result = compact_authoring_cfg({"schema": "hepta.hia.program.v9",
                                    "module": "ndu_package_members", "functions": functions})
    if (sum(len(fn["blocks"]) for fn in result["functions"]) >= 1536
            or sum(len(b["ops"]) for fn in result["functions"] for b in fn["blocks"]) > 8192):
        raise ValueError("native NDU package policy exceeds the original compiler limits")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--profile", choices=sorted(RANK_PROFILE_PINS), default=CURRENT_PROFILE)
    args = parser.parse_args()
    raw = render_assembly(document(profile=args.profile)).encode("ascii")
    path = ROOT / OUTPUT
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("generated native NDU package policy differs")
    else:
        path.write_bytes(raw)
    print(OUTPUT, len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
