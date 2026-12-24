from pathlib import Path
import json,hashlib,ctypes,random,os,sys
from unittest.mock import patch
product=Path(os.environ["HIA_GRAPH_PRODUCT"]);sys.path.insert(0,str(product))
from hepta.hia_json_graph_native import NativeGraphSerializer,graph_records,WORKSPACE_BYTES,MAX_BYTES,SOURCE,SOURCE_SHA256,IMAGE_SHA256
from hepta.hia_local_pure_pretty_cli import _compact_graph_wire
d=Path('/tmp/hia-native-graph-1999');b=d/'build';m=json.loads((b/'manifest.json').read_bytes())
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def req(x,m):
    if not x:raise AssertionError(m)
source=SOURCE.read_bytes();image=(b/m['image_path']).read_bytes()
req(sha(source)==m['source_sha256']==SOURCE_SHA256 and sha(image)==m['image_sha256']==IMAGE_SHA256,'exact native source/image')
native=NativeGraphSerializer(image,m['image_sha256']);native.admitted_source_sha256=m['source_sha256']
def rx():
    a=native._image_address;n=native._image_size
    req(sha(ctypes.string_at(a,n))==m['image_sha256'],'live bytes')
    rows=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        start,end=row.split()[0].split('-')
        if int(start,16)<=a and a+n<=int(end,16):rows.append(row.split()[1])
    req(len(rows)==1 and rows[0].startswith('r-x'),'live RX')
def forbid(*a,**k):raise AssertionError('host JSON graph encoder entered native serialization')
def native_value(x):
    with patch.object(json,'dumps',side_effect=forbid),patch.object(json.JSONEncoder,'iterencode',side_effect=forbid),patch.object(json.JSONEncoder,'encode',side_effect=forbid):
        rx();got=native.serialize(x);rx();return got
prior=Path('/tmp/hia-native-json-pretty-1953/source-owner-2/observations/report.json')
p=json.loads(prior.read_bytes());fixtures=[]
for i,r in enumerate(p['rows']):
    text=r['reference'][1]
    if text.startswith('hia-asm.'):continue
    fixtures.append((f'cli-{i}',json.loads(text)))
req(len(fixtures)==24,'actual prior CLI JSON rows')
cases=fixtures+[(f'boundary-{i}',x) for i,x in enumerate([None,True,False,0,-1,1,2**63-1,-2**63,2**64-1,2**64,-2**64,10**100,-10**100,(1<<4096)-1,-((1<<4096)-1),[],{},(),{'':'','\x00':'\x01\b\t\n\f\r\x1f','é':'雪𝄞\u2028\u2029','slash':'\\\"/'},'\x7f\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff', ''.join(chr(i) for i in range(32)),[{},[],[{}],{'a':(1,2),'b':False}]] )]
# Exact 128-depth scalar and empty child.
for terminal in (None,{},[]):
    value=terminal
    for i in range(128):value=[value]
    cases.append(('depth128-'+type(terminal).__name__,value))
rng=random.Random(1999)
def rand(depth):
    atoms=[False,True,None,'', 'é🙃\x00\n"\\',rng.randrange(-(1<<200),1<<200)]
    t=rng.randrange(4 if depth<5 else 1)
    if t==0:return rng.choice(atoms)
    if t==1:return [rand(depth+1) for _ in range(rng.randrange(5))]
    if t==2:return tuple(rand(depth+1) for _ in range(rng.randrange(5)))
    return {f'{j}雪':rand(depth+1) for j in range(rng.randrange(5))}
for i in range(100):cases.append((f'random-{i}',rand(0)))
rows=[]
for label,x in cases:
    expected=_compact_graph_wire(x);got=native_value(x);req(got==expected,('value mismatch',label,got[:200],expected[:200]))
    rows.append({'name':label,'bytes':len(got),'sha256':sha(got),'record_bytes':len(graph_records(x))})
controls=[]
def raw(record,cap,scratch=WORKSPACE_BYTES):
    src=ctypes.create_string_buffer(record);out=ctypes.create_string_buffer(b'\xa5'*(cap+17));work=ctypes.create_string_buffer(max(1,scratch))
    before=out.raw;rx();status=native._entry(src,len(record),out,cap,work,scratch);rx()
    req(src.raw[:len(record)]==record,'input unchanged')
    return status,out.raw,before
