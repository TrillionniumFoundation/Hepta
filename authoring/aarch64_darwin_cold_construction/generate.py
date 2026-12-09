"""Author a HIA-owned six-stage Darwin construction from the qualified leaf owner.

This is development serialization. The emitted HIA policy owns the runtime
graph, file hashes, complete generation comparisons, deadlines and child waits.
The original Linux sixty-phase cold contract is unchanged and remains separate.
"""
from pathlib import Path
import argparse
import ast
import copy
import hashlib
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from authoring.aarch64_darwin_executable.generate import document

COLD_BASE = 24576
ACTIVE_BASE = 33024
PREDECESSOR = {'bytes':185815,'sha256':'b00b22eecf791d2c3d45926bb6cec4e9c5a6215307216af56ffc390a85939109'}
SOURCE_PIN = {'bytes':476671,'sha256':'8f90cb35bcf26c8fe11350ea10d81e3eeaaac6c9ff1449264cbfdc85386ed1d2'}
FLAT_PIN = {'bytes':975332,'sha256':'9b2efd51c4d7806110d228550d9e63837108f836efe822b86ba7531caf841339'}
COMPILER_PIN = {'bytes':1007372,'sha256':'4c02977a5778e25c2c51d0aee2896de28c16ff9c6cee38b7b6ff1d0f10afb11d'}
PACKER_PIN = {'bytes':115724,'sha256':'b7cdb233bade7eff12ebc30c010fc3e4cb6f332300edf8025b3c5d69d0b7f2c5'}


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def retained_policy(definition):
    source = definition['native_policy'][0]['authored_source']
    original = ast.parse(source)
    derived = copy.deepcopy(original)
    changes, undo = [], []

    def at(tree, path):
        node = tree
        for part in path:
            node = node[part] if isinstance(part,int) else getattr(node,part)
        return node

    def assign(tree, path, value):
        parent = at(tree,path[:-1])
        if isinstance(path[-1],int):
            parent[path[-1]] = value
        else:
            setattr(parent,path[-1],value)

    def replace(path, value, reason):
        old = copy.deepcopy(at(derived,path))
        new = copy.deepcopy(value)
        changes.append({'path':path,'reason':reason,'before':ast.dump(old,include_attributes=False),
                        'after':ast.dump(new,include_attributes=False)})
        undo.append((list(path),old,new))
        assign(derived,path,value)

    def paths(node,path):
        yield path,node
        for field,value in ast.iter_fields(node):
            if isinstance(value,ast.AST):
                yield from paths(value,path+[field])
            elif isinstance(value,list):
                for i,item in enumerate(value):
                    if isinstance(item,ast.AST):
                        yield from paths(item,path+[field,i])

    for i,function in enumerate(derived.body):
        assert isinstance(function,ast.FunctionDef)
        if function.name in ('admit','allowed_target'):
            args = copy.deepcopy(function.args)
            args.args.append(ast.arg(arg='w',annotation=ast.Name(id='mutbuf',ctx=ast.Load())))
            replace(['body',i,'args'],args,'Read the internally constructed active leaf header from bounded state.')
    retained_sha_names = {f.name for f in ast.parse(definition['sha_relation']['derived_complete_source']).body}
    for i,function in enumerate(derived.body):
        if function.name in retained_sha_names or function.name == 'uint':
            continue
        for path,node in list(paths(function,['body',i])):
            if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Name):
                continue
            name = node.func.id
            if name in ('admit','allowed_target'):
                new = copy.deepcopy(node)
                new.args.append(ast.Name(id='w',ctx=ast.Load()))
                replace(path,new,'Pass the state containing the complete internal leaf header.')
            elif name in ('uint','byte','length') and node.args and isinstance(node.args[0],ast.Name) and node.args[0].id == 's':
                if name == 'length':
                    replace(path,ast.Constant(value=192),'The internal leaf header has exactly the original 192-byte extent.')
                else:
                    function_name = 'get' if name == 'uint' else 'byte'
                    address = ast.BinOp(left=ast.Constant(value=ACTIVE_BASE),op=ast.Add(),right=copy.deepcopy(node.args[1]))
                    new = ast.Call(func=ast.Name(id=function_name,ctx=ast.Load()),
                                   args=[ast.Name(id='w',ctx=ast.Load()),address],keywords=[])
                    replace(path,new,'Relocate the complete original leaf header read to its disjoint bounded state region.')

    def rewrite(name, edits):
        i = next(i for i,n in enumerate(derived.body) if n.name == name)
        before = ast.unparse(derived.body[i])+'\n'
        after = before
        for old,new in edits:
            assert after.count(old) == 1,(name,old)
            after = after.replace(old,new,1)
        restored = after
        for old,new in reversed(edits):
            assert restored.count(new) == 1
            restored = restored.replace(new,old,1)
        assert restored == before
        replace(['body',i],ast.parse(after).body[0],'Explicit construction integration in the complete retained '+name+' function; full textual inverse exact.')

    rewrite('advance',[(
        '    r = get(w, 8)\n',
        '    r = get(w, 8)\n    if get(w, 24616) == 0 or p >= 1000:\n        return cold(s, o, w, p, r)\n')])
    rewrite('admission',[
        ('        put(w, 128, r + get(w, 176))\n',
         '        deadline = r + get(w, 176)\n        if deadline > get(w, 24584):\n            deadline = get(w, 24584)\n        if deadline <= r:\n            return finish(o, w, 65)\n        put(w, 128, deadline)\n'),
        ('        put(w, 576, 16386)\n',
         '        if get(w, 24592) > 1:\n            put(w, 272, get(w, 24608))\n            put(w, 584, get(w, 24600))\n            return call(o, w, 13, 39, 0, 0, 0, 0, 0, 0, 0)\n        put(w, 576, 16386)\n'),
        ('        return call(o, w, 11, 362, 0, 0, 0, 0, 0, 0, 0)\n',
         '        put(w, 24600, getn(w, 584, 4))\n        return call(o, w, 11, 362, 0, 0, 0, 0, 0, 0, 0)\n'),
        ('        put(w, 272, r)\n','        put(w, 272, r)\n        put(w, 24608, r)\n')])
    rewrite('validate_stat',[(
        '        if get(w, 2144) != expected:\n',
        '        if index == 4:\n            expected = (get(w, 24592) - 1) * 576\n        if get(w, 2144) != expected:\n')])
    rewrite('copying',[(
        '        if mode == 2:\n            return clock(o, w, 300)\n',
        '        if mode == 2:\n            return cold_compare(s, o, w)\n')])
    rewrite('publishing',[(
        '        if get(w, 360) == 0:\n            return finish(o, w, 0)\n',
        '        if get(w, 360) == 0:\n            return cold_done(s, o, w)\n')])
    for name in retained_sha_names:
        old = next(f for f in original.body if f.name == name)
        new = next(f for f in derived.body if f.name == name)
        assert ast.dump(old,include_attributes=False) == ast.dump(new,include_attributes=False)
    ast.fix_missing_locations(derived)
    restored = copy.deepcopy(derived)
    for path,before,after in reversed(undo):
        assert ast.dump(at(restored,path),include_attributes=False) == ast.dump(after,include_attributes=False)
        assign(restored,path,before)
    assert ast.dump(restored,include_attributes=False) == ast.dump(original,include_attributes=False)
    text = ast.unparse(derived)+'\n'
    return text,{'original_complete_source':source,'derived_complete_source':text,
                 'complete_ast_changes':changes,'complete_original_ast_inverse_exact':True,
                 'original_hash_rounds_syscalls_waits_identity_checks_retained':True,
                 'active_header_state_offset':ACTIVE_BASE,'construction_state_offset':COLD_BASE}


