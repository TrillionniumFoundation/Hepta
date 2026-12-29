"""Build a checked Core model by sharing only identical private functions."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE))
from functions.audit_packets import asm,verify_program,count_nodes,need,digest,refusal

MODULES = [('f0','nominal_json'),('c0','composite_constructor_owner'),
           ('r0','composite_constructor_render'),('t0','composite_types'),
           ('a0','composite_function_admit'),('b0','composite_outer_owner'),
           ('x0','composite_outer_render'),('y0','composite_function_render')]
SITES = [[22031],[3149,49604,58977],[4022,50890],[58781],
         [98594,111330],[98790,106885],[107891],[113111]]
IMAGE = '74b38e9b711d4a03ea50d5e1d054d22ba69f16dec2b4f38a89452b76b0d0cf9e'
MODEL = 'd5385c49df82fe981f0f49b3c10abc9dbf646bb0d1d97931c39bb8679d8af290'


def calls(function):
    for block in function['blocks']:
        for op in block['ops']:
            if op['op']=='call':
                yield op['attrs']


def normalized(function,aliases):
    result = deepcopy(function)
    result['name'] = '_'
    for call in calls(result):
        call['function'] = aliases.get(call['function'],call['function'])
    return result


def share(data):
    original = data['functions']
    names = {f['name'] for f in original}
    need(len(original)==len(names) and all(c['function'] in names for f in original for c in calls(f)),
         'duplicate or unresolved')
    aliases = {}
    while True:
        seen = {}
        before = len(aliases)
        for fn in original:
            name = fn['name']
            if name in aliases:
                continue
            body = json.dumps(normalized(fn,aliases),sort_keys=True,separators=(',',':'))
            if body in seen:
                aliases[name] = seen[body]
            else:
                seen[body] = name
        if len(aliases)==before:
            break
    for name in aliases:
        while aliases[name] in aliases:
            aliases[name] = aliases[aliases[name]]
    retained = {}
    for fn in original:
        name = fn['name']
        if name not in aliases:
            retained[name] = dict(normalized(fn,aliases),name=name)
    need(original[0]['name'] in retained and all(k in retained for k,_ in MODULES),'entry identity')
    for fn in original:
        local = fn['name']
        dest = aliases.get(local,local)
        need(dict(normalized(fn,aliases),name=dest)==retained[dest],'nonidentical function')
    return dict(data,functions=list(retained.values())),aliases


def full(direct,build):
    out = build/'borrowed.out'
    source = (out/'main').read_bytes()
    imports = (HERE/'imports.hia.inc').read_bytes()
    prefix = (out/'prefix').read_bytes()
    image = (build/'flow').read_bytes()
    need(source.endswith(imports) and digest(source)=='5a313b2d42354b0a1ca75864d957429f666577f9cf1838e30fa023175414263e'
         and digest(image)==IMAGE and image.startswith(prefix),'driver binding')
    need(image[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<QQ',image,96)==(len(image),len(image)),
         'ELF length')
    core = asm._parse_assembly_document(source[:-len(imports)])
    local = core['functions'].copy()
    cursor = len(prefix)
    records,declared = [],[]
    wrapper = (direct/'nominal_json.hepta.flat').read_bytes()[:78]
    for (key,module),sites in zip(MODULES,SITES,strict=True):
        src = (direct/(module+'.hepta')).read_bytes()
        flat = (direct/(module+'.hepta.flat')).read_bytes()
        body = (out/key).read_bytes()
        need(flat==wrapper+body and image[cursor:cursor+len(body)]==body,'exact linked body')
        need(sum(c['function']==key for fn in local for c in calls(fn))==len(sites),'source calls')
        for at in sites:
            need(prefix[at]==232 and at+5+struct.unpack_from('<i',prefix,at+1)[0]==cursor,'relative call')
        verified = asm.assemble_program(src)
        functions = verified.as_dict()['functions']
        entry = functions[0]
        need([p['type'] for p in entry['params']]==['readbuf','mutbuf','mutbuf'] and
             entry['returns']==['u32'] and entry['effects']==['read','write','trap'],'entry contract')
        declared.append(f'fn {key}(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) {len(body)}\n')
        names = {f['name']:(key if j==0 else 'module'+key+'_'+f['name']) for j,f in enumerate(functions)}
        for fn in functions:
            fn['name'] = names[fn['name']]
            for op in calls(fn):
                op['function'] = names[op['function']]
        core['functions'].extend(functions)
        records.append(dict(alias=key,module=module,source_sha256=digest(src),flat_sha256=digest(flat),
                            calls=sites,offset=cursor,bytes=len(body),core_sha256=verified.sha256))
        cursor += len(body)
    need(cursor==len(image) and imports==''.join(declared).encode(),'link extent or declarations')
    need(refusal(verify_program,core)=='E_HIA_LIMIT','retain original node limit')
    compact,aliases = share(core)
    checked = verify_program(compact)
    need(checked.sha256==MODEL,'changed shared Core')
    return checked,dict(image_sha256=IMAGE,image_bytes=len(image),main_sha256=digest(source),
                        prefix_bytes=len(prefix),controller_functions=len(local),components=records,
                        full_functions=len(core['functions']),full_nodes=count_nodes(core),
                        original_refusal='E_HIA_LIMIT',aliases=len(aliases),
                        alias_sha256=digest(json.dumps(aliases,sort_keys=True).encode()),
                        shared_functions=len(compact['functions']),shared_nodes=count_nodes(compact),
                        shared_core_sha256=checked.sha256)
