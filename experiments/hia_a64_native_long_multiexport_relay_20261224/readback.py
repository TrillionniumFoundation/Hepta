"""Independent exact source/M1 multi-export serializer bytes/guest receipt readback, no helper execution."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,struct,sys
from pathlib import Path
from custody import source_guard
C,D=map(Path,sys.argv[1:3]);identity=source_guard(C)
sha=lambda b:hashlib.sha256(b).hexdigest();h=C/'experiments/hia_a64_native_stream_register64_dag_20261224'
g=json.loads(gzip.decompress((h/'GENERATION.json.gz').read_bytes()));r=json.loads((D/'REPORT.json').read_bytes());assert r['source_identity']==identity
fixture=json.loads((h/'SOURCE_GRAPHS.json').read_bytes());source={x['name']:x for x in fixture};prev={x['name']:x for x in g['actual_cases']};assert len(source)==226 and len(prev)==194
caps={'Max cpu time':[10,10],'Max address space':[256<<20]*2,'Max stack size':[8<<20]*2,'Max file size':[16<<20]*2,'Max open files':[32]*2,'Max core file size':[0,0]}
MASK=(1<<64)-1
opcodes={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def calc(k,a,b):
 return (a+b,a-b,a*b,a&b,a|b,a^b)[k-1]&MASK
def terminal(record,name):
 assert record['host_caps']==caps and record['terminal_exit']==0
 assert (D/(name+'.stdout')).read_bytes()==record['stdout'].encode() and (D/(name+'.stderr')).read_bytes()==b'' and record['stderr_sha256']==sha(b'')
def container(row,folder,valid):
 terminal(row,folder);p=D/folder;data=(p/'input').read_bytes();o=(p/'output').read_bytes();w=(p/'workspace').read_bytes()
 assert [sha(x) for x in (data,o,w)]==[row[k] for k in ('input_sha256','output_sha256','workspace_sha256')] and len(o)==4104 and len(w)==8
 z=row['guest'];assert z['abi_status']==0 and z['actual_abi_guards'] and z['source_unchanged'] and z['loaded_hia_glibc_before_after'] and z['actual_original_numeric_process_bounds']
 assert json.loads(row['stdout'].split('\n',1)[1])==z
 if not valid:assert row['status']==4294967293==z['core_u32'] and o==b'\xa5'*4104 and w==b'\x5a'*8;return
 length=struct.unpack_from('<Q',o)[0];assert row['status']==0==z['core_u32'] and 0<length<=4096 and o[8+length:]==b'\xa5'*(4096-length) and w==struct.pack('<Q',length+8)
 return data,o[8:8+length]
total=0;covered=set();aliases={};maxn=0;maxtext=0
for row in r['actual_objects']:
 name=row['name'];packet,obj=container(row['serializer'],'serialize_'+name,True)
 magic,cmd,n,d,al,ts,z0,z1=struct.unpack_from('<8Q',packet);assert magic==int.from_bytes(b'HIAA64M1','little') and cmd==1 and d==4 and 1<=n<=16 and al==row['alignment'] in (16,32,64) and z0==z1==0 and 4<=ts<=2464 and len(packet)==64+16*n+ts<=2784
 records=list(struct.iter_unpack('<2Q',packet[64:64+16*n]));assert sorted(set(a for a,b in records))==[a for a,b in records] and sum(b for a,b in records)==ts
 text=packet[64+16*n:];assert sha(text)==row['text_sha256']
 assert obj==(D/(name+'.o')).read_bytes() and sha(obj)==row['object_sha256']
 assert obj[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',obj,16)==(1,183)
 off=struct.unpack_from('<Q',obj,40)[0];size,num,shstr=struct.unpack_from('<HHH',obj,58);assert size==64 and num==7 and off+num*size==len(obj)
 secs=[struct.unpack_from('<II4QII2Q',obj,off+i*size) for i in range(num)]
 def data(i):q=secs[i];return obj[q[4]:q[4]+q[5]]
 strings=data(shstr)
 def cstr(t,i):return t[i:t.index(b'\0',i)]
 assert [cstr(strings,t[0]) for t in secs]==[b'',b'.text',b'.rela.text',b'.symtab',b'.strtab',b'.shstrtab',b'.note.GNU-stack']
 assert data(1)==text and secs[1][2]==6 and secs[1][8]==al and data(2)==b'' and secs[6][2]==0
 syms=list(struct.iter_unpack('<IBBHQQ',data(3)));assert len(syms)==n+3 and syms[:3]==[(0,0,0,0,0,0),(0,3,0,1,0,0),(1,0,0,1,0,0)]
 maxn=max(maxn,n);maxtext=max(maxtext,ts);offset=0;part=[]
 for i,(rec,alias,sym) in enumerate(zip(records,row['aliases'],syms[3:])):
  ordinal,length=rec;assert 1000<=ordinal<1194 and 4<=length and length%4==0
  label=f'dag_{ordinal:04d}';assert label==alias['alias']
  old=g['actual_cases'][ordinal-1000];s=source[old['name']];assert alias['source_name']==old['name']==s['name'] and s['ops']==old['ops'] and s['result']==old['result'] and alias['ops']==len(s['ops']) and alias['source_core']==old['core_sha256']
  assert label not in aliases or aliases[label]==s['name'];aliases[label]=s['name'];covered.add(s['name']);part.append(s)
  code=text[offset:offset+length];assert sha(code)==alias['text_sha256'] and code==b''.join(struct.pack('<I',int(w,16)) for w in old['words'])
  j,info,vis,section,value,nbytes=sym;assert cstr(data(4),j)==label.encode() and (j,info,vis,section,value,nbytes)==(4+9*i,18,0,1,offset,length)
  offset+=length
  # All-input ordered expression refinement using structural tuples as intern keys.
  ids={('arg',0):0,('arg',1):1}
  def intern(k,a,b):
   pair=(k,a,b)
   if pair not in ids:ids[pair]=len(ids)
   return ids[pair]
  vals=[0,1]
  for k,a,b in s['ops']:vals.append(intern(k,vals[a],vals[b]))
  regs={0:0,1:1};words=list(x[0] for x in struct.iter_unpack('<I',code));assert words[-1]==0xd65f03c0
  for i,w in enumerate(words[:-1]):
   if w&0xffe0ffff==0xaa0003e0:assert i==len(words)-2;regs[0]=regs[(w>>16)&31]
   else:
    op=opcodes[w&0xffe0fc00];a=(w>>5)&31;b=(w>>16)&31;dst=w&31;assert dst in (0,1,9,10,11,12,13,14,15);regs[dst]=intern(op,regs[a],regs[b])
  assert regs[0]==vals[s['result']]
 assert offset==ts and data(4)==b'\0$x\0'+b''.join(x['alias'].encode()+b'\0' for x in row['aliases'])
 f=(D/(name+'.fixture')).read_bytes();count=n*57;assert sha(f)==row['fixture_sha256'] and f[:24]==b'HIA64DAG'+struct.pack('<QQ',count,n)
 k=0
 for idx,a,b,z0,z1,z2,z3,expected in struct.iter_unpack('<8Q',f[24:]):
  assert idx==k//57 and z0==z1==z2==z3==0;s=part[idx];k+=1
  values=[a,b]
  for op,l,u in s['ops']:values.append(calc(op,values[l],values[u]))
  assert values[s['result']]==expected;total+=1
 assert k==count
 terminal(row['target'],'target_'+name);assert row['target']['stdout']==f'READY exact guest caps\nPASS rows={count} native_calls={count} full_loaded_text_equal=1 ABI=1\n'
 l=row['link'];e=(D/(name+'.observer')).read_bytes();assert sha(e)==l['linked_executable_sha256'] and e[l['linked_text_file_offset']:l['linked_text_file_offset']+l['text_bytes']]==text and l['relocations']==0 and l['all_exact_function_spans']==n
 assert l==json.loads((D/(name+'.link.json')).read_bytes())
for x in r['actual_atomic_refusals']:container(x['receipt'],'refuse_'+x['name'],False)
packet,obj=container(r['actual_repeat'],'repeat_first',True);first=r['actual_objects'][0];assert packet==(D/('serialize_'+first['name'])/'input').read_bytes() and obj==(D/(first['name']+'.o')).read_bytes()
assert covered==set(prev) and len(covered)==194 and len(aliases)==194 and total==r['actual_target_calls'] and maxn==16 and maxtext==2464
out={'report_sha256':sha((D/'REPORT.json').read_bytes()),'independent_exact_ELF_objects':len(r['actual_objects']),'independent_all_input_DAG_proof_occurrences':total//57,'unique_source_proofs':len(covered),'max_exports_observed':maxn,'maximum_text_bytes_observed':maxtext,'independent_target_fixture_rows':total,'actual_raw_dual_cap_receipts':2*len(r['actual_objects'])+len(r['actual_atomic_refusals'])+1,'atomic_refusals':len(r['actual_atomic_refusals']),'source_identity':identity,'physical':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))