for label,x in cases[:24]+cases[24:45]:
    wire=graph_records(x);expected=_compact_graph_wire(x);n=len(expected)
    st,out,before=raw(wire,n)
    req(st==n and out[:n]==expected and out[n:]==before[n:],('exact capacity',label,st))
    st,out,before=raw(wire,n-1)
    req(st==0xfffffffe and out==before,('short capacity transactional',label,st))
    controls.append({'name':'exact-short-'+label,'status':st})
def strrecord(x):return b'\x05'+len(x).to_bytes(4,'little')+x
for name,wire,status in [
 ('empty',b'',0xffffffff),('unknown',b'\xff',0xffffffff),('two-root',b'\x01\x01',0xffffffff),
 ('array-close',b'\x09',0xffffffff),('wrong-close',b'\x06\x0a',0xffffffff),('incomplete',b'\x06\x01',0xffffffff),
 ('object-value-no-key',b'\x07\x01\x0a',0xffffffff),('key-root',b'\x08\x00\x00\x00\x00',0xffffffff),
 ('object-key-no-value',b'\x07\x08\x00\x00\x00\x00\x0a',0xffffffff),
 ('str-length',b'\x05\xff\xff\xff\xff',0xffffffff),('truncated-len',b'\x05\x01',0xffffffff),
 ('negative-zero',b'\x04\x01\x00\x00\x00\x00',0xffffffff),('integer-leading-zero',b'\x04\x00\x01\x00\x00\x00\x00',0xffffffff),
 ('integer-sign',b'\x04\x02\x00\x00\x00\x00',0xffffffff),('integer-magnitude',b'\x04\x00'+(513).to_bytes(4,'little')+b'\xff'*513,0xffffffff),
 ('too-deep',b'\x06'*129+b'\x01'+b'\x09'*129,0xfffffffe),
 ('too-many-nodes',b'\x06'+b'\x01'*(1<<20)+b'\x09',0xfffffffe),
 *[(f'invalid-utf8-{i}',strrecord(x),0xffffffff) for i,x in enumerate([b'\x80',b'\xc0\x80',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80',b'\xef\xbf',b'\xe2\x28\xa1'])]]:
    st,out,before=raw(wire,64);req(st==status and out==before,(name,st));controls.append({'name':name,'status':st})
st,out,before=raw(b'\x01',16,WORKSPACE_BYTES-1);req(st==0xfffffffd and out==before,'scratch bound');controls.append({'name':'scratch','status':st})
st,out,before=raw(strrecord(b'\x00'*(MAX_BYTES//6+1)),64);req(st==0xfffffffe and out==before,'output global cap');controls.append({'name':'output-global-cap','status':st})
for bad in (1.25,float('nan'),{1:'x'},object(),1<<4096,'\ud800'):
    try:native_value(bad)
    except (ValueError,OverflowError,UnicodeError):controls.append({'name':'host-refusal-'+type(bad).__name__})
    else:raise AssertionError('host refused profile')
cycle=[];cycle.append(cycle)
try:native_value(cycle)
except OverflowError:controls.append({'name':'cycle-depth'})
else:raise AssertionError('cycle')
rx();req(sha(SOURCE.read_bytes())==m['source_sha256'] and sha((b/m['image_path']).read_bytes())==m['image_sha256'],'source/image unchanged')
report={'schema':'hepta.hia.dot.native-graph-serialization-proof.v1','manifest':m,'prior_cli_report_sha256':sha(prior.read_bytes()),'rows':rows,'controls':controls,'live_rx_before_after':True,'actual_cli_graphs':24,'host_encoder_forbidden':True,'host_neutral_walk_utf8_magnitude_bytes_remain':True,'integer_magnitude_bits':4096,'native_layout_compact_only':True,'no_current_default_or_admission':True}
req(all(not getattr(module,'__file__',None) or Path(module.__file__).is_relative_to(product) for name,module in sys.modules.items() if name=='hepta' or name.startswith('hepta.')),'actual selected package import')
if os.environ['HIA_EOF_MODE']=='installed':req(sys.flags.isolated and sys.flags.no_site and os.environ['PATH']=='' and not any(n=='tools' or n.startswith('tools.') for n in sys.modules),'isolated actual installed package')
report['mode']=os.environ['HIA_EOF_MODE']
Path(os.environ['HIA_GRAPH_RAW_OUTPUT']).write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('actual rows',len(rows),'controls',len(controls),'all exact')
