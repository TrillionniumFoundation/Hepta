"""Normal data author for a complete 8262-operation two-module HIA witness."""
from __future__ import annotations
import json
from pathlib import Path
import struct
import sys
from hepta.hia_agent_assembly import render_assembly, assemble_program
from hepta.hia_program import verify_program
from hepta.hia_admitted_core_projection import PARTITION_SCHEMA, _wire

ROOT = Path(__file__).resolve().parents[1]
STEM = ROOT / 'examples/hia_capacity/generic_budgeted_8262'
HELPERS = 64
ADDITIONS_PER_HELPER = 127
MASK = (1 << 64) - 1


def value(name, typ):
    return {'name': name, 'type': typ}


def op(name, typ, opcode, args, attrs=None):
    return {'op': opcode, 'args': list(args), 'out': [] if name is None else [value(name,typ)],
            'attrs': {} if attrs is None else attrs}


def function(name, params, result, ops, returned):
    return {'name': name, 'params': params, 'returns': [result],
            'effects': ['read','write','trap'], 'entry':'b0',
            'blocks':[{'id':'b0','params':params,'ops':ops,'term':{'op':'ret','values':[returned]}}]}


def document():
    params = [value('v0','readbuf'),value('v1','mutbuf'),value('v2','mutbuf')]
    root_ops = [op('v3','u64','const',[],{'value':0}),
                op('v4','usize','int.cast',['v3'],{'mode':'wrap'}),
                op('v5','u64','buffer.load.u64.le',['v0','v4'])]
    current = 'v5'
    for i in range(1,HELPERS+1):
        target = 'v'+str(i+5)
        root_ops.append(op(target,'u64','call',[current],{'function':'f'+str(i)}))
        current = target
    root_ops += [op(None,None,'buffer.store.u64.le',['v1','v4',current]),
                 op('v70','u64','const',[],{'value':8}),
                 op('v71','u32','int.cast',['v70'],{'mode':'wrap'})]
    functions = [function('f0',params,'u32',root_ops,'v71')]
    for i in range(1,HELPERS+1):
        params = [value('v0','u64')]
        ops = [op('v1','u64','const',[],{'value':i})]
        current = 'v0'
        for j in range(ADDITIONS_PER_HELPER):
            target = 'v'+str(j+2)
            ops.append(op(target,'u64','int.add.wrap',[current,'v1']))
            current = target
        functions.append(function('f'+str(i),params,'u64',ops,current))
    return {'schema':'hepta.hia.program.v9','module':'generic_capacity_witness','functions':functions}


def partition():
    return {'schema':PARTITION_SCHEMA,'scope':'whole-program','root':None,
            'modules':[{'name':'capacity_frontend','functions':['f'+str(i) for i in range(33)]},
                       {'name':'capacity_helpers','functions':['f'+str(i) for i in range(33,65)]}]}


def expected_output(seed):
    if type(seed) is not int or not 0 <= seed <= MASK:
        raise ValueError('seed must be one full u64 value')
    return struct.pack('<Q',(seed+ADDITIONS_PER_HELPER*HELPERS*(HELPERS+1)//2)&MASK)


def products():
    checked = verify_program(document())
    text = render_assembly(checked).encode()
    if assemble_program(text).canonical_bytes != checked.canonical_bytes:
        raise ValueError('complete normal HIA/Core round trip differs')
    return {str(STEM)+'.hepta':text,str(STEM)+'.core.json':checked.canonical_bytes,
            str(STEM)+'.partition.json':_wire(partition())}


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args not in ([],['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_generic_budgeted_capacity_witness [--check]')
    for name,raw in products().items():
        path=Path(name)
        if args:
            if path.read_bytes()!=raw:
                raise ValueError('normal capacity witness output differs: '+name)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({'source_only':True,'new_native_calls':0,'functions':65,
                      'ordinary_operations':8262,'output_bytes':8,'increment_modulo_u64':264160},sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