def helpers():
    text = '\ndef cold_source_contract(s:readbuf) -> u64:\n'
    for offset,value in ((128,COMPILER_PIN),(160,SOURCE_PIN),(192,PACKER_PIN)):
        words = struct.unpack('<4Q',bytes.fromhex(value['sha256']))
        condition = ' or '.join('uint(s, %d) != %d'%(offset+i*8,v) for i,v in enumerate(words))
        text += '    if '+condition+':\n        return 0\n'
    text += '    return 1\n\ndef cold_expected_output(s:readbuf, w:mutbuf) -> u64:\n'
    text += '    if get(w, 24592) & 1 != 0:\n'
    condition = ' or '.join(['get(w, 248) != '+str(FLAT_PIN['bytes'])]+[
        'get(w, %d) != %d'%(9064+i*8,v) for i,v in enumerate(struct.unpack('<4Q',bytes.fromhex(FLAT_PIN['sha256'])))])
    text += '        if '+condition+':\n            return 0\n'
    text += '    else:\n        if get(w, 248) != uint(s, 80):\n            return 0\n        i = 0\n        while i < 32:\n            if byte(w, 9064 + i) != byte(s, 128 + i):\n                return 0\n            i = i + 1\n    return 1\n'
    names = ['cold-flat-1','cold-exe-1','cold-flat-2','cold-exe-2','cold-flat-3','cold-exe-3',
             'cold-wire-1','cold-wire-2','cold-wire-3']
    text += '\ndef cold_names(w:mutbuf) -> u64:\n'
    for index,name in enumerate(names):
        for offset,value in enumerate(name.encode()+b'\0'):
            text += '    store(w, %d, %d)\n'%(65568+index*32+offset,value)
    return text+'    return 0\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    args.output.mkdir()
    predecessor_path = ROOT/'authoring/aarch64_darwin_leaf_owner/definition.json'
    predecessor = predecessor_path.read_bytes()
    assert pin(predecessor) == PREDECESSOR
    definition = json.loads(predecessor)
    retained,relation = retained_policy(definition)
    original_template = Path(__file__).with_name('construction.author.py').read_bytes()
    extra = original_template.decode()
    values = {'COLD_BASE':COLD_BASE,'ACTIVE_BASE':ACTIVE_BASE,
              'MAGIC_COLD_REQUEST':int.from_bytes(b'HIDCBU01','little'),
              'MAGIC_COLD_RECEIPT':int.from_bytes(b'HIDCBR01','little'),
              'MAGIC_LEAF_REQUEST':int.from_bytes(b'HIDCOW01','little'),
              'MAGIC_MACH_PACKET':int.from_bytes(b'HMACH1M1','little')}
    for name,value in values.items():
        assert re.search(r'\b'+name+r'\b',extra)
        extra = re.sub(r'\b'+name+r'\b',str(value),extra)
    source = retained+'\n'+extra+'\n'+helpers()
    parsed = ast.parse(source)
    assert len({n.name for n in parsed.body}) == len(parsed.body)
    value = document(source)
    value['module'] = 'darwin_cold_construction_owner'
    assembly = render_assembly(value).encode()
    counts = {'functions':len(value['functions']),
              'blocks':sum(len(f['blocks']) for f in value['functions']),
              'operations':sum(len(b['ops']) for f in value['functions'] for b in f['blocks'])}
    assert counts['functions'] <= 128 and counts['blocks'] <= 1536 and counts['operations'] <= 8192
    assert len(assembly) <= 1048576
    output = ROOT/'examples/hia_bootstrap/darwin_cold_construction_owner.hepta'
    with output.open('xb') as stream:
        stream.write(assembly)
    report = {'schema':'hepta.hia.darwin-six-stage-construction-source.v1',
              'predecessor_definition':PREDECESSOR,'retained_leaf_source_relation':relation,
              'new_construction_template':pin(original_template),'authored_complete_source':source,
              'native_source':pin(assembly),'counts':counts,
              'mechanical_adapter':definition['mechanical_adapter'],
              'retained_native_prefix_packer':definition['native_policy'][1]['source'],
              'bound_seed_compiler':COMPILER_PIN,'bound_compiler_source':SOURCE_PIN,
              'bound_profile3_packer':PACKER_PIN,'expected_fixedpoint_flat':FLAT_PIN,
              'compiler_source_output_workspace_bytes':1048576,'owner_state_bytes':4194304,
              'stage_work_seconds':[20,15,20,15,20,15],'whole_work_seconds':180,'cleanup_seconds':3,
              'stages':6,'complete_byte_generation_comparisons':4,
              'native_construction_qualified':False,'full_darwin_cold_qualified':False,
              'installation_qualified':False,'whole_native_delivery_qualified':False,
              'arbitrary_descendant_adoption_claimed':False,
              'current_compiler_is_explicit_seed':True,'target_independent_preseed_claimed':False}
    raw = canonical(report)
    with Path(__file__).with_name('definition.json').open('xb') as stream:
        stream.write(raw)
    (args.output/'REPORT.json').write_bytes(raw)
    (args.output/'authored-complete-policy.author.py').write_text(source)
    assert predecessor_path.read_bytes() == predecessor
    assert Path(__file__).with_name('construction.author.py').read_bytes() == original_template
    print(json.dumps({'status':'PASS','counts':counts,'native_source':pin(assembly),
                      'native_construction_qualified':False},sort_keys=True),flush=True)


if __name__ == '__main__':
    main()
