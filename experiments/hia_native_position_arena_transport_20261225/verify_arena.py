"""Actual native arena differential; missing historical raw fixtures never reconstructed."""
from pathlib import Path
import json,hashlib,ctypes,struct,ast,copy,sys,os
from unittest.mock import patch
import arena_transport as arena_module
from arena_transport import NativeArenaTransport,relocated_validated_value,HEADER,INVALID
from hepta import hia_json_source_positions_native as original
from hepta.hia_json_decode_native import materialize
from hepta.hia_core_json_source_map import core_json_locations
from hepta.hia_json_source_positions import ReferenceJsonPositions
from hepta.hia_program import SCHEMA as ORIGINAL_SCHEMA
d=Path(os.environ['HIA_ARENA_PROOF_ROOT']);b=d/'build'
restored=Path('/workspace/scratch/686d2b155c4e/hia-pointer-recovered-2035')
source_ref=restored/'original-source-reference';experiment=restored/'public-experiment/experiments/hia_native_json_pointer_span_20261225'
artifacts=restored/'exact-native-artifacts';sha=lambda raw:hashlib.sha256(raw).hexdigest()
def req(x,label):
    if not x:raise AssertionError(label)
m=json.loads((b/'manifest.json').read_bytes());source=(b/'json-position-arena.hepta').read_bytes();image=(b/m['image_path']).read_bytes()
req(sha(source)==m['source_sha256'] and sha(image)==m['image_sha256'],'exact native source/image')
transport=NativeArenaTransport(image,m['image_sha256']);transport.admitted_source_sha256=m['source_sha256']
prior=Path(os.environ['HIA_ARENA_DECODER_MANIFEST']);pm=json.loads(prior.read_bytes())
req(sha(original.SOURCE.read_bytes())==pm['source_sha256']=='3872a7815fc1912fc83e2821265bdc9ad0a97515a636ad71ab293ed690394dd8','exact original position source')
req(sha((prior.parent/pm['image_path']).read_bytes())==pm['image_sha256']=='7285683404c900577f41640a1e98be9e76647c8fd1caefe1be6f23e9e140564c','exact known original native position image')
if pm['schema']==original.SCHEMA and sha(prior.read_bytes())=='2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8':
    decoder=original.installed_source_positions(str(prior))
