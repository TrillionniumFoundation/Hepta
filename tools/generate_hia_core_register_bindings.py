"""Bind both original Core register-plan callers to the HIA relay policy.

The complete earlier source-owner text remains recoverable. Only the explicit
new source slot, one call relocation, and full source/object digests change.
All earlier module ordinals, admission branches and five packed payload slots
retain their original definitions.
"""
from __future__ import annotations
import argparse,ast,json,re,struct
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import render_assembly,_parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_selfhost import compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_system_jobctl_request import RequestBuilder

ROOT=Path(__file__).resolve().parents[1]
APP='examples/hia_bootstrap/source_core_application.hepta'
LINK='examples/hia_bootstrap/source_core_edit_link.hepta'
SOURCE='examples/hia_bootstrap/core_cli/register_relay.hepta'
OLD_RELAY='tests/fixtures/hia_core_register_relay_before.inc'
BASE_SHA={
 APP:'7d728eb4d3668347a4ff5a4bba7e3b396d8bf560e441d8c2d2a02a5e48dda84b',
 LINK:'80b12465d59e07ee6b8488675ac4ca6833e9548e54672bc4b1d9844a14562d89',
}
OLD_RELAY_SHA='f74c662fedd9aa30bf44af25b0fd9055e48191656f118423e9888813d746dc3c'
HEADER=b'hia-asm.v1 hepta.hia.program.v9 core_register_relay\n'
APP_DIGEST_VARIABLES=('v483','v493','v503','v513')
LINK_DIGEST_VARIABLES=('v28','v34','v41','v48','v79','v85','v92','v99')
APP_COUNTS=(('f25','v60',9,10),('f26','v60',11,12),
 ('f2','v15',104,112),('f2','v88',9,10),
 ('f2','v51',3760580753126148424,3832638347164076360))
LINK_COUNTS=(('admit','v222',32,33),('admit','v223',35,36),('admit','v948',37,38))


def function(text,name):
    found=list(re.finditer(r'^fn '+re.escape(name)+r'\(.*?^end$',text,re.M|re.S))
    if len(found)!=1:raise ValueError('source-owner function is not unique: '+name)
    return found[0]


def replace_function(text,name,change):
    match=function(text,name)
    return text[:match.start()]+change(match.group())+text[match.end():]


def replace_word(text,name,var,before,after):
    old=var+':u64 = const() {"value":'+str(before)+'}'
    new=var+':u64 = const() {"value":'+str(after)+'}'
    def apply(body):
        if body.count(old)!=1:raise ValueError('complete old scalar preimage differs: '+name+'/'+var)
        return body.replace(old,new)
    return replace_function(text,name,apply)


def signatures(text):
    result={}
    for name,args,ret in re.findall(r'^fn (\w+)\(([^\n]*)\) -> \((\w+)\)',text,re.M):
        result[name]=([piece.split(':')[1] for piece in args.split(',') if piece],[ret][0])
    return result


