"""Actual native decoded arenas; independent retained original pointer and coordinate semantics."""
from pathlib import Path
import json,hashlib,ctypes,struct,itertools,random,copy,os,sys,ast,zipfile
product=Path(os.environ["HIA_POINTER_PRODUCT"]);sys.path.insert(0,str(product))
from unittest.mock import patch
from hepta.hia_json_pointer_span_native import (NativePositionSelection,NativePointerSpanBinding,BoundNativePointerPositions,explicit_native_pointer_positions,HEADER,WORKSPACE,SOURCE,SOURCE_SHA256,IMAGE_SHA256)
from hepta import hia_native_helpers as helpers
from hepta import hia_json_source_positions_native as original
from hepta.hia_json_source_positions import ReferenceJsonPositions
from hepta.hia_core_json_source_map import core_json_locations
# Exact original fixture functions only, extracted from verified full source
# for the isolated installed child without importing unrelated test suites.
fixture_root=Path(os.environ['HIA_POINTER_SOURCE'])/'tests'
fixture_hashes={'test_hia_program.py':'37d8e9ae8d5cd72bfee40cda1666e1979b52acada799306256271744b76f5339',
                'test_hia_rejection_diagnostics.py':'921bd27c1ae5ebaba8e679a6ccbb7ed392f32a351b507912a958efbbb9015f63'}
from hepta.hia_program import SCHEMA as ORIGINAL_SCHEMA
fixture_namespace={'SCHEMA':ORIGINAL_SCHEMA,'deepcopy':copy.deepcopy}
for name,functions in (('test_hia_program.py',{'p','i','c','b','f','m','ret'}),('test_hia_rejection_diagnostics.py',{'core_refusal_documents'})):
    raw=(fixture_root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=fixture_hashes[name]:raise ValueError('exact original fixture helper identity')
    nodes=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef) and node.name in functions]
    if {node.name for node in nodes}!=functions:raise ValueError('missing original fixture function')
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(fixture_root/name),'exec'),fixture_namespace)
core_refusal_documents=fixture_namespace['core_refusal_documents']
b=Path(os.environ['HIA_POINTER_NATIVE_MANIFEST']).parent;m=json.loads((b/'manifest.json').read_bytes());sha=lambda x:hashlib.sha256(x).hexdigest()
def req(x,label):
    if not x:raise AssertionError(label)
source_root=Path(os.environ['HIA_POINTER_SOURCE']);installed_root=Path(os.environ['HIA_POINTER_INSTALLED']);wheel=Path(os.environ['HIA_POINTER_WHEEL'])
support=source_root/'docs/HIA_SELFHOST_CORE_SUPPORT.json';support_sha=os.environ['HIA_POINTER_SUPPORT_SHA256'];wheel_sha=os.environ['HIA_POINTER_WHEEL_SHA256']
req(sha(support.read_bytes())==support_sha,'exact package support identity')
pins=json.loads(support.read_bytes())['source_identity']['files'];pins['docs/HIA_SELFHOST_CORE_SUPPORT.json']=support_sha
def custody():
    req(sha(wheel.read_bytes())==wheel_sha,'exact shared actual wheel')
    req(all(sha((source_root/name).read_bytes())==digest for name,digest in pins.items()),'complete exact source pins')
    package={}
    with zipfile.ZipFile(wheel) as archive:
        names=archive.namelist();req(len(names)==len(set(names)) and archive.testzip() is None,'actual CRC member domain')
        for name in names:
            if not name.startswith('hepta/') or name.endswith('/'):continue
            path=source_root/name
            if not path.is_file() and name.startswith('hepta/_data/'):path=source_root/name.removeprefix('hepta/_data/')
            digest=sha(archive.read(name))
            req(path.is_file() and sha(path.read_bytes())==digest==sha((installed_root/name).read_bytes()) and pins[path.relative_to(source_root).as_posix()]==digest,('exact source/wheel/installed member',name))
            package[name]=digest
    return package,len(names)
