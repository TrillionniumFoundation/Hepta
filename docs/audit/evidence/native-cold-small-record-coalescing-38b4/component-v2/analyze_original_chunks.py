"""Pure data attribution over the four captured original native journals."""
from pathlib import Path
import ast, bisect, collections, gzip, hashlib, json, struct, time
BASE=Path(__file__).resolve().parent
ORIG=BASE/'originals'
ROOT=Path('/tmp/runtime-aa912-journal-component-38b4-v2/source')
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def wire(value): return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def need(value,message):
    if not value: raise ValueError(message)
def fingerprint(raw):
    value=14695981039346656037; at=0
    while len(raw)-at>=8:
        value=((value^struct.unpack_from('<Q',raw,at)[0])*1099511628211)&((1<<64)-1); at+=8
    for byte in raw[at:]: value=((value^byte)*1099511628211)&((1<<64)-1)
    return value
decoder=ROOT/'tools/qualify_hia_cold_qualification_codec_lz.py'
source=decoder.read_bytes()
need(pin(source)['git_blob']=='5ee1ef7bf39559a083ce61c1777e4104442356b9','original data decoder differs')
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='decode']
need(len(nodes)==1,'unique data decoder')
namespace=dict(struct=struct,OLD=b'HIAQAZ01',NEW=b'HIAQAZ02',MAX_RAW=65504,MAX_ENCODED=65536)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(decoder),'exec'),namespace)
decode=namespace['decode']
component_raw=(ORIG/'COMPONENT-RESULT.json').read_bytes(); component=json.loads(component_raw)
captures_raw=(ORIG/'CAPTURES.jsonl').read_bytes(); events=[json.loads(x) for x in captures_raw.splitlines()]
inputs={str(decoder):pin(source),str(ORIG/'COMPONENT-RESULT.json'):pin(component_raw),str(ORIG/'CAPTURES.jsonl'):pin(captures_raw)}

def physical_chunks(raw):
    at=0; logical_at=0; boundaries={}; cache={}; chunks=[]; logical=[]
    while at<len(raw):
        need(len(raw)-at>=33,'partial physical chunk')
        magic,size,payload,mode=struct.unpack_from('<8s3Q',raw,at)
        need(1<=size<=65504,'raw size')
        reference=None
        if magic==b'HIAQAZ03':
            need(payload==8 and mode==3 and len(raw)-at>=40,'backref header')
            reference=struct.unpack_from('<Q',raw,at+32)[0]
            need(reference in boundaries and at-reference>=64,'prior raw boundary')
            encoded,part=boundaries[reference]
            key=fingerprint(encoded)
            need(len(encoded)>=64 and reference+len(encoded)<=at and cache.get(key&8191)==(key,reference+1,len(encoded)),'bounded raw cache')
            need(decode(encoded)==part and len(part)==size,'backref decode')
            count=40
        else:
            need(magic in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504 and payload+32<=len(raw)-at,'raw extent')
            count=payload+32; encoded=raw[at:at+count]; part=decode(encoded)
            need(len(part)==size,'decoded extent'); boundaries[at]=(encoded,part)
            if count>=64:
                key=fingerprint(encoded); cache[key&8191]=(key,at+1,count)
        chunks.append(dict(physical_at=at,physical_bytes=count,logical_at=logical_at,logical_bytes=size,
                           backref=reference is not None,source_encoded_bytes=len(encoded),source_encoded_sha256=hashlib.sha256(encoded).hexdigest()))
        logical.append(part); logical_at+=size; at+=count
    return b''.join(logical),chunks

def records(raw):
    at=0; rows=[]
    while at<len(raw):
        need(len(raw)-at>=64,'partial record')
        magic,index,op,identifier,argc,payload,result,failure=struct.unpack_from('<8s7Q',raw,at)
        need(magic==b'HIAQJL01' and index==len(rows) and failure==0,'original record identity')
        body=argc*8+payload; end=at+64+body+result
        need(end<=len(raw),'record extent')
        rows.append(dict(index=index,op=op,at=at,end=end,body=body,result=result,argc=argc,payload=payload,chunks=[]))
        at=end
    return rows

report=dict(schema='hepta.audit.native-component-original-chunk-attribution.v1',native_executed=False,
            source_unchanged=True,component_result=pin(component_raw),decoder=pin(source),
            scope='Complete original physical chunks and logical record attribution. Encoded-size >=64 is digest eligibility, not measured SHA calls or CPU time; cache hits and unsuccessful probes are not observable from these files.',pairs=[])
