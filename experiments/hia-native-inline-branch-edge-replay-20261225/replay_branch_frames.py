"""Actual exact observed original branch edge numeric materialization replay.
Pinned existing HIALAY01 image; no generated-program execution or native compile.
"""
import argparse,ctypes,gzip,hashlib,json,struct,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
CAPTURE='6db4b304ab8966ebdd60b2d8af2cca2bffc297be1e1c989ef4e532be9725877f'
SOURCE='c880231148a462e561ee77a120b1058a83161432d189039a54bbbbebe02dd2f2'
IMAGE='f2cd7ffc2da587208fe71a56caeafa15c19fcafce77f50633d0df399fd09b493'
MANIFEST='e2701b42e8f77beb858057fcd16962ad7293fa61afcc38607958c070f42108f9'
MAGIC=int.from_bytes(b'HIALAY01','little');OUT=int.from_bytes(b'HIALYO01','little')
INVALID=0xffffffff;LIMIT=0xfffffffe;GUARD=bytes(range(32))
def need(v,m):
    if not v:raise AssertionError(m)
def wire(nxt,blocks,target,env,keys):
    return struct.pack('<8Q',MAGIC,1,4,nxt,blocks,target,len(env),len(keys))+b''.join(struct.pack('<3Q',*r) for r in env)+b''.join(struct.pack('<Q',k) for k in keys)
def result(nxt,blocks,target,rows):
    return struct.pack('<7Q',OUT,1,4,nxt,blocks,len(rows),target)+b''.join(struct.pack('<3Q',*r) for r in rows)
def controls():
    e=[(7,1,6),(1,1,6),(512,2,7)]
    v=wire(3,2,2,e,[512,7,7,1]);r=result(3,2,2,[(512,2,7),(7,1,6),(7,1,6),(1,1,6)])
    yield 'reordered-repeated-alias',v,len(r),r,len(r)+17
    yield 'exact-output-cap',v,len(r),r,len(r)
    yield 'one-short-output',v,LIMIT,b'',len(r)-1
    yield 'zero-output',v,LIMIT,b'',0
    f=wire(1,1,1,[],[]);out=result(1,1,1,[])
    yield 'empty-env-edge',f,len(out),out,len(out)+17
    f=wire(3,2,1,e,[1]);out=result(3,2,1,[(1,1,6)])
    yield 'subset-edge',f,len(out),out,len(out)+17
    for name,f in [
        ('missing-late-key',wire(3,2,1,e,[1,7,8])),
        ('duplicate-environment-key',wire(3,2,1,[*e,(7,2,7)],[1])),
        ('unknown-target',wire(3,2,3,e,[1])),('zero-target',wire(3,2,0,e,[1])),
        ('future-old-id',wire(3,2,1,[(1,3,1)],[1])),
        ('bad-late-type',wire(3,2,1,[*e,(3,1,17)],[1])),
        ('row-truncated',v[:-1]),('extra-byte',v+b'\0'),('bad-magic',b'WRONG!!!'+v[8:])]:
        yield name,f,INVALID,b'',6208
    f=wire(3,2,1,e,[1]*257)
    yield 'key-overcap',f,LIMIT,b'',6208
def main():
    p=argparse.ArgumentParser()
    for k in ('root','source','image','manifest','capture','output'):
        p.add_argument('--'+k,type=lambda s:Path(s).resolve(),required=True)
    a=p.parse_args();sys.path.insert(0,str(a.root))
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    for f,pin in ((a.source,SOURCE),(a.image,IMAGE),(a.manifest,MANIFEST)):need(H(f.read_bytes())==pin,'exact previous artifact identity')
    raw=gzip.decompress(a.capture.read_bytes());need(H(raw)==CAPTURE,'exact independent observed raw corpus')
    rows=json.loads(raw);need(len(rows)==1360,'complete 680 original branches')
    image=a.image.read_bytes();native=NativeHiaJsonImage(image,IMAGE)
    def check_rx():
        need(ctypes.string_at(native._image_address,native._image_size)==image,'exact RX mapping bytes')
        matches=[]
        for r in Path('/proc/self/maps').read_text().splitlines():
            lo,hi=(int(v,16) for v in r.split()[0].split('-'))
            if lo<=native._image_address and native._image_address+native._image_size<=hi:matches.append(r.split()[1])
        need(len(matches)==1 and matches[0].startswith('r-x'),'actual RX/nonwrite mapping')
    def call(packet,status,expect,cap):
        initial=(packet,b'\xa5'*cap,b'\x6b'*32)
        buffers=[ctypes.create_string_buffer(GUARD+v+GUARD) for v in initial]
        addr=[ctypes.addressof(v)+32 for v in buffers]
        rc=int(native._entry(addr[0],len(packet),addr[1],cap,addr[2],32))
        actual=[bytes(v.raw[:-1]) for v in buffers]
        need(all(v[:32]==GUARD and v[-32:]==GUARD for v in actual),'outer guards')
        s,o,w=(v[32:-32] for v in actual)
        need(s==packet and w==initial[2],'immutable input/workspace')
        need(rc==status and o==expect+b'\xa5'*(cap-len(expect)),('exact output and tail',rc,status))
        return {'frame_sha256':H(s),'result_sha256':H(o[:len(expect)]),'workspace_sha256':H(w),'native_return':rc,'output_cap':cap}
    replays=[];negative=[];groups={}
    check_rx()
    try:
        for row in rows:
            packet=bytes.fromhex(row['frame_hex']);expect=bytes.fromhex(row['expected_hex'])
            need(H(packet)==row['frame_sha256'] and H(expect)==row['expected_sha256'],'exact captured frame bytes')
            key=(row['function'],row['source_block']);groups.setdefault(key,[]).append(row['side'])
            r=call(packet,len(expect),expect,6208);r.update({k:row[k] for k in ('function','source_block','condition','side','target')});replays.append(r)
        need(len(groups)==680 and all(v==['then','else'] for v in groups.values()),'complete ordered arm pairs')
        for name,pkt,status,expect,cap in controls():
            r=call(pkt,status,expect,cap);r.update({'case':name,'frame_hex':pkt.hex(),'expected_hex':expect.hex()});negative.append(r)
        check_rx()
    finally:native._mapping.close()
    a.output.mkdir();b=json.dumps(replays,sort_keys=True,separators=(',',':')).encode()
    (a.output/'REPLAY-ROWS.json.gz').write_bytes(gzip.compress(b,mtime=0))
    report={'status':'PASS_EXACT_EXISTING_NATIVE_BRANCH_EDGE_LOOKUP_REPLAY','observed_original_capture_sha256':CAPTURE,
        'original_branches':len(groups),'actual_replay_frames':len(replays),'rows_raw_sha256':H(b),
        'source_sha256':SOURCE,'image_sha256':IMAGE,'manifest_sha256':MANIFEST,'controls':negative,
        'input_workspace_guards_exact':True,'output_tail_exact':True,'condition_or_polarity_decided_by_native':False,
        'live_branch_author_integration_tested':False,'default_changed':False,'current_cold_admission':False,
        'generated_program_execution':False,'new_native_compilation':False}
    (a.output/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({**{k:v for k,v in report.items() if k!='controls'},'controls':len(negative)},sort_keys=True))
if __name__=='__main__':main()