package,crc_count=custody()
source=SOURCE.read_bytes();image=(b/m['image_path']).read_bytes()
req(sha(source)==m['source_sha256']==SOURCE_SHA256 and sha(image)==m['image_sha256']==IMAGE_SHA256,'exact native development source/image')
manifest_pin='b9f3fe281ffa384c91131f12a3a21546624875611bfe467c8ea8ef5ce30df9b6'
req(sha((b/'manifest.json').read_bytes())==manifest_pin,'exact external pointer developer manifest')
registry=(dict(helpers.HELPERS),dict(helpers.FACTORY_VIEWS))
binding=NativePointerSpanBinding(str(b/'manifest.json'),manifest_pin);selector=binding.native
prior=Path(os.environ['HIA_POINTER_POSITION_MANIFEST'])
pm=json.loads(prior.read_bytes())
req(sha(prior.read_bytes())=='2fb8c9e0178ba58c74d73dd32ce951d439ed3e13e7f31414405ebdffe1eab0f8','actual old native position manifest')
req(sha(original.SOURCE.read_bytes())==pm['source_sha256']=='3872a7815fc1912fc83e2821265bdc9ad0a97515a636ad71ab293ed690394dd8','exact current #2017 source bytes')
prior_image=(prior.parent/pm['image_path']).read_bytes();req(sha(prior_image)==pm['image_sha256'],'old position image')
decoder=original.installed_source_positions(str(prior))
def rx(native,pin):
    a=native._image_address;n=native._image_size
    req(sha(ctypes.string_at(a,n))==pin,'live exact RX bytes')
    rows=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        x,y=row.split()[0].split('-')
        if int(x,16)<=a and a+n<=int(y,16):rows.append(row.split()[1])
    req(len(rows)==1 and rows[0].startswith('r-x'),'live mapped RX')
counts={'pointer':0,'coordinates':0,'original_arenas':0}
entry=selector._entry
def selected_entry(s,n,o,cap,w,scratch):
    role=ctypes.string_at(s,min(n,8))
    counts['pointer' if role==struct.pack('<Q',1) else 'coordinates']+=1
    rx(selector,m['image_sha256']);result=entry(s,n,o,cap,w,scratch);rx(selector,m['image_sha256']);return result
selector._entry=selected_entry
def forbid(*a,**k):raise AssertionError('hosted original position owner entered selected path')
def selected(fn):
    with patch.object(original.PositionedJson,'_parts',side_effect=forbid),patch.object(original.PositionedJson,'node',side_effect=forbid),patch.object(original.PositionedJson,'spans',side_effect=forbid),patch.object(original,'add_source_coordinates',side_effect=forbid):
        return fn()
def outcome(fn):
    try:return ['return',fn()]
    except (ValueError,KeyError,UnicodeError) as exc:return ['refusal',type(exc).__name__,list(exc.args)]
def all_paths(v,p=''):
    yield p
    if type(v) is dict:
        for k,item in v.items():yield from all_paths(item,p+'/'+k.replace('~','~0').replace('/','~1'))
    elif type(v) is list:
        for i,item in enumerate(v):yield from all_paths(item,p+'/'+str(i))
arenas=[];rows=[];controls=[];coord_rows=[]
def admitted(name,wire):
    rx(decoder,pm['image_sha256']);arena=decoder.arena(wire);rx(decoder,pm['image_sha256']);counts['original_arenas']+=1
    ref=original.PositionedJson(arena,wire)
    native=BoundNativePointerPositions(binding,arena,wire)
    req(native.value==ref.value and native.source_sha256==ref.source_sha256,'original complete validator/materializer')
    arenas.append({'name':name,'wire_sha256':sha(wire),'arena_sha256':sha(arena),'wire_bytes':len(wire),'arena_bytes':len(arena),'node_count':len(ref._rows)})
    return arena,ref,native