elif pm['schema']=='hepta.hia.core-json-decode-positions-native.v1' and pm['compiler_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96':
    # Actual matching-current original builder has a distinct schema; retain it
    # and use the original standalone depth64 factory directly as its tests do.
    decoder=original.NativeJsonSourcePositions((prior.parent/pm['image_path']).read_bytes(),pm['image_sha256'])
    decoder.admitted_source_sha256=pm['source_sha256'];decoder.admitted_manifest_sha256=sha(prior.read_bytes())
else:raise ValueError('unsupported decoder artifact provenance')
historical_path=Path(os.environ['HIA_ARENA_HISTORICAL_DECODER_MANIFEST'])
historical_record=json.loads(historical_path.read_bytes())
req(sha(historical_path.read_bytes())=='2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8','exact recovered historical manifest')
req((historical_path.parent/historical_record['image_path']).read_bytes()==(prior.parent/pm['image_path']).read_bytes(),'fresh original rebuild equals recovered exact historical native image')
historical_decoder=original.installed_source_positions(str(historical_path))
req(sha((experiment/'position_transport.py').read_bytes())=='0ea61e79cdfeb22c7daaf8584a4b7b50e9bbc6ba5f9e36356ab68525463d33a1','recovered prior pointer adapter exact')
sys.path.insert(0,str(experiment))
from position_transport import NativePositionSelection,ExplicitNativePositionedJson
pmanifest=artifacts/'manifest.json';pp=json.loads(pmanifest.read_bytes())
req(sha(pmanifest.read_bytes())=='b9f3fe281ffa384c91131f12a3a21546624875611bfe467c8ea8ef5ce30df9b6','recovered exact pointer manifest')
pi=(artifacts/pp['image_path']).read_bytes();req(sha(pi)==pp['image_sha256'],'recovered exact pointer image')
selector=NativePositionSelection(pi,pp['image_sha256']);selector.admitted_source_sha256=pp['source_sha256']
prior_report=artifacts/'test-report.json';req(sha(prior_report.read_bytes())=='ecbf1e558d7da64cac96d2d8575f0f45b9baaefa709ee99abcaea3804c052d64','exact published prior arena identities')
prior_arenas={r['name']:r for r in json.loads(prior_report.read_bytes())['arenas']}
def rx(native,pin):
    a=native._image_address;n=native._image_size
    req(sha(ctypes.string_at(a,n))==pin,'exact live image bytes')
    rows=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        x,y=row.split()[0].split('-')
        if int(x,16)<=a and a+n<=int(y,16):rows.append(row.split()[1])
    req(len(rows)==1 and rows[0].startswith('r-x'),'actual RX')
counts={'relocate':0,'validate':0,'pointer':0,'coordinate':0,'original_materialize':0,'original_arenas':0,'recovered_historical_arenas':0}
status=[];entry=transport._entry
def observed_entry(s,n,o,cap,w,scratch):
    role=ctypes.string_at(s,min(n,8));key='relocate' if role==struct.pack('<Q',1) else 'validate'
    counts[key]+=1;rx(transport,m['image_sha256']);code=entry(s,n,o,cap,w,scratch);rx(transport,m['image_sha256']);status.append((key,code));return code
transport._entry=observed_entry
pointer_entry=selector._entry
def observed_pointer(s,n,o,cap,w,scratch):
    role=ctypes.string_at(s,min(n,8));counts['pointer' if role==struct.pack('<Q',1) else 'coordinate']+=1
    rx(selector,pp['image_sha256']);code=pointer_entry(s,n,o,cap,w,scratch);rx(selector,pp['image_sha256']);return code
selector._entry=observed_pointer
fixture_namespace={'SCHEMA':ORIGINAL_SCHEMA,'deepcopy':copy.deepcopy,'json':json}
fixture_hashes={'test_hia_program.py':'37d8e9ae8d5cd72bfee40cda1666e1979b52acada799306256271744b76f5339',
                'test_hia_rejection_diagnostics.py':'921bd27c1ae5ebaba8e679a6ccbb7ed392f32a351b507912a958efbbb9015f63'}
for name,functions in (('test_hia_program.py',{'p','i','c','b','f','m','ret'}),('test_hia_rejection_diagnostics.py',{'core_refusal_documents'})):
    raw=(source_ref/'tests'/name).read_bytes();req(sha(raw)==fixture_hashes[name],'exact original fixture helper')
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in functions]
    req({n.name for n in nodes}==functions,'fixture helper exact function set')
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source_ref/'tests'/name),'exec'),fixture_namespace)
# Only recovered user-authorized original raw CLI files are accepted. If absent,
# explicitly omit the two historical raw rows, never synthesize their bytes.
missing=[]
fixtures=[]
folder=os.environ.get('HIA_ARENA_PRIOR_CLI_FIXTURES')
for name,file in (('prior-valid','valid.hia'),('prior-bad','bad.hia')):
    path=Path(folder)/file if folder else None
    if path is None or not path.is_file():missing.append(name);continue
    raw=path.read_bytes();req(sha(raw)==prior_arenas[name]['wire_sha256'],'exact restored original raw CLI wire')
    fixtures.append((name,raw))
# Re-execute deterministic synthetic test author definitions from the exact
# published prior proof, not a reconstruction of missing experimental data.
fixture_source=(experiment/'verify_positions.py').read_bytes()
req(hashlib.sha1(f'blob {len(fixture_source)}\0'.encode()+fixture_source).hexdigest()=='92a3b2d53058bef8fe72591412f21be17f6d4374','exact prior fixture author object')
tree=ast.parse(fixture_source);body=tree.body
start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='fixtures' for t in n.targets))
stop=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='special_ref' for t in n.targets))
block=body[start:stop];first=block[0]
req(isinstance(first.value,ast.List) and len(first.value.elts)==4,'exact original fixture author list')
fixture_namespace['fixtures']=fixtures
addition=ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id='fixtures',ctx=ast.Load()),attr='extend',ctx=ast.Load()),args=[ast.List(elts=first.value.elts[2:],ctx=ast.Load())],keywords=[]))
exec(compile(ast.fix_missing_locations(ast.Module(body=[addition]+block[1:],type_ignores=[])),str(experiment/'verify_positions.py'),'exec'),fixture_namespace)
fixtures=fixture_namespace['fixtures']
def all_paths(v,p=''):
    yield p
    if type(v) is dict:
        for k,item in v.items():yield from all_paths(item,p+'/'+k.replace('~','~0').replace('/','~1'))
    elif type(v) is list:
        for i,item in enumerate(v):yield from all_paths(item,p+'/'+str(i))
