"""Bind selected compiler options to the unchanged installed Worker entry ABI.

This pure HIA owner consumes a normal native entry configuration, the exact
immutable compiler configuration, and its actual admitted selection. It adds
only the four validated selector arguments to the two existing bound vectors.
The entry's eleven sections and descriptor/process ABI stay unchanged.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_selection as selection
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_install_entry.hepta"
MAGIC = b"HIAWCI01"
INPUT_LIMIT = 1048576 + 262144 + 65536 + 32
OUTPUT_LIMIT = 1048576
WORKSPACE_BYTES = 131072
TEXT = {
    "manifest": b"--selfhost-compiler-manifest\0",
    "digest": b"--selfhost-compiler-sha256\0",
    "delivery": b"--selfhost-delivery-profile\0selfhost-scalar-shared-v1\0",
    "execution": b"--selfhost-execution-profile\0selfhost-scalar-shared-execution-v1\0",
    "request": b"--request-json-stdin\0",
    "manifest_helpers": b"--installation-manifest\0--native-helpers-manifest\0",
    "helpers_pin": b"--expected-native-helpers-sha256\0",
    "backend_key": b'{"backend_sha256":"',
    "catalog_key": b'","catalog_sha256":"',
    "helpers_key": b'","native_helpers_sha256":"',
    "worker_key": b'","worker_sha256":"',
    "identity_end": b'"}\n',
}

POLICY = r'''
def compiler_install_entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 + 104 + 131 + 160 or length(s) > INPUT_LIMIT or length(o) < OUTPUT_LIMIT or length(w) < WORKSPACE_BYTES:
        return INVALID
    if word_load(s, 0) != INPUT_MAGIC:
        return INVALID
    config = word_load(s, 8)
    frozen = word_load(s, 16)
    admitted = word_load(s, 24)
    if config < 104 or config > 1048576 or frozen < 131 or frozen > 262144 or admitted < 160 or admitted > 65536:
        return INVALID
    if length(s) != 32 + config + frozen + admitted:
        return INVALID
    put(w, PRIVATE, 32)
    put(w, PRIVATE + 8, 32 + config)
    put(w, PRIVATE + 16, 32 + config + frozen)
    if entry_sections(s, w, config) == False:
        return INVALID
    f = get(w, PRIVATE + 8)
    if word_load(s, f) != FROZEN_MAGIC:
        return INVALID
    root = word_load(s, f + 8)
    choice = word_load(s, f + 16)
    runner = word_load(s, f + 24)
    if root == 0 or root > 4095 or choice == 0 or choice > 16384 or runner < 176 or frozen != 128 + root + choice + runner:
        return INVALID
    i = 96
    while i < 128:
        if byte(s, f + i) != 0:
            return INVALID
        i = i + 1
    put(w, SELECT_SPANS, f + 128 + root)
    put(w, SELECT_SPANS + 8, choice)
    put(w, SELECT_META + 32, 0)
    put(w, SELECT_META + 40, 0)
    if parse_piece(s, o, w, 0) == False or selection(o, w) == False:
        return INVALID
    a = get(w, PRIVATE + 16)
    path = word_load(s, a + 16)
    name = word_load(s, a + 24)
    producer = word_load(s, a + 32)
    if word_load(s, a) != ADMITTED_MAGIC or word_load(s, a + 8) != admitted or word_load(s, a + 56) != 0:
        return INVALID
    if path < 2 or path > 4095 or name == 0 or name > 255 or producer < 2 or producer > 16384 or admitted != 160 + path + name + producer:
        return INVALID
    if path != get(w, SELECT_META + 16) or word_load(s, a + 40) != get(w, SELECT_META + 32) or word_load(s, a + 48) != get(w, SELECT_META + 40):
        return INVALID
    if equal_private(s, w, a + 160, SELECT_PATH, path) == False or equal_private(s, w, a + 96, SELECT_PIN, 32) == False:
        return INVALID
    identity = get(w, SECTIONS + 5 * 16)
    if identity_fields(s, w, identity, get(w, SECTIONS + 5 * 16 + 8), a + 64, f + 32) == False:
        return INVALID
    if original_vectors(s, w) == False:
        return INVALID
    n = selector_vector(w)
    if n == 0 or n > 8192 or config + 2 * n > OUTPUT_LIMIT:
        return INVALID
    word_store(o, 0, ENTRY_MAGIC)
    word_store(o, 8, config + 2 * n)
    at = 104
    i = 0
    while i < 11:
        p = get(w, SECTIONS + i * 16)
        size = get(w, SECTIONS + i * 16 + 8)
        word_store(o, 16 + i * 8, at)
        word_store(o, at, size + choose(i == 6 or i == 9, n, 0))
        at = at + 8
        if i == 6:
            copy_input(s, o, p, at, size - REQUEST_BYTES)
            at = at + size - REQUEST_BYTES
            copy_extra(w, o, at, n)
            at = at + n
            copy_input(s, o, p + size - REQUEST_BYTES, at, REQUEST_BYTES)
            at = at + REQUEST_BYTES
        else:
            copy_input(s, o, p, at, size)
            at = at + size
            if i == 9:
                copy_extra(w, o, at, n)
                at = at + n
        i = i + 1
    return at

def entry_sections(s:readbuf, w:mutbuf, size:u64) -> bool:
    if word_load(s, 32) != ENTRY_MAGIC or word_load(s, 40) != size:
        return False
    end = 104
    i = 0
    while i < 11:
        at = word_load(s, 48 + i * 8)
        if at != end or at > size or size - at < 8:
            return False
        n = word_load(s, 32 + at)
        if n > size - at - 8:
            return False
        put(w, SECTIONS + i * 16, 40 + at)
        put(w, SECTIONS + i * 16 + 8, n)
        end = at + 8 + n
        i = i + 1
    return end == size

def equal_private(s:readbuf, w:mutbuf, a:u64, b:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(w, b + i):
            return False
        i = i + 1
    return True

def input_hex(s:readbuf, at:u64) -> bool:
    i = 0
    while i < 64:
        c = byte(s, at + i)
        if (c < 48 or c > 57) and (c < 97 or c > 102):
            return False
        i = i + 1
    return True

def digest_matches(s:readbuf, text:u64, binary:u64) -> bool:
    i = 0
    while i < 32:
        c = byte(s, binary + i)
        if byte(s, text + i * 2) != hex_digit(c >> 4) or byte(s, text + i * 2 + 1) != hex_digit(c & 15):
            return False
        i = i + 1
    return True

def identity_fields(s:readbuf, w:mutbuf, at:u64, size:u64, backend:u64, worker:u64) -> bool:
    if size != IDENTITY_BYTES or is_backend_key(s, at) == False:
        return False
    at = at + BACKEND_KEY_BYTES
    if digest_matches(s, at, backend) == False:
        return False
    at = at + 64
    if is_catalog_key(s, at) == False:
        return False
    at = at + CATALOG_KEY_BYTES
    if input_hex(s, at) == False:
        return False
    at = at + 64
    if is_helpers_key(s, at) == False:
        return False
    at = at + HELPERS_KEY_BYTES
    if input_hex(s, at) == False:
        return False
    put(w, PRIVATE + 24, at)
    at = at + 64
    if is_worker_key(s, at) == False:
        return False
    at = at + WORKER_KEY_BYTES
    return digest_matches(s, at, worker) and is_identity_end(s, at + 64)

def original_vectors(s:readbuf, w:mutbuf) -> bool:
    at = get(w, SECTIONS + 9 * 16)
    n = get(w, SECTIONS + 9 * 16 + 8)
    if n != 8 + MANIFEST_HELPERS_BYTES + HELPERS_PIN_BYTES + 65 or word_load(s, at) != MANIFEST_HELPERS_BYTES:
        return False
    at = at + 8
    if is_manifest_helpers(s, at) == False or is_helpers_pin(s, at + MANIFEST_HELPERS_BYTES) == False:
        return False
    pin = at + MANIFEST_HELPERS_BYTES + HELPERS_PIN_BYTES
    if byte(s, pin + 64) != 0 or input_same(s, pin, get(w, PRIVATE + 24), 64) == False:
        return False
    at = get(w, SECTIONS + 6 * 16)
    n = get(w, SECTIONS + 6 * 16 + 8)
    if n < 8 + HELPERS_PIN_BYTES + 65 + REQUEST_BYTES or word_load(s, at) != n - 8 - HELPERS_PIN_BYTES - 65 - REQUEST_BYTES:
        return False
    end = at + n
    if is_request(s, end - REQUEST_BYTES) == False or is_helpers_pin(s, end - REQUEST_BYTES - 65 - HELPERS_PIN_BYTES) == False:
        return False
    return byte(s, end - REQUEST_BYTES - 1) == 0 and input_same(s, end - REQUEST_BYTES - 65, pin, 64)

def input_same(s:readbuf, a:u64, b:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return False
        i = i + 1
    return True

def selector_vector(w:mutbuf) -> u64:
    at = append_manifest(w, 0)
    size = get(w, SELECT_META + 16)
    i = 0
    while i < size:
        store(w, EXTRA + at + i, byte(w, SELECT_PATH + i))
        i = i + 1
    at = at + size
    store(w, EXTRA + at, 0)
    at = append_digest(w, at + 1)
    i = 0
    while i < 32:
        c = byte(w, SELECT_PIN + i)
        store(w, EXTRA + at + i * 2, hex_digit(c >> 4))
        store(w, EXTRA + at + i * 2 + 1, hex_digit(c & 15))
        i = i + 1
    at = at + 64
    store(w, EXTRA + at, 0)
    at = at + 1
    if get(w, SELECT_META + 32) == 1:
        at = append_delivery(w, at)
    if get(w, SELECT_META + 40) == 1:
        at = append_execution(w, at)
    return at

def copy_extra(w:mutbuf, o:mutbuf, at:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, at + i, byte(w, EXTRA + i))
        i = i + 1
    return size
'''


def reachable(source, roots):
    nodes = {n.name: n for n in ast.parse(source).body}
    wanted = set(roots)
    pending = list(roots)
    while pending:
        name = pending.pop()
        for node in ast.walk(nodes[name]):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                called = node.func.id
                if called in nodes and called not in wanted:
                    wanted.add(called)
                    pending.append(called)
    return "\n".join(ast.unparse(node) for name, node in nodes.items() if name in wanted)


def literals():
    rows = []
    for name, data in TEXT.items():
        if name in ("manifest", "digest", "delivery", "execution"):
            rows.append(f"def append_{name}(w:mutbuf, at:u64) -> u64:")
            for offset, value in enumerate(data):
                rows.append(f"    store(w, EXTRA + at + {offset}, {value})")
            rows.append(f"    return at + {len(data)}")
        else:
            rows.append(f"def is_{name}(s:readbuf, at:u64) -> bool:")
            rows.extend((f"    if at > length(s) or length(s) - at < {len(data)}:", "        return False"))
            for offset, value in enumerate(data):
                rows.extend((f"    if byte(s, at + {offset}) != {value}:", "        return False"))
            rows.append("    return True")
        rows.append("")
    return "\n".join(rows)


def source_program():
    base = reachable(selection.source_program(),
        ("parse_piece", "selection", "get", "put", "copy_input", "hex_digit"))
    constants = {
        "INPUT_LIMIT": INPUT_LIMIT, "OUTPUT_LIMIT": OUTPUT_LIMIT, "WORKSPACE_BYTES": WORKSPACE_BYTES,
        "INPUT_MAGIC": int.from_bytes(MAGIC, "little"), "ENTRY_MAGIC": int.from_bytes(b"HIAWEC01", "little"),
        "FROZEN_MAGIC": int.from_bytes(b"HIAWCB01", "little"),
        "ADMITTED_MAGIC": int.from_bytes(selection.OUTPUT_MAGIC, "little"), "INVALID": 4294967293,
        "SELECT_SPANS": selection.C["SPANS"], "SELECT_META": selection.C["META"],
        "SELECT_PATH": selection.C["PATH"], "SELECT_PIN": selection.C["MANIFEST_PIN"],
        "PRIVATE": 120000, "SECTIONS": 120256, "EXTRA": 100000,
        "IDENTITY_BYTES": 256 + sum(len(TEXT[name]) for name in
            ("backend_key", "catalog_key", "helpers_key", "worker_key", "identity_end")),
        **{name.upper() + "_BYTES": len(value) for name, value in TEXT.items()},
    }
    body = "\n".join((POLICY, base, literals()))
    for name in sorted(constants, key=len, reverse=True):
        body = re.sub(r"\b" + name + r"\b", str(constants[name]), body)
    nodes = ast.parse(body).body
    if len({node.name for node in nodes}) != len(nodes):
        raise ValueError("duplicate selected installation function")
    return body


def render():
    return render_assembly(document(source_program(), "worker_compiler_install_entry"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