# New deterministic source-author reproduction of both unavailable historical raw CLI inputs.
# Their bytes match the original published hashes, but they are newly produced, not original recovered files.
fresh=Path(os.environ['HIA_POINTER_FRESH_PRIOR_FIXTURES'])
fresh_wires=[(fresh/'valid.hia').read_bytes(),(fresh/'bad.hia').read_bytes()]
assert sha(fresh_wires[0])=='a106b91f68a82a3c392316060e875496c74a61141816ca8edb709e4078166099'
assert sha(fresh_wires[1])=='42b6eb0a2a4f688f0d0b89b96c404091f638801395474432abe72600a16264fb'
prior_report=json.loads(Path(os.environ['HIA_POINTER_PRIOR_REPORT']).read_bytes())
prior_arenas={a['name']:a for a in prior_report['arenas']}
fixtures=[('prior-valid',fresh_wires[0]),('prior-bad',fresh_wires[1]),('original-unicode-crlf','{\r\n  "é": ["😀", -0, {"a/b~": true}],\r  "\\u0061": null, "": []\n}'.encode()),('original-order',b'{"functions":[{"name":"same","params":[]},{"name":"same","params":[]}]}')]
special={'':{'':3},'~':1,'~1':2,'~~1':3,'/':4,'a/b~':5,'雪😀':6,'nul\x00':7,'é':8,'e\u0301':9,'arr':[0,{},[],{'':True}],'~0~1':'x','01':11,'١':12}
fixtures.append(('synthetic-pointer',json.dumps(special,ensure_ascii=False,indent=2).replace('\n','\r\n').encode()))
fixtures.extend((f'primitive-{i}',w) for i,w in enumerate((b'null',b'-13',b'[]',b'{}',b'[0]',b'"\\ud83d\\ude00"')))
for name,doc in core_refusal_documents():fixtures.append(('original-core-'+name,json.dumps(doc,indent=2).replace('\n','\r\n').encode()))
special_ref=None;special_native=None;special_arena=None
for name,wire in fixtures:
    arena,ref,native=admitted(name,wire);paths=list(all_paths(ref.value))
    if name in prior_arenas:req(arenas[-1]==prior_arenas[name],('exact retained prior native arena',name))
    (Path(os.environ['HIA_POINTER_OUT'])/('fixture-'+str(len(arenas)-1)+'.wire')).write_bytes(wire)
    expected=ref.spans(paths);got=selected(lambda:native.spans(paths));req(got==expected,('full value batch',name))
    node_expected=[ref.node(p) for p in paths];node_got=selected(lambda:[native.node(p) for p in paths]);req(node_got==node_expected,('all nodes',name))
    key_paths=[p for p in paths if outcome(lambda:ref.span(p,key=True))[0]=='return']
    key_expected=ref.spans(key_paths,keys=True);key_got=selected(lambda:native.spans(key_paths,keys=True));req(key_got==key_expected,('all keys',name))
    rev=list(reversed(paths))+paths[:3]
    req(selected(lambda:native.spans(rev))==ref.spans(rev),('duplicate/reversed batch',name))
    if name.startswith('original-core-'):
        expected_locations=core_json_locations(ReferenceJsonPositions(wire))
        req(core_json_locations(ref)==expected_locations and selected(lambda:core_json_locations(native))==expected_locations,('ordinary Core location map',name))
    if name=='synthetic-pointer':special_ref=ref;special_native=native;special_arena=arena
    rows.append({'name':name,'nodes_exact':len(paths),'value_spans_exact':len(paths),'key_spans_exact':len(key_paths),'reversed_duplicate_spans_exact':len(rev),'value_span_sha256':sha(json.dumps(got,sort_keys=True).encode()),'key_span_sha256':sha(json.dumps(key_got,sort_keys=True).encode())})
