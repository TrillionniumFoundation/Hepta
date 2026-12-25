"""Freeze disjoint original-final byte partition, source-only envelope reference."""
import collections,gzip,hashlib,json,re,struct,sys
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave33-operation-envelope-joint/source'
H=lambda b:hashlib.sha256(b).hexdigest()
CANON=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
raw=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-CORE.json.gz').read_bytes());assert len(raw)==1170914 and H(raw)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
sys.path.insert(0,str(R));from hepta.hia_program import verify_program
p=verify_program(raw);assert p.canonical_bytes==raw
doc=json.loads(raw);assert CANON(doc)==raw and doc['schema']=='hepta.hia.program.v9' and doc['module']=='selfhost'
FBT=ROOT/'hia-wave43-postfold-final-fragment-prep/actual-proof';fbt_concat=gzip.decompress((FBT/'NATIVE-FRAGMENTS.bin.gz').read_bytes());fbt_rows_raw=gzip.decompress((FBT/'ROWS.json.gz').read_bytes());assert H(fbt_concat)=='eaf5ef293a5db87fdc4e76636cd8857ee1b0d02e4d85160d4541c4f5e102a347' and H(fbt_rows_raw)=='e4abef21b023cd8690610eb0340670286d7fe4acbc787e8edd45ba18a8dc2cc0'
fbt_rows=[r for r in json.loads(fbt_rows_raw) if r['kind']=='actual'];assert len(fbt_rows)==1520 and len(fbt_concat)==380073
MAGIC=int.from_bytes(b'HIAFEN01','little');PARAM_TYPES={1:'u64',5:'bool',6:'readbuf',7:'mutbuf'};RETURN_TYPES={1:'u64',3:'u32'};PARAM_CODE={v:k for k,v in PARAM_TYPES.items()};RETURN_CODE={v:k for k,v in RETURN_TYPES.items()}
KIND={'module-begin':1,'module-end':2,'function-begin':3,'function-end':4,'block-begin':5,'ops-end':6,'block-end':7,'op-comma':8}
def ident(s,pre,bound):
    assert re.fullmatch(pre+'(?:0|[1-9][0-9]*)',s);n=int(s[1:]);assert n<bound;return n+1
def packet(kind,fi=0,bi=0,ordinal=0,params=(),ret=0,effects=0,entry=0):
    return struct.pack('<12Q',MAGIC,1,KIND[kind],fi,bi,ordinal,len(params),ret,effects,entry,0,0)+b''.join(struct.pack('<2Q',*x) for x in params)
def reference(frame):
    if not 96<=len(frame)<=352 or len(frame)%8:return None
    magic,ver,k,f,b,i,n,t,e,entry,res0,res1=struct.unpack_from('<12Q',frame)
    if (magic,ver,res0,res1)!=(MAGIC,1,0,0) or n>16 or len(frame)!=96+16*n:return None
    if k in (1,2):
        if any((f,b,i,n,t,e,entry)):return None
        x=CANON({'functions':[],'module':'selfhost','schema':'hepta.hia.program.v9'});cut=x.index(b']')
        return x[:cut] if k==1 else x[cut:]
    if not 1<=f<=126:return None
    if k in (3,4):
        if b or i!=f:return None
        if k==3:
            if any((n,t,e,entry)):return None
            return (b',' if i>1 else b'')+CANON({'blocks':[]})[:-2]
        if t not in RETURN_TYPES or (e,entry)!=(14,1):return None
        entries=list(struct.iter_unpack('<2Q',frame[96:]));assert len(entries)==n
        if len({s for s,t in entries})!=n or any(not 1<=s<=2048 or t not in PARAM_TYPES for s,t in entries):return None
        meta={'effects':['read','write','trap'],'entry':'b0','name':'f'+str(f-1),'params':[{'name':'v'+str(v-1),'type':PARAM_TYPES[c]} for v,c in entries],'returns':[RETURN_TYPES[t]]}
        return b'],'+CANON(meta)[1:]
    if k not in (5,6,7,8) or not 1<=b<=256 or not 1<=i<=256 or any((n,t,e,entry)):return None
    if k==5:return (b',' if i>1 else b'')+CANON({'id':'b'+str(b-1),'ops':[]})[:-2]
    if k==6:return b'],'
    if k==7:return b'}'
    if i<2:return None
    return b','
rows=[];partition=[];pos=0;owner_offsets={'fen':0,'fop':0,'fbt':0};owner_rows=collections.Counter();kind_count=collections.Counter();kind_bytes=collections.Counter();source_params=collections.Counter();source_returns=collections.Counter();max_op=0
def part(owner,label,want):
    global pos
    offset=pos;assert raw[offset:offset+len(want)]==want,(owner,label,offset,want[:50],raw[offset:offset+50])
    idx=owner_rows[owner];concat_off=owner_offsets[owner]
    r={'owner':owner,'label':label,'raw_offset':offset,'bytes':len(want),'sha256':H(want),'owner_row':idx,'owner_concat_offset':concat_off};partition.append(r)
    pos+=len(want);owner_offsets[owner]+=len(want);owner_rows[owner]+=1;return r
