"""Enumerate all language-side writes on the two fixed effect call graphs.

This is a source review inventory, not a machine-level alias or execution proof.
The only summarized memory primitives are unchanged byte-expanded word stores
and the original bounded copy loop; every use retains its exact IR and arguments.
"""
from pathlib import Path
import hashlib
import json
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / 'host-fixture'))
from hepta.hia_agent_assembly import assemble_program

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def edges(term):
    if term['op'] == 'jump':
        return [(term['target'], term['args'])]
    if term['op'] == 'branch':
        return [(term[key]['target'], term[key]['args']) for key in ('then', 'else')]
    return []

def inspect(label, entry, word_write, copy=None):
    relative = 'examples/hia_bootstrap/core_edit/' + label + '.hepta'
    raw = (BASE / 'candidate' / relative).read_bytes()
    original = assemble_program((BASE / 'before' / relative).read_bytes()).as_dict()
    current = assemble_program(raw).as_dict()
    fs = {f['name']: f for f in current['functions']}
    old = {f['name']: f for f in original['functions']}
    assert fs[word_write] == old[word_write]
    if copy:
        assert fs[copy] == old[copy]
    initial = ('input', 'output', 'workspace')
    queue = [(entry, initial)]
    seen = set()
    accesses = []
    calls = []
    copies = []
    while queue:
        name, origins = queue.pop(0)
        context = (name, tuple(origins))
        if context in seen:
            continue
        seen.add(context)
        fn = fs[name]
        aliases = {p['name']: frozenset((origin,)) for p, origin in
                   zip(fn['params'], origins, strict=True) if origin}
        blocks = {b['id']: b for b in fn['blocks']}
        changed = True
        while changed:
            changed = False
            for block in fn['blocks']:
                for target, args in edges(block['term']):
                    for param, value in zip(blocks[target]['params'], args, strict=True):
                        if 'buf' not in param['type']:
                            continue
                        incoming = aliases.get(value, frozenset())
                        merged = aliases.get(param['name'], frozenset()) | incoming
                        if merged != aliases.get(param['name'], frozenset()):
                            aliases[param['name']] = merged
                            changed = True
        constants = {o['out'][0]['name']: o['attrs']['value']
                     for b in fn['blocks'] for o in b['ops'] if o['op'] == 'const'}
        for block in fn['blocks']:
            for index, op in enumerate(block['ops']):
                at = {'function': name, 'block': block['id'], 'op_index': index}
                if op['op'].startswith('buffer.store'):
                    origin = sorted(aliases.get(op['args'][0], ()))
                    assert origin, (name, block['id'], op)
                    accesses.append(dict(at, kind='direct-byte-store', origins=origin,
                                         exact_ir=op))
                    assert 'workspace' not in origin, ('unclassified direct workspace store', at)
                if op['op'] != 'call':
                    continue
                target = op['attrs']['function']
                callee = fs[target]
                origins_out = []
                for param, arg in zip(callee['params'], op['args'], strict=True):
                    if 'buf' in param['type']:
                        roots = aliases.get(arg, frozenset())
                        assert len(roots) == 1, ('ambiguous or absent buffer origin', at, arg, roots)
                        origins_out.append(next(iter(roots)))
                    else:
                        origins_out.append(None)
                row = dict(at, callee=target, buffer_origins=origins_out,
                           literal_arguments=[constants.get(a) for a in op['args']], exact_ir=op)
                calls.append(row)
                if target == word_write:
                    offset = constants.get(op['args'][1])
                    assert isinstance(offset, int), ('word offset not literal', row)
                    access = dict(at, kind='unchanged-word-store', origins=[origins_out[0]],
                                  start=offset, end=offset+8, callee=target)
                    accesses.append(access)
                    if origins_out[0] == 'workspace':
                        assert offset+8 <= 232 or offset >= 240
                elif target == copy:
                    values = [constants.get(a) for a in op['args'][1:]]
                    assert values in ([1168, 1024, 144], [1168, 1600, 144]), values
                    source, destination, extent = values
                    assert origins_out[0] == 'workspace'
                    assert destination >= 240 and destination+extent <= 98304
                    copies.append(dict(at, origins=['workspace'], source=source,
                                       destination=destination, extent=extent,
                                       loop='i=0; while i<extent: dst[destination+i]=src[source+i]; i+=1',
                                       exact_function=callee))
                else:
                    queue.append((target, tuple(origins_out)))
    w = [a for a in accesses if a['origins'] == ['workspace']]
    return {'source': dict(path=relative, **pin(raw)), 'entry': entry,
            'effect_contexts': [{'function': name, 'parameter_origins': list(origins)}
                                for name, origins in sorted(seen, key=repr)],
            'complete_call_inventory': calls, 'complete_language_store_inventory': accesses,
            'unchanged_word_store_function': fs[word_write],
            'workspace_word_offsets': sorted({a['start'] for a in w}),
            'workspace_copy_ranges': copies,
            'unclassified_language_workspace_writes': [],
            'language_marker_range_232_240_untouched': True}