req(special_ref is not None,'special fixture')
# Original two-stage replace semantics including surprising accepted ~~01;
# compare entire exact exception vocabulary before lookup.
parts=[''.join(p) for n in range(5) for p in itertools.product('~01a/',repeat=n)]
paths=['/'+p for p in parts]+['/~~01','/~01','/~1~0','/arr/0','/arr/00','/arr/01','/arr/-1','/arr/1.0','/arr/١','/arr/0000000','/arr/9999999','/arr/10000000','/arr/4','/arr/3/','/arr/0/x','/missing/~x','/missing/'+'/'*64,'x','/\ud800','/\udfff','/\ud800/~x','/'+('雪'*4095),'/'+('😀'*4096),'/'*64,'/'*65]
pointer_outcomes=[]
for p in paths:
    expected=outcome(lambda:special_ref.node(p));got=selected(lambda:outcome(lambda:special_native.node(p)))
    req(got==expected,('pointer outcome',repr(p),expected,got));pointer_outcomes.append({'pointer_sha256':sha(p.encode('utf-8','surrogatepass')),'outcome':got})
req(special_ref.node('/~~01')==special_ref.node('/~0~01'),'exact legacy non-RFC escape anomaly')
for p in ('','/arr/0','/arr/3/','/arr','/missing','/missing/~x'):
    expected=outcome(lambda:special_ref.span(p,key=True));got=selected(lambda:outcome(lambda:special_native.span(p,key=True)))
    req(got==expected,('key refusal',p));controls.append({'name':'key-'+p,'outcome':got})
for p in (None,123,object()):
    got=selected(lambda:outcome(lambda:special_native.node(p)))
    req(got==outcome(lambda:special_ref.node(p)),'pointer type refusal');controls.append({'name':'type-'+type(p).__name__,'outcome':got})
for group in ([{},'/~x'],['/missing','/~x'],['/arr/0','/missing'],['/arr/0',None]):
    req(selected(lambda:outcome(lambda:special_native.spans(group)))==outcome(lambda:special_ref.spans(group)),'batch sequential error order')
    controls.append({'name':'batch-error-order','outcome':'exact'})
