"""Frozen HIALAY01 proof runner. Source-only until parent CPU release."""
import argparse,ctypes,gzip,hashlib,json,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
MAGIC=int.from_bytes(b'HIALAY01','little');OUT=int.from_bytes(b'HIALYO01','little')
INVALID=0xffffffff;LIMIT=INVALID-1
TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))}
LEDGER='9ddd1b871083570044cfbbff3bb9593b372512d9d10d75d86a342dc739a80e4b'
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
def req(v,m):
    if not v:raise AssertionError(m)
def packet(op,nxt,blocks,target,rows,keys=()):
    return struct.pack('<8Q',MAGIC,1,op,nxt,blocks,target,len(rows),len(keys))+b''.join(struct.pack('<3Q',*r) for r in rows)+b''.join(struct.pack('<Q',k) for k in keys)
def answer(op,nxt,blocks,target,rows):
    return struct.pack('<7Q',OUT,1,op,nxt,blocks,len(rows),target)+b''.join(struct.pack('<3Q',*r) for r in rows)
def env(rows):return [(k+1,v+1,TYPES[t]) for k,v,t in rows]
def frames(data):
    for function,before,typ,(out,ot),after in data['rows']['value']:
        yield 'value',function,packet(1,before+1,0,0,[(0,0,TYPES[typ])]),answer(1,after+1,0,0,[(0,out+1,TYPES[ot])])
    for function,(slot,typ),(out,ot) in data['rows']['param']:
        yield 'param',function,packet(2,0,0,0,[(0,slot+1,TYPES[typ])]),answer(2,0,0,0,[(0,out+1,TYPES[ot])])
    for r in data['rows']['fresh']:
        yield 'fresh',r['function'],packet(3,r['next_value_before']+1,r['next_block_before'],0,env(r['input_env'])),answer(3,r['next_value_after']+1,r['next_block_after'],r['new_block']+1,env(r['output_env']))
    for r in data['rows']['jump']:
        types={k:TYPES[t] for k,v,t in r['input_env']}
        rows=[(k+1,v+1,types[k]) for k,v in zip(r['requested_keys'],r['output_value_ids'],strict=True)]
        yield 'jump',r['function'],packet(4,r['next_value_before']+1,r['next_block_before'],r['target_block']+1,env(r['input_env']),[k+1 for k in r['requested_keys']]),answer(4,r['next_value_before']+1,r['next_block_before'],r['target_block']+1,rows)
def synthetic():
    def ok(name,p,a,cap=6208,wcap=64):return name,p,len(a),a,cap,wcap
    def bad(name,p,rc=INVALID,cap=6208,wcap=64):return name,p,rc,b'',cap,wcap
    v=packet(1,1,0,0,[(0,0,1)])
    e=[(7,1,6),(1,1,6),(512,2,7)]
    f=packet(3,3,1,0,e)
    fr=answer(3,6,2,2,[(7,3,6),(1,4,6),(512,5,7)])
    j=packet(4,3,2,1,e,[512,7,7,1])
    jr=answer(4,3,2,1,[(512,2,7),(7,1,6),(7,1,6),(1,1,6)])
    yield ok('fresh-alias-resource-order',f,fr)
    yield ok('jump-reordered-repeat',j,jr)
    yield ok('jump-empty-keys',packet(4,3,2,1,e),answer(4,3,2,1,[]))
    yield ok('fresh-empty-at-exhausted-serial',packet(3,2049,255,0,[]),answer(3,2049,256,256,[]))
    yield ok('fresh-last-value-and-block',packet(3,2048,255,0,[(1,1,16)]),answer(3,2049,256,256,[(1,2048,16)]))
    yield ok('value-last',packet(1,2048,0,0,[(0,0,16)]),answer(1,2049,0,0,[(0,2048,16)]))
    yield ok('param-last',packet(2,0,0,0,[(0,2048,16)]),answer(2,0,0,0,[(0,2048,16)]))
    for t in range(1,17):yield ok('value-type-'+str(t),packet(1,1,0,0,[(0,0,t)]),answer(1,2,0,0,[(0,1,t)]))
    full=[(i,1,6) for i in range(1,257)];keys=list(reversed(range(1,257)))
    yield ok('fresh-full256',packet(3,2,1,0,full),answer(3,258,2,2,[(i,i+1,6) for i in range(1,257)]))
    yield ok('jump-full256',packet(4,2,256,256,full,keys),answer(4,2,256,256,[(i,1,6) for i in keys]))
    yield ok('output-exact',f,fr,len(fr),0)
    yield bad('output-one-short',f,LIMIT,len(fr)-1)
    yield bad('output-zero',v,LIMIT,0,0)
    yield bad('value-exhausted',packet(1,2049,0,0,[(0,0,1)]),LIMIT)
    yield bad('fresh-exhausted-value',packet(3,2049,1,0,[(1,1,1)]),LIMIT)
    yield bad('fresh-exhausted-block',packet(3,1,256,0,[]),LIMIT)
    yield bad('fresh-over256',packet(3,2,1,0,[(i,1,1) for i in range(1,258)]),LIMIT)
    yield bad('jump-over256',packet(4,2,1,1,[(1,1,1)],[1]*257),LIMIT)
    yield bad('missing-key',packet(4,3,2,1,e,[1,8]))
    yield bad('duplicate-env-key-late',packet(3,3,1,0,[*e,(1,2,1)]))
    yield bad('target-absent',packet(4,3,2,3,e,[1]))
    yield bad('target-zero',packet(4,3,2,0,e,[1]))
    yield bad('future-value',packet(3,3,1,0,[(1,3,1)]))
    yield bad('zero-old-slot',packet(3,3,1,0,[(1,0,1)]))
    yield bad('zero-key',packet(3,3,1,0,[(0,1,1)]))
    yield bad('over-key',packet(3,3,1,0,[(513,1,1)]))
    yield bad('bad-type-late',packet(3,3,1,0,[*e,(2,1,17)]))
    yield bad('zero-type',packet(1,1,0,0,[(0,0,0)]))
    yield bad('value-op-unexpected-block',packet(1,1,1,0,[(0,0,1)]))
    yield bad('param-unexpected-next',packet(2,2,0,0,[(0,1,1)]))
    yield bad('param-over-slot',packet(2,0,0,0,[(0,2049,1)]))
    yield bad('fresh-unexpected-key-request',packet(3,3,1,0,e,[1]))
    yield bad('fresh-unexpected-target',packet(3,3,1,1,e))
    yield bad('unknown-op',packet(5,1,0,0,[]))
    yield bad('unknown-magic',b'BROKEN!!'+v[8:])
    yield bad('unknown-version',v[:8]+struct.pack('<Q',2)+v[16:])
    yield bad('header-truncated',v[:63])
    yield bad('row-truncated',f[:-1])
    yield bad('trailing-byte',j+b'\x00')
    yield bad('huge-count',v[:48]+struct.pack('<Q',(1<<64)-1)+v[56:],LIMIT)
    yield bad('output-over-one-MiB',v,INVALID,(1<<20)+1)
    yield bad('workspace-over-one-MiB',v,INVALID,6208,(1<<20)+1)
    yield bad('input-over-one-MiB',b'X'*((1<<20)+1))
