"""Reference evaluation of v4 HIA framing/linking, without native execution."""
from copy import deepcopy
from hashlib import sha256
import json
import struct

from generate_compiler_module_v4 import HERE, PUBLIC_PREFIX, ELF_FLAGS
from generate_compiler_module_v4_transport import INPUT_SCHEMA, LINK_MAGIC, ABI_MAGIC
from closure_fixture import reference_run, closure, packet
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_decode_native import arena_sizes


def load_checked(name):
    return verify_program(json.loads((HERE / (name + '.core.json')).read_text()))


def frontend_reference(module):
    core_checked, workspace, _provenance = closure()
    by_name = {fn['name']: fn for fn in core_checked.as_dict()['functions']}
    item = next(row for row in workspace['modules'] if row['core']['module'] == module)
    public = module == workspace['entry']
    expected, _source, declarations = packet(item, by_name, public=public)
    core = deepcopy(item['core'])
    if public:
        core['exports'] = item['exports']
    wire = json.dumps({'schema': INPUT_SCHEMA, 'imports': declarations,
                       'exports': [{'local': name, 'symbol': name} for name in item['exports']],
                       'core': core}, separators=(',', ':')).encode()
    maximum, depth = 1 << 20, 128
    workspace_size, key_size = arena_sizes(len(wire), maximum, depth)
    region = bytearray(workspace_size)
    struct.pack_into('<QQQ', region, 40, int(public), maximum, depth)
    result, roots = reference_run(load_checked('compiler_module_v4_frontend'),
                                 [wire, bytes(max(1 << 20, key_size)), region])
    result['source_unchanged'] = roots[0] == wire
    if result['status'] == 'returned' and 64 <= result['values'][0] <= 1 << 20:
        actual = roots[1][:result['values'][0]]
        result['packet_sha256'] = sha256(actual).hexdigest()
        result['matches_independent_reference_packet'] = actual == expected
        (HERE / (module + '.hia_frontend.packet')).write_bytes(actual)
    (HERE / (module + '.frontend_reference.json')).write_text(json.dumps(result, indent=2) + '\n')
    return result


def probe_object():
    source = '''hia-asm.v1 hepta.hia.program.v8 compiler_entry_probe
fn probe(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  zero:u64 = const() {"value":0}
  result:u64 = call(zero) {"function":"f98"}
  ret(result)
end
'''
    # The partial caller has one real, unresolved declaration.  Admit it only
    # with the original, real f96/f98 definitions, preserving all call bodies.
    from hepta.hia_agent_assembly import _parse_assembly_document
    partial = _parse_assembly_document(source)
    checked, _workspace, _provenance = closure()
    by_name = {fn['name']: fn for fn in checked.as_dict()['functions']}
    whole = deepcopy(partial)
    whole['functions'] += [deepcopy(by_name[name]) for name in ('f96', 'f98')]
    verify_program(whole)
    module = {'core': partial, 'imports': [{'alias': 'f98', 'module': 'compiler_types', 'symbol': 'f98'}],
              'exports': ['probe']}
    frame, _source, _declarations = packet(module, by_name, public=True)
    result, roots = reference_run(load_checked('compiler_module_v4'),
                                 [frame, bytes(1 << 20), bytes(1 << 20)])
    assert result['status'] == 'returned' and 64 <= result['values'][0] <= 1 << 20, result
    assert roots[0] == frame and struct.unpack_from('<Q', roots[2], 40)[0] == 0
    raw = roots[1][:result['values'][0]]
    (HERE / 'entry_probe.reference.o').write_bytes(raw)
    return raw, result


def link_reference(objects, entry):
    name = PUBLIC_PREFIX + b'02.' + entry.encode()
    wire = bytearray(struct.pack('<4Q', LINK_MAGIC, len(objects), len(name), 2) + name)
    for raw in objects:
        wire.extend(struct.pack('<Q', len(raw)) + raw)
    result, roots = reference_run(load_checked('compiler_module_v4_linker'),
                                 [wire, bytes(8 << 20), bytes(16 << 20)])
    result['source_unchanged'] = roots[0] == wire
    if result['status'] == 'returned' and 4352 <= result['values'][0] <= 8 << 20:
        payload = roots[1][:result['values'][0]]
        words = struct.unpack_from('<32Q', payload, len(payload) - 256)
        assert words[:2] == (ABI_MAGIC, 4) and words[2] + 256 == len(payload)
        assert words[8:12] == (2, 16, 1, 14)
        assert words[12:28] == (6, 7) + (0,) * 14
        assert words[28] == ELF_FLAGS and words[30] == 256
        assert payload[232:234] == b'\x0f\x0b'
        result['payload_sha256'] = sha256(payload).hexdigest()
        result['descriptor'] = list(words)
        (HERE / (entry + '.reference.linked')).write_bytes(payload)
    (HERE / (entry + '.linker_reference.json')).write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('operation', choices=('frontend_types', 'frontend_exports', 'link_probe', 'link_closure'))
    args = parser.parse_args()
    if args.operation.startswith('frontend_'):
        result = frontend_reference('compiler_' + args.operation.split('_', 1)[1])
    elif args.operation == 'link_probe':
        raw, compiler_result = probe_object()
        result = {'probe_compile': compiler_result,
                  'link': link_reference(((HERE / 'compiler_types.reference.o').read_bytes(), raw), 'probe')}
    else:
        objects = tuple((HERE / (module + '.reference.o')).read_bytes()
                        for module in ('compiler_state', 'compiler_types', 'compiler_names', 'compiler_exports'))
        result = link_reference(objects, 'f121')
    print(json.dumps(result, indent=2))
