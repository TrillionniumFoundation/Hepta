"""Explicit complete canonical-JSON frontend with bounded eight-byte string copies.

The previous complete frontend remains immutable. Only append_byte and
append_string change. Each string bulk arm proves full source/output bounds,
excludes the mutable cursor from its source span, and checks all eight bytes
for the exact original escape predicate. Every other input follows the entire
original byte loop. A successful original checked cursor read dominates the
direct cursor store. This profile is restricted to the retained whole assembly
adapter, whose canonical output and arena use disjoint mmap subranges. It does
not broaden the arbitrary-pointer C ABI of a standalone helper. This source
author does not claim native qualification.
"""
from __future__ import annotations
import argparse
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_json_canonical as original
from tools import generate_hia_seed_front_bulk as bulk
from tools import hia_seed_front_hot as hot
from tools.hia_front_inline_reads import inline_calls
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
PARENT = "examples/hia_bootstrap/seed_front_inline_reads/json_canonical.hepta"
PARENT_PIN = (119514, "5092cef51b623ee43556e0788d6fbb76c2075422f377e7c3a7c104fdb93a2015")
OUTPUT = "examples/hia_bootstrap/seed_front_bulk_strings/json_canonical.hepta"
PROFILE = "checked-canonical-string-word-copy-v1"
ADAPTER = "tools/hia_core_edit_import_assembly.S"
ADAPTER_PIN = (18406, "ddfd54db9dd14f63447a2c568670b13a49294037903c6253a05a64971a27b25e")
ONES = 0x0101010101010101
HIGHS = 0x8080808080808080
LOW = 0x7f7f7f7f7f7f7f7f
PLUS = 0x6060606060606060
QUOTES = 0x2222222222222222
SLASHES = 0x5c5c5c5c5c5c5c5c
MASK = (1 << 64) - 1

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def safe_word(value):
    """Independent source-control predicate; native body is ordinary HIA."""
    def zero(x):
        return (((x - ONES) & MASK) & (x ^ MASK) & HIGHS) != 0
    return ((((value & LOW) + PLUS) | value) & HIGHS) == HIGHS and not zero(value ^ QUOTES) and not zero(value ^ SLASHES)

FAST_ARM = """
copied = 0
if size - i >= 8:
    if start <= length(w) and i <= length(w) - start and length(w) - start - i >= 8:
        position = start + i
        if position >= 64 or position <= 48:
            chunk = word_load(w, position)
            high = (((chunk & 9187201950435737471) + 6944656592455360608) | chunk) & 9259542123273814144
            quotes = chunk ^ 2459565876494606882
            slashes = chunk ^ 6655295901103053916
            zero_quote = (quotes - 72340172838076673) & (quotes ^ 18446744073709551615) & 9259542123273814144
            zero_slash = (slashes - 72340172838076673) & (slashes ^ 18446744073709551615) & 9259542123273814144
            if high == 9259542123273814144 and zero_quote == 0 and zero_slash == 0:
                index = get(w, 56)
                if index <= length(o) and length(o) - index >= 8:
                    word_store(o, index, chunk)
                    word_store(w, 56, index + 8)
                    i = i + 8
                    copied = 1
"""

def original_nodes():
    return ast.parse(original.SOURCE + original.decoder_source()).body

def changed_nodes():
    before = original_nodes()
    after = copy.deepcopy(before)
    by_name = {node.name: node for node in after}
    require(len(by_name) == len(after) == 22, "complete canonical author inventory differs")
    byte = by_name["append_byte"]
    expected = ast.parse("def append_byte(o:mutbuf,w:mutbuf,value:u64)->u64:\n    index = get(w,56)\n    store(o,index,value)\n    put(w,56,index+1)\n    return 0\n").body[0]
    require(ast.dump(byte, include_attributes=False) == ast.dump(expected, include_attributes=False),
            "complete original append-byte function differs")
    require(isinstance(byte.body[2], ast.Expr) and isinstance(byte.body[2].value, ast.Call)
            and byte.body[2].value.func.id == "put", "original cursor publication differs")
    byte.body[2].value.func.id = "word_store"
    string = by_name["append_string"]
    require(len(string.body) == 5 and isinstance(string.body[2], ast.While),
            "complete original string loop shape differs")
    loop = string.body[2]
    require(ast.unparse(loop.test) == "i < size" and not loop.orelse,
            "original string loop limit differs")
    fallback = copy.deepcopy(loop.body)
    guard = ast.If(test=ast.Compare(left=ast.Name(id="copied", ctx=ast.Load()),
                    ops=[ast.Eq()], comparators=[ast.Constant(value=0)]),
                   body=fallback, orelse=[])
    loop.body = ast.parse(FAST_ARM).body + [guard]
    restored = copy.deepcopy(after)
    restored_by_name = {node.name: node for node in restored}
    restored_by_name["append_byte"].body[2].value.func.id = "put"
    restored_by_name["append_string"].body[2].body = copy.deepcopy(loop.body[-1].body)
    require(ast.dump(ast.Module(body=restored, type_ignores=[]), include_attributes=False)
            == ast.dump(ast.Module(body=before, type_ignores=[]), include_attributes=False),
            "whole original 22-function author inverse differs")
    return ast.fix_missing_locations(ast.Module(body=after, type_ignores=[])).body

def compile_nodes(nodes):
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
                          "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v9", "module": "json_canonical", "functions": functions})