def call(img,p,status,expected,cap=6208,wcap=64):
    s=ctypes.create_string_buffer(p,max(1,len(p)));o=ctypes.create_string_buffer(cap);w=ctypes.create_string_buffer(wcap)
    ctypes.memset(o,165,cap);ctypes.memset(w,90,wcap)
    rc=img._entry(s,len(p),o,cap,w,wcap)
    req(rc==status,('native status',rc,status))
    req(s.raw[:len(p)]==p,'input unchanged')
    req(w.raw[:wcap]==b'\x5a'*wcap,'workspace unchanged')
    req(o.raw[:cap]==expected+b'\xa5'*(cap-len(expected)),'exact output extent and tail canary')
    return {'input_sha256':H(p),'output_sha256':H(expected),'native_return':rc,'output_cap':cap,'workspace_cap':wcap}
def main():
    p=argparse.ArgumentParser()
    for n in ('compiler','cold','observer','source','ledger','output'):p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args();D=a.output;D.mkdir()
    from tools import qualify_hia_selfhost as build
    from tools.build_hia_json_preflight import admit_cold_build
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS)):req(H(f.read_bytes())==pin,'exact historical artifact')
    raw=gzip.decompress(a.ledger.read_bytes());req(H(raw)==LEDGER,'exact actual observed raw ledger')
    ledger=json.loads(raw);counts={'value':21183,'param':21583,'fresh':1651,'jump':693}
    req(ledger['frame_counts']==counts,'exact actual event counts')
    admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());req(len(admitted)==5418,'original historical source admission')
    build.NATIVE_OBSERVER=a.observer;src=a.source.read_bytes()
    first,_=build.compile_stage(D,'first',a.compiler,src);second,_=build.compile_stage(D,'second',a.compiler,src,workspace_fill=255)
    image=first.read_bytes();req(image==second.read_bytes(),'two actual native images exact')
    native=NativeHiaJsonImage(image,H(image))
    def rx():
        req(ctypes.string_at(native._image_address,native._image_size)==image,'exact mapped image')
        maps=[]
        for row in Path('/proc/self/maps').read_text().splitlines():
            lo,hi=(int(v,16) for v in row.split()[0].split('-'))
            if lo<=native._image_address and native._image_address+native._image_size<=hi:maps.append(row.split()[1])
        req(len(maps)==1 and maps[0].startswith('r-x'),'actual RX mapping')
    rx()
    seen={k:0 for k in counts};records=[];controls=[]
    # Exact original capture vectors, no hosted construction of expected IDs:
    # packet encoder uses captured input, expected payload uses captured output.
    for op,function,p,e in frames(ledger):
        rec=call(native,p,len(e),e);rec.update({'op':op,'function':function,'ordinal':seen[op]});seen[op]+=1;records.append(rec)
    req(seen==counts,'complete original frame readback')
    for name,p,status,e,cap,wcap in synthetic():
        rec=call(native,p,status,e,cap,wcap);rec.update({'case':name,'request_hex':p.hex() if len(p)<=8256 else None,'expected_hex':e.hex()});controls.append(rec)
    rx()
    body=json.dumps(records,sort_keys=True,separators=(',',':')).encode()
    (D/'ROWS.json.gz').write_bytes(gzip.compress(body,mtime=0))
    result={'status':'PASS_HISTORICAL_NATIVE_CLOSED_LAYOUT_REPLAY','counts':seen,'total':sum(seen.values()),
            'ledger_raw_sha256':LEDGER,'rows_raw_sha256':H(body),'source_sha256':H(src),'image_sha256':H(image),
            'historical_admitted_sources':len(admitted),'two_builds_exact':True,'controls':controls,
            'current_cold_admission':False,'default_changed':False,'generated_program_execution':False,
            'ordinary_author_integration_tested':False,'all_canaries_exact':True}
    (D/'REPORT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({**{k:v for k,v in result.items() if k!='controls'},'controls':len(controls)},sort_keys=True))
if __name__=='__main__':main()
