from pathlib import Path
from hashlib import sha256
import sys,types,json,ast,ctypes,struct,time,traceback
import argparse
p=argparse.ArgumentParser(description="All 52 old/current native Worker installation receipt controls, including complete mutable buffers.")
p.add_argument("--source",type=Path,default=Path(__file__).resolve().parents[1])
p.add_argument("--bootstrap",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args();W=args.source.resolve();O=args.output;O.mkdir(mode=0o700)
history=json.loads((W/'tests/fixtures/hia_worker_install_receipt_profile_v1.json').read_text())

sys.path.insert(0,str(W));sys.dont_write_bytecode=True
from tools.qualify_hia_mcp_request_history_seed import HistorySeeds
from hepta.hia_json_preflight_native import NativeHiaJsonImage
seeds=HistorySeeds(W,args.bootstrap,O/'construction')
def pin(x):return {'bytes':len(x),'sha256':sha256(x).hexdigest()}
codes={};policies={};records={}
for name,raw in [('original',history['original_author']['text'].encode()),('current',(W/'tools/generate_hia_worker_install_bind.py').read_bytes())]:
 assert pin(raw)=={key:history[name+'_author'][key]for key in ('bytes','sha256')}
 path=W/'tools/generate_hia_worker_install_bind.py'
 m=types.ModuleType('_bind_receipt_'+name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__)
 source=m.policy_source('03');assembly=m.render('03')[0].encode();flat=seeds.compile(assembly,'div-word')
 (O/(name+'.hepta')).write_bytes(assembly);(O/(name+'.flat')).write_bytes(flat);(O/(name+'.pseudo.py')).write_text(source)
 codes[name]=NativeHiaJsonImage(flat,sha256(flat).hexdigest());records[name]={'author':pin(raw),'assembly':pin(assembly),'flat':pin(flat)}
 ns={'readbuf':object,'mutbuf':object,'u64':int,'u32':int,'bool':bool,'length':len,'byte':lambda b,i:b[i],'store':lambda b,i,v:b.__setitem__(i,v),'word_load':lambda b,i:int.from_bytes(b[i:i+8],'little'),'choose':lambda c,a,b:a if c else b}
 exec(compile(source,name+'.pseudo','exec'),ns);policies[name]=ns
 print('COMPILED_RECEIPT',name,len(flat),flush=True)
seeds.save()
old_ast={n.name:ast.get_source_segment((O/'original.pseudo.py').read_text(),n)for n in ast.parse((O/'original.pseudo.py').read_text()).body}
new_ast={n.name:ast.get_source_segment((O/'current.pseudo.py').read_text(),n)for n in ast.parse((O/'current.pseudo.py').read_text()).body}
assert set(old_ast)==set(new_ast)
changed=[n for n in old_ast if old_ast[n]!=new_ast[n]]
assert all(n.startswith('constants')or n in ('literal_offset','literal_size')for n in changed),changed
constant_values={}
for name,ns in policies.items():
 w=bytearray(2<<20);ns['constants'](w);vals=[]
 for i in range(1024):
  n=ns['literal_size'](i)
  if n==0:break
  at=ns['literal_offset'](i);vals.append(bytes(w[at:at+n]))
 constant_values[name]=vals
assert len(constant_values['original'])==len(constant_values['current'])
diff=[i for i,(a,b)in enumerate(zip(constant_values['original'],constant_values['current']))if a!=b];assert len(diff)==1
changed_literal=diff[0]
assert constant_values['original'][changed_literal]==b'{"native_helpers_manifest": "'
assert constant_values['current'][changed_literal]==b'{"schema": "hepta.hia.native-worker-install.v1", "installed": true, "source_attested": true, "native_helpers_manifest": "'
users=[]
for fn in ast.parse((O/'current.pseudo.py').read_text()).body:
 for n in ast.walk(fn):
  if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='literal'and isinstance(n.args[-1],ast.Constant)and n.args[-1].value==changed_literal:users.append(fn.name)
assert users==['result_template'],users
def packet(parts,selected=8,kind=0,count=None):
 return b'HIAWIB01'+struct.pack('<3Q',selected,kind,len(parts)if count is None else count)+b''.join(struct.pack('<Q',len(p))+p for p in parts)
ctrl=b'HIACTO01'+struct.pack('<2Q',26,20)+bytes(range(32))+bytes(reversed(range(32)))+bytes(8)
base=[b'/owned/worker',bytes(range(32)),b'{"profile":1}',b'\x7fELF'+bytes(range(172)),*[b'{"manifest":'+str(i).encode()+b'}'for i in range(6)],ctrl,bytes(8)]
assert len(base)==12
cases=[]
for path in (b'/owned/worker',b'/owned/"slash\\tab\tline\n',('/owned/\x7f\u00a0\u03b1\U0001f40b').encode(),b'/'+b'a'*4094):
 for flag in (0,1):
  p=list(base);p[0]=path;p[11]=struct.pack('<Q',flag);cases.append(('positive/'+str(len(cases)),packet(p),0))
def change(label,index,value):
 p=list(base);p[index]=value;cases.append((label,packet(p),16))
for label,i,v in [('empty-path',0,b''),('relative-path',0,b'x'),('long-path',0,b'/'+b'a'*4095),('nul-path',0,b'/x\0y'),('package-short',1,bytes(31)),('profile-short',2,b'x'),('profile-over',2,b'x'*(1048576+1)),('worker-short',3,b'\x7fELF'+bytes(171)),('worker-magic',3,b'xxxx'+bytes(172)),('worker-over',3,b'\x7fELF'+bytes(2097153-4)),('controller-short',10,ctrl[:-1]),('flag-short',11,bytes(7)),('flag-two',11,struct.pack('<Q',2))]:change(label,i,v)
for i in range(4,10):
 change('manifest-short/'+str(i),i,b'x');change('manifest-over/'+str(i),i,b'x'*(1048576+1))
for q,v in [(0,b'BADMAGIC'),(8,struct.pack('<Q',25)),(16,struct.pack('<Q',19)),(88,struct.pack('<Q',1))]:
 c=bytearray(ctrl);c[q:q+8]=v;change('controller-field/'+str(q),10,bytes(c))
for x in (b'\x80',b'\xc0\x80',b'\xc2',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf0\x80\x80\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80'):
 change('path-utf8/'+x.hex(),0,b'/'+x)
for label,raw in [('bad-magic',b'BADMAGIC'+packet(base)[8:]),('wrong-count',packet(base,count=11)),('trailing',packet(base)+b'x'),('truncated',packet(base)[:-1]),('wrong-kind',packet(base,kind=1)),('wrong-selected',packet(base,selected=9)),('too-short',b'HIAWIB01')]:
 cases.append((label,raw,16))
guard=bytes(range(32));rows=[];start=time.monotonic()
for label,frame,expected in cases:
 returned={}
 for name in ('original','current'):
  initial=bytearray(2<<20);struct.pack_into('<Q',initial,0,1);struct.pack_into('<Q',initial,16,1)
  initial_out=b'\xa5'*(32<<20);want_w=bytearray(initial);want_o=bytearray(initial_out);t=time.monotonic_ns();want_code=policies[name]['entry'](frame,want_o,want_w);assert want_code==expected,(name,label,want_code,expected)
  ib=ctypes.create_string_buffer(guard+frame+guard,len(frame)+64);ob=ctypes.create_string_buffer(guard+initial_out+guard,len(initial_out)+64);wb=ctypes.create_string_buffer(guard+initial+guard,len(initial)+64)
  code=int(codes[name]._entry(ctypes.byref(ib,32),len(frame),ctypes.byref(ob,32),len(initial_out),ctypes.byref(wb,32),len(initial)))
  actual_o=ob.raw;actual_w=wb.raw
  assert code==want_code,(name,label,code,want_code)
  assert ib.raw==guard+frame+guard and actual_o==guard+want_o+guard and actual_w==guard+want_w+guard,(name,label,'entire guarded input/output/workspace differs')
  extent=struct.unpack_from('<Q',want_w,88)[0]
  if code==0:
   output=actual_o[32:32+extent];returned[name]=json.loads(output)
   assert output==bytes(want_o[:extent])
  row={'name':name,'case':label,'returncode':code,'input':pin(frame),'full_output':pin(actual_o[32:-32]),'full_workspace':pin(actual_w[32:-32]),'all_three_guards_and_every_byte_equal':True,'elapsed_ns':time.monotonic_ns()-t};rows.append(row)
  with (O/'observations.jsonl').open('a')as f:f.write(json.dumps(row,sort_keys=True)+'\n')
 if expected==0:
  c=dict(returned['current']);assert c.pop('schema')=='hepta.hia.native-worker-install.v1' and c.pop('installed')is True and c.pop('source_attested')is True and c==returned['original']
 print('RECEIPT_CONTROL',label,'PASS',flush=True)
r={'schema':'hepta.hia.worker-install-complete-receipt-native-controls.v1','passed':True,'scope':'complete old/current result binding policies; not ordinary installation or business qualification','source_base':'777c3fda9d31d0eda7b200aa00b3426da322af63','sources':records,'case_count':len(cases),'native_calls':len(rows),'all_complete_mutable_buffers_and_input_guards_equal':True,'positive_cases':sum(e==0 for _,_,e in cases),'negative_cases':sum(e!=0 for _,_,e in cases),'original_policy_functions_unchanged_except_constant_tables':True,'only_changed_literal_index':changed_literal,'only_literal_consumer':users,'historical_protocol01_and02_source_unchanged':True,'original_success_fields_restored':True,'old_fields_all_equal':True,'observations':pin((O/'observations.jsonl').read_bytes()),'elapsed_seconds':time.monotonic()-start,'ordinary_installation_qualified':False,'whole_worker_qualified':False}
(O/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('COMPLETE_RECEIPT_NATIVE_CONTROLS_PASS',json.dumps(r),flush=True)
