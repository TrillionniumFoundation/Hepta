# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check compact entry, const, call, untouched text, recovery and whole Core admission."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compact_v2 import IMAGE, preview, restore
from qualify_bindings import EMPTY, PAIR
from qualify_rename import FLOW, LOAN
from rename import COMPILER, digest, invoke, pinned, require, wire

LATE = """hia-asm.v1 hepta.hia.program.v9 later
fn entry(block:u8,fn:u8) -> (u8) effects() entry(entry)
block done(total:u8)
  ret(total)
block entry(block:u8,fn:u8)
  value:u8 = int.add.wrap(block,fn)
  jump done(value)
end"""
BOOL = """hia-asm.v1 hepta.hia.program.v9 literals
fn choose() -> (i8,bool,bool) effects() entry(z)
block z()
  a:i8 = const() {"value":-17}
  b:bool = const() {"value":false}
  c:bool = const() {"value":true}
  ret(a,b,c)
end"""


def run(root, tool, compiler):
    sys.path.insert(0, str(root))
    from hepta import hia_agent_assembly as asm
    pinned(tool, IMAGE)
    pinned(compiler, COMPILER)
    sample = (HERE/"compact-example.hia.inc").read_text()
    shorter = (sample.replace("block start(x:u8,y:u8)", "block start(*)")
               .replace("block start(value:u8)", "block start(*)")
               .replace('const() {"value":5}', 'const 5')
               .replace('call( value , n ) {"function":"plus"}', 'call plus( value , n )'))
    rows, products, rejected = [], [], []
    counts = Counter()

    def check(label, source, expected, compile_pair=False):
        raw = source.encode()
        result = preview(tool, raw, digest(raw))
        require(result["source"] == expected and result["exact_inverse"] and
                result["idempotent"] and result["identical_core"], label)
        target = expected.encode()
        inverse = restore(tool, target, result["source_sha256"], digest(raw), result["inverse"])
        require(inverse["source"] == source and inverse["core_sha256"] == result["core_sha256"], label)
        require(asm.canonicalize_assembly(source)["source"] == asm.canonicalize_assembly(expected)["source"],
                label + " canonical")
        if compile_pair:
            original = invoke(compiler, raw)
            changed = invoke(compiler, target)
            require(original == changed, label + " direct")
            products.append([label, len(original), digest(original)])
        rows.append([label, digest(wire(result))])
        counts.update(result["counts"])
        return result

    def refuse(label, fn, *args):
        try:
            fn(*args)
        except ValueError:
            rejected.append(label)
            return
        raise ValueError(label + " should be refused")

    example = check("example", sample, shorter, True)
    require(example == json.loads((HERE/"compact-example.json").read_bytes()), "published preview")
    for schema in range(6, 10):
        for ending in ("\n", "\r\n"):
            for last in (False, True):
                def spell(text):
                    body = text.rstrip("\n").replace("program.v9", f"program.v{schema}")
                    return body.replace("\n", ending) + (ending if last else "")
                name = f"{schema}/{len(ending)}/{int(last)}"
                original = spell(sample)
                check("v2/"+name, original, spell(shorter), True)
                v1 = asm.render_assembly(asm.assemble_program(original))
                explicit = spell(v1)
                abbreviated = (explicit.replace("hia-asm.v1", "hia-asm.v2")
                               .replace("block start(x:u8,y:u8)", "block start(*)")
                               .replace("block start(value:u8)", "block start(*)")
                               .replace('const() {"value":5}', 'const 5')
                               .replace('call(value,n) {"function":"plus"}', 'call plus(value,n)'))
                check("v1/"+name, explicit, abbreviated, True)
    check("late entry", LATE, LATE.replace("v1 ", "v2 ").replace("block entry(block:u8,fn:u8)", "block entry(*)"))
    check("bool and signed", BOOL, BOOL.replace("v1 ", "v2 ").replace('const() {"value":', 'const ').replace("}", ""))
    check("loan", LOAN.replace("block start(*)", "block start(x:readbuf,y:u8)"), LOAN)
    check("empty", EMPTY, EMPTY)
    check("multiple", PAIR.replace("call id_pair(a,b)", 'call(a,b) {"function":"id_pair"}'), PAIR)
    check("branch", FLOW, FLOW.replace('call(b) {"function":"helper"}', 'call helper(b)'))
    check("comment decoy", sample.replace("# constant", '# fake = const() {"value":5}'),
          shorter.replace("# constant", '# fake = const() {"value":5}'))
    check("tab spacing", sample.replace(') {"', ')\t\t{"'), shorter)
    # Noncanonical JSON remains explicit. An escaped function name is
    # intentionally retained exactly as written.
    odd = (sample.replace('{"value":5}', '{ "value": 5 }')
           .replace('{"function":"plus"}', r'{"function":"\u0070lus"}'))
    check("odd attrs", odd, odd.replace("block start(x:u8,y:u8)", "block start(*)")
          .replace("block start(value:u8)", "block start(*)"))
    refuse("stale request", preview, tool, sample.encode(), "0"*64)
    for name, text in (("misdeclared", sample.replace("v2 ", "v1 ")),
                       ("changed parameter", sample.replace("block start(value:u8)", "block start(n:u8)")),
                       ("invalid abbreviation", LATE.replace("v1 ", "v2 ").replace("done(total:u8)", "done(*)")),
                       ("unknown instruction", sample.replace("int.add.wrap", "int.unknown"))):
        refuse(name, preview, tool, text.encode(), digest(text.encode()))
    packet = [tool, shorter.encode(), example["source_sha256"], example["original_sha256"]]
    refuse("missing inverse", restore, *packet, example["inverse"][1:])
    refuse("out of order", restore, *packet, example["inverse"][::-1])
    refuse("stale preview", restore, tool, shorter.encode()+b"\n", *packet[2:], example["inverse"])
    refuse("wrong original", restore, *packet[:3], "0"*64, example["inverse"])
    # Recovering the right text with an alternative interval is still
    # refused. The checked inverse must equal the forward projection.
    refuse("alternative interval", restore, *packet, [[0, len(shorter.encode()), sample]])
    return dict(schema="hepta.experimental.hia.compact-v2-controls.v1", cases=len(rows), counts=counts,
                rejected=rejected, checks=digest(wire(rows)), direct_pairs=len(products),
                direct_checks=digest(wire(products)), compiler=COMPILER, operator=IMAGE,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("compact_v2.py", "compact_v2.hia.inc", "compact_v2.sh", "qualify_compact.py",
                          "compact-example.hia.inc", "compact-example.json", "qualify_bindings.py", "qualify_rename.py")},
                products_loaded=False, inputs_executed=False, writes_sources=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "tool", "compiler"):
        parser.add_argument(arg, type=Path)
    opts = parser.parse_args()
    print(json.dumps(run(opts.root.resolve(), opts.tool.absolute(), opts.compiler.absolute()),
                     sort_keys=True, indent=2))
