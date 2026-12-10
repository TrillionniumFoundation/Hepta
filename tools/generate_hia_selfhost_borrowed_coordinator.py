"""Author the fixed four-role HIA-native borrowed compiler container."""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as original
from tools.generate_hia_selfhost_compact import compact_private_results, structure

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = "tools/hia_selfhost_borrowed_coordinator.S"
SOURCE = "examples/hia_bootstrap/selfhost_borrowed_packer.hepta"
METADATA = "docs/HIA_SELFHOST_BORROWED_CONTAINER.json"
MAGIC = int.from_bytes(b"HIABCP01", "little")
ROLES = ("projector", "compiler", "adapter", "linker")
CAPACITY = 1 << 20


def elf_header():
    return (b"\x7fELF\x02\x01\x01" + bytes(9)
        + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
        + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16))


def author_adapter(output):
    output = Path(output)
    output.mkdir(mode=0o700)
    source = (ROOT / ADAPTER).read_bytes()
    (output / "adapter.S").write_bytes(source)
    commands = (
        ("assemble", ["/usr/bin/as", "--64", "-o", "adapter.o", "adapter.S"]),
        ("relocations", ["/usr/bin/readelf", "-r", "adapter.o"]),
        ("symbols", ["/usr/bin/nm", "--target=elf64-x86-64", "-n", "adapter.o"]),
        ("text", ["/usr/bin/objcopy", "-O", "binary", "-j", ".text", "adapter.o", "adapter.bin"]),
    )
    observations = {}
    for name, command in commands:
        result = subprocess.run(command, input=b"", cwd=output, capture_output=True,
            env={"PATH": "", "LANG": "C", "LC_ALL": "C"}, timeout=20)
        (output / (name + ".stdout")).write_bytes(result.stdout)
        (output / (name + ".stderr")).write_bytes(result.stderr)
        observations[name] = {"argv": command, "returncode": result.returncode,
            "stdout_sha256": sha256(result.stdout).hexdigest(), "stderr_sha256": sha256(result.stderr).hexdigest()}
        result.check_returncode()
    if (output / "relocations.stdout").read_bytes().strip() != b"There are no relocations in this file.":
        raise ValueError("borrowed coordinator contains an unresolved relocation")
    symbols = {}
    for line in (output / "symbols.stdout").read_bytes().splitlines():
        values = line.split()
        if len(values) == 3 and values[1] in (b"t", b"T"):
            symbols[values[2].decode()] = int(values[0], 16)
    raw = (output / "adapter.bin").read_bytes()
    holes = tuple(symbols[role + "_call_hole"] for role in ROLES)
    if not 0 < len(raw) < 4096 or symbols.get("_start") != 0 or len(set(holes)) != len(ROLES):
        raise ValueError("invalid fixed borrowed coordinator layout")
    for hole in holes:
        if not 1 <= hole <= len(raw) - 4 or raw[hole - 1:hole + 4] != b"\xe8" + bytes(4):
            raise ValueError("borrowed coordinator call hole differs")
    if (ROOT / ADAPTER).read_bytes() != source:
        raise ValueError("borrowed coordinator source changed during authoring")
    return source, raw, holes, observations


def document(adapter_source, adapter, holes):
    prefix = elf_header() + adapter
    text = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > 1048576:
        return 4294967295
    if word_load(s, 0) != {MAGIC} or word_load(s, 8) != 1 or word_load(s, 16) != 4 or word_load(s, 24) != 0:
        return 4294967295
'''
    for index, role in enumerate(ROLES):
        text += f"    {role} = word_load(s, {32 + index * 8})\n"
        text += f"    if {role} == 0 or {role} > 1048576:\n        return 4294967295\n"
    total = " + ".join(ROLES)
    text += f'''    total = {total}
    if total + 64 != length(s):
        return 4294967295
    size = total + {len(prefix)}
    if size > 1048576 or size > length(o):
        return 4294967294
    template(o)
    put(o, 96, size)
    put(o, 104, size)
