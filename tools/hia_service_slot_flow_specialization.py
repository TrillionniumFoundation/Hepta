"""Deterministically remove one infeasible Service carrier call-graph edge.

The retained carrier calls f53 with the literal 30 from f116. f53 dispatches
to f39 only for selectors 19 through 24. Its remaining path is expanded at
that exact call site, retaining every ordered call that can read, write or
trap. The native compiler's cycle refusal and all capacity limits stay intact.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

RELATIVE_SOURCE = 'examples/hia_bootstrap/service_slot_lease_flow.hepta'
ORIGINAL_BYTES = 422189
ORIGINAL_SHA256 = '1ee4cbcf7e4fe25d6a418277adb6ee16edd69d93f88429a7dcd7771c0599474c'
CALLER = 'f116'
CALLEE = 'f53'
SELECTOR = 30
OLD = b'''block b3(v24:mutbuf,v25:mutbuf)
  v30:u64 = const() {"value":30}
  v31:u64 = call(v24,v25,v30) {"function":"f53"}
  ret(v31)
block b4(v27:mutbuf,v28:mutbuf)
'''
NEW = b'''block b3(v24:mutbuf,v25:mutbuf)
  v30:u64 = const() {"value":30}
  v33:u64 = const() {"value":3896}
  v34:u64 = call(v25,v33) {"function":"f91"}
  v35:u64 = const() {"value":272}
  v36:u64 = call(v25,v35,v30) {"function":"f83"}
  v37:u64 = const() {"value":176}
  v38:u64 = const() {"value":0}
  v39:u64 = call(v24,v37,v38) {"function":"f83"}
  v40:u64 = const() {"value":24}
  v41:u64 = const() {"value":8}
  v31:u64 = call(v24,v25,v40,v41,v38,v38,v38,v38) {"function":"f61"}
  ret(v31)
block b4(v27:mutbuf,v28:mutbuf)
'''

def require(value, message):
    if not value:
        raise ValueError(message)

def functions(raw):
    require(type(raw) is bytes and raw.startswith(b'hia-asm.v1 hepta.hia.program.v8 '),
            'complete retained v8 Service carrier required')
    entries = list(re.finditer(rb'(?m)^fn ([A-Za-z_][A-Za-z_0-9]*)\(', raw))
    result = {}
    for index, match in enumerate(entries):
        name = match.group(1).decode('ascii')
        require(name not in result, 'duplicate carrier function')
        end = entries[index + 1].start() if index + 1 < len(entries) else len(raw)
        result[name] = raw[match.start():end]
    require(len(result) == 125 and set(result) == {f'f{i}' for i in range(125)},
            'complete retained function domain differs')
    return result

def original_source(raw):
    """Read either exact representation; reject every unrelated source change."""
    require(type(raw) is bytes, 'complete source bytes required')
    if len(raw) == ORIGINAL_BYTES and sha256(raw).hexdigest() == ORIGINAL_SHA256:
        baseline = raw
    else:
        require(raw.count(NEW) == 1 and OLD not in raw, 'not the exact specialized representation')
        baseline = raw.replace(NEW, OLD, 1)
        require(len(baseline) == ORIGINAL_BYTES and sha256(baseline).hexdigest() == ORIGINAL_SHA256,
                'source outside the single retained call site changed')
    parts = functions(baseline)
    require(parts[CALLER].count(OLD) == 1 and baseline.count(OLD) == 1,
            'the fixed literal-30 caller differs')
    return baseline

def specialize(raw):
    baseline = original_source(raw)
    result = baseline.replace(OLD, NEW, 1)
    before, after = functions(baseline), functions(result)
    require(set(before) == set(after) and before[CALLEE] == after[CALLEE]
            and {name for name in before if before[name] != after[name]} == {CALLER},
            'specialization must change only the fixed caller')
    require(result.replace(NEW, OLD, 1) == baseline, 'exact source migration inverse differs')
    return result

def call_graph(raw):
    result = {}
    for name, body in functions(raw).items():
        result[name] = set()
        for line in body.splitlines():
            if b' = call(' in line:
                value = json.loads(line.split(b') ', 1)[1])
                require(set(value) == {'function'} and type(value['function']) is str,
                        'explicit direct carrier call required')
                result[name].add(value['function'])
    require(all(target in result for targets in result.values() for target in targets),
            'undefined direct carrier call')
    return result

def acyclic_order(raw):
    graph = call_graph(raw)
    remaining = {name: set(targets) for name, targets in graph.items()}
    order = []
    while remaining:
        ready = sorted(name for name, targets in remaining.items() if not targets)
        require(ready, 'carrier still contains a static call cycle')
        order.extend(ready)
        for name in ready:
            del remaining[name]
        for targets in remaining.values():
            targets.difference_update(ready)
    return order

def report(raw):
    baseline = original_source(raw)
    result = specialize(baseline)
    return {'schema': 'hepta.hia.service-flow-literal-specialization.v1',
        'source': RELATIVE_SOURCE, 'caller': CALLER, 'callee': CALLEE, 'selector': SELECTOR,
        'original': {'bytes': len(baseline), 'sha256': sha256(baseline).hexdigest()},
        'specialized': {'bytes': len(result), 'sha256': sha256(result).hexdigest()},
        'changed_functions': [CALLER], 'function_count': 125,
        'acyclic_call_order': acyclic_order(result),
        'ordered_effect_calls': ['f91(state,3896)', 'f83(state,272,30)',
                                 'f83(output,176,0)', 'f61(output,state,24,8,0,0,0,0)'],
        'integer_modes_changed': False, 'resource_operations_changed': False,
        'native_compiler_cycle_check_changed': False, 'native_qualification': False,
        'worker_installation_qualified': False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    raw = args.source.read_bytes()
    result = specialize(raw)
    if args.output is not None:
        with args.output.open('xb') as stream:
            stream.write(result)
    print(json.dumps(report(raw), sort_keys=True, indent=2))

if __name__ == '__main__':
    main()
