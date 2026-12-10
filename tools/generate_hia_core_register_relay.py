"""Author the original Core register relay's continuation and JSON policy in HIA.

The carrier binds bounded views and exposes fixed allocation, protection,
copying and HIA-call ports. This source owns the optional digest comparison,
JSON framing, hexadecimal encoding, stage order and original status mapping.
"""
from __future__ import annotations
import argparse,ast,json,re
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_system_jobctl_request import RequestBuilder

ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/core_cli/register_relay.hepta'
CONSTANTS=dict(ARENA=4096,SOURCE=41943040,LAYOUT=8388608,
 PLAN_LENGTH=0,JSON_LENGTH=24,SCHEDULE_LENGTH=48,HASH_DIGEST=64,
 PHASE=1248,VALUE=1256,CORE_LENGTH=1264,EXPECTED=1280,EXPECTED_HEX=1296,
 INVALID=4294967295,CAPACITY=4294967294,IO=4294967293)
POLICY="\ndef relay(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(w) != ARENA:\n        return IO\n    core = get(w, CORE_LENGTH)\n    plan = get(w, PLAN_LENGTH)\n    if core > SOURCE or plan > LAYOUT or length(s) != SOURCE + plan:\n        return INVALID\n    phase = get(w, PHASE)\n    if phase == 0:\n        if get(w, EXPECTED) > 1 or get(w, VALUE) != 0 or length(o) != 0:\n            return INVALID\n        put(w, JSON_LENGTH, core + plan + 70)\n        if get(w, EXPECTED) == 1:\n            put(w, PHASE, 1)\n            return 1\n        put(w, PHASE, 2)\n        return 2\n    if phase == 1:\n        if get(w, VALUE) != 32 or length(o) != 0:\n            return INVALID\n        i = 0\n        while i < 32:\n            value = byte(w, HASH_DIGEST + i)\n            if byte(w, EXPECTED_HEX + i * 2) != hex_digit(value >> 4):\n                return INVALID\n            if byte(w, EXPECTED_HEX + i * 2 + 1) != hex_digit(value & 15):\n                return INVALID\n            i = i + 1\n        put(w, PHASE, 2)\n        return 2\n    if phase == 2:\n        if get(w, VALUE) != 32 or length(o) != 0:\n            return INVALID\n        put(w, PHASE, 3)\n        return 3\n    if get(w, JSON_LENGTH) != core + plan + 70 or length(o) != core + plan + 70:\n        return INVALID\n    if phase == 3:\n        store(o, 0, 91)\n        copy_input(s, o, 0, 1, core)\n        store(o, core + 1, 44)\n        store(o, core + 2, 34)\n        i = 0\n        while i < 32:\n            value = byte(w, HASH_DIGEST + i)\n            store(o, core + 3 + i * 2, hex_digit(value >> 4))\n            store(o, core + 4 + i * 2, hex_digit(value & 15))\n            i = i + 1\n        store(o, core + 67, 34)\n        store(o, core + 68, 44)\n        copy_input(s, o, SOURCE, core + 69, plan)\n        store(o, core + plan + 69, 93)\n        put(w, PHASE, 4)\n        return 4\n    if phase == 4:\n        put(w, PHASE, 5)\n        return 5\n    if phase == 5:\n        value = get(w, VALUE)\n        if value < 80:\n            return INVALID\n        if value > LAYOUT:\n            return native_error(value)\n        put(w, SCHEDULE_LENGTH, value)\n        put(w, PHASE, 6)\n        return 6\n    if phase == 6:\n        put(w, PHASE, 7)\n        return 7\n    if phase == 7:\n        value = get(w, VALUE)\n        if value < 96:\n            return INVALID\n        if value > LAYOUT:\n            return native_error(value)\n        schedule = get(w, SCHEDULE_LENGTH)\n        if schedule < 80 or schedule > LAYOUT:\n            return INVALID\n        if value > LAYOUT - schedule:\n            return CAPACITY\n        put(w, PHASE, 8)\n        return 8\n    if phase == 8:\n        put(w, PHASE, 9)\n        return 9\n    return INVALID\n\ndef native_error(value:u64) -> u32:\n    if value > 4294967295 or value == IO:\n        return IO\n    if value == CAPACITY:\n        return CAPACITY\n    return INVALID\n\ndef hex_digit(value:u64) -> u64:\n    if value < 10:\n        return value + 48\n    return value + 87\n\ndef get(w:mutbuf, index:u64) -> u64:\n    return word_load(w, index)\n\ndef put(w:mutbuf, index:u64, value:u64) -> u64:\n    word_store(w, index, value)\n    return 0\n\ndef copy_input(s:readbuf, o:mutbuf, source:u64, target:u64, n:u64) -> u64:\n    i = 0\n    while i < n and n - i >= 8:\n        word_store(o, target + i, word_load(s, source + i))\n        i = i + 8\n    while i < n:\n        store(o, target + i, byte(s, source + i))\n        i = i + 1\n    return 0\n"

def source_program():
    result=POLICY
    for name,value in CONSTANTS.items():
        result=re.sub(r'\b'+name+r'\b',str(value),result)
    return result

def document():
    nodes=ast.parse(source_program()).body
    names={node.name:node.name for node in nodes}
    if len(names)!=len(nodes):
        raise ValueError('duplicate register relay helper')
    signatures={node.name:([arg.annotation.id for arg in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        builder=RequestBuilder(node,names,signatures,total)
        builder.statements(node.body)
        functions.append(dict(name=names[node.name],params=[builder.param(v) for v in builder.params],
            returns=[builder.returns],effects=['read','write','trap'],entry='b0',blocks=builder.blocks))
    return compact_authoring_cfg(dict(schema='hepta.hia.program.v9',module='core_register_relay',functions=functions))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    doc=document();raw=render_assembly(doc).encode('ascii')
    counts=dict(functions=len(doc['functions']),blocks=sum(len(f['blocks']) for f in doc['functions']),
        operations=sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        max_function_blocks=max(len(f['blocks']) for f in doc['functions']))
    if len(raw)>1<<20 or counts['functions']>128 or counts['blocks']>1536 or counts['operations']>8192 or counts['max_function_blocks']>256:
        raise ValueError('register relay exceeds the original compiler limits: '+repr(counts))
    path=ROOT/SOURCE
    if args.check:
        if path.read_bytes()!=raw:
            raise ValueError('register relay differs from its complete HIA author')
    else:
        path.write_bytes(raw)
    print(json.dumps(dict(source=SOURCE,bytes=len(raw),sha256=sha256(raw).hexdigest(),
        counts=counts,whole_cold_qualified=False),sort_keys=True))

if __name__=='__main__':
    main()