def forbid(*a,**kw):raise AssertionError('hosted original position processing entered selected path')
def original_outcome(arena,wire):
    state={'stage':'relocation','legacy':None,'value':None,'message':None}
    def observed(legacy,raw,**kwargs):
        state['stage']='legacy-materialize';state['legacy']=legacy;counts['original_materialize']+=1
        result=materialize(legacy,raw,**kwargs);state['stage']='position';return result
    with patch.object(original,'materialize',side_effect=observed):
        try:pos=original.PositionedJson(arena,wire)
        except ValueError as exc:
            state['message']=str(exc)
            if state['stage']=='position' and isinstance(exc.__cause__,UnicodeError):state['stage']='wire-utf8'
            return state
    state['stage']='success';state['value']=pos.value;state['positioned']=pos;return state
def native_outcome(arena,wire):
    state={'stage':'relocation','legacy':None,'value':None,'message':None}
    try:
        legacy=transport.relocate(arena,wire);state['legacy']=legacy;state['stage']='legacy-materialize'
        try:
            counts['original_materialize']+=1;value=materialize(legacy,wire)
        except (ValueError,UnicodeError,OverflowError,struct.error) as exc:raise ValueError(INVALID) from exc
        state['stage']='position';transport.validate(arena,wire);state['stage']='success';state['value']=value
    except ValueError as exc:
        state['message']=str(exc)
        if state['stage']=='position' and status[-1]==('validate',0xfffffff1):state['stage']='wire-utf8'
    return state
class NewPositioned(ExplicitNativePositionedJson):
    def __init__(self,arena,wire):
        self.value=relocated_validated_value(transport,arena,wire)
        self.source_sha256=sha(wire);self._selector=selector;self._arena=arena;self.wire=wire
def native_paths(fn):
    with patch.object(original.PositionedJson,'__init__',side_effect=forbid),patch.object(original.PositionedJson,'_parts',side_effect=forbid),patch.object(original.PositionedJson,'node',side_effect=forbid),patch.object(original.PositionedJson,'spans',side_effect=forbid),patch.object(original,'add_source_coordinates',side_effect=forbid):
        return fn()
def compare(arena,wire,label):
    old=original_outcome(arena,wire);new=native_outcome(arena,wire)
    req(old['stage']==new['stage'] and old['message']==new['message'] and old['legacy']==new['legacy'] and old['value']==new['value'],('original phase/legacy/value mismatch',label,old['stage'],new['stage'],old['message'],new['message']))
    return old,new
rows=[];actual={};controls=[]
for name,wire in fixtures:
    rx(decoder,pm['image_sha256']);arena=decoder.arena(wire);rx(decoder,pm['image_sha256']);counts['original_arenas']+=1
    rx(historical_decoder,pm['image_sha256']);historical_arena=historical_decoder.arena(wire);rx(historical_decoder,pm['image_sha256']);counts['recovered_historical_arenas']+=1
    req(historical_arena==arena,'fresh original rebuild and recovered historical native decoded arena exact')
    old_identity=prior_arenas[name];req(sha(wire)==old_identity['wire_sha256'] and sha(arena)==old_identity['arena_sha256'],'prior actual arena identity matched')
    old,new=compare(arena,wire,name);req(old['stage']=='success','valid complete arena')
    ref=old['positioned'];previous=counts['original_materialize']
    def observed_composed(legacy,raw):
        counts['original_materialize']+=1;req(legacy==old['legacy'] and raw==wire,'composed actual exact legacy/native wire');return materialize(legacy,raw)
    with patch.object(arena_module,'materialize',side_effect=observed_composed):
        composed=native_paths(lambda:NewPositioned(arena,wire))
    req(composed.value==ref.value and counts['original_materialize']==previous+1,'actual composed exactly once original materializer')
    paths=list(all_paths(ref.value));got=native_paths(lambda:composed.spans(paths));req(ref.spans(paths)==got,('all values',name))
    keys=[]
    for path in paths:
        try:ref.span(path,key=True);keys.append(path)
        except KeyError:pass
    req(native_paths(lambda:composed.spans(keys,keys=True))==ref.spans(keys,keys=True),('all keys',name))
    req(native_paths(lambda:[composed.node(path) for path in paths])==[ref.node(path) for path in paths],('all nodes',name))
    if name.startswith('original-core-'):
        expected_locations=core_json_locations(ReferenceJsonPositions(wire))
        req(core_json_locations(ref)==expected_locations and native_paths(lambda:core_json_locations(composed))==expected_locations,('exact original Core map',name))
    rows.append({'name':name,'wire_sha256':sha(wire),'arena_sha256':sha(arena),'legacy_sha256':sha(old['legacy']),'legacy_bytes':len(old['legacy']),'nodes':len(paths),'key_spans':len(keys),'value_spans_sha256':sha(json.dumps(got,sort_keys=True).encode())})
    actual[name]=(arena,wire,ref)