def emit(kind,label,frame,want):
    assert reference(frame)==want and len(frame)<=352 and len(want)<=4096
    r=part('fen',label,want);rows.append({'label':label,'kind':kind,'packet_hex':frame.hex(),'packet_sha256':H(frame),'expected_hex':want.hex(),'expected_sha256':H(want),'expected_bytes':len(want),'raw_fragment_offset':r['raw_offset'],'native_concat_offset':r['owner_concat_offset']})
    kind_count[kind]+=1;kind_bytes[kind]+=len(want)
module_skeleton=CANON({'functions':[],'module':doc['module'],'schema':doc['schema']});cut=module_skeleton.index(b']')
emit('module-begin','module/begin',packet('module-begin'),module_skeleton[:cut])
for fi,fn in enumerate(doc['functions'],1):
    assert ident(fn['name'],'f',126)==fi and fn['effects']==['read','write','trap'] and fn['entry']=='b0'
    emit('function-begin',fn['name']+'/begin',packet('function-begin',fi,0,fi),(b',' if fi>1 else b'')+CANON({'blocks':[]})[:-2])
    for ordinal,blk in enumerate(fn['blocks'],1):
        bi=ident(blk['id'],'b',256);label=fn['name']+'/'+blk['id']
        emit('block-begin',label+'/begin',packet('block-begin',fi,bi,ordinal),(b',' if ordinal>1 else b'')+CANON({'id':blk['id'],'ops':[]})[:-2])
        max_op=max(max_op,len(blk['ops']))
        for j,op in enumerate(blk['ops'],1):
            if j>1:
                emit('op-comma',label+'/op'+str(j-1)+'/comma',packet('op-comma',fi,bi,j),b',')
            part('fop',label+'/op'+str(j-1),CANON(op))
        emit('ops-end',label+'/ops-end',packet('ops-end',fi,bi,ordinal),b'],')
        want=CANON({'params':blk['params'],'term':blk['term']})[1:-1]
        idx=owner_rows['fbt'];offset=owner_offsets['fbt'];native=fbt_concat[offset:offset+len(want)];obs=fbt_rows[idx]
        assert native==want and obs['label']==label and obs['raw_fragment_offset']==pos and obs['actual_output_sha256']==H(native) and obs['actual_status']==obs['actual_output_bytes']==len(want)
        part('fbt',label,native)
        emit('block-end',label+'/end',packet('block-end',fi,bi,ordinal),b'}')
    params=[(ident(p['name'],'v',2048),PARAM_CODE[p['type']]) for p in fn['params']];assert len(fn['returns'])==1
    source_params.update(p['type'] for p in fn['params']);source_returns.update(fn['returns'])
    want=b'],'+CANON({k:v for k,v in fn.items() if k!='blocks'})[1:]
    emit('function-end',fn['name']+'/end',packet('function-end',fi,0,fi,params,RETURN_CODE[fn['returns'][0]],14,1),want)
emit('module-end','module/end',packet('module-end'),module_skeleton[cut:])
assert pos==len(raw) and len(doc['functions'])==126 and owner_rows=={'fen':11456,'fop':8057,'fbt':1520} and owner_offsets=={'fen':65238,'fop':725603,'fbt':380073}
assert len(rows)==11456 and sum(kind_bytes.values())==65238 and kind_count=={'module-begin':1,'module-end':1,'function-begin':126,'function-end':126,'block-begin':1520,'ops-end':1520,'block-end':1520,'op-comma':6642}
assert all(r['raw_offset']==sum(x['bytes'] for x in partition[max(0,i-1):i])+ (partition[i-1]['raw_offset'] if i else 0) for i,r in enumerate(partition))
def record(label,frame,want):
    assert reference(frame)==want
    return {'label':label,'kind':'format-boundary','packet_hex':frame.hex(),'packet_sha256':H(frame),'expected_hex':want.hex(),'expected_sha256':H(want),'expected_bytes':len(want)}
names=[1,10,11,100,101,1000,1001,2048,2,3,4,5,6,7,8,9];pars=[(v,list(PARAM_TYPES)[i%4]) for i,v in enumerate(names)]
boundary_frames=[
    ('module-begin',packet('module-begin')),('module-end',packet('module-end')),
    ('function-first',packet('function-begin',1,0,1)),('function-last',packet('function-begin',126,0,126)),
    ('function-empty-u32',packet('function-end',1,0,1,(),3,14,1)),
    ('function-max-u64',packet('function-end',126,0,126,pars,1,14,1)),
    ('function-max-u32',packet('function-end',126,0,126,pars,3,14,1)),
    ('block-first-max-id',packet('block-begin',126,256,1)),('block-last-max-ordinal',packet('block-begin',1,1,256)),
    ('ops-end-max',packet('ops-end',126,256,256)),('block-end-max',packet('block-end',126,256,256)),
    ('op-comma-min',packet('op-comma',1,1,2)),('op-comma-max',packet('op-comma',126,256,256))]
