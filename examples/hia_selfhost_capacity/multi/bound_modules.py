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
                 ('k0','composite_function_terms'),('z0','task_helpers')]
SITES = [[22031], [3149, 49923, 59441], [4022, 51209], [59245], [99058, 108596], [99254, 143392, 154312, 195610, 202373], [144801], [110377, 132181, 152140], [123619, 125247], [124161, 174056], [124315], [199917]]
IMAGE = 'f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8'
UNPACK = '0dc195597a4b6a1cf289cc0de13526f9210d55249938a9362b7ba71fe62bedea'
SOURCE = 'a2b6043dbb3f30d0f7f656cd1023afae8bde94fede5d994b08fa942a6067f4a7'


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