def changed(raw,off,value):
    q=bytearray(raw);struct.pack_into('<Q',q,off,value);return bytes(q)
def rowoff(node,field):return 64+node*88+field*8
def field(arena,node,j):return struct.unpack_from('<Q',arena,rowoff(node,j))[0]
def mutate(arena,node,field_index,value):return changed(arena,rowoff(node,field_index),value)
def wirechange(wire,index,value):
    q=bytearray(wire);q[index]=value;return bytes(q)
a,w,r=actual['synthetic-pointer'];arr=r.node('/arr');child=r.node('/arr/0');array_child=r.node('/arr/2');object_node=r.node('/arr/3');key_a=r.node('/é');key_b=r.node('/雪😀')
sa,sw,sr=actual['original-unicode-crlf'];string_node=sr.node('/é/0');literal_node=sr.node('/é/2/a~1b~0');int_node=sr.node('/é/1')
oa,ow,oref=actual['original-order'];first=oref.node('/functions/0');second=oref.node('/functions/1')
order_bad=mutate(mutate(oa,second,7,field(oa,first,7)),second,8,field(oa,first,8))
mutations=[
 ('short-header',a[:63],w,'relocation'),('bad-magic',changed(a,0,0),w,'relocation'),
 ('zero-count',changed(a,8,0),w,'relocation'),('bad-base',changed(a,16,1),w,'relocation'),
 ('bad-end',changed(a,24,len(a)-1),w,'relocation'),('bad-used',changed(a,32,len(a)-1),w,'relocation'),
 ('wrong-wire-length',changed(a,40,len(w)+1),w,'relocation'),('bad-version',changed(a,48,1),w,'relocation'),
 ('bad-record-bytes',changed(a,56,56),w,'relocation'),
 ('string-offset-under-base',mutate(sa,string_node,3,0),sw,'relocation'),
 ('string-extent-over-end',mutate(sa,string_node,4,len(sa)),sw,'relocation'),
 ('key-offset-under-base',mutate(a,key_a,5,1),w,'relocation'),
 ('key-extent-over-end',mutate(a,key_a,6,len(a)),w,'relocation'),
 ('invalid-kind',mutate(a,child,0,9),w,'legacy-materialize'),('parent-self',mutate(a,child,1,child),w,'legacy-materialize'),
 ('sibling-self',mutate(a,child,2,child),w,'legacy-materialize'),('non-object-key-size',mutate(a,child,6,1),w,'legacy-materialize'),
 ('duplicate-decoded-key',mutate(mutate(a,key_b,5,field(a,key_a,5)),key_b,6,field(a,key_a,6)),w,'legacy-materialize'),
 ('integer-source-range',mutate(sa,int_node,3,len(sw)),sw,'legacy-materialize'),
 ('literal-spelling',sa,wirechange(sw,field(sa,literal_node,7),ord('f')),'position'),
 ('integer-pos-offset',mutate(sa,int_node,7,field(sa,int_node,7)+1),sw,'position'),
 ('string-opening',sa,wirechange(sw,field(sa,string_node,7),ord('x')),'position'),
 ('array-delimiter',a,wirechange(w,field(a,arr,7),ord('{')),'position'),
 ('object-delimiter',a,wirechange(w,field(a,object_node,8)-1,ord(']')),'position'),
 ('span-empty',mutate(a,child,8,field(a,child,7)),w,'position'),
 ('span-beyond-wire',mutate(a,child,8,len(w)+1),w,'position'),
 ('parent-nesting',mutate(a,array_child,7,field(a,arr,7)),w,'position'),
 ('object-key-empty',mutate(a,key_a,10,field(a,key_a,9)),w,'position'),
 ('object-key-quote',a,wirechange(w,field(a,key_a,9),ord('x')),'position'),
 ('array-key-span',mutate(a,child,9,1),w,'position'),('root-key-span',mutate(a,0,9,1),w,'position'),
 ('position-order',order_bad,ow,'position'),('wire-utf8',a,wirechange(w,1,255),'wire-utf8'),
 ('wire-utf8-before-bad-span',mutate(a,child,8,field(a,child,7)),wirechange(w,1,255),'wire-utf8'),
 ('legacy-before-wire-utf8',mutate(a,child,1,child),wirechange(w,1,255),'legacy-materialize'),
 ('relocation-before-legacy-and-utf8',changed(mutate(a,child,1,child),0,0),wirechange(w,1,255),'relocation')]