def prior_transforms(document):
    value = copy.deepcopy(document)
    patterns = bulk.replacements()
    for index, fn in enumerate(value["functions"]):
        found = patterns.get(bulk.fingerprint(fn))
        if found is not None:
            replacement = copy.deepcopy(found[1])
            replacement["name"], replacement["effects"] = fn["name"], fn["effects"]
            value["functions"][index] = replacement
    hot.rewrite(value, "json_canonical.hepta")
    value["schema"] = "hepta.hia.program.v9"
    value, edits = inline_calls(value)
    raw = render_assembly(value).encode()
    canonical = json.loads(assemble_program(raw).canonical_bytes)
    require(canonical == value, "complete transformed canonical source differs")
    return value

def parent_document(root=ROOT):
    adapter = (Path(root) / ADAPTER).read_bytes()
    require((len(adapter), sha256(adapter).hexdigest()) == ADAPTER_PIN,
            "complete retained disjoint-buffer assembly adapter differs")
    raw = (Path(root) / PARENT).read_bytes()
    require((len(raw), sha256(raw).hexdigest()) == PARENT_PIN,
            "complete previous canonical frontend identity differs")
    parent = json.loads(assemble_program(raw).canonical_bytes)
    reproduced = prior_transforms(compile_nodes(original_nodes()))
    require(reproduced == parent, "all prior canonical author transformations must reproduce the exact parent")
    return parent

def compose(root=ROOT):
    parent = parent_document(root)
    current = prior_transforms(compile_nodes(changed_nodes()))
    require(len(parent["functions"]) == len(current["functions"]) == 22,
            "complete function count differs")
    # The retained inliner numbers its private offsets across the whole
    # document. One extra read in f3 shifts names in later functions. Restore
    # only those private SSA names, and require every complete unchanged
    # function to be byte-for-byte structurally equal afterwards.
    for index, (old, new) in enumerate(zip(parent["functions"], current["functions"], strict=True)):
        if index in (1, 3):
            continue
        require(len(old["blocks"]) == len(new["blocks"]), "unrelated block count differs")
        mapping = {}
        for a, b in zip(old["blocks"], new["blocks"], strict=True):
            require(len(a["ops"]) == len(b["ops"]), "unrelated operation count differs")
            for x, y in zip(a["ops"], b["ops"], strict=True):
                require(len(x["out"]) == len(y["out"]), "unrelated output count differs")
                for left, right in zip(x["out"], y["out"], strict=True):
                    if right["name"].startswith("frontend_inline_read_offset_"):
                        require(left["name"].startswith("frontend_inline_read_offset_")
                                and left["type"] == right["type"] == "usize"
                                and x["op"] == y["op"] == "int.cast",
                                "retained private offset definition differs")
                        mapping[right["name"]] = left["name"]
        def rename(value):
            if isinstance(value, str):
                return mapping.get(value, value)
            if isinstance(value, list):
                return [rename(item) for item in value]
            if isinstance(value, dict):
                return {key: rename(item) for key, item in value.items()}
            return value
        restored_function = rename(new)
        require(restored_function == old, "complete unrelated function differs")
        current["functions"][index] = restored_function
    changed = [index for index, (a, b) in enumerate(zip(parent["functions"], current["functions"], strict=True)) if a != b]
    require(changed == [1, 3], "only complete append-byte/string functions may change")
    restored = copy.deepcopy(current)
    for index in changed:
        restored["functions"][index] = copy.deepcopy(parent["functions"][index])
    require(restored == parent, "complete canonical frontend inverse differs")
    raw = render_assembly(current).encode()
    require(json.loads(assemble_program(raw).canonical_bytes) == current,
            "new complete source failed Core assembly validation")
    return current

def restore(current, root=ROOT):
    parent, expected = parent_document(root), compose(root)
    require(current == expected, "changed complete canonical source is not the exact current profile")
    result = copy.deepcopy(current)
    for index in (1, 3):
        result["functions"][index] = copy.deepcopy(parent["functions"][index])
    require(result == parent, "whole canonical source inverse differs")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    current = compose(args.source)
    raw = render_assembly(current).encode()
    args.output.mkdir(mode=0o700, exist_ok=False)
    (args.output / "json_canonical.hepta").write_bytes(raw)
    evidence = {"schema": "hepta.hia.front-bulk-strings.source.v1", "profile": PROFILE,
        "parent_path": PARENT, "parent": {"bytes": PARENT_PIN[0], "sha256": PARENT_PIN[1]},
        "adapter_path": ADAPTER, "adapter": {"bytes": ADAPTER_PIN[0], "sha256": ADAPTER_PIN[1]},
        "entry_scope": "retained whole assembly adapter; distinct canonical-output and arena ranges",
        "current": pin(raw), "complete_functions": len(current["functions"]),
        "blocks": sum(len(fn["blocks"]) for fn in current["functions"]),
        "operations": sum(len(b["ops"]) for fn in current["functions"] for b in fn["blocks"]),
        "changed_functions": ["f1", "f3"], "whole_parent_inverse": restore(current, args.source) == parent_document(args.source),
        "native_calls": 0, "whole_cold_qualified": False, "performance_claimed": False}
    (args.output / "SOURCE.json").write_text(json.dumps(evidence, sort_keys=True, indent=2) + "\n")
    print(json.dumps(evidence, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()

