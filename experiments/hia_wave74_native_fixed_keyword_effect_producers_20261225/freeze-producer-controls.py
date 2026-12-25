"""Mechanical fixed input/independent expected output and concrete data-only controls.
No project imports, lowered source or native execution. Synthetic valid controls labelled.
"""
from pathlib import Path
import gzip,json,hashlib,struct
W=Path(__file__).resolve().parent;D=W.parent/'hia-wave72-native-fixed-source-transforms-prep/actual-original-pure-source-first';H=lambda b:hashlib.sha256(b).hexdigest()
wraw=(W/'PRODUCER-WITNESSES.json').read_bytes();assert H(wraw)=='f87ffceb9d88b8716aca82b2501bfc6986c6e887c404ebe042ee717d552f3bfd';w=json.loads(wraw)
kw=(W/'RAW-ORIGINAL-KEYWORD-TABLE.bin').read_bytes();em=(W/'RAW-ORIGINAL-EFFECT-MASK-TABLE.bin').read_bytes();pre=(W/'FIXED-ORIGINAL-KEYWORD-PRELUDE.bin').read_bytes();effect=(W/'FIXED-ORIGINAL-EFFECT-LITERAL.bin').read_bytes()
assert (H(kw),H(em),H(pre),H(effect))==('1923c337f68372fbbb8cabaf402c779fa74ddfd39509febbf0d65643d813bce0','05338c2762b863082d608b9f4ee92a2a312b7650702af759b36478075ec46c63','c459de05b90bca44e8d8b26af61abb34ae3b9ad9293602919196765bbf7109f3','74acd3cdc7f012ffc35308d5bdc9d88028c1a0b6665986813585a6af1468f87f')
MAGIC=int.from_bytes(b'HIATXP01','little');FAIL=0xfffffffd;CAP=1048576

