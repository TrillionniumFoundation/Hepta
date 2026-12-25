"""Freeze exact postfold original compiler graph corpus; host reference only."""
import collections,gzip,hashlib,json,re,struct,sys
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave33-operation-envelope-joint/source'
H=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-CORE.json.gz').read_bytes())
assert H(raw)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and len(raw)==1170914
sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
checked=verify_program(raw);assert checked.canonical_bytes==raw and checked.sha256==H(raw)
MAGIC=int.from_bytes(b'HIAFBT01','little');TYPES={1:'u64',5:'bool',6:'readbuf',7:'mutbuf'};codes={v:k for k,v in TYPES.items()}
TERMS={'ret':1,'jump':2,'branch':3}
CANON=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
doc=json.loads(raw);assert CANON(doc)==raw
def ident(s,prefix,max_nr):
    assert re.fullmatch(prefix+'(?:0|[1-9][0-9]*)',s)
    number=int(s[1:]);assert 0<=number<max_nr;return number+1
def v(s):return ident(s,'v',2048)
def b(s):return ident(s,'b',256)
def f(s):return ident(s,'f',126)
def pack(func,block,params,term):
    p=[(v(x['name']),codes[x['type']]) for x in params];k=TERMS[term['op']]
    if k==1:c=d0=d1=0;a0=[v(x) for x in term['values']];a1=[]
    elif k==2:c=d1=0;d0=b(term['target']);a0=[v(x) for x in term['args']];a1=[]
    else:c=v(term['cond']);d0=b(term['then']['target']);d1=b(term['else']['target']);a0=[v(x) for x in term['then']['args']];a1=[v(x) for x in term['else']['args']]
    return struct.pack('<12Q',MAGIC,1,f(func),b(block),len(p),k,c,d0,d1,len(a0),len(a1),0)+b''.join(struct.pack('<2Q',*x) for x in p)+b''.join(struct.pack('<Q',x) for x in a0+a1)
def expected(params,term):return CANON({'params':params,'term':term})[1:-1]
def decode_reference(frame):
    # Structurally reject before obtaining variable packet spans. This is an
    # independent host parser/formatter, not the implementation under test.
    if not 96<=len(frame)<=608 or len(frame)%8:return None
    m,ver,fi,bi,np,k,c,d0,d1,n0,n1,res=struct.unpack_from('<12Q',frame)
    if (m,ver,res)!=(MAGIC,1,0) or not (1<=fi<=126 and 1<=bi<=256):return None
    if max(np,n0,n1)>16 or len(frame)!=96+16*np+8*(n0+n1):return None
    entries=list(struct.iter_unpack('<2Q',frame[96:96+16*np]));a0=struct.unpack_from('<'+str(n0)+'Q',frame,96+16*np);a1=struct.unpack_from('<'+str(n1)+'Q',frame,96+16*np+8*n0)
    if len({x for x,t in entries})!=np or any(not 1<=x<=2048 or t not in TYPES for x,t in entries) or any(not 1<=x<=2048 for x in a0+a1):return None
    if k==1:
        if (c,d0,d1,n0,n1)!=(0,0,0,1,0):return None
        term={'op':'ret','values':['v'+str(a0[0]-1)]}
    elif k==2:
        if c or d1 or n1 or not 1<=d0<=256:return None
        term={'op':'jump','args':['v'+str(x-1) for x in a0],'target':'b'+str(d0-1)}
    elif k==3:
        if not 1<=c<=2048 or not 1<=d0<=256 or not 1<=d1<=256:return None
        term={'op':'branch','cond':'v'+str(c-1),'then':{'args':['v'+str(x-1) for x in a0],'target':'b'+str(d0-1)},'else':{'args':['v'+str(x-1) for x in a1],'target':'b'+str(d1-1)}}
    else:return None
    return expected([{'name':'v'+str(x-1),'type':TYPES[t]} for x,t in entries],term)
def record(name,frame,want,kind='actual'):
    return {'label':name,'kind':kind,'packet_hex':frame.hex(),'packet_sha256':H(frame),'expected_hex':want.hex(),'expected_sha256':H(want),'expected_bytes':len(want)}
rows=[];terms=collections.Counter();types=collections.Counter();pos=0;recomposed=bytearray();op_count=0
assert len(doc['functions'])==126
for fn in doc['functions']:
    blocks={x['id']:x for x in fn['blocks']};slots={x['name']:x['type'] for x in fn['params']}
    for blk in fn['blocks']:
        for p in blk['params']+[p for op in blk['ops'] for p in op['out']]:slots[p['name']]=p['type']
    for blk in fn['blocks']:
        term=blk['term'];k=term['op'];terms[k]+=1;types.update(p['type'] for p in blk['params']);op_count+=len(blk['ops'])
        if k=='branch':assert slots[term['cond']]=='bool';edges=(term['then'],term['else'])
        elif k=='jump':edges=(term,)
        else:assert len(term['values'])==len(fn['returns'])==1 and [slots[vv] for vv in term['values']]==fn['returns'];edges=()
        for edge in edges:assert [slots[vv] for vv in edge['args']]==[p['type'] for p in blocks[edge['target']]['params']]
        frame=pack(fn['name'],blk['id'],blk['params'],term);want=expected(blk['params'],term)
        assert decode_reference(frame)==want and len(frame)<=608 and len(want)<=4096
        # The exact canonical block suffix must be present in its own original
        # raw coordinate, not just equal to a freshly rendered reference.
        original_block=CANON(blk);start=raw.find(original_block,pos);assert start>=pos
        frag_offset=start+len(original_block)-len(want)-1;assert raw[frag_offset:frag_offset+len(want)]==want and raw[frag_offset+len(want)]==125
        recomposed.extend(raw[pos:frag_offset]);recomposed.extend(want);pos=frag_offset+len(want)
        row=record(fn['name']+'/'+blk['id'],frame,want);row['raw_fragment_offset']=frag_offset;rows.append(row)
