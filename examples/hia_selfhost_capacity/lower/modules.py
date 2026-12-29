"""Check each original module and all controller bodies against their actual interfaces."""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE/'advance'),str(BASE)]
from whole import MODULES as FIRST,asm,calls,share,verify_program,count_nodes,digest,need,refusal
from hepta import hia_program as core

MODULES = FIRST+[('g0','composite_function_records'),('j0','composite_function_advanced'),
                 ('k0','composite_function_terms')]
SITES = [[22031],[3149,49604,58977],[4022,50890],[58781],[98594,111965],
         [98790,106885,146060,148255],[107891,149215],[113746,136961,143934],
         [126988,128616],[127530],[127684]]
IMAGE = 'ecb21bfb0c30faf783a2461358b7bbefe3026b68529eac49fee9633ad18d6083'
UNPACK = 'ea4500fe948bbaae03d1e4238fd3290d6f61df43e31609795d991e9ad328a1e0'
SOURCE = 'dd8189aeb97ff10743b34828bf3ba4cd23d49da3c30bfd42fadce4f4d4e1a03b'


def model(direct,build):
    out = build/'borrowed.out'
    text = (out/'driver').read_bytes()
    decl = (HERE/'imports.hia.inc').read_bytes()
    prefix = (out/'prefix').read_bytes()
    image = (build/'flow').read_bytes()
    need(text.endswith(decl) and digest(text)==SOURCE and digest(image)==IMAGE and
         image.startswith(prefix) and struct.unpack_from('<QQ',image,96)==(len(image),len(image)),
         'link input')
    source = asm._parse_assembly_document(text[:-len(decl)])
    need(refusal(verify_program,source)=='E_HIA_CALL','standalone unresolved imports')
    # This is a local body check only. No aggregate receipt or VerifiedProgram is made.
    document,raw = core._decode(source)
    local,blocks = core._primitive_structure(document)
    interfaces = core._function_interfaces(local)
    combined = dict(source,functions=source['functions'].copy())
    cursor,records,actual = len(prefix),[],[]
    wrapper = (direct/'nominal_json.hepta.flat').read_bytes()[:78]
    for (key,name),sites in zip(MODULES,SITES,strict=True):
        src = (direct/(name+'.hepta')).read_bytes()
        flat = (direct/(name+'.hepta.flat')).read_bytes()
        body = (out/key).read_bytes()
        need(flat==wrapper+body and image[cursor:cursor+len(body)]==body,'bound body')
        need(sum(c['function']==key for fn in local.values() for c in calls(fn))==len(sites),'caller count')
        for at in sites:
            need(prefix[at]==232 and at+5+struct.unpack_from('<i',prefix,at+1)[0]==cursor,'displacement')
        verified = asm.assemble_program(src)
        fns = verified.as_dict()['functions']
        entry = fns[0]
        need([p['type'] for p in entry['params']]==['readbuf','mutbuf','mutbuf'] and
             entry['returns']==['u32'] and entry['effects']==['read','write','trap'] and
             key not in interfaces,'ABI')
        interfaces.update(core._function_interfaces({key:entry}))
        actual.append(f'fn {key}(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) {len(body)}\n')
        rename = {fn['name']:(key if i==0 else 'module'+key+'_'+fn['name']) for i,fn in enumerate(fns)}
        for fn in fns:
            fn['name'] = rename[fn['name']]
            for op in calls(fn):
                op['function'] = rename[op['function']]
        combined['functions'].extend(fns)
        records.append(dict(alias=key,module=name,source_sha256=digest(src),flat_sha256=digest(flat),
                            calls=sites,offset=cursor,bytes=len(body),core_sha256=verified.sha256))
        cursor += len(body)
    need(cursor==len(image) and decl==''.join(actual).encode(),'declaration and extent')
    for key,body in local.items():
        core._verify_function(document['schema'],body,blocks[key],interfaces)
    need(refusal(verify_program,combined)=='E_HIA_LIMIT','aggregate gate')
    compact,aliases = share(combined)
    need(refusal(verify_program,compact)=='E_HIA_LIMIT','compact gate')
    return document,dict(components=records,image_sha256=IMAGE,image_bytes=len(image),
                         prefix_bytes=len(prefix),controller_functions=len(local),
                         local_nodes=count_nodes(source),local_document_sha256=digest(raw),
                         full_functions=len(combined['functions']),full_nodes=count_nodes(combined),
                         shared_functions=len(compact['functions']),shared_nodes=count_nodes(compact),
                         aggregate_refusal='E_HIA_LIMIT',shared_refusal='E_HIA_LIMIT',
                         aggregate_admitted=False,standalone_refusal='E_HIA_CALL')
