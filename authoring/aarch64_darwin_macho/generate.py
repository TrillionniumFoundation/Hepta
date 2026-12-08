"""Author the current HIA owner of the closed Darwin arm64 Mach-O profile.

All header, section, symbol and payload bytes are emitted by the HIA program.
The Python author is a source construction input, never a runtime object writer.
The pre-existing 41-case corpus and installed Apple SDK layouts are independent
qualification inputs. No unavailable f901 source or binary implements this owner.
"""
from __future__ import annotations
import argparse, ast
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as retained

PROGRAM = "def macho(s: readbuf, o: mutbuf, w: mutbuf) -> u32:\n    if length(s) < 32:\n        return 4294967295\n    if length(s) > 4194096:\n        return 4294967295\n    if word(s, 0) != 3544406854488639816:\n        return 4294967295\n    n = word(s, 8)\n    if n == 0:\n        return 4294967295\n    if n > 4194064:\n        return 4294967295\n    if (n & 3) != 0:\n        return 4294967295\n    if length(s) != n + 32:\n        return 4294967295\n    if word(s, 16) != 0:\n        return 4294967295\n    if word(s, 24) != 1:\n        return 4294967295\n    aligned = (n + 7) & 18446744073709551608\n    total = aligned + 240\n    if length(o) < total:\n        return 4294967294\n    i = 0\n    while i < total:\n        store(o, i, 0)\n        i = i + 1\n    ignored = put_word(o, 0, 72057649854544591)\n    ignored = put_word(o, 8, 4294967296)\n    ignored = put_word(o, 16, 755914244098)\n    ignored = put_word(o, 32, 652835029017)\n    ignored = put_word(o, 64, n)\n    ignored = put_word(o, 72, 208)\n    ignored = put_word(o, 80, n)\n    ignored = put_word(o, 88, 30064771079)\n    ignored = put_word(o, 96, 1)\n    ignored = put_word(o, 104, 128060447022943)\n    ignored = put_word(o, 120, 92738097012575)\n    ignored = put_word(o, 144, n)\n    ignored = put_word(o, 152, 17179869392)\n    ignored = put_word(o, 168, 2147484672)\n    ignored = put_word(o, 184, 103079215106)\n    ignored = put_word(o, 192, (208 + aligned) | 4294967296)\n    ignored = put_word(o, 200, (224 + aligned) | 68719476736)\n    i = 0\n    while i < n:\n        store(o, 208 + i, byte(s, 32 + i))\n        i = i + 1\n    ignored = put_word(o, 208 + aligned, 1163936137217)\n    ignored = put_word(o, 224 + aligned, 7954869188804763392)\n    ignored = put_word(o, 232 + aligned, 7959156)\n    return total\n\ndef word(s: readbuf, p: u64) -> u64:\n    value = 0\n    i = 0\n    while i < 8:\n        value = value | (byte(s, p + i) << (8 * i))\n        i = i + 1\n    return value\n\ndef put_word(o: mutbuf, p: u64, value: u64) -> u64:\n    i = 0\n    while i < 8:\n        store(o, p + i, (value >> (8 * i)) & 255)\n        i = i + 1\n    return 0\n"

def document():
    nodes = ast.parse(PROGRAM).body
    retained.strip_redundant_store_masks(nodes)
    retained.fold_authoring_literals(nodes)
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    calls = retained.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = retained.Builder(node, names, signatures, calls)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    result = {'schema': 'hepta.hia.program.v8',
              'module': 'darwin_arm64_macho_current', 'functions': functions}
    result = retained.fold_single_use_authoring_casts(result)
    result = retained.compact_authoring_cfg(result)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    args=parser.parse_args()
    value=document()
    raw=render_assembly(value).encode('utf-8')
    with args.output.open('xb') as stream: stream.write(raw)
    report={'schema':'hepta.hia.darwin-macho-current-author.v1',
        'source_program_sha256':sha256(PROGRAM.encode()).hexdigest(),
        'source_bytes':len(raw),'source_sha256':sha256(raw).hexdigest(),
        'functions':len(value['functions']),
        'blocks':sum(len(f['blocks']) for f in value['functions']),
        'operations':sum(len(b['ops']) for f in value['functions'] for b in f['blocks']),
        'legacy_f901_source_or_binary_used':False,
        'native_qualification_completed':False,'whole_delivery_qualified':False}
    with args.report.open('x') as stream: stream.write(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,sort_keys=True))
if __name__=='__main__':
    main()
