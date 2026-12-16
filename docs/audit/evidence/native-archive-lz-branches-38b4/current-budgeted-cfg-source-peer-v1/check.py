"""Read-only independent CFG source and original Core relation peer."""
import ast, hashlib, json, re
from pathlib import Path
ROOT=Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-cfg-001')
OUT=Path(__file__).resolve().parent
inputs={}
def pin(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def stamp(p):
    s=p.stat();return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink]
def read(rel):
    p=ROOT/rel;a=stamp(p);b=p.read_bytes();assert stamp(p)==a
    inputs[rel]={'pin':pin(b),'physical':a};return b
def source(rel):return read('source/'+rel).decode()
def literal(text,name):
    n=[n.value for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    assert len(n)==1;return ast.literal_eval(n[0])
def definition(text,name):
    m=list(re.finditer(r'^def '+re.escape(name)+r'\(',text,re.M));assert len(m)==1
    start=m[0].start();end=text.find('\ndef ',start)
    return text[start:end if end>=0 else len(text)].strip()+'\n'
inventory=json.loads(read('SOURCE_FILES.json'))
assert len(inventory['new_files'])==12 and inventory['changed_old_files']==[]
for row in inventory['new_files']:
    assert pin(read('source/'+row['path']))=={k:row[k] for k in ('bytes','sha256','git_blob')}
o=source('tools/generate_hia_current_budgeted_cfg_object.py')
c=source('hepta/hia_current_budgeted_cfg_contract.py')
n=source('hepta/hia_current_budgeted_cfg_native.py')
assert pin(o.encode())['git_blob']=='fd224f919aa8464767e540bd15723c056a6349d3'
assert pin(c.encode())['git_blob']=='dbe192762f32412b2d729befd2c38218b2a92953'
assert pin(n.encode())['git_blob']=='a41c83c5de2d95fd13fe66b1f70a62b47ae479c3'
author=source('tools/hia_current_budgeted_word_author.py')
source('tools/hia_current_budgeted_cfg_author.py')
current=literal(source('tools/generate_hia_selfhost.py'),'SOURCE')
fixups=literal(source('tools/generate_hia_borrowed_cfg_module_object.py'),'CFG_FIXUPS')
prior=source('tools/generate_hia_borrowed_write_module_object.py')
scalar=literal(source('tools/generate_hia_scalar_module_object.py'),'SOURCE')
source('tools/generate_hia_scalar_helper_module_object.py')
source('tools/hia_scalar_module_support.py')
front=source('tools/generate_hia_current_budgeted_cfg_frontend.py')
link=source('tools/generate_hia_current_budgeted_cfg_linker.py')
assert 'FIX_ALL = retained_cfg.CFG_FIXUPS' in o
assert 'result.update(profile.current_budget_definitions())' in o
assert 'for name in ("function_start", "frame", "copy_argument")' in author
budget={k:definition(current,k) for k in ('function_start','frame','copy_argument')}
assert budget['function_start'].count('(frame(w) + 16) * 512 + 1')==2
assert budget['function_start'].index('(frame(w) + 16) * 512 + 1')<budget['function_start'].index('emit(o, w, 85)')
assert 'mem(o, w, 137, 2, 5, 18446744073709551600)' in budget['function_start']
assert 'mem(o, w, 137, 6, 5, 18446744073709551608)' in budget['function_start']
assert 'mem(o, w, 139, 2, 5, 18446744073709551600)' in o
assert 'copy_argument(o, w, av, i, at)' in definition(scalar,'module_instruction')
assert definition(scalar,'module_instruction').index('copy_argument(o, w, av, i, at)')<definition(scalar,'module_instruction').index('mem(o, w, 141, 7, 5, 0 - frame(w))')
assert 'Only an explicit public root initializes the fixed budget.' in o
edge=definition(literal(o,'FUNCTION'),'cfg_edge')
assert 'if cfg_resource_origin(w, v) != i:' in edge
assert 'if t == 7:\n                return fail(w, 62)' in edge
assert 'b < get(w, 96) or b >= get(w, fb + 16) or bid >= 1536' in edge
node=ast.parse(edge).body[0];region=node.body[-2]
assert isinstance(region,ast.If) and ast.unparse(region.test)=='get(w, 48) > 0'
loops=[x for x in region.body if isinstance(x,ast.While)];assert len(loops)==2
calls=lambda x:[v.func.id for v in ast.walk(x) if isinstance(v,ast.Call) and isinstance(v.func,ast.Name)]
assert 'copy_argument' in calls(loops[0]) and 'store_var' not in calls(loops[0])
assert 'store_var' in calls(loops[1]) and 'copy_argument' not in calls(loops[1])
assert 'if t == 7:' in ast.unparse(loops[1])
assert 'load_var(o, w, 2, a, 1)' in o and 'load_var(o, w, 0, a, 0)' in o
assert 'cfg_resource_count(w, fb) != 2' in o
assert '(index == 1 and code != 7 and code != 1)' in front and '(index > 1 and code != 1)' in front
assert 'get(w, 104) != 18' in link and 'extent != 18' in link
assert 'size != 18' in n and "struct.unpack_from('<i', wrapper, 10)" in n
assert 'codes = (7, 7) + (1,) * (argument_count - 2)' in n
assert "'pointer_ownership_established': False" in n
core=json.loads(read('author-attempt001/complete-original.core.json'))
projection=json.loads(read('author-attempt001/projection.json'))
requests=json.loads(read('author-attempt001/requests.json'))
assert core['schema']=='hepta.hia.program.v9' and len(core['functions'])==127
selected=[core['functions'][i] for i in (25,38,39)]
assert [f['name'] for f in selected]==['f25','f38','f39']
assert sum(len(f['blocks']) for f in selected)==7 and sum(len(b['ops']) for f in selected for b in f['blocks'])==69
bindings=[];actual_calls=[];edges=[]
for module,f,req in zip(projection['modules'],selected,requests['module_requests']):
    assert module['projected_core']['functions']==req['json_input']['core']['functions']==[f]
    sig={'params':[p['type'] for p in f['params']],'param_names':[p['name'] for p in f['params']],'returns':f['returns'],'effects':f['effects']}
    assert requests['actual_signatures'][f['name']]==sig
    nr=sum(p['type']=='mutbuf' for p in f['params']);index={b['id']:i for i,b in enumerate(f['blocks'])}
    for bi,b in enumerate(f['blocks']):
        types={p['name']:p['type'] for p in b['params']};origins={p['name']:i for i,p in enumerate(b['params'][:nr])}
        for oi,op in enumerate(b['ops']):
            if op['op']=='call':
                target=op['attrs']['function'];ti=int(target[1:]);callee=core['functions'][ti]
                assert [types[a] for a in op['args']]==[p['type'] for p in callee['params']]
                assert op['out'][0]['type']==callee['returns'][0]
                bindings.append(dict(block_index=bi,caller_index=int(f['name'][1:]),operation_index=oi,target_index=ti,target_module=(25,38,39).index(ti)))
                actual_calls.append(dict(function=f['name'],block=b['id'],target=target,resource_argument=op['args'][0],resource_origin=origins[op['args'][0]]))
            types.update((p['name'],p['type']) for p in op['out'])
        term=b['term'];arms=[] if term['op']=='ret' else ([term] if term['op']=='jump' else [term['then'],term['else']])
        for arm,e in enumerate(arms):
            dest=f['blocks'][index[e['target']]];assert index[e['target']]>bi
            assert [types[a] for a in e['args']]==[p['type'] for p in dest['params']]
            assert [origins[a] for a in e['args'][:nr]]==list(range(nr))
            edges.append(dict(**{'from':b['id']},arm=arm,to=e['target'],resource_origins=list(range(nr)),arguments=e['args'],target_parameters=dest['params'],parallel_copy_required=True))
    for imp in module['imports']:
        actual=core['functions'][imp['function_index']]
        assert actual['name']==imp['symbol']==imp['alias']
        assert imp['signature']==requests['actual_signatures'][actual['name']]
assert bindings==projection['call_bindings'] and len(actual_calls)==2
assert all(x['resource_origin']==1 for x in actual_calls)
assert len(edges)==6 and edges==requests['finite_cfg_relations']['f25']['edges']
for path,row in inputs.items():
    assert stamp(ROOT/path)==row['physical'] and pin((ROOT/path).read_bytes())==row['pin']
report={'schema':'hepta.current-budgeted-cfg-independent-source-peer.v1','status':'STATIC_ABI_AND_ORIGINAL_CORE_RELATION_PEER_GO',
 'source_commit':'9315ae0627557c22330a0b757353dec43538e4a8','new_source_files_exact':12,
 'complete_original_cfg_fixups':pin(fixups.encode()),'current_budget_functions':{k:pin(v.encode()) for k,v in budget.items()},
 'budget':{'depth_bits':9,'depth_limit':256,'stack_bytes':6<<20,'initial_budget':((6<<20)<<9)|256,'charge':'((frame + 16) << 9) | 1','saved_budget':'rbp-16','saved_result_pointer':'rbp-8','internal_refill':False,'public_wrapper_bytes':18,'rel32_offset':10},
 'edge_relation':{'edges':6,'ordered_symbolic_prefix':True,'complete_staging_before_destination_writes':True,'both_descriptor_words_copied':True,'forward_only':True},
 'actual_original_core':{'complete_functions':127,'selected':[25,38,39],'blocks':7,'operations':69,'full_selected_bodies_exact_in_projection_and_requests':True,'call_bindings':bindings,'second_mutbuf_calls':actual_calls},
 'manual_full_source_review':['Complete object, contract, frontend, linker, native adapter and retained call/emission/fixup sources were read.','Every byte store retains original descriptor bounds and source store order; earlier effects can survive later traps.','Distinct profile flags, magic, namespace, descriptor and typed imports separate this interface from old two-pointer native objects.'],
 'limitations':['Source and data inspection only; no emitted-code equivalence or target execution claim.','Symbolic resource origin order does not establish physical disjointness or storage ownership.','Only the exact forward-CFG f25/f38/f39 profile; no general loops or recursive modules.','No previous native qualification transferred.'],
 'project_imports':0,'project_author_calls':0,'native_product_calls':0,'all_input_physical_and_byte_pins_unchanged':True,'inputs':inputs}
(OUT/'READBACK.json').write_bytes((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps({'status':report['status'],'inputs':len(inputs),'readback':pin((OUT/'READBACK.json').read_bytes()),'checker':pin(Path(__file__).read_bytes())}))
