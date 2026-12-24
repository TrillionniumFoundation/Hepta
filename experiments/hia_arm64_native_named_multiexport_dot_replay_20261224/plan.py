"""Replay exact #1723 raw native planner/fixture custody without Z3."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,itertools,json,random,struct,zipfile
from pathlib import Path
from hepta.hia_program import verify_program
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
MASK=(1<<64)-1
PINS={'evidence/PUBLIC_SUMMARY.json':'0f9de86fdd64e87018055e11409a7b35d689411a4e15308ff337b37516a02c4e','evidence/ACTUAL.json.gz':'7ea2712427f968b3e1d40db7232a810fcf15ba9540725f987c4d5c327bd1cd29','evidence/ACTUAL_RETAINED_EVIDENCE.zip':'a9f6055f08172f199670107d76810bb88cec0515d0f2230e7139073092ac621e','run_actual.py':'6ba2b20e764d3bf0774939dadf202fa9ff9e56436ff54ab33e5eb525200cac27','readback.py':'aff8eb7e871ff194a52e86a7c8c40dad9c5051529ce797523cdab9cef8186855'}
PARTIAL={'run_named.py':'2249f998d555b9c569cfad8e3a8fea3e25f1f7d76096a9c3eacc0806e24b407e','evidence/partial-readback.json':'3dc8ac9f17eac403c076908e110cb98e960bd79366e38fe3219ab1a39e2a7026','evidence/ACTUAL_PARTIAL_EVIDENCE.zip':'1fec05dfb43bfe1631fd4378ad6e93d66ef12b8b67d84ac2a906bd81f6e19427'}
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];names=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[names[a],names[b]],'out':[{'name':names[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[names[ret]]}}]}]})
def expected(ops,ret,a,b):
 v=[a,b]
 for k,x,y in ops:
  l,r=v[x],v[y];v.append((l+r,l-r,l*r,l&r,l|r,l^r)[k-1]&MASK)
 return v[ret]
def proof(row,words):
 ids={('arg',0):0,('arg',1):1}
 def node(k,a,b):
  t=(k,a,b)
  if t not in ids:ids[t]=len(ids)
  return ids[t]
 vals=[0,1]
 for k,a,b in row['ops']:vals.append(node(k,vals[a],vals[b]))
 regs={0:0,1:1};assert words[-1]==0xd65f03c0
 for i,w in enumerate(words[:-1]):
  assert 0<=w<1<<32;op=BASE[w&0xffe0fc00];d=w&31;a=(w>>5)&31;b=(w>>16)&31
  assert d<18 and b<18 and b in regs
  if a==31:assert i==len(words)-2 and op==5 and d==0;regs[0]=regs[b]
  else:assert a<18 and a in regs;regs[d]=node(op,regs[a],regs[b])
 assert regs[0]==vals[row['result']]
def select_source(root):
 p=root/'experiments/hia_arm64_authored_stream_register_dag_20261224';q=root/'experiments/hia_arm64_native_named_multiexport_elf_20261224'
 assert all(sha((p/k).read_bytes())==v for k,v in PINS.items()) and all(sha((q/k).read_bytes())==v for k,v in PARTIAL.items())
 prior=json.loads((q/'evidence/partial-readback.json').read_bytes());assert prior['actual_successful_native_serialized_objects']==30 and prior['actual_target_ABI_calls']==0 and prior['actual_first_unreleased_process']['name']=='g2-n1-a16' and not prior['actual_first_unreleased_process']['native_call_or_output']
 summary=json.loads((p/'evidence/PUBLIC_SUMMARY.json').read_bytes());raw=gzip.decompress((p/'evidence/ACTUAL.json.gz').read_bytes());assert sha(raw)=='f51700fd76f72ea944e19bb15343caf9f19b52712024e4540cb8b4e5cf8f3c99'
 g=json.loads(raw);rows=g['actual_cases'];assert len(rows)==1122 and g['actual_target_ABI_calls']==63954
 with zipfile.ZipFile(p/'evidence/ACTUAL_RETAINED_EVIDENCE.zip') as z:
  manifest=summary['actual_archive_members'];assert len(z.namelist())==len(set(z.namelist()))==len(manifest) and set(z.namelist())==set(manifest)
  for k,v in manifest.items():
   b=z.read(k);assert len(b)==v['bytes'] and sha(b)==v['sha256']
  corpus=json.loads(z.read('corpus.json'));assert sha(z.read('corpus.json'))==g['actual_target_source_corpus_sha256'] and len(corpus)==1122
  for c,r in zip(corpus,rows):
   assert all(r[k]==v for k,v in c.items()) and core_source(c['name'],c['ops'],c['result']).sha256==c['core_sha256']
  neg=0
  for batch in g['actual_planner_batches']:
   start=batch['start'];part=rows[start:start+96];prefix=f'plan-{start}/'
   payload=b'HIAASIN1'+struct.pack('<2Q',len(part),int(start==0))
   for c in part:
    enc=[op|(a<<3)|(b<<9) for op,a,b in c['ops']];payload+=struct.pack('<34Q',len(enc),c['result'],*enc,*([0]*(32-len(enc))))
   assert payload==z.read(prefix+'fixture.bin') and sha(payload)==batch['actual_fixture_sha256']
   stdout=z.read(prefix+'guest.stdout');err=z.read(prefix+'guest.stderr');gate=json.loads(z.read(prefix+'gate.json'));assert gate==batch['actual_guest_gate'] and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and not err and sha(stdout)==gate['stdout_sha256'] and sha(err)==gate['stderr_sha256']
   assert all(x['exact'] and x['soft']==x['hard'] for x in gate['actual_host_limits'].values())
   ready=b'ORIGINAL_RESOURCE_GATES_READY\n';assert stdout.startswith(ready);b=stdout[len(ready):];assert sha(b)==batch['actual_guest_body_sha256'];assert b[:8]==b'HIAASO01' and struct.unpack_from('<2Q',b,8)==(len(part),int(start==0))
   at=24
   def take(n):
    nonlocal at
    v=struct.unpack_from('<'+'Q'*n,b,at);at+=8*n;return v
   invalid=0
   for c in part:
    assert take(4)==(len(c['ops']),c['result'],18014398509477952,18014398509481983)
    words=[]
    for t in c['actual_trace']:
     before,after,word,lo,hi,*bad=take(11);assert before==t['before_live'] and after==t['after_live'] and f'{word:08x}'==t['actual_word'] and [lo,hi]==t['after_map'] and bad==[MASK]*6;invalid+=6
     if word:words.append(word)
    ln,w1,w2,bad=take(4);assert ln==c['actual_finish_words'] and bad==MASK;invalid+=1
    words.append(w1)
    if ln==2:words.append(w2)
    else:assert w2==MASK;invalid+=1
    assert [f'{w:08x}' for w in words]==c['actual_guest_words'];proof(c,words)
   if start==0:assert take(15)==(MASK,)*15;invalid+=15
   assert b[at:]==b'TEXTOK01' and invalid==batch['actual_negative_controls'];neg+=invalid
  assert neg==57140
  rng=random.Random(202612241846);cases={}
  for m in g['actual_complete_modules']:
   start=m['start'];part=rows[start:start+96];obj=Elf(z.read(f'target-{start}/actual-generated.o'),1);assert sha(obj.raw)==m['object_sha256'] and len(obj.defs)==len(part) and obj.relocs('.rela.text',obj.symbols)=={}
   fixture=bytearray()
   for i,c in enumerate(part):
    words=struct.pack('<'+'I'*len(c['actual_guest_words']),*(int(w,16) for w in c['actual_guest_words']));assert words==obj.body(c['name'])
    pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
    rows_i=[(x,y,0x123456789abcdef0,expected(c['ops'],c['result'],x,y)) for x,y in pairs]
    for x in rows_i:fixture.extend(struct.pack('<5Q',i,*x))
    cases[c['name']]=(rows_i,words,start,m['object_sha256'])
   assert sha(b'HIAWDAG1'+struct.pack('<2Q',len(part)*57,len(part))+fixture)==m['fixture_sha256']
 return rows,cases,prior

# Original #1749 deterministic packet and case plan (copied unchanged).
MAGIC=int.from_bytes(b"HIAA64M2","little")
def groups(rows,cases):
    by={c['name']:c for c in rows}
    original=['dag_100','pressure_16','dag_1','dag_1000','dag_10','pressure_9','dag_0','dag_2','dag_11','dag_111','pressure_10','dag_1110','dag_101','pressure_15','dag_99','dag_9']
    aliases=['Q','_','HiaAudit','HiaAudit_A','HiaAudit_a','HiaAudit_0','HiaAudit_00','HiaAudit_9','HiaAudit_7','HiaAudit_','HiaAudit_a0','HiaAudit_Z','HiaAudit_'+('x'*119),'HiaAudit_'+('x'*118),'HiaAudit_ab','HiaAudit_aB']
    # Exactly 128 bytes for the long names. Different name spellings are
    # explicit export labels on exact prior native leaf bodies, not claims
    # that the original source graph had those labels.
    assert max(map(len,aliases))==128
    long=['HiaLong_'+('z'*max(0,119-i))+chr(65+i) for i in range(16)]
    assert max(map(len,long))==128
    small=sorted(rows[:1114],key=lambda c:(len(c['actual_guest_words']),c['name']))[:16]
    families=[[(by[n],n) for n in original],[(by[n],alias) for n,alias in zip(original,aliases)],[(c,name) for c,name in zip(small,long)]]
    result=[]
    for g,f in enumerate(families):
        for count in (1,2,4,8,16):
            part=[({**c,'export_name':name},*cases[c['name']]) for c,name in f[:count]]
            for al in (16,32,64):result.append((f'g{g}-n{count}-a{al}',g,al,part))
    assert len(result)==45;return result
def packet(al,records,name_pool,text,reserved=(0,0)):
    return struct.pack('<8Q',MAGIC,1,len(records),al,len(text),len(name_pool),*reserved)+b''.join(struct.pack('<2Q',*r) for r in records)+name_pool+text
def wire(g,al,part):
    return packet(al,[(len(c['export_name']),len(t)) for c,rs,t,*_ in part],b''.join(c['export_name'].encode() for c,*_ in part),b''.join(t for c,rs,t,*_ in part))
def controls():
    text=bytes(8);records=[(2,4),(3,4)];b=packet(16,records,b'aAaAb',text)
    def change(off,q):
        a=bytearray(b);struct.pack_into('<Q',a,off,q);return bytes(a)
    return [(label,change(off,q),4104,8) for label,off,q in (
       ('magic',0,0),('version',8,2),('zero-count',16,0),('count17',16,17),('alignment',24,8),('empty-text',32,0),('unaligned-text',32,7),('over-text',32,2468),('empty-name-pool',40,0),('oversize-name-pool',40,257),('reserved',48,1),('relocation-extension',56,1),('name-empty',64,0),('name129',64,129),('name-over-pool',64,6),('name-sum-short',80,2),('text-size0',72,0),('text-size-unaligned',72,3),('text-size-over',72,12))]+[
       ('duplicate',packet(16,[(2,4),(2,4)],b'aAaA',text),4104,8),('numeric-start',packet(16,records,b'1AaAb',text),4104,8),('invalid-nul',packet(16,records,b'a\x00aAb',text),4104,8),('invalid-hyphen',packet(16,records,b'a-aAb',text),4104,8),('invalid-nonascii',packet(16,records,b'a\xffaAb',text),4104,8),('literal-dollar-mapping',packet(16,records,b'$xaAb',text),4104,8),
       ('truncated',b[:-1],4104,8),('trailing',b+b'x',4104,8),('oversize-packet',b+bytes(4833-len(b)),4104,8),('output-cap',b,4103,8),('workspace-cap',b,4104,7),
       ('text-sum-short',packet(16,records,b'aAaAb',bytes(12)),4104,8),
       ('object-extent-overflow',packet(16,[(128,152)]*15+[(128,184)],b''.join(('N'+str(i).zfill(2)+'x'*125).encode() for i in range(16)),bytes(2464)),4104,8)]
def exact_object(obj,al,part):
    text=b''.join(x[2] for x in part);definitions=[];off=0
    for c,rows,raw,*_ in part:
        definitions.append({'name':c['export_name'],'offset':off,'size':len(raw),'global':True});off+=len(raw)
    ref=write_elf_object(text,definitions,[],text_alignment=al);assert obj==ref
    q=Elf(obj,1);ns=[q.string(q.data(q.sections[5]),s[0]) for s in q.sections]
    assert ns==['','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack'] and [s[1] for s in q.sections]==[0,1,4,2,3,3,1]
    sorted_defs=sorted(definitions,key=lambda r:r['name'])
    syms=[('',0,0,0,0,0),('',3,0,1,0,0),('$x',0,0,1,0,0)]+[(r['name'],18,0,1,r['offset'],r['size']) for r in sorted_defs]
    assert q.by_name['.text'][1][4:6]==(64,len(text)) and q.by_name['.text'][1][8]==al and q.symbols==syms and q.relocs('.rela.text',q.symbols)=={}
    assert q.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and q.by_name['.symtab'][1][6:10]==(4,3,8,24)
    assert q.data(q.by_name['.strtab'][1])==b'\0$x\0'+b''.join(r['name'].encode()+b'\0' for r in sorted_defs)
    assert set(q.defs)=={r['name'] for r in definitions} and all(q.body(c['export_name'])==raw for c,rows,raw,*_ in part)
    assert obj[:8]==b'\x7fELF\x02\x01\x01\0' and struct.unpack_from('<HH',obj,16)==(1,183) and struct.unpack_from('<I',obj,48)[0]==0
    return {'object_sha256':sha(obj),'object_bytes':len(obj),'text_sha256':sha(text),'text_bytes':len(text),'exports_in_physical_code_order':definitions,'exports_in_native_lexical_order':[r['name'] for r in sorted_defs],'alignment':al,'actual_stock_full_object_equal':True,'relocations':0}
def fixture(part):
    return b'HIAWDAG1'+struct.pack('<2Q',57*len(part),len(part))+b''.join(struct.pack('<5Q',i,*r) for i,(c,rows,*_) in enumerate(part) for r in rows)