for label,arena,wire,stage in mutations:
    old,new=compare(arena,wire,label);req(old['stage']==stage,('expected original stage',label,old['stage']))
    controls.append({'name':label,'stage':old['stage'],'message':old['message'],'exact_legacy_sha256':sha(old['legacy']) if old['legacy'] is not None else None,'arena_sha256':sha(arena),'wire_sha256':sha(wire)})
def raw(frame,cap,scratch):
    inp=ctypes.create_string_buffer(frame,max(1,len(frame)));out=ctypes.create_string_buffer(b'\xa5'*(cap+17));work=ctypes.create_string_buffer(max(1,scratch));before=out.raw
    rx(transport,m['image_sha256']);result=entry(inp,len(frame),out,cap,work,scratch);rx(transport,m['image_sha256'])
    req(inp.raw[:len(frame)]==frame,'raw source unchanged');return result,out.raw,before
def rf(arena,wire):return HEADER.pack(1,len(arena),len(wire),0)+arena
def vf(arena,wire):return HEADER.pack(2,len(arena),len(wire),0)+arena+wire
for name,(arena,wire,ref) in actual.items():
    old=original_outcome(arena,wire);legacy=old['legacy'];n=len(legacy);count=len(ref._rows)
    result,out,before=raw(rf(arena,wire),n,0);req(result==n and out[:n]==legacy and out[n:]==before[n:],('exact relocation cap',name))
    result,out,before=raw(rf(arena,wire),n-1,0);req(result==0xfffffffe and out==before,('short relocation cap',name))
    result,out,before=raw(vf(arena,wire),8,count*8);req(result==8 and out[:8]==struct.pack('<Q',count) and out[8:]==before[8:],('exact row validation cap',name))
    result,out,before=raw(vf(arena,wire),7,count*8);req(result==0xfffffffe and out==before,('short row output cap',name))
    result,out,before=raw(vf(arena,wire),8,count*8-1);req(result==0xfffffffd and out==before,('short row scratch cap',name))
    controls.append({'name':'exact-short-scratch-'+name,'legacy_bytes':n,'count':count,'transactional':True})
for label,frame,cap,scratch,code in [
 ('unknown-role',HEADER.pack(9,len(a),len(w),0)+a,len(a),0,0xffffffff),
 ('malformed-header',rf(changed(a,0,0),w),len(a),0,0xffffffff),
 ('raw-count-high',rf(changed(a,8,(1<<64)-1),w),len(a),0,0xffffffff),
 ('relocation-range',rf(mutate(a,key_a,5,1),w),len(a),0,0xffffffff),
 ('row-invalid',vf(mutate(a,child,8,field(a,child,7)),w),8,len(r._rows)*8,0xffffffff),
 ('row-utf8-priority',vf(mutate(a,child,8,field(a,child,7)),wirechange(w,1,255)),8,len(r._rows)*8,0xfffffff1),
 ('truncated-frame',vf(a,w)[:-1],8,len(r._rows)*8,0xffffffff)]:
    result,out,before=raw(frame,cap,scratch);req(result==code and out==before,('raw malformed no-write',label,result))
    controls.append({'name':label,'status':result,'output_unchanged':True})
req(sha((b/'json-position-arena.hepta').read_bytes())==m['source_sha256'] and sha((b/m['image_path']).read_bytes())==m['image_sha256'],'source/image unchanged')
report={'schema':'hepta.hia.dot.native-position-arena-transport-proof.v1','manifest':m,'prior_pointer_report_sha256':sha(prior_report.read_bytes()),'prior_pointer_manifest_sha256':sha(pmanifest.read_bytes()),'original_positions_manifest_sha256':sha(prior.read_bytes()),'recovered_exact_historical_position_manifest_sha256':sha(historical_path.read_bytes()),'fresh_original_rebuild_image_matches_historical':True,'original_position_manifest_schema':pm['schema'],'original_position_manifest_is_exact_historical':sha(prior.read_bytes())=='2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8','rows':rows,'missing_historical_raw_fixtures':missing,'controls':controls,'actual_native_calls':counts,'original_full_legacy_materialize_retained':True,'original_default_changed':False,'raw_transport_grants_no_admission':True,'selected_original_position_host_loops_forbidden':True,'legacy_bytes_exact':True,'original_error_class_message_and_phase_exact':True,'codec_cause_parity_not_claimed':True,'live_RX_identity':True}
(d/'test-report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('arenas',len(rows),'missing original raw',missing,'controls',len(controls),'actual',counts)