parent = inspect('publication_program', 'f10', 'f22')
policy = inspect('publication_policy', 'f0', 'f24', 'f18')
report = {'schema': 'nominal-fixed-effect-workspace-source-audit-v1',
          'marker': {'start': 232, 'end': 240, 'magic': 'HIAPDG01'},
          'parent': parent, 'policy': policy,
          'kernel_workspace_write_ranges': {
              'parent': [{'range': [1024,1168], 'operation': 'two original-style newfstatat observations'}],
              'publisher': [{'range': [a,a+144], 'operation': 'original fstat/newfstatat'}
                            for a in (1024,1168,1312,1456,2048,2200)] + [
                  {'range': [4096,4112], 'operation': 'original 16-byte getrandom'},
                  {'range': [32768,98304], 'operation': 'original bounded pread, at most 65536 bytes'}],
              'adapter_acknowledgement': [{'range': [24,40], 'operation': 'sequence and syscall result'}]},
          'output_writes_are_distinct_mapping': {
              'plan': [0,96], 'parent_root_path': [256,258],
              'parent_component': [4096,8192], 'publisher_destination': [4096,8192],
              'publisher_temp_path': [8192,12288], 'publisher_leaf': [12288,12302]},
          'lifetime': {
              'allocation': 'Each effect_allocate uses new MAP_PRIVATE|MAP_ANONYMOUS mmap, 98304 bytes, initially zero.',
              'initialization': 'State magic at0 and marker at232 are written after each successful fresh allocation.',
              'success_transition': 'First effect state and output are munmapped before second effect_allocate; no retained marker is reused.',
              'refusal_transition': 'Typed90/91 follow existing terminal/cleanup paths then process exit; normal effect_release is not claimed for every refusal.',
              'hash_workspace': 'Separate4096 mapping passed as1184-byte view; released before either effect stage.',
              'selector': 'Parent input is admitted absolute path beginning47; program_entry selects f6, whose original output1048576/state98304/magic predicate selects f10.'},
          'source_review_scope': 'Closed fixed effect call graphs, original ABI pointer encoding and exact authored source only; not a new machine-address experiment or native execution.',
          'kernel_range_basis': 'All original literal syscall plans and their bounded read/count helpers, plus unchanged translation base/extent pairs; EINTR replay preserves the previously authored plan.',
          'machine_alias_proved': False, 'native_executed': False}
(BASE / 'workspace-write-audit.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
print(json.dumps({'parent_workspace_word_offsets':parent['workspace_word_offsets'],
                  'publisher_workspace_word_offsets':policy['workspace_word_offsets'],
                  'parent_contexts':len(parent['effect_contexts']),
                  'publisher_contexts':len(policy['effect_contexts']),
                  'marker_untouched_in_fixed_language_graphs':True}))