details={}; started=time.monotonic_ns()
for pair in component['pairs']:
    result=dict(name=pair['name'],lanes={})
    for lane_name,lane in pair['lanes'].items():
        role='driver-phase:'+pair['name']+'-'+lane_name+'/evidence.hiaqj'
        match=[x for x in events if x['role']==role]
        need(len(match)==1 and match[0]['raw']==lane['physical_journal'],'exact captured journal')
        path=ORIG/'objects'/match[0]['object']; encoded_file=path.read_bytes(); inputs[str(path)]=pin(encoded_file)
        need(pin(encoded_file)==match[0]['compressed'],'compressed original differs')
        physical=gzip.decompress(encoded_file); need(pin(physical)==lane['physical_journal'],'physical original differs')
        logical,chunks=physical_chunks(physical); need(pin(logical)==lane['logical_journal']==pair['expected_logical_journal'],'complete logical original differs')
        rows=records(logical); need(len(rows)==pair['nodes'],'record count differs'); starts=[x['at'] for x in rows]
        for chunk in chunks:
            row=rows[bisect.bisect_right(starts,chunk['logical_at'])-1]
            begin=chunk['logical_at']; end=begin+chunk['logical_bytes']; need(row['at']<=begin<end<=row['end'],'chunk crosses record boundary')
            header_end=row['at']+64; body_end=header_end+row['body']
            if begin>=body_end: area='result'
            elif end<=header_end: area='header'
            elif begin>=header_end and end<=body_end: area='body'
            else:
                need(begin==row['at'] and end==body_end,'unexpected prefix composition'); area='header+body'
            chunk['area']=area; row['chunks'].append(chunk)
        by_op={}
        for row in rows:
            key=str(row['op']); value=by_op.setdefault(key,dict(nodes=0,body_histogram={},areas={}))
            value['nodes']+=1; body=str(row['body']); value['body_histogram'][body]=value['body_histogram'].get(body,0)+1
            for chunk in row['chunks']:
                area=value['areas'].setdefault(chunk['area'],dict(chunks=0,physical_bytes=0,backrefs=0,raw_chunks=0,digest_eligible_chunks=0,raw_digest_eligible_chunks=0,encoded_bytes_histogram={}))
                area['chunks']+=1; area['physical_bytes']+=chunk['physical_bytes']; area['backrefs']+=int(chunk['backref']); area['raw_chunks']+=int(not chunk['backref'])
                eligible=int(chunk['source_encoded_bytes']>=64); area['digest_eligible_chunks']+=eligible; area['raw_digest_eligible_chunks']+=eligible*int(not chunk['backref'])
                amount=str(chunk['source_encoded_bytes']); area['encoded_bytes_histogram'][amount]=area['encoded_bytes_histogram'].get(amount,0)+1
        need(sum(a['physical_bytes'] for v in by_op.values() for a in v['areas'].values())==len(physical),'physical accounting')
        result['lanes'][lane_name]=dict(journal=lane['physical_journal'],chunks=len(chunks),backrefs=sum(x['backref'] for x in chunks),by_op=by_op)
        details[pair['name']+'-'+lane_name]=rows
    report['pairs'].append(result)
for path,expected in inputs.items(): need(pin(Path(path).read_bytes())==expected,'input changed during pure reading')
report['inputs']=inputs; report['elapsed_ns']=time.monotonic_ns()-started
detail_raw=wire(details); compressed=gzip.compress(detail_raw,compresslevel=6,mtime=0)
(BASE/'OP-CHUNKS.json.gz').write_bytes(compressed); report['details']=dict(raw=pin(detail_raw),gzip=pin(compressed))
(BASE/'OP-COST.json').write_bytes(wire(report))
print(json.dumps({'result':pin(wire(report)),'details':report['details'],'elapsed_ns':report['elapsed_ns']}))
for pair in report['pairs']:
    for label,lane in pair['lanes'].items():
        for op,value in sorted(lane['by_op'].items(),key=lambda x:int(x[0])):
            print(json.dumps({'pair':pair['name'],'lane':label,'op':op,'nodes':value['nodes'],'areas':{k:{a:b for a,b in v.items() if a!='encoded_bytes_histogram'} for k,v in value['areas'].items()}}))
