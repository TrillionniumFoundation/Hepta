"""Bind selected Discovery data to the real compiler backend identity.

An ordinary, fully shaped Worker capsule is projected into the separate
selected-object protocol. Its appended producer preimage is hashed in HIA and
must equal the capsule backend. The selected launcher rechecks that relationship
before capturing any roles. Default capsule readers and the 70-role Emit ABI
remain unchanged; shared delivery is refused by this object-only projection.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_readonly_worker_capsule as normal
from tools.generate_hia_sha256 import source_program as sha_program
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_worker_evaluate_launcher import inventory
from tools.generate_hia_worker_inspection_effect import function
from tools.generate_hia_worker_compiler_install_entry import reachable
from tools import generate_hia_worker_compiler_discovery as discovery

ROOT = Path(__file__).resolve().parents[1]
MAGIC = b"HIAWDC01"
OUTPUT_LIMIT = 2097152
WORKSPACE_BYTES = 1088
SOURCES = {
    "project": "examples/hia_bootstrap/worker_compiler_capsule_project.hepta",
    "authority": "examples/hia_bootstrap/worker_compiler_capsule.hepta",
}
IDENTITY_PARTS = (b'{"backend_sha256":"', b'","catalog_sha256":"',
                  b'","native_helpers_sha256":"', b'","worker_sha256":"', b'"}')
IDENTITY_BYTES = sum(map(len, IDENTITY_PARTS)) + 256
BACKEND_OFFSET = len(IDENTITY_PARTS[0])
WORKER_OFFSET = sum(map(len, IDENTITY_PARTS[:4])) + 192


IDENTITY = r'''
def identity_shape(s:readbuf, at:u64, size:u64) -> bool:
    if size != IDENTITY_BYTES or at > length(s) or size > length(s) - at:
        return False
    if identity_0(s, at) == False:
        return False
    at = at + IDENTITY_0_BYTES
    if hex_pin(s, at) == False or identity_1(s, at + 64) == False:
        return False
    at = at + 64 + IDENTITY_1_BYTES
    if hex_pin(s, at) == False or identity_2(s, at + 64) == False:
        return False
    at = at + 64 + IDENTITY_2_BYTES
    if hex_pin(s, at) == False or identity_3(s, at + 64) == False:
        return False
    at = at + 64 + IDENTITY_3_BYTES
    return hex_pin(s, at) and identity_4(s, at + 64)

def input_digest(s:readbuf, text:u64, digest:u64) -> bool:
    i = 0
    while i < 32:
        value = byte(s, digest + i)
        if byte(s, text + i * 2) != hex_digit(value >> 4) or byte(s, text + i * 2 + 1) != hex_digit(value & 15):
            return False
        i = i + 1
    return True

def output_digest(s:readbuf, o:mutbuf, digest:u64) -> bool:
    i = 0
    while i < 32:
        if byte(o, i) != byte(s, digest + i):
            return False
        i = i + 1
    return True

def output_hex(s:readbuf, o:mutbuf, text:u64) -> bool:
    i = 0
    while i < 32:
        value = byte(o, i)
        if byte(s, text + i * 2) != hex_digit(value >> 4) or byte(s, text + i * 2 + 1) != hex_digit(value & 15):
            return False
        i = i + 1
    return True

def hex_digit(value:u64) -> u64:
    return choose(value < 10, 48 + value, 87 + value)
'''


def identity_helpers():
    result = IDENTITY.replace("IDENTITY_BYTES", str(IDENTITY_BYTES))
    for i, raw in enumerate(IDENTITY_PARTS):
        result = result.replace(f"IDENTITY_{i}_BYTES", str(len(raw)))
        result += f"\ndef identity_{i}(s:readbuf, at:u64) -> bool:\n    return "
        result += " and ".join(f"byte(s, at + {index}) == {value}" for index, value in enumerate(raw)) + "\n"
    result += function(discovery.plan.POLICY, "hex_pin")
    return result


def sliced_hash(*, inplace=False):
    """Retain SHA's original workspace; slice indices are scalar parameters."""
    original = sha_program(word_memory=True, inline_helpers=True)
    def extract(name):
        matches = [node for node in ast.parse(original).body if node.name == name]
        if len(matches) != 1:
            raise ValueError("one original SHA function required: " + name)
        return ast.get_source_segment(original, matches[0]) + "\n"
    body = extract("sha256")
    body = discovery.substitute(body,
        "def sha256(s: readbuf, o: mutbuf, w: mutbuf) -> u32:",
        "def selected_hash(s:readbuf, o:mutbuf, w:mutbuf, base:u64, n:u64) -> u32:")
    body = body.replace("length(s)", "n")
    body = discovery.substitute(body, "    if n > 8388608", "    if base > length(s) or n > length(s) - base or n > 8388608")
    body = discovery.substitute(body, "padded_byte(s, block + i * 4 + j, padded)",
                                "selected_padded(s, block + i * 4 + j, padded, base, n)")
    padding = extract("padded_byte")
    padding = discovery.substitute(padding,
        "def padded_byte(s:readbuf, index:u64, total:u64) -> u64:",
        "def selected_padded(s:readbuf, index:u64, total:u64, base:u64, n:u64) -> u64:")
    padding = padding.replace("length(s)", "n").replace("byte(s, index)", "byte(s, base + index)")
    result = body + "\n" + padding
    if not inplace:
        return result
    tree = ast.parse(result)

    class Inplace(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name == "selected_hash":
                node.args.args = [arg for arg in node.args.args if arg.arg != "o"]
            for arg in node.args.args:
                if arg.arg == "s":
                    arg.annotation = ast.Name(id="mutbuf")
            return self.generic_visit(node)

        def visit_Name(self, node):
            if node.id == "o":
                node.id = "s"
            return node

    return ast.unparse(ast.fix_missing_locations(Inplace().visit(tree))) + "\n"


def old_capsule_shape():
    body = reachable(normal.source_program(artifact=True, evaluate_full=True), ("manifest_shape",))
    tree = ast.parse(body)
    names = {node.name: "old_" + node.name for node in tree.body}

    class Slice(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node.name = names[node.name]
            return self.generic_visit(node)

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                if node.func.id in names:
                    node.func.id = names[node.func.id]
                elif node.func.id == "length" and len(node.args) == 1 and isinstance(node.args[0], ast.Name) and node.args[0].id == "s":
                    return ast.Call(func=ast.Name(id="word"), args=[ast.Name(id="s"), ast.Constant(value=8)], keywords=[])
                elif node.func.id == "byte" and isinstance(node.args[0], ast.Name) and node.args[0].id == "s":
                    node.args[1] = ast.BinOp(left=ast.Constant(value=32), op=ast.Add(), right=node.args[1])
            return node

    return ast.unparse(ast.fix_missing_locations(Slice().visit(tree))) + "\n"


PROJECT = r'''
def project(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 + 179 + 160 or length(s) > OUTPUT_LIMIT + 65536 + 32 or length(o) < OUTPUT_LIMIT or length(w) < 1088:
        return 4294967293
    if word(s, 0) != PROJECT_MAGIC or word(s, 24) != 0:
        return 4294967293
    size = word(s, 8)
    selected = word(s, 16)
    if size < 179 or size > OUTPUT_LIMIT or selected < 160 or selected > 65536 or length(s) != 32 + size + selected:
        return 4294967293
    if old_manifest_shape(s) == False:
        return 4294967293
    admitted = 32 + size
    path = word(s, admitted + 16)
    name = word(s, admitted + 24)
    producer = word(s, admitted + 32)
    if word(s, admitted) != ADMITTED_MAGIC or word(s, admitted + 8) != selected or word(s, admitted + 56) != 0:
        return 4294967293
    if path < 2 or path > 4095 or name == 0 or name > 255 or producer < 2 or producer > 3072 or selected != 160 + path + name + producer:
        return 4294967293
    if word(s, admitted + 40) != 0 or word(s, admitted + 48) != 0:
        return 4294967293
    raw_producer = admitted + 160 + path + name
    if byte(s, raw_producer) != 123 or byte(s, raw_producer + producer - 1) != 125:
        return 4294967293
    bootstrap = DOSSIER_OFFSET + word(s, 56)
    config = word(s, 64)
    identities = word(s, 32 + bootstrap + 16)
    identity = 32 + bootstrap + 176
    if identity_shape(s, identity, identities) == False or input_digest(s, identity + BACKEND_OFFSET, admitted + 64) == False:
        return 4294967293
    extra = PREIMAGE_OVERHEAD + producer
    if extra > 3072 or config + extra > 4274 or size + extra > OUTPUT_LIMIT:
        return 4294967293
    end = bootstrap + config
    at = write_head(o, end)
    at = copy(s, o, raw_producer, at, producer)
    at = write_tail(o, at)
    at = copy(s, o, identity + WORKER_OFFSET, at, 64)
    store(o, at, 34)
    store(o, at + 1, 125)
    if at + 2 != end + extra or widen(selected_hash(o, w, end, extra)) != 32:
        return 4294967293
    if output_digest(s, o, admitted + 64) == False:
        return 4294967293
    copy(s, o, 32, 0, end)
    copy(s, o, 32 + end, end + extra, size - end)
    put(o, 32, config + extra)
    put(o, bootstrap, BOOTSTRAP_MAGIC)
    put(o, bootstrap + 32, extra)
    put(o, bootstrap + 40, 0)
    return size + extra
'''


def project_program():
    body = PROJECT
    constants = {"OUTPUT_LIMIT": OUTPUT_LIMIT, "PROJECT_MAGIC": int.from_bytes(MAGIC, "little"),
                 "ADMITTED_MAGIC": int.from_bytes(b"HIACPSR1", "little"),
                 "BOOTSTRAP_MAGIC": int.from_bytes(discovery.BOOTSTRAP_MAGIC, "little"),
                 "DOSSIER_OFFSET": normal.HEADER_BYTES + len(inventory()) * normal.ROW_BYTES,
                 "BACKEND_OFFSET": BACKEND_OFFSET, "WORKER_OFFSET": WORKER_OFFSET,
                 "PREIMAGE_OVERHEAD": len(discovery.PREIMAGE_HEAD) + len(discovery.PREIMAGE_TAIL) + 66}
    for name, value in constants.items():
        body = re.sub(r"\b" + name + r"\b", str(value), body)
    body += identity_helpers() + old_capsule_shape() + sliced_hash(inplace=True)
    body += function(normal.POLICY, "widen")
    for name in ("copy", "word", "put"):
        body += function(discovery.plan.POLICY, name)
    for name, raw in (("head", discovery.PREIMAGE_HEAD), ("tail", discovery.PREIMAGE_TAIL)):
        body += f"\ndef write_{name}(o:mutbuf, at:u64) -> u64:\n"
        for i, value in enumerate(raw):
            body += f"    store(o, at + {i}, {value})\n"
        body += f"    return at + {len(raw)}\n"
    return body


def authority_program():
    body = normal.source_program(artifact=True, evaluate_full=True)
    body = discovery.substitute(body, "manifest_shape(s) == False", "manifest_shape(s, o, w) == False")
    body = discovery.substitute(body, "def manifest_shape(s:readbuf) -> bool:", "def manifest_shape(s:readbuf, o:mutbuf, w:mutbuf) -> bool:")
    body = discovery.substitute(body, "dossier_shape(s, dossier, after, config)", "dossier_shape(s, o, w, dossier, after, config)")
    body = discovery.substitute(body,
        "def dossier_shape(s:readbuf, dossier:u64, config_at:u64, config_size:u64) -> bool:",
        "def dossier_shape(s:readbuf, o:mutbuf, w:mutbuf, dossier:u64, config_at:u64, config_size:u64) -> bool:")
    body = discovery.substitute(body, str(int.from_bytes(normal.BOOTSTRAP_MAGIC, "little")), str(int.from_bytes(discovery.BOOTSTRAP_MAGIC, "little")))
    body = discovery.substitute(body,
        "    if root_digits < 1 or root_digits > 2 or config_size != 176 + actual + root_digits:",
        "    extra = capsule_word(s, config_at + 32)\n"
        "    if root_digits < 1 or root_digits > 2 or config_size != 176 + actual + root_digits + extra:")
    body = discovery.substitute(body,
        "    if capsule_word(s, config_at + 32) != 0 or capsule_word(s, config_at + 40) != 0:",
        "    if extra < 2 or extra > 3072 or capsule_word(s, config_at + 40) != 0:")
    anchor = "    return same_range(s, at + 56, config_at + 48, 64) and same_range(s, identities, identities + actual, actual) and same_range(s, identities, config_at + 176, actual)"
    body = discovery.substitute(body, anchor,
        "    if identity_shape(s, identities, actual) == False:\n        return False\n"
        "    preimage = config_at + 176 + actual + root_digits\n"
        "    producer = producer_shape(s, preimage, extra)\n"
        "    if producer == 0:\n        return False\n"
        f"    if same_range(s, preimage + {len(discovery.PREIMAGE_HEAD) + len(discovery.PREIMAGE_TAIL)} + producer, identities + {WORKER_OFFSET}, 64) == False:\n        return False\n"
        "    if widen(selected_hash(s, o, w, preimage, extra)) != 32:\n        return False\n"
        f"    if output_hex(s, o, identities + {BACKEND_OFFSET}) == False:\n        return False\n" + anchor)
    return body + sliced_hash() + identity_helpers() + discovery.preimage_helpers()


def render(kind):
    body = project_program() if kind == "project" else authority_program()
    nodes = ast.parse(body).body
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError("duplicate selected capsule function")
    return render_assembly(document(body, Path(SOURCES[kind]).stem))


if __name__ == "__main__":
    for kind, path in SOURCES.items():
        (ROOT / path).write_text(render(kind), encoding="utf-8")
