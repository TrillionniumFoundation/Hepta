"""Author HIA tool discovery, route selection and fixed Linux x86-64 static linkage.

The assembly-level adapters are the same bounded stream ABIs as the individual
tools. Every HIA component is built from the pinned compiler sources. There is
no runtime path selection, dynamic linking or execution of a generated object.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_stdio import (
    dispatcher_source, document, template as agent_template, writes,
)
from tools.generate_hia_core_json_cli import template as import_template
from tools.generate_hia_elf_linker import SOURCE as LINK_HELPERS
from tools.generate_hia_agent_rebuild import (
    INPUTS, SLOTS, REBUILD_WORKSPACE, coordinator, rebuild_calls,
)
from tools.generate_hia_native_filter import template as syntax_template
from tools import generate_hia_tools_mcp as mcp
from tools.generate_hia_agent_u8_table import comparison_document
from tools.generate_hia_agent_affine import source_program as affine_source
from tools.generate_hia_agent_arm import source_program as arm_source


BOOT = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap"
MAGIC = int.from_bytes(b"HIATOOL1", "little")
LIMIT = 1 << 20
MAXIMUM = 8 << 20
HEADER = 176
FRAME = 16 + 16 * len(SLOTS)
PROFILES = {
    "scalar": ("primitive_import", "selfhost"),
    "borrow": ("borrowed_import", "selfhost"),
    "wide": ("wide_import", "selfhost_five"),
    "record": ("record_import", "selfhost_five"),
    "enum": ("enum_import", "selfhost_five"),
    "task": ("task_import", "selfhost_five"),
    "asm-elf": ("primitive_import", "selfhost"),
}
ROLES = ("flat", "elf", "syntax", *PROFILES, "large", "rebuild", "mcp")


def catalog():
    details = {
        "flat": ("Core v8/v9 JSON or HIA assembly", "flat or diagnostic"),
        "elf": ("Core v8/v9 JSON or HIA assembly", "scalar ELF or diagnostic"),
        "syntax": ("HIA assembly", "Core JSON syntax only"),
        "scalar": ("primitive JSON", "scalar ELF"),
        "borrow": ("borrowed v8/v9 JSON", "buffer ABI ELF"),
        "wide": ("primitive JSON with up to five results", "scalar ELF"),
        "record": ("composite v1/v3 flat record", "scalar ELF"),
        "enum": ("composite v1 owned enum", "scalar ELF"),
        "task": ("composite v1/v2 cooperative task", "scalar ELF"),
        "asm-elf": ("primitive HIA assembly", "scalar ELF"),
        "mcp": ("local MCP stdio requests", "newline-delimited JSON-RPC replies"),
        "rebuild": ("ordered HIA source concatenation", "successor ET_EXEC"),
        "large": ("large buffer ABI assembly", "flat or selfhost executable"),
    }
    tools = []
    for role in ROLES:
        item = dict(role=role, stdin=details[role][0], stdout=details[role][1])
        if role in ("flat", "elf"):
            item["actions"] = ["capabilities", "compile", "assemble", "verify",
                               "render-assembly", "check-assembly"]
        if role == "rebuild":
            item["sources"] = [name + ".hepta" for name in INPUTS]
            item["input_bytes_max"] = MAXIMUM
            item["previous_generation_only"] = True
        if role == "mcp":
            item.update(tools=list(mcp.NAMES), frame_bytes_max=mcp.LINE, protocols=list(mcp.PROTOCOLS))
        tools.append(item)
    return dict(schema="hepta.hia.tools.v1", target="linux-x86_64", usage="hia-tools ROLE [ACTION]",
                discovery="hia-tools tools", tools=tools, runtime_python_required=False,
                executes_generated_programs=False, automatic_optimization=False,
                automatic_profile_selection=False, object_kind="ET_REL")


def catalog_bytes():
    return (json.dumps(catalog(), sort_keys=True, separators=(",", ":")) + "\n").encode()


def selection_source():
    data = catalog_bytes()
    assert len(ROLES) < len(data) <= 4096
    code = """def select_tool(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 4096:
        return 0
"""
    for number, name in enumerate(ROLES, 1):
        raw = name.encode("ascii")
        assert 0 < len(raw) <= 8
        code += f"    if matches(s, {len(raw)}, {int.from_bytes(raw, 'little')}) == 1:\n"
        code += f"        return {number}\n"
    code += f"""    if matches(s, 5, {int.from_bytes(b'tools', 'little')}) == 0:
        return 0
"""
    code += writes(data) + f"    return {len(data)}\n"
    src = dispatcher_source()
    return code + src[src.index("\ndef matches("):src.index("\ndef read_word(")] + src[src.index("\ndef put_word("):]


def adapter():
    """Lay out the fixed ELF entry and stream adapters. Resolve only local labels."""
    core, _ = agent_template()
    code = bytearray(core[:HEADER])
    branches, labels, calls = [], {}, {}

    def emit(hexadecimal):
        code.extend(bytes.fromhex(hexadecimal))

    def word(n):
        code.extend(struct.pack("<I", n))

    def label(name):
        labels[name] = len(code)

    def branch(op, name):
        emit(op)
        branches.append((len(code), name))
        word(0)

    def external(op, name):
        emit(op)
        calls[len(code)] = name
        word(0)

    # Linux process entry. Obtain a bounded, NUL-terminated role name, then
    # call HIA with a 4096-byte reply and a disjoint 4096-byte scratch view.
    emit("48 83 3c 24 02")
    branch("0f 82", "usage")
    emit("48 83 3c 24 03")
    branch("0f 87", "usage")
    emit("48 8b 7c 24 10 31 f6")
    label("length")
    emit("48 83 fe 08")
    branch("0f 87", "usage")
    emit("80 3c 37 00")
    branch("0f 84", "selector")
    emit("48 ff c6")
    branch("e9", "length")
    label("selector")
    emit("48 81 ec 00 20 00 00 48 89 e2 b9 00 10 00 00")
    emit("4c 8d 84 24 00 10 00 00 41 b9 00 10 00 00")
    external("e8", "agent_tools")
    emit("48 3d")
    word(len(catalog_bytes()))
    branch("0f 84", "catalog")
    # Remove the role from the argv view consumed by each fixed adapter.
    # Keep the original 16-byte stack alignment. These adapters never use envp.
    emit("48 81 c4 00 20 00 00 48 ff 0c 24")
    emit("48 8b 54 24 18 48 89 54 24 10 48 c7 44 24 18 00 00 00 00")
    for number, name in enumerate(ROLES, 1):
        emit("83 f8")
        code.append(number)
        if name == "large":
            external("0f 84", "large_entry")
        else:
            branch("0f 84", name)
    label("usage")
    emit("bf 40 00 00 00")
    branch("e9", "exit")
    label("catalog")
    emit("48 83 bc 24 00 20 00 00 02")
    branch("0f 85", "usage")
    emit("49 89 e7 41 89 c6")
    label("write")
    emit("4d 85 f6")
    branch("0f 84", "done")
    emit("b8 01 00 00 00 bf 01 00 00 00 4c 89 fe 4c 89 f2 0f 05 48 83 f8 fc")
    branch("0f 84", "write")
    emit("48 85 c0")
    branch("0f 8e", "io")
    emit("49 01 c7 49 29 c6")
    branch("e9", "write")
    label("io")
    emit("bf 04 00 00 00")
    branch("e9", "exit")
    label("done")
    emit("31 ff")
    label("exit")
    emit("b8 3c 00 00 00 0f 05 0f 0b")

    def add(name, body, holes, targets, profile):
        label(name)
        base = len(code) - HEADER
        code.extend(body[HEADER:])
        for field, offset in holes.items():
            if field.startswith("profile"):
                struct.pack_into("<I", code, base + offset, profile)
            else:
                calls[base + offset] = targets[field]

    direct = dict(compiler="selfhost", frontend="core_json_frontend",
                  assembly_frontend="assembly_v2_frontend")
    for stage in ("initial", "verified", "assembly"):
        direct["dispatch_" + stage] = "agent_stdio_dispatch"
    for profile, name in enumerate(("flat", "elf")):
        add(name, *agent_template(), direct, profile)
    body, hole = syntax_template()
    add("syntax", body, {"syntax": hole}, {"syntax": "assembly_core_frontend"}, 0)
    for role, (front, backend) in PROFILES.items():
        add(role, *import_template(require_elf=True, assembly_input=role == "asm-elf"),
            dict(frontend=front, compiler=backend, syntax="assembly_core_frontend"), 1)
    body, targets = syntax_template(workspace_bytes=REBUILD_WORKSPACE, composition=rebuild_calls)
    add("rebuild", body, targets, {key: key for key in targets}, 0)
    body, targets = mcp.template()
    add("mcp", body, targets, {key: key for key in targets}, 0)
    for pos, name in branches:
        struct.pack_into("<i", code, pos, labels[name] - pos - 4)
    return bytes(code), calls


def linker_source():
    prefix, relocations = adapter()
    n = len(SLOTS)
    body = f"""def link(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < {FRAME} or length(s) > {MAXIMUM} or length(w) < {n*8}:
        return 4294967295
    if uint(s, 0, 8) != {MAGIC} or uint(s, 8, 8) != {n}:
        return 4294967295
    total = 0
    i = 0
    while i < {n}:
        if uint(s, 16 + i * 16, 8) != i + 1:
            return 4294967295
        size = uint(s, 24 + i * 16, 8)
        if size == 0 or size > {LIMIT}:
            return 4294967295
        put(w, i * 8, total)
        total = total + size
        i = i + 1
    if length(s) != {FRAME} + total:
        return 4294967295
    full = {len(prefix)} + total
    if length(o) < full or full > {MAXIMUM}:
        return 4294967294
"""
    # Split fixed literal writes into ordinary small HIA functions. The same
    # compiled compiler and dispatch images serve many independent call sites.
    chunks = ""
    for start in range(0, len(prefix), 512):
        name = f"piece{start}"
        body += f"    {name}(o)\n"
        chunks += f"\ndef {name}(o:mutbuf) -> u64:\n"
        for i in range(start, min(start + 512, len(prefix)), 8):
            chunk = prefix[i:i+8]
            chunks += f"    write(o, {i}, {int.from_bytes(chunk, 'little')}, {len(chunk)})\n"
        chunks += "    return 0\n"
    body += "    write(o, 96, full, 8)\n    write(o, 104, full, 8)\n"
    for pos, name in sorted(relocations.items()):
        idx = SLOTS.index(name)
        body += f"    write(o, {pos}, {len(prefix)-pos-4} + get(w, {idx*8}), 4)\n"
    body += f"    copy_bytes(s, o, {FRAME}, {len(prefix)}, total)\n    return full\n"
    return body + chunks + LINK_HELPERS[LINK_HELPERS.index("\ndef uint("):]


def author():
    for name, source in (("agent_tools", selection_source()), ("agent_tools_link", linker_source()),
                         ("agent_tools_rebuild", coordinator(MAGIC)),
                         ("agent_tools_mcp", mcp.source_program()),
                         ("agent_affine_leaf", affine_source()),
                         ("agent_arm_packet", arm_source())):
        yield BOOT / (name + ".hepta"), render_assembly(document(source, name)).encode()
    yield BOOT / "agent_u8_table.hepta", render_assembly(comparison_document()).encode()


if __name__ == "__main__":
    for path, raw in author():
        path.write_bytes(raw)
        print(path.name, len(raw))