# Coordinate batch exact original semantics, arbitrary sorted Unicode boundaries
# and exclusive endpoints; original ignores any wire bytes after last endpoint.
rng=random.Random(2017)
texts=['','\r','\n','\r\n','\r\r\n','A\rB\n雪😀\r\n\x00\ud7ff\ue000', ''.join(chr(i) for i in range(32))]
for i in range(40):texts.append(''.join(rng.choice(['é','\r','\n','😀','a','\x00','\u2028']) for j in range(rng.randrange(80))))
for i,t in enumerate(texts):
    wire=t.encode();endpoints=[0];at=0
    for c in t:
        at+=len(c.encode());endpoints.append(at)
    query=sorted(set(endpoints[::max(1,len(endpoints)//7)]+[len(wire)]))
    spans=[{'byte_start':p,'byte_end':p} for p in query];expected=original.add_source_coordinates(wire,spans)
    got=selector.coordinates(wire,query);req(got==[(s['line'],s['column']) for s in expected],('coordinates',i))
    coord_rows.append({'index':i,'wire_sha256':sha(wire),'points':len(query),'result_sha256':sha(json.dumps(got).encode())})
req(selector.coordinates(b'a\xff',[0,1])==[(1,1),(1,2)],'original ignores suffix after last point')
controls.append({'name':'coordinate-unread-suffix','outcome':'exact'})
def raw(frame,cap,scratch=WORKSPACE):
    inp=ctypes.create_string_buffer(frame,max(1,len(frame)));out=ctypes.create_string_buffer(b'\xa5'*(cap+17));work=ctypes.create_string_buffer(max(1,scratch));before=out.raw;rx(selector,m['image_sha256'])
    result=entry(inp,len(frame),out,cap,work,scratch);rx(selector,m['image_sha256'])
    req(inp.raw[:len(frame)]==frame,'raw input unchanged');return result,out.raw,before
def pf(path,arena=None,flag=0):
    if arena is None:arena=special_arena
    return HEADER.pack(1,len(arena),len(path),flag)+arena+path
def cf(wire,points):
    return HEADER.pack(2,len(wire),len(points),0)+wire+b''.join(struct.pack('<Q',p) for p in points)
for label,frame,cap,status,ws in [
 ('short-header',b'\x00'*31,24,0xffffffff,WORKSPACE),('unknown-role',HEADER.pack(3,0,0,0),24,0xffffffff,WORKSPACE),
 ('bad-key-mode',pf(b'',flag=2),24,0xffffffff,WORKSPACE),('bad-arena-header',pf(b'',arena=b'\x00'*64),24,0xffffffff,WORKSPACE),
 ('bad-path-utf8',pf(b'/\x80'),24,0xffffffff,WORKSPACE),('later-invalid-escape',pf(b'/missing/~x'),24,0xfffffff2,WORKSPACE),
 ('pointer-short-cap',pf(b'/arr/0'),23,0xfffffffe,WORKSPACE),('pointer-scratch-short',pf(b''),24,0xfffffffd,WORKSPACE-1),
 ('coord-short',cf(b'\r\nA',[0,1,2,3]),63,0xfffffffe,WORKSPACE),
 ('coord-midpoint',cf('雪'.encode(),[0,1]),32,0xfffffff5,WORKSPACE),('coord-invalid-utf8',cf(b'\xed\xa0\x80',[3]),16,0xfffffff5,WORKSPACE),
 ('coord-duplicate',cf(b'abc',[1,1]),32,0xffffffff,WORKSPACE),('coord-decrease',cf(b'abc',[2,1]),32,0xffffffff,WORKSPACE),
 ('coord-beyond',cf(b'abc',[4]),16,0xffffffff,WORKSPACE),('coord-high-u64',cf(b'abc',[(1<<64)-1]),16,0xffffffff,WORKSPACE)]:
    result,out,before=raw(frame,cap,ws);req(result==status and out==before,('transactional raw refusal',label,result));controls.append({'name':label,'status':result,'output_unchanged':True})
for label,frame,expected in [('pointer-exact',pf(b'/arr/0'),struct.pack('<3Q',*selector.pointer(special_arena,'/arr/0'))),('coord-exact',cf(b'\r\nA',[0,1,2,3]),b''.join(struct.pack('<2Q',*p) for p in [(1,1),(2,1),(2,1),(2,2)]))]:
    result,out,before=raw(frame,len(expected));req(result==len(expected) and out[:result]==expected and out[result:]==before[result:],('exact cap canary',label));controls.append({'name':label,'status':result,'guard_unchanged':True})
# Original complete validator is still the gate in this explicit developer wrapper.
bad=bytearray(special_arena);struct.pack_into('<Q',bad,0,0)
with patch.object(selector,'_entry',side_effect=forbid):
    try:BoundNativePointerPositions(binding,bytes(bad),fixtures[4][1])
    except ValueError:controls.append({'name':'original-arena-validator-before-selection'})
    else:raise AssertionError('invalid arena admitted')
for wire in (b'{"x":1,"\\u0078":2}',b'{"x":1,"x":2}'):
    try:decoder.arena(wire)
    except ValueError:controls.append({'name':'original-decoder-duplicate-refusal','wire_sha256':sha(wire)})
    else:raise AssertionError('duplicate JSON admitted')
# Exercise public developer API with exact selected binding, then private copy
# manifest/image drift refuses before native selection with no host fallback.
public=explicit_native_pointer_positions(special_arena,fixtures[4][1],manifest_path=str(b/'manifest.json'),manifest_sha256=manifest_pin)
rx(public._selector,m['image_sha256'])
req(selected(lambda:public.spans(['/arr/0','/~~01']))==special_ref.spans(['/arr/0','/~~01']),'public explicit exact pointer/span')
rx(public._selector,m['image_sha256']);controls.append({'name':'public-explicit-actual'})
with patch.object(NativePositionSelection,'__init__',side_effect=forbid):
    for path,pin in ((b/'manifest.json','0'*64),(prior,sha(prior.read_bytes()))):
        try:explicit_native_pointer_positions(special_arena,fixtures[4][1],manifest_path=str(path),manifest_sha256=pin)
        except ValueError:controls.append({'name':'explicit-invalid-pin-or-schema'})
        else:raise AssertionError('bad selection')
    with patch.dict(os.environ,{'HEPTA_HIA_JSON_POINTER_SPAN_MANIFEST':''}):
        try:explicit_native_pointer_positions(special_arena,fixtures[4][1],manifest_path=str(b/'manifest.json'),manifest_sha256=manifest_pin)
        except ValueError:controls.append({'name':'ambient-unregistered-selection'})
        else:raise AssertionError('ambient selection')
for drift in ('manifest','image'):
    folder=Path(os.environ['HIA_POINTER_OUT'])/('private-'+drift);folder.mkdir()
    manifest=folder/'manifest.json';manifest.write_bytes((b/'manifest.json').read_bytes())
    image_file=folder/m['image_path'];image_file.write_bytes(image)
    bound=explicit_native_pointer_positions(special_arena,fixtures[4][1],manifest_path=str(manifest),manifest_sha256=manifest_pin)
    if drift=='manifest':manifest.write_bytes(manifest.read_bytes()+b' ')
    else:image_file.write_bytes(bytes((image[0]^1,))+image[1:])
    with patch.object(bound._selector,'_entry',side_effect=forbid):
        try:bound.node('/arr/0')
        except ValueError:controls.append({'name':'selected-file-drift-'+drift})
        else:raise AssertionError('changed selected file')
req(registry==(dict(helpers.HELPERS),dict(helpers.FACTORY_VIEWS)),'original registry unchanged')
req(custody()==(package,crc_count),'complete source/wheel/installed bytes unchanged after')
req(sha(SOURCE.read_bytes())==m['source_sha256'] and sha((b/m['image_path']).read_bytes())==m['image_sha256'] and sha((b/'manifest.json').read_bytes())==manifest_pin,'source/image/manifest unchanged')
req(all(not getattr(module,'__file__',None) or Path(module.__file__).is_relative_to(product) for name,module in sys.modules.items() if name=='hepta' or name.startswith('hepta.')),'exact actual package import')
if os.environ['HIA_POINTER_MODE']=='installed':
    req(sys.flags.isolated and sys.flags.no_site and os.environ['PATH']=='' and not any(n=='tools' or n.startswith('tools.') for n in sys.modules),'isolated package without tools')

req(len(set(prior_arenas)&{a['name'] for a in arenas})==14,'14 original arena SHA exact; two CLI inputs generated anew with exact published identities')
report={'prior_original_arenas_exact':14,'original_raw_unavailable_but_fresh_exact_fixture_author_replayed':['prior-valid','prior-bad'],'fresh_additional_arenas':[],'schema':'hepta.hia.dot.native-json-pointer-coordinate-joint-proof.v1','manifest':m,'historical_position_manifest_sha256':sha(prior.read_bytes()),'arenas':arenas,'rows':rows,'pointer_outcomes':pointer_outcomes,'coordinate_rows':coord_rows,'controls':controls,'actual_native_calls':counts,'live_RX_identity':True,'original_full_arena_validation_retained':True,'host_pointer_and_coordinate_selection_forbidden':True,'host_endpoint_ordering_and_materialization_retained':True,'original_non_rfc_escape_anomaly_preserved':True,'ordinary_default_changed':False,'actual_package_mode':os.environ['HIA_POINTER_MODE'],'explicit_binding_manifest_sha256':manifest_pin,'original_registry_unchanged':True,'original_fixture_source_hashes':fixture_hashes,'source_tree':os.environ['HIA_POINTER_TREE'],'source_commit':os.environ['HIA_POINTER_COMMIT'],'support_sha256':support_sha,'source_members':len(pins),'wheel_sha256':wheel_sha,'wheel_crc_members':crc_count,'package_exact_members':len(package),'whole_admission_granted':False}
(Path(os.environ['HIA_POINTER_OUT'])/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print('arenas',len(arenas),'pointer outcomes',len(pointer_outcomes),'coordinate batches',len(coord_rows),'controls',len(controls),'actual',counts)