boundaries=[record(name,frame,reference(frame)) for name,frame in boundary_frames]
def alter(frame,word,val):
    z=bytearray(frame);struct.pack_into('<Q',z,8*word,val);return bytes(z)
def invalid(label,frame,oc=4096,wc=4096):
    assert reference(frame) is None or oc>4096 or wc>4096
    controls.append({'label':label,'packet_hex':frame.hex(),'packet_sha256':H(frame),'output_capacity':oc,'workspace_capacity':wc,'expected_status':0xffffffff,'expected_untouched':True})
controls=[];mod=packet('module-begin');fun=packet('function-begin',1,0,1);base=packet('function-end',126,0,126,pars,1,14,1);block=packet('block-begin',126,256,256);comma=packet('op-comma',126,256,256)
for name,ix,vals in [('magic',0,[0,MAGIC^1]),('version',1,[0,2]),('kind',2,[0,9,2**64-1]),('function',3,[0,127,2**64-1]),('function-block-id',4,[1,2**64-1]),('function-ordinal',5,[0,1,127]),('param-count',6,[17,2**64-1]),('return',7,[0,2,5,7,2**64-1]),('effects',8,[0,1,15,2**64-1]),('entry',9,[0,2,257]),('reserved0',10,[1,2**64-1]),('reserved1',11,[1,2**64-1]),('param-slot',12,[0,2049,2**64-1]),('param-type',13,[0,2,3,16]),('duplicate-param',14,[1])]:
    for val in vals:invalid(name+'-'+str(val),alter(base,ix,val))
for b,lab,fields in [(mod,'module',range(3,10)),(fun,'function-begin',(4,6,7,8,9)),(block,'block',(6,7,8,9)),(comma,'comma',(6,7,8,9))]:
    for ix in fields:invalid(lab+'-unused-'+str(ix),alter(b,ix,1))
for val in (0,257,2**64-1):invalid('block-id-'+str(val),alter(block,4,val));invalid('block-ordinal-'+str(val),alter(block,5,val))
invalid('comma-first',alter(comma,5,1))
for n in (0,1,95,96,351):invalid('trunc-'+str(n),base[:n])
invalid('trailing-byte',base+b'\0');invalid('trailing-word',mod+b'\0'*8)
invalid('output-over-cap',base,4097,0);invalid('workspace-over-cap',base,4096,4097)
for row in boundaries:
    frame=bytes.fromhex(row['packet_hex']);want=bytes.fromhex(row['expected_hex'])
    for oc in sorted({0,len(want)-1}):
        controls.append({'label':row['label']+'-short-'+str(oc),'packet_hex':frame.hex(),'packet_sha256':H(frame),'output_capacity':oc,'workspace_capacity':0,'expected_status':0xfffffffe,'expected_untouched':True})
summary={'status':'HOST_REFERENCE_DISJOINT_FINAL_GRAPH_PARTITION_ONLY_NATIVE_NOT_COMPILED_OR_EXECUTED','input_final_core_sha256':H(raw),'input_final_core_bytes':len(raw),'original_public_verifier_canonical_exact':True,'actual_function_count':126,'actual_block_count':1520,'actual_op_count':8057,'actual_op_max_per_block':max_op,'actual_function_parameter_types':dict(source_params),'actual_function_return_types':dict(source_returns),'three_owner_fragment_counts':dict(owner_rows),'three_owner_exact_total_bytes':owner_offsets,'envelope_kind_counts':dict(kind_count),'envelope_kind_bytes':dict(kind_bytes),'envelope_max_packet_bytes':max(len(bytes.fromhex(r['packet_hex'])) for r in rows),'envelope_max_output_bytes':max(r['expected_bytes'] for r in rows),'packet_bound_bytes':352,'output_workspace_bound_bytes':4096,'actual_prior_native_fbt_concat_sha256':H(fbt_concat),'actual_prior_native_fbt_rows_sha256':H(fbt_rows_raw),'all_original_byte_offsets_contiguous_disjoint':True,'all_original_byte_extents_matched_exact':True,'actual_prior_native_fbt_bytes_bound':True,'format_boundary_positives':len(boundaries),'refusal_controls':len(controls)}
corpus={**summary,'envelope_rows':rows,'format_boundaries':boundaries,'controls':controls};cd=CANON(corpus);cz=gzip.compress(cd,compresslevel=9,mtime=0);(W/'ENVELOPE-CORPUS.json.gz').write_bytes(cz)
pd=CANON({'status':'EXACT_DISJOINT_FINAL_BYTE_PARTITION_HOST_REFERENCE','original_sha256':H(raw),'original_bytes':len(raw),'owner_counts':dict(owner_rows),'owner_bytes':owner_offsets,'sequence':partition});pz=gzip.compress(pd,compresslevel=9,mtime=0);(W/'DISJOINT-PARTITION.json.gz').write_bytes(pz)
summary.update(envelope_corpus_raw_sha256=H(cd),envelope_corpus_gzip_sha256=H(cz),envelope_corpus_gzip_bytes=len(cz),partition_raw_sha256=H(pd),partition_gzip_sha256=H(pz),partition_gzip_bytes=len(pz))
(W/'CORPUS-SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
