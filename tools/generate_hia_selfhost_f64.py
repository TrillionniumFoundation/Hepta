"""Author a separate v10 finite-F64 keyword compiler under unchanged limits.

The ordinary classic and keyword compiler sources remain byte-identical.
Only this explicit profile adds the six keywords and typed SSE2 operations.
Its source is still integer-only primitive v8 and can be compiled by a matching
current cold predecessor. No finite F64 calculation occurs during authoring.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as legacy
from tools import generate_hia_selfhost_keyword_modules as keyword
from tools.hia_selfhost_f64 import EXTRA_KEYWORDS, SOURCE as F64_SOURCE, keyword_checks
from tools.hia_selfhost_keywords import keyword_source
from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "hepta.hia.selfhost-keyword-finite-f64-rne.v10"
SOURCE_PATH = "examples/hia_bootstrap/selfhost_keyword_f64_v10.hepta"
SOURCE_PATHS = {**keyword.SOURCE_PATHS, "semantic": SOURCE_PATH}
ALL_WORDS = {**legacy.W, **EXTRA_KEYWORDS}
# Used by the retained spelling transforms below, not a new workspace layout.
VBASE, CAPBASE = legacy.VBASE, legacy.CAPBASE


def replace_exact(source, old, new, count=1):
    if source.count(old) != count:
        raise ValueError("reviewed finite-F64 authoring anchor changed: " + old[:100])
    return source.replace(old, new)


def extended_source():
    if (len(legacy.W) != 103 or set(legacy.W.values()) != set(range(300, 403))
            or set(legacy.W) & set(EXTRA_KEYWORDS)):
        raise ValueError("finite profile requires the unchanged 103-record keyword table")
    text = legacy.SOURCE
    text = replace_exact(text, "        if get(w, 8) == @hepta.hia.program.v9@:\n            put(w, SCHEMA_STATE, 9)\n            expect(s, w, @hepta.hia.program.v9@)\n        else:\n            put(w, SCHEMA_STATE, 8)\n            expect(s, w, @hepta.hia.program.v8@)",
                         "        if get(w, 8) == @hepta.hia.program.v10@:\n            put(w, SCHEMA_STATE, 10)\n            expect(s, w, @hepta.hia.program.v10@)\n        else:\n            if get(w, 8) == @hepta.hia.program.v9@:\n                put(w, SCHEMA_STATE, 9)\n                expect(s, w, @hepta.hia.program.v9@)\n            else:\n                put(w, SCHEMA_STATE, 8)\n                expect(s, w, @hepta.hia.program.v8@)", 1)
    text = replace_exact(text, "def operation(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:\n    if op == @select@:",
                         "def operation(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:\n    if op >= @f64.from_bits.checked@ and op <= @f64.mul.rne.checked@:\n        return f64_operation(o, w, op, n, a, b, at, bt, t)\n    if op == @select@:", 1)
    text = replace_exact(text, "    next_token(s, w)\n    if t < @u64@ or t > @unit@:",
                         "    next_token(s, w)\n    if t == @f64@:\n        if get(w, SCHEMA_STATE) != 10:\n            return fail(w, 41)\n        return 17\n    if t < @u64@ or t > @unit@:", 1)
    text = replace_exact(text, "    if v >= 2048 or t == 0 or t > 16:\n        return fail(w, 37)",
                         "    if v >= 2048 or t == 0 or t > 17:\n        return fail(w, 37)", 1)
    text = replace_exact(text, "(c == 118 or c == 102 or c == 98)",
                         "(c == 118 or c == 98)", 1)
    text = replace_exact(text, "if scalar_type(t) != 1 and resource_type(t) != 1:",
                         "if scalar_type(t) != 1 and resource_type(t) != 1 and t != 17:", 2)
    text = replace_exact(text, "if word and get(w, SCHEMA_STATE) != 9:",
                         "if word and get(w, SCHEMA_STATE) != 9 and get(w, SCHEMA_STATE) != 10:", 1)
    text = replace_exact(text, "def instruction_effects(op:u64) -> u64:\n",
                         "def instruction_effects(op:u64) -> u64:\n    if op == @f64.from_bits.checked@ or op == @f64.add.rne.checked@ or op == @f64.mul.rne.checked@:\n        return 8\n", 1)
    return text + F64_SOURCE


def source_program():
    # The scanner shortcut excludes only these exact first two ASCII bytes.
    # Fail authoring if future keywords would make that exclusion unsound.
    for word in ALL_WORDS:
        if len(word) >= 2 and word[0] in 'vfb' and '0' <= word[1] <= '9' and word not in EXTRA_KEYWORDS:
            raise ValueError('numeric identifier prefix conflicts with keyword: ' + word)
    text = extended_source().replace('KEYWORD_FUNCTION', keyword_source(ALL_WORDS))
    for k,v in ALL_WORDS.items(): text = text.replace('@'+k+'@', str(v))
    for key in ['FBASE','FSTRIDE','BBASE','BSTRIDE','VBASE','ARGS','FIXBASE','CBASE','CSTATE','CAPBASE','KBASE','CAPTMP','QBASE','ORIGINBASE','BLOCKORIGIN',
                'MAX_INSTRUCTIONS', 'MAX_CORE_NODES', 'MAX_RELOCATIONS', 'TYPE_CODE_BIAS', 'SCHEMA_STATE',
                'LITERAL_VALUES', 'LITERAL_FLAGS', 'RAX_VALUE', 'RAX_POSITION']:
        text = text.replace(key, str(getattr(legacy, key)))
    # These private header words are cleared in full before each semantic
    # pass. Their only writes are quote0/1, phase0..2, function counts0..128,
    # function ordinal0..127 and output profile0..2. Higher bytes remain zero.
    # Use byte accesses for those internal state fields without narrowing any
    # input, public scalar value, counter, table extent or generic get/put ABI.
    for at in (32, 48, 64, 72, 232):
        text = text.replace(f'get(w, {at})', f'byte(w, {at})')
        text = text.replace(f'put(w, {at},', f'store(w, {at},')
    # Private cursors/kinds/errors, output offsets and bounded Core counters.
    # Source positions are bounded by the <=1MiB input; token kinds/errors are
    # a closed inventory, blocks/SSA/arguments/relocations/nodes have the above
    # fixed admission limits. Output positions count only fixed templates for
    # <=8192 instructions/1536 blocks/128 functions, never user-sized emission.
    # Full header clearing leaves these words' high four bytes zero every pass.
    # Do not narrow numeric token payloads (word16), arbitrary SSA constants,
    # table entries, public values or the generic get/put helper semantics.
    for at in (0, 8, 24, 40, 56, 80, 88, 96, 104, 112, 120, 136, 224, 240, 248):
        text = text.replace(f'get(w, {at})', f'state_get32(w, {at})')
        text = text.replace(f'put(w, {at},', f'state_put32(w, {at},')
    # Additional PRIVATE reads only; retain each original full-word write.
    # 264/360/432 are boolean flags. No additional state_get32 offsets,
    # public arguments or generic word helpers are narrowed.
    for at in (264, 360, 432):
        text = text.replace(f'get(w, {at})', f'byte(w, {at})')
    # VBASE is fully cleared before use, then define writes only types 1..17
    # and full-width block+1 <=1536. Capability live words are initialized by define and
    # thereafter written only 0/1. Reads still occur at the same CFG point;
    # all original name/type/owner/provenance checks and writes remain.
    text = re.sub(rf'get\(w, {VBASE} \+ ([A-Za-z_][A-Za-z_0-9]*) \* 16\)',
                  rf'byte(w, {VBASE} + \1 * 16)', text)
    text = re.sub(rf'get\(w, {CAPBASE} \+ ([A-Za-z_][A-Za-z_0-9]*) \* 24 \+ 16\)',
                  rf'byte(w, {CAPBASE} + \1 * 24 + 16)', text)
    return text


def semantic_nodes():
    nodes = ast.parse(source_program()).body
    index = next(i for i, node in enumerate(nodes) if node.name == "keyword")
    if index != 33:
        raise ValueError("review required: original keyword function identity moved")
    body = keyword.keyword_source()
    anchor = "    bucket = " + str(keyword.TABLE_START + keyword.HEADER_BYTES) + " + size * " + str(keyword.BUCKET_BYTES)
    body = replace_exact(body, anchor, keyword_checks() + anchor)
    nodes[index] = ast.parse(body).body[0]
    scanner = next(node for node in nodes if node.name == "next_token")
    calls = [node for node in ast.walk(scanner) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == "keyword"]
    if len(calls) != 1 or len(calls[0].args) != 3:
        raise ValueError("review required: scanner keyword call changed")
    calls[0].args.insert(1, ast.Name(id="w", ctx=ast.Load()))
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
           and node.func.id == "keyword"
           for fn in nodes if fn.name not in ("keyword", "next_token") for node in ast.walk(fn)):
        raise ValueError("review required: additional keyword caller")
    entry = nodes[0]
    if (entry.name != "compile" or not isinstance(entry.body[5], ast.Expr)
            or not isinstance(entry.body[5].value, ast.Call)
            or entry.body[5].value.func.id != "fill_range"):
        raise ValueError("review required: original length checks changed")
    entry.body[5:5] = ast.parse(keyword.initialization_guard()).body
    return nodes


def document():
    return keyword.lower(semantic_nodes(), "selfhost_keyword_f64_v10")


def source_inventory(document):
    rows = []
    for fn in document["functions"]:
        definitions = {p["name"] for p in fn["params"]}
        for block in fn["blocks"]:
            definitions.update(p["name"] for p in block["params"])
            definitions.update(p["name"] for ins in block["ops"] for p in ins["out"])
        rows.append({"function": fn["name"], "blocks": len(fn["blocks"]),
                     "operations": sum(len(block["ops"]) for block in fn["blocks"]),
                     "ssa_names": len(definitions)})
    value = {"functions": len(rows), "blocks": sum(row["blocks"] for row in rows),
             "operations": sum(row["operations"] for row in rows), "per_function": rows}
    if (value["functions"] > MAX_FUNCTIONS or value["blocks"] > MAX_BLOCKS
            or value["operations"] > MAX_INSTRUCTIONS
            or any(row["blocks"] > 256 or row["ssa_names"] > 2048 for row in rows)):
        raise ValueError("finite-F64 compiler exceeds unchanged native limits: " + repr(value))
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    doc = document()
    inventory = source_inventory(doc)
    raw = render_assembly(doc).encode("utf-8")
    if len(raw) > 1 << 20:
        raise ValueError("finite compiler exceeds unchanged source byte limit")
    path = ROOT / SOURCE_PATH
    if args.check:
        if path.read_bytes() != raw:
            raise ValueError("checked-in finite compiler differs from exact author")
    else:
        path.write_bytes(raw)
    report = {"schema": "hepta.hia.finite-f64-compiler-author.v1", "profile": PROFILE,
              "path": SOURCE_PATH, "source_bytes": len(raw), "source_sha256": sha256(raw).hexdigest(),
              "table_bytes": keyword.TABLE_BYTES, "table_sha256": sha256(keyword.table_bytes()).hexdigest(),
              "out_of_line_keywords": EXTRA_KEYWORDS, "inventory": inventory,
              "native_or_vm_execution_performed": False, "qualified_native_compiler": False}
    if args.report:
        with args.report.open("x") as stream:
            stream.write(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