def packet(mode,table=kw,masks=em):
 f=pre if mode==0 else effect;m=b'' if mode==0 else masks
 return struct.pack('<16Q',MAGIC,1,mode,103,48,len(table),len(m)//16,16,len(m),len(f),*([0]*6))+table+m+f

def witness(mode,p):
 h=struct.unpack_from('<16Q',p);k=p[128:128+h[5]];m=p[128+h[5]:128+h[5]+h[8]];f=p[128+h[5]+h[8]:];words=[]
 for token,n,s in struct.iter_unpack('<2Q32s',k):
  assert 1<=n<=32 and s[n:]==bytes(32-n);words.append((s[:n],token))
 assert len(words)==103 and [v for _,v in words]==list(range(300,403)) and len({raw for raw,_ in words})==103
 if mode==0:
  o=bytearray(f);lengths=sorted({len(raw)for raw,_ in words})
  for n in lengths:
   o.extend(f'    if size == {n}:\n'.encode())
   for raw,token in words:
    if len(raw)!=n:continue
    packed=[int.from_bytes(raw[i:i+8].ljust(8,b'\0'),'little')for i in range(0,n,8)];cond=' and '.join(f'{a} == {b}'for a,b in zip('abcd',packed));o.extend(f'        result = choose({cond}, {token}, result)\n'.encode())
   o.extend(b'        return result\n')
  o.extend(b'    return result\n');groups=len(lengths);count=len(words)
 else:
  name={k:v for k,v in words};masks=dict(struct.iter_unpack('<2Q',m));assert len(masks)==27 and all(0<=v<=15 and 300<=k<=402 for k,v in masks.items());start=name[b'const'];end=max(name[b'chain.head_mut'],*masks);o=bytearray(f);o.extend(b'\ndef instruction_effects(op:u64) -> u64:\n');groups=0
  for a in range(start,end+1,16):
   b=min(a+15,end);v=sum(masks.get(j,0)<<(4*(j-a))for j in range(a,b+1));o.extend(f'    if op >= {a} and op <= {b}:\n        return ({v} >> ((op - {a}) * 4)) & 15\n'.encode());groups+=1
  o.extend(b'    return 0\n');count=len(masks)
 return struct.pack('<8Q',MAGIC,1,mode,len(o),groups,count,0,0)+o
src=[packet(i)for i in (0,1)];out=[witness(i,src[i])for i in (0,1)];
for i,name in enumerate(('ACTUAL-KEYWORD-PRODUCER.bin.gz','ACTUAL-EFFECT-PRODUCER.bin.gz')):assert out[i][64:]==gzip.decompress((D/name).read_bytes())
controls=[];seen=set()
def control(label,mode,patches=(),cut=0,extra=b'',capacity=None,positive=False,workspace=16,synthetic=False):
 b=bytearray(src[mode]);ps=[]
 for off,val in patches:
  if type(val)is int:val=struct.pack('<Q',val)
  assert 0<=off and off+len(val)<=len(b);b[off:off+len(val)]=val;ps.append([off,val.hex()])
 if cut:del b[-cut:]
 b=bytes(b)+extra;want=witness(mode,b)if positive else None;cap=capacity if capacity is not None else len(want)+17 if positive else len(out[mode])+17
 assert not positive or cap>=len(want);ident=(H(b),cap,workspace);assert ident not in seen;seen.add(ident)
 controls.append({'label':label,'mode':mode,'patches':ps,'cut':cut,'extra_hex':extra.hex(),'capacity':cap,'workspace':workspace,'packet_bytes':len(b),'packet_sha256':H(b),'positive':positive,'synthetic_valid':synthetic,'expected_status':len(want)if positive else FAIL,'expected_output_sha256':H(want)if positive else None,'expected_full_output_sha256':H((want+b'\xa5'*(cap-len(want)))if positive else b'\xa5'*cap),'expected_workspace_sha256':H(b'\x6b'*workspace)})
for mode in (0,1):
 prelabel='keyword'if mode==0 else 'effect'
 for name,off,v in [('magic',0,0),('version',8,2),('mode',16,2),('keyword-count',24,104),('keyword-stride',32,56),('keyword-bytes',40,4943),('effect-count',48,1 if mode==0 else 28),('effect-stride',56,24),('effect-bytes',64,1 if mode==0 else 431),('literal-extent',72,556 if mode==0 else 866),('reserved',80,1),('first-id',128,301),('first-name-empty',136,0),('first-name-too-long',136,33)]:control(prelabel+'-'+name,mode,[(off,v)])
 control(prelabel+'-short-header',mode,cut=len(src[mode])-127);control(prelabel+'-short-input',mode,cut=1);control(prelabel+'-extra-input',mode,extra=b'\0');control(prelabel+'-NUL',mode,[(144,b'\0')]);control(prelabel+'-non-ASCII',mode,[(144,b'\xff')]);control(prelabel+'-first-padding',mode,[(144+len('hia-asm.v1'),b'X')]);control(prelabel+'-forbidden-numeric-prefix',mode,[(144,b'v1')]);control(prelabel+'-duplicate-name',mode,[(128+48+8,struct.pack('<Q',len('hia-asm.v1'))+b'hia-asm.v1'.ljust(32,b'\0'))]);control(prelabel+'-output-short',mode,capacity=len(out[mode])-1);control(prelabel+'-output-over-cap',mode,capacity=CAP+1);control(prelabel+'-workspace-short',mode,workspace=15);control(prelabel+'-workspace-long',mode,workspace=65)
 control(prelabel+'-exact',mode,capacity=len(out[mode]),positive=True);control(prelabel+'-tail-one',mode,capacity=len(out[mode])+1,positive=True);control(prelabel+'-max-tail',mode,capacity=CAP,positive=True);control(prelabel+'-workspace64',mode,workspace=64,positive=True)
eoff=128+4944;first=struct.unpack_from('<Q',em)[0];control('effect-mask16',1,[(eoff+8,16)]);control('effect-id-outside-vocabulary',1,[(eoff,403)]);control('effect-duplicate-id',1,[(eoff+16,first)])
# Explicitly isolated bounded valid packing controls, not original raw corpus.
control('synthetic-keyword-32-byte-full-four-words',0,[(136,struct.pack('<Q',32)+b'abcdefghijklmnopqrstuvwxzyABCDEF')],positive=True,synthetic=True)
control('synthetic-effect-first-mask15',1,[(eoff+8,15)],positive=True,synthetic=True)
report={'status':'SOURCE_ONLY_EXACT_ORIGINAL_PRODUCER_PACKETS_AND_CONCRETE_CONTROLS','previous_witness_sha256':H(wraw),'actual_original_packets':[{'mode':i,'packet_sha256':H(src[i]),'packet_bytes':len(src[i]),'expected_output_sha256':H(out[i]),'expected_output_bytes':len(out[i]),'expected_body_sha256':H(out[i][64:])}for i in (0,1)],'controls':controls,'malformed':sum(not c['positive']for c in controls),'positive':sum(c['positive']for c in controls),'native_execution':False,'expected_output_selected_input':False}
for i in (0,1):
 for n,b in [(f'AUTHENTIC-MODE{i}-PACKET.bin',src[i]),(f'INDEPENDENT-EXPECTED-MODE{i}.bin',out[i])]:
  f=W/n;assert not f.exists();f.write_bytes(b);print(n,len(b),H(b))
f=W/'FROZEN-PRODUCER-CONTROLS.json';assert not f.exists();b=json.dumps(report,sort_keys=True,indent=2).encode()+b'\n';f.write_bytes(b);print(f.name,len(b),H(b),report['malformed'],report['positive'])