recomposed.extend(raw[pos:]);assert bytes(recomposed)==raw and len(rows)==1520 and op_count==8057 and terms=={'branch':680,'ret':404,'jump':436}
# Synthetic representation only: no semantic or executable qualification.
names=['v'+str(x) for x in (0,9,10,99,100,999,1000,2047,1,2,3,4,5,6,7,8)]
params=[{'name':n,'type':list(TYPES.values())[i%4]} for i,n in enumerate(names)]
positive_specs=[
    ('max-branch', 'f125','b255',params,{'op':'branch','cond':'v2047','then':{'target':'b255','args':names},'else':{'target':'b0','args':names[::-1]}}),
    ('empty-branch','f0','b0',[],{'op':'branch','cond':'v0','then':{'target':'b0','args':[]},'else':{'target':'b0','args':[]}}),
    ('max-jump-repeat','f125','b255',params,{'op':'jump','target':'b255','args':['v2047']*16}),
    ('empty-jump','f0','b0',[],{'op':'jump','target':'b0','args':[]}),
    ('ret-max-decimal','f125','b255',[],{'op':'ret','values':['v2047']}),
]
for tag,fi,bi,p,t in positive_specs:
    frame=pack(fi,bi,p,t);want=expected(p,t);assert decode_reference(frame)==want
    rows.append(record(tag,frame,want,'format-boundary'))
def alter(frame,word,val):
    z=bytearray(frame);struct.pack_into('<Q',z,8*word,val);return bytes(z)
base=pack(*positive_specs[0][1:]);ret=pack(*positive_specs[-1][1:]);jump=pack(*positive_specs[3][1:])
controls=[]
def invalid(label,frame,oc=4096,wc=4096):
    assert decode_reference(frame) is None or oc>4096 or wc>4096
    controls.append({'label':label,'packet_hex':frame.hex(),'packet_sha256':H(frame),'output_capacity':oc,'workspace_capacity':wc,'expected_status':0xffffffff,'expected_untouched':True})
for field,ix,cases in [('magic',0,[0,MAGIC^1]),('version',1,[0,2]),('function',2,[0,127,2**64-1]),('block',3,[0,257]),('params',4,[17,2**64-1]),('term-kind',5,[0,4,2**64-1]),('condition',6,[0,2049]),('then-destination',7,[0,257]),('else-destination',8,[0,257]),('first-count',9,[17,2**64-1]),('second-count',10,[17,2**64-1]),('reserved',11,[1,2**64-1]),('first-param-slot',12,[0,2049]),('first-param-type',13,[0,2,16]),('second-param-duplicate',14,[1]),('first-argument',44,[0,2049]),('last-argument',75,[0,2049])]:
    for val in cases:invalid(field+'-'+str(val),alter(base,ix,val))
for field,ix in [('ret-condition',6),('ret-d0',7),('ret-d1',8),('ret-second-count',10),('jump-condition',6),('jump-d1',8),('jump-second-count',10)]:
    invalid(field,alter(ret if field.startswith('ret') else jump,ix,1))
invalid('ret-zero-values',alter(ret[:-8],9,0))
for n in (0,1,95,96,607):invalid('trunc-'+str(n),base[:n])
invalid('trailing-byte',base+b'\0');invalid('trailing-word',jump+b'\0'*8)
invalid('output-over-cap',base,4097,0);invalid('workspace-over-cap',base,4096,4097)
for row in rows[-5:]:
    frame=bytes.fromhex(row['packet_hex']);want=bytes.fromhex(row['expected_hex'])
    for oc in (0,1,len(want)-1):
        controls.append({'label':row['label']+'-short-'+str(oc),'packet_hex':frame.hex(),'packet_sha256':H(frame),'output_capacity':oc,'workspace_capacity':0,'expected_status':0xfffffffe,'expected_untouched':True})
report={'status':'HOST_REFERENCE_CORPUS_ONLY_NATIVE_NOT_COMPILED_OR_EXECUTED','input_final_core_sha256':H(raw),'input_final_core_bytes':len(raw),'full_original_public_verifier_canonical_exact':True,'actual_function_count':126,'actual_block_count':1520,'actual_operation_count':op_count,'actual_term_counts':dict(terms),'actual_param_types':dict(types),'actual_fragment_bytes':sum(x['expected_bytes'] for x in rows[:1520]),'actual_recomposition_matches_raw_core_exact':True,'max_actual_packet_bytes':max(len(bytes.fromhex(x['packet_hex'])) for x in rows[:1520]),'max_actual_fragment_bytes':max(x['expected_bytes'] for x in rows[:1520]),'bounded_packet_bytes':608,'bounded_output_workspace_bytes':4096,'positive_format_controls':len(positive_specs),'refusal_controls':len(controls),'rows':rows,'controls':controls}
data=CANON(report);gz=gzip.compress(data,compresslevel=9,mtime=0);(W/'CORPUS.json.gz').write_bytes(gz)
summary={k:v for k,v in report.items() if k not in ('rows','controls')};summary.update(corpus_raw_sha256=H(data),corpus_gzip_sha256=H(gz),corpus_gzip_bytes=len(gz));(W/'CORPUS-SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