def wrappers(text,source,module):
    nodes=ast.parse(source).body
    old=signatures(text)
    new={node.name:([arg.annotation.id for arg in node.args.args],node.returns.id) for node in nodes}
    if old.keys()&new.keys():raise ValueError('wrapper would overwrite a retained function')
    sigs={**old,**new};names={name:name for name in sigs}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        builder=RequestBuilder(node,names,sigs,total)
        builder.statements(node.body)
        functions.append({'name':node.name,'params':[builder.param(v) for v in builder.params],
          'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    complete=_parse_assembly_document(text)
    complete['functions'].extend(functions)
    # Admit the complete call graph; no stand-in external declarations are used.
    raw=render_assembly(compact_authoring_cfg(complete))
    return '\n'.join(function(raw,node.name).group() for node in nodes)+'\n'


def header_checks(reader):
    source=''
    for at in range(0,len(HEADER),8):
        piece=HEADER[at:at+8]
        source+=f'    if {reader}(s, start + {at}, {len(piece)}) != {int.from_bytes(piece,"little")}:\n        return 0\n'
    return source+'    return 1\n'


APP_WRAPPER='''def f29(role:u64, index:u64, s:readbuf, start:u64, n:u64) -> u64:
    if role != 12 or index != 9:
        return f29_before_register(role, index, s, start, n)
    if start > length(s) or n > length(s) - start or n < HEADER_BYTES:
        return 0
'''.replace('HEADER_BYTES',str(len(HEADER)))+header_checks('f73')
LINK_WRAPPERS='''def source_header(s:readbuf, start:u64, n:u64, role:u64) -> u64:
    if role != 71:
        return source_header_before_register(s, start, n, role)
    if start > length(s) or n > length(s) - start or n < HEADER_BYTES:
        return 0
'''.replace('HEADER_BYTES',str(len(HEADER)))+header_checks('uint')+'''
def role_part(role:u64, index:u64) -> u64:
    if role == 0 and index == 34:
        return 71
    return role_part_before_register(role, index)

def name_bytes(o:mutbuf, at:u64, role:u64) -> u64:
    if role != 71:
        return name_bytes_before_register(o, at, role)
    if at > length(o) or length(o) - at < LABEL_BYTES:
        return 0
'''.replace('LABEL_BYTES',str(len('build_register_relay')))
for _index,_value in enumerate(b'build_register_relay'):
    LINK_WRAPPERS+=f'    store(o, at + {_index}, {_value})\n'
LINK_WRAPPERS+='    return '+str(len('build_register_relay'))+'\n'


def adapter_words(root):
    from tools.generate_hia_relocatable_templates import assemble
    from tools.build_hia_core_edit import REGISTER_RELAY,expand_register_relay
    old=(root/OLD_RELAY).read_bytes()
    if sha256(old).hexdigest()!=OLD_RELAY_SHA:raise ValueError('complete original relay fixture differs')
    current=(root/REGISTER_RELAY).read_bytes()
    expected={
     'tools/hia_core_edit_emit_object.S':'e7d4ac8c9c420e38617bb1bb4309c99928bf913a980f7bdbd77804863329f3e4',
     'tools/hia_core_edit_build_object.S':'c6830b9d885f0126302dcba90fe333e19d2f864b62a49816cb15ae63370b9d0a'}
    result={}
    for name,pinned in expected.items():
        source=(root/name).read_bytes()
        if sha256(source).hexdigest()!=pinned:raise ValueError('original fixed caller source differs: '+name)
        oldsource=expand_register_relay(source,old)
        newsource=expand_register_relay(source,current)
        if name.endswith('emit_object.S'):
            from tools.build_hia_agent_batch_commit import assemble_adapter
            from tools.build_hia_core_edit import ADAPTER_RECORD,STATIC_RELOCATIONS
            current_calls=STATIC_RELOCATIONS[name]
            old_calls=tuple(row for row in current_calls if row[0]!='register_relay')
            if len(old_calls)!=11 or current_calls!=(*old_calls,('register_relay',9)):
                raise ValueError('original static relocation order changed')
            records=[]
            for source,calls in ((oldsource,old_calls),(newsource,current_calls)):
                with TemporaryDirectory(prefix='hia-register-complete-static-row-') as tmp:
                    stub,symbols,identity=assemble_adapter(Path(tmp),name,source)
                offsets=[symbols[call+'_hole'] for call,_ in calls]
                row=ADAPTER_RECORD.pack(sha256(source).digest(),sha256(stub).digest(),bytes.fromhex(identity),len(stub),len(offsets))
                row+=struct.pack('<'+'Q'*len(offsets),*offsets)+stub
                records.append(sha256(row).digest())
            before,after=records
        else:
            with TemporaryDirectory(prefix='hia-register-source-before-') as tmp:
                oldobj=assemble(Path(tmp),name,oldsource)
            with TemporaryDirectory(prefix='hia-register-source-after-') as tmp:
                newobj=assemble(Path(tmp),name,newsource)
            before=sha256(oldsource).digest()+sha256(oldobj).digest()
            after=sha256(newsource).digest()+sha256(newobj).digest()
        result['app' if name.endswith('emit_object.S') else 'link']=(struct.unpack('<'+'Q'*(len(before)//8),before),struct.unpack('<'+'Q'*(len(after)//8),after))
    return result


def generated_suffix(text,kind):
    selected=('f29',) if kind=='app' else ('source_header','role_part','name_bytes')
    for name in selected:
        old='fn '+name+'(';new='fn '+name+'_before_register('
        if old not in text or new in text:raise ValueError('source owner was partly renamed: '+name)
        text=text.replace(old,new,1)
    body=APP_WRAPPER if kind=='app' else LINK_WRAPPERS
    return text,wrappers(text,body,'core_register_'+kind+'_bindings')


def transform(base,kind,words):
    text=base.decode('ascii')
    renamed,suffix=generated_suffix(text,kind)
    changes=APP_COUNTS if kind=='app' else LINK_COUNTS
    for name,var,old,new in changes:renamed=replace_word(renamed,name,var,old,new)
    before,after=words[kind]
    function_name='f27' if kind=='app' else 'pin_0'
    variables=APP_DIGEST_VARIABLES if kind=='app' else LINK_DIGEST_VARIABLES
    for var,old,new in zip(variables,before,after,strict=True):
        renamed=replace_word(renamed,function_name,var,old,new)
    return (renamed+suffix).encode('ascii')


def inverse(raw,kind,words):
    path=APP if kind=='app' else LINK
    if sha256(raw).hexdigest()==BASE_SHA[path]:return raw
    text=raw.decode('ascii')
    selected=('f29',) if kind=='app' else ('source_header','role_part','name_bytes')
    first=text.rfind('\nfn '+selected[0]+'(')
    if first<0:raise ValueError('complete wrapper suffix missing')
    prefix=text[:first+1]
    for name in selected:
        old='fn '+name+'_before_register(';new='fn '+name+'('
        if prefix.count(old)!=1:raise ValueError('retained complete source function missing: '+name)
        prefix=prefix.replace(old,new,1)
    changes=APP_COUNTS if kind=='app' else LINK_COUNTS
    for name,var,old,new in changes:prefix=replace_word(prefix,name,var,new,old)
    before,after=words[kind]
    fn='f27' if kind=='app' else 'pin_0'
    variables=APP_DIGEST_VARIABLES if kind=='app' else LINK_DIGEST_VARIABLES
    for var,old,new in zip(variables,before,after,strict=True):prefix=replace_word(prefix,fn,var,new,old)
    base=prefix.encode('ascii')
    if sha256(base).hexdigest()!=BASE_SHA[path] or transform(base,kind,words)!=raw:
        raise ValueError('complete old source or new wrapper differs: '+path)
    return base



TABLE='examples/hia_bootstrap/release_stage_sources.tsv'
TABLE_BEFORE='tests/fixtures/hia_core_register_release_sources_before.tsv'
TABLE_BEFORE_SHA='cf2f4102190d7059288d3728cbd09bb06deb60ca891fb5ee78532483566f0a14'
TABLE_AFTER_SHA='719dbbdfee987004e0ce8bb565384a496efd8b0a9f769c276db77d5c7737420a'
TABLE_SOURCE='core_cli/register_relay.hepta'

def table_transform(before):
    if sha256(before).hexdigest()!=TABLE_BEFORE_SHA:
        raise ValueError('complete original release source table differs')
    rows=before.decode('ascii').splitlines(keepends=True)
    addition='compile\t3\tapplications\tregister_relay.hepta\t'+TABLE_SOURCE+'\n'
    anchor='compile\t3\tapplications\tselfhost_controller.hepta\tcore_cli/selfhost_controller.hepta\n'
    if rows.count(anchor)!=1 or addition in rows:
        raise ValueError('original static source row boundary differs')
    rows.insert(rows.index(anchor),addition)
    indices=[i for i,row in enumerate(rows) if row.startswith('compile\t3\tnominal-')]
    if not indices or indices!=list(range(indices[0],indices[-1]+1)):
        raise ValueError('original nominal source batches differ')
    paths=[rows[i].rstrip('\n').split('\t')[4] for i in indices]
    if paths!=sorted(set(paths)) or TABLE_SOURCE in paths:
        raise ValueError('original nominal source set differs')
    original=['compile\t3\tnominal-'+str(i//12)+'\tunit-'+str(i%12)+'.hepta\t'+path+'\n' for i,path in enumerate(paths)]
    if [rows[i] for i in indices]!=original:
        raise ValueError('original nominal source aliases differ')
    paths=sorted([*paths,TABLE_SOURCE])
    replacement=['compile\t3\tnominal-'+str(i//12)+'\tunit-'+str(i%12)+'.hepta\t'+path+'\n' for i,path in enumerate(paths)]
    rows[indices[0]:indices[-1]+1]=replacement
    return ''.join(rows).encode('ascii')

def table_predecessor(raw,root=ROOT):
    before=(Path(root)/TABLE_BEFORE).read_bytes()
    if sha256(before).hexdigest()!=TABLE_BEFORE_SHA:
        raise ValueError('complete release source table fixture differs')
    expected=table_transform(before)
    if sha256(expected).hexdigest()!=TABLE_AFTER_SHA:
        raise ValueError('new release source table endpoint differs')
    if raw not in (before,expected):
        raise ValueError('unrelated or mixed release source table')
    return before

def checked_release_sources(root=ROOT):
    root=Path(root)
    from tools import build_hia_core_edit as core,build_hia_core_static as static
    from tools.hia_native_release_dependencies import read_recipe,read_source_table,release_dependencies
    raw=(root/TABLE).read_bytes()
    table_predecessor(raw,root)
    if sha256(raw).hexdigest()!=TABLE_AFTER_SHA:
        raise ValueError('new register source table was not activated')
    rows=[row.split('\t') for row in raw.decode('ascii').splitlines()]
    static_rows={row[4] for row in rows if row[:3]==['compile','3','applications']}
    nominal_rows={row[4] for row in rows if len(row)==5 and row[:2]==['compile','3'] and row[2].startswith('nominal-')}
    if TABLE_SOURCE not in static_rows or TABLE_SOURCE not in nominal_rows:
        raise ValueError('register relay is absent from a direct source declaration')
    if SOURCE not in static.source_paths('emit_object',core.PROGRAMS['emit_object'][1]):
        raise ValueError('static native register role missing')
    if core.OBJECT_BUILD_IMAGES.get(SOURCE)!='build_register_relay':
        raise ValueError('nominal native register role missing')
    recipe=read_recipe((root/'examples/hia_bootstrap/release_stage_core.hiastd').read_bytes())
    if SOURCE not in recipe['sources']:
        raise ValueError('actual native stage3 does not capture the register policy')
    table=read_source_table(raw)
    required=release_dependencies(root)
    if SOURCE not in table['sources'] or SOURCE not in required['required_sources']:
        raise ValueError('actual native release dependency closure omits the register policy')
    return {'required_sources':len(required['required_sources']),'core_recipe':recipe,
            'table_sha256':table['sha256'],'new_source':SOURCE,'whole_release_qualified':False}

def generated(root=ROOT):
    root=Path(root);words=adapter_words(root);result={}
    for path,kind in ((APP,'app'),(LINK,'link')):
        base=inverse((root/path).read_bytes(),kind,words)
        if sha256(base).hexdigest()!=BASE_SHA[path]:raise ValueError('old complete source differs: '+path)
        result[path]=transform(base,kind,words)
        verify_program(_parse_assembly_document(result[path]))
        if inverse(result[path],kind,words)!=base:raise ValueError('source-owner inverse failed')
    from tools.generate_hia_core_edit_packer import render as render_packer
    result['examples/hia_bootstrap/core_edit/packer.hepta']=render_packer().encode('ascii')
    from tools import generate_hia_core_edit_templates as template
    for group in template.STATIC_ADAPTERS:result[group]=template.render(group).encode('ascii')
    for group in template.NOMINAL_TEMPLATE_GROUPS:result[group]=template.render_nominal(group).encode('ascii')
    from tools.generate_hia_core_packed_assets import render as packed
    path='examples/hia_bootstrap/source_core_packed_assets.hepta'
    if (root/path).read_bytes()!=packed().encode('ascii'):
        raise ValueError('the original five packed slots changed')
    from tools.generate_hia_release_core_recipe import CoreRecipe
    recipe=CoreRecipe().build()
    result['examples/hia_bootstrap/release_stage_core.hiastd']=recipe.binary()
    result[TABLE]=table_transform(table_predecessor((root/TABLE).read_bytes(),root))
    for path,raw in result.items():
        if len(raw)>1048576:raise ValueError('original source byte limit exceeded: '+path)
        if path.endswith('.hepta'):
            s=raw.decode('ascii')
            functions=re.split(r'(?=^fn )',s,flags=re.M)[1:]
            blocks=[len(re.findall(r'^block ',f,re.M)) for f in functions]
            ops=len(re.findall(r'^  [^ ]+.* = ',s,re.M))
            if len(functions)>128 or sum(blocks)>1536 or max(blocks)>256 or ops>8192:
                raise ValueError('original HIA compiler bound exceeded: '+path)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();outputs=generated();rows=[]
    for name,raw in outputs.items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('source-bound register endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw)
        rows.append({'path':name,'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'changed':changed})
    print(json.dumps({'outputs':rows,'old_complete_source_inverse':True,'native_budget_changed':False,
      'whole_cold_qualified':False,'installed_callers_qualified':False},sort_keys=True))


if __name__=='__main__':main()