'''
    previous = []
    for role, hole in zip(ROLES, holes, strict=True):
        value = str(len(adapter) - hole - 4) + (" + " + " + ".join(previous) if previous else "")
        text += f"    write4(o, {176 + hole}, {value})\n"
        previous.append(role)
    text += f'''    i = 64
    while i < length(s):
        store(o, {len(prefix)} + i - 64, byte(s, i))
        i = i + 1
    return size

def template(o:mutbuf) -> u64:
'''
    for at in range(0, len(prefix), 8):
        piece = prefix[at:at + 8]
        if len(piece) == 8:
            text += f"    put(o, {at}, {int.from_bytes(piece, 'little')})\n"
        else:
            for offset, value in enumerate(piece):
                text += f"    store(o, {at + offset}, {value})\n"
    text += "    return 0\n"
    library = {node.name: node for node in ast.parse(original.source_program()).body}
    nodes = ast.parse(text).body + [library["put"], library["write4"]]
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    functions = []
    for node in nodes:
        builder = original.Builder(node, names, signatures, original.total_scalar_functions(nodes))
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(p) for p in builder.params],
            "returns": [builder.returns], "effects": ["read", "write", "trap"],
            "entry": "b0", "blocks": builder.blocks})
    result, _ = compact_private_results({"schema": "hepta.hia.program.v9", "module": "selfhost_borrowed_packer", "functions": functions})
    # Ordinary unreachable literals bind the complete adapter source and bytes
    # to this reviewed HIA source, without becoming a runtime trust predicate.
    binding = sha256(adapter_source).digest() + sha256(adapter).digest() + struct.pack("<5Q", len(adapter), *holes)
    result["functions"].append({"name": "adapter_binding", "params": [], "returns": [], "effects": [], "entry": "entry",
        "blocks": [{"id": "entry", "params": [], "ops": [
            {"op": "const", "args": [], "out": [{"name": "word" + str(i), "type": "u64"}], "attrs": {"value": word}}
            for i, word in enumerate(struct.unpack("<13Q", binding))], "term": {"op": "ret", "values": []}}]})
    counts = structure(result)
    if counts["functions"] > 128 or counts["blocks"] > 1536 or counts["instructions"] > 8192:
        raise ValueError("borrowed packer exceeds unchanged compiler capacities")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source, adapter, holes, observations = author_adapter(args.author_output)
    doc = document(source, adapter, holes)
    raw = render_assembly(doc).encode()
    target = ROOT / SOURCE
    metadata = {"schema": "hepta.hia.selfhost-borrowed-container-author.v1",
        "adapter_source_sha256": sha256(source).hexdigest(), "packer_source_sha256": sha256(raw).hexdigest(),
        "adapter_hex": adapter.hex(), "holes": dict(zip(ROLES, holes, strict=True)),
        "roles": list(ROLES), "image_and_container_limit": CAPACITY,
        "native_execution_claimed": False, "whole_cold_qualified": False}
    metadata_raw = (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode()
    if args.check:
        if target.read_bytes() != raw or (ROOT / METADATA).read_bytes() != metadata_raw:
            raise ValueError("borrowed packer differs from source-bound authoring")
    else:
        if target.exists():
            raise ValueError("refusing to overwrite an existing borrowed packer")
        target.write_bytes(raw)
        with (ROOT / METADATA).open("xb") as stream:
            stream.write(metadata_raw)
    report = {"schema": "hepta.hia.selfhost-borrowed-packer-author.v1", "source_bytes": len(raw),
        "source_sha256": sha256(raw).hexdigest(), "counts": structure(doc),
        "adapter_bytes": len(adapter), "adapter_sha256": sha256(adapter).hexdigest(),
        "adapter_source_sha256": sha256(source).hexdigest(), "holes": dict(zip(ROLES, holes, strict=True)),
        "commands": observations, "capacity_increased": False, "native_executions": 0}
    (args.author_output / "RESULT.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
