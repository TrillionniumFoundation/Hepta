"""Explicit native continuation controls for incremental metadata snapshots.

The actual compiled owner is exercised with declared syscall returns. This is
independent of the real-kernel COW suite and does not claim kernel fault injection.
"""
from __future__ import annotations
import argparse, ctypes, gzip, json, os, struct
from hashlib import sha256
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_request_audit_common import C
from tools.generate_hia_mcp_request_audit_index import C as IC

ROOT=Path(__file__).resolve().parents[1]
MASK=(1<<64)-1
STATE=C['STATE_BYTES']
Q_WATCHES=(17<<20)+32768

def event(wd,mask,name,span=None):
    raw=name+b'\0';size=(len(raw)+15)&~15
    return struct.pack('<4I',wd,mask,0,size if span is None else span)+raw+bytes(size-len(raw))

def event_cases():
    retained=b'a'*64+b'.json';staged=b'.'+b'a'*64+b'-'+b'b'*64+b'.tmp'
    for mask in [2,4,8,128,256,2|8,2|4|8|128|256]:
        yield 'retained-update-'+str(mask),event(8,mask,retained),1
    for mask in [64,512,64|128,512|256,1,16,32,1024,2048,4096,8192,16384,32768,0x40000000|256,0]:
        yield 'retained-full-'+str(mask),event(8,mask,retained),2
    for mask in [2,4,8,64,128,256,512,2|4|8|64|128|256|512]:
        yield 'staged-only-'+str(mask),event(8,mask,staged),0
    for mask in [0,1,16,32,1024,2048,4096,8192,16384,32768,0x40000000|256]:
        yield 'staged-invalid-mask-'+str(mask),event(8,mask,staged),2
    for at in [0,1,8,63,64,65,66,73,128,129,130,131,132,133]:
        raw=bytearray(staged);raw[at]=ord('G')
        yield 'staged-invalid-byte-'+str(at),event(8,64,bytes(raw)),2
    for at in [0,7,8,63,64,65,66,67,68]:
        raw=bytearray(retained);raw[at]=ord('G')
        yield 'retained-invalid-byte-'+str(at),event(8,256,bytes(raw)),2
    for name in [retained[:-1],retained+b'x',staged[:-1],staged+b'x',b'',b'a.json']:
        yield 'wrong-name-'+name.hex(),event(8,256,name),2
    yield 'unknown-watch',event(9,256,retained),2
    yield 'root-protected-namespace',event(7,256,b'request-archive-v11'),2
    yield 'root-unrelated',event(7,2,b'#private-inode'),0
    yield 'unrelated-staged-then-retained',event(7,8,b'#private')+event(8,64,staged)+event(8,128,retained),1
    yield 'update-then-real-delete',event(8,128,retained)+event(8,512,retained),2
    yield 'overflow',struct.pack('<4I',0xffffffff,0x4000,0,0),2
    yield 'span-overrun',event(8,256,retained,4096),2
    yield 'short-header',bytes(15),2
    yield 'unterminated',struct.pack('<4I',8,256,0,16)+b'a'*16,2
    yield 'trailing-byte',event(8,256,retained)+b'x',2

class Owner:
    def __init__(self,image):
        self.image=image;self.storage=ctypes.create_string_buffer(STATE+64)
        self.base=ctypes.addressof(self.storage)+32
        self.source=ctypes.create_string_buffer(1);self.output=ctypes.create_string_buffer(96)
        self.frame=C['FRAMES']+C['FRAME_BYTES']
    def put(self,at,value):struct.pack_into('<Q',self.storage,32+at,value&MASK)
    def get(self,at):return struct.unpack_from('<Q',self.storage,32+at)[0]
    def write(self,at,raw):ctypes.memmove(self.base+at,raw,len(raw))
    def read(self,at,size):return ctypes.string_at(self.base+at,size)
    def reset(self):
        ctypes.memset(self.storage,0,STATE+64)
        ctypes.memset(self.base-32,0xa5,32);ctypes.memset(self.base+STATE,0xa5,32)
        for at,value in [(16,18),(32,1),(self.frame,16),(self.frame+8,44),
                         (C['LOCKED'],1),(C['INPUT']+256,103),
                         (IC['I_DISK_FD'],11),(IC['I_DISK_READY'],1),
                         (IC['I_NEW_FD'],MASK),(IC['I_WATCH'],17),
                         (IC['I_WATCH_ROOT'],7),(IC['I_WATCH_COUNT'],2),
                         (IC['I_WATCH_IDS'],7),(IC['I_WATCH_IDS']+8,8)]:
            self.put(at,value)
    def invoke(self,phase,result,operation=None):
        # Each explicit continuation is admitted in this owned procedure frame.
        self.put(16,18);self.put(32,1)
        self.put(0,phase);self.put(8,result)
        if operation is not None:self.put(self.frame+16,operation)
        ctypes.memset(self.output,0xa7,96)
        status=self.image._entry(self.source,0,self.output,64,self.base,STATE)
        if status==1 and self.get(0)==900:
            assert struct.unpack_from('<Q',self.output,0)[0]==228
            self.put(8,0);self.put(self.frame+2048,100);self.put(self.frame+2056,0)
            ctypes.memset(self.output,0xa7,96)
            status=self.image._entry(self.source,0,self.output,64,self.base,STATE)
        assert self.output.raw[64:]==b'\xa7'*32
        assert self.read(-32,32)==self.read(STATE,32)==b'\xa5'*32
        plan=list(struct.unpack_from('<8Q',self.output)) if status in (1,8) else None
        return status,self.get(0),plan


def recovery_controls(build,output,owner,check):
    from tools.qualify_hia_mcp_index_tree import Observer, record
    construction=json.loads((build/'qualification.json').read_bytes())
    part=construction['parts']['index_tree']
    raw=(build/'index_tree.flat').read_bytes()
    assert sha256(raw).hexdigest()==part['flat_sha256'] and len(raw)==part['flat_bytes']
    tree=NativeHiaJsonImage(raw,sha256(raw).hexdigest())
    counts={'calls':0,'raw_bytes':0,'reads':0,'writes':0}
    stream=gzip.open(output/'readonly-tree-observations.bin.gz','wb',compresslevel=1)
    observer=Observer(tree,output/'readonly-index.pages',stream,counts)
    def committed(raw):
        return [struct.unpack_from('<Q',raw,at)[0] for at in [8,16,24,80,176]]
    def reset_readonly(label,force):
        prior=ctypes.string_at(observer.address,65536)
        owner.reset();owner.write(IC['I_TREE_STATE'],prior)
        owner.put(IC['I_FORCE_REBUILD'],force)
        status,phase,plan=owner.invoke(0,0,3)
        after=owner.read(IC['I_TREE_STATE'],65536)
        expected=bytearray(prior)
        struct.pack_into('<Q',expected,0,0);struct.pack_into('<Q',expected,184,2)
        check('recovery',label,status==6 and after==bytes(expected)
              and committed(after)==committed(prior)
              and owner.get(IC['I_FORCE_REBUILD'])==force,
              committed_metadata=committed(after),before_phase=struct.unpack_from('<Q',prior)[0])
        ctypes.memmove(observer.address,after,65536)
    try:
        observer.call(0);observer.call(3)
        rows={f'{n:064x}'.encode():record(n,stamp=n+1) for n in range(20)}
        for row in rows.values():
            words,_=observer.call(2,row);assert words[:2]==(0,1)
        observer.call(4)
        key=f'{10:064x}'.encode()
        answer=observer.step(struct.pack('<8Q',1,0,0,0,0,0,0,0)+key)
        assert struct.unpack_from('<Q',answer)[0]==1
        reset_readonly('pending-real-page-read-preserves-identity-root',0)
        words,row=observer.call(1,key)
        check('recovery','new-read-after-pending-operation-rereads-real-page',words[:2]==(0,1) and row==rows[key])
        header=os.pread(observer.fd,4096,0);root=struct.unpack_from('<Q',header,16)[0]
        original=os.pread(observer.fd,4096,root*4096);assert len(original)==4096
        damaged=b'CORRUPT!'+original[8:]
        assert os.pwrite(observer.fd,damaged,root*4096)==4096
        words,_=observer.call(1,key);assert words[0]==3
        reset_readonly('bad-page-error-resets-only-readonly-continuation',1)
        words,_=observer.call(1,key)
        check('recovery','still-damaged-real-page-is-still-refused',words[0]==3)
        assert os.pwrite(observer.fd,original,root*4096)==4096
        reset_readonly('restored-page-keeps-original-committed-identity',1)
        words,row=observer.call(1,key)
        check('recovery','restored-real-page-fresh-read-matches-original-record',words[:2]==(0,1) and row==rows[key])
        return counts
    finally:
        observer.close();stream.close()


def qualify(build,output):
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    raw_report=(build/'qualification.json').read_bytes();construction=json.loads(raw_report)
    part=construction['parts']['index'];raw=(build/'index.flat').read_bytes()
    assert len(raw)==part['flat_bytes'] and sha256(raw).hexdigest()==part['flat_sha256']
    assert sha256((ROOT/part['source']).read_bytes()).hexdigest()==part['source_sha256']
    for name,pin in construction['sources'].items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==pin,name
    image=NativeHiaJsonImage(raw,sha256(raw).hexdigest());owner=Owner(image)
    report={'schema':'hepta.hia.index-cow-native-continuations.v1','passed':False,
        'construction_sha256':sha256(raw_report).hexdigest(),'image_sha256':sha256(raw).hexdigest(),
        'observer_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
        'syscall_returns_are_explicit_injections':True,'real_kernel_faults_claimed':False,
        'query_budget_seconds':3,'events':[],'ownership':[],'binding':[],'recovery':[]}
    def check(group,name,value,**details):
        assert value,(name,details)
        report[group].append({'case':name,'passed':True,**details})
    try:
        for label,data,mode in event_cases():
            owner.reset();owner.write(IC['I_TREE_INPUT']+64,data)
            status,phase,plan=owner.invoke(3,len(data))
            if mode==2:
                check('events',label,status==1 and phase==1 and plan[0]==257
                      and owner.get(IC['I_REBUILD'])==owner.get(IC['I_FORCE_REBUILD'])==1,
                      mode=mode,input_hex=data.hex())
            else:
                assert status==1 and phase==3 and plan[:4]==[0,17,IC['I_TREE_INPUT']+64,4096]
                assert owner.get(IC['I_EVENT_MODE'])==mode
                status,phase,plan=owner.invoke(3,MASK-10)
                if mode==0:ok=status==6 and owner.get(IC['I_REBUILD'])==0
                else:ok=status==1 and phase==50 and plan[:4]==[72,11,1030,3] and owner.get(IC['I_REBUILD'])==2 and owner.get(IC['I_FORCE_REBUILD'])==1
                check('events',label,ok,mode=mode,input_hex=data.hex())
        old_state=bytearray((i*37+11)&255 for i in range(65536))
        for at,value in [(0,0),(8,5),(16,99),(24,321),(80,0),(176,7),(184,2)]:
            struct.pack_into('<Q',old_state,at,value)
        old=bytes(old_state)
        for result in [MASK-3,MASK-10,MASK,0,2,11]:
            owner.reset();owner.write(IC['I_TREE_STATE'],old);owner.put(IC['I_FORCE_REBUILD'],1)
            status,phase,plan=owner.invoke(50,result)
            check('ownership','duplicate-failure-'+str(result),
                status==6 and owner.get(96)==38 and owner.get(IC['I_DISK_FD'])==11
                and owner.get(IC['I_NEW_READY'])==(1 if result in (0,2) else 0)
                and owner.get(IC['I_FORCE_REBUILD'])==1
                and owner.read(IC['I_TREE_STATE'],65536)==old)
            if result in (0,2):
                status,phase,plan=owner.invoke(0,0,3)
                check('ownership','refused-low-duplicate-cleanup-'+str(result),
                      status==1 and phase==990 and plan[:2]==[3,result]
                      and owner.get(IC['I_DISK_FD'])==11
                      and owner.get(IC['I_NEW_READY'])==0
                      and owner.get(IC['I_NEW_FD'])==MASK)
                status,phase,plan=owner.invoke(990,0,3)
                check('ownership','refused-low-duplicate-close-not-retried-'+str(result),
                      status==6 and owner.get(IC['I_DISK_FD'])==11
                      and owner.read(IC['I_TREE_STATE'],65536)==old)
        owner.reset();owner.write(IC['I_TREE_STATE'],old);owner.put(IC['I_REBUILD'],2);owner.put(IC['I_FORCE_REBUILD'],1)
        status,phase,plan=owner.invoke(50,19)
        check('ownership','duplicate-success-preserves-old-context',status==8 and phase==10
            and owner.get(IC['I_DISK_FD'])==11 and owner.get(IC['I_NEW_FD'])==19
            and owner.get(IC['I_NEW_READY'])==1 and owner.read(IC['I_TREE_STATE'],65536)==old
            and owner.read(IC['I_TREE_NEW'],65536)==old)
        owner.put(IC['I_TREE_OUTPUT'],3)
        status,phase,plan=owner.invoke(10,64)
        check('ownership','failed-shared-header-is-not-claimed-rolled-back',status==6 and owner.get(96)==38
            and owner.get(IC['I_FORCE_REBUILD'])==1 and owner.read(IC['I_TREE_STATE'],65536)==old)
        status,phase,plan=owner.invoke(0,0,3)
        check('ownership','cleanup-closes-only-duplicate',status==1 and phase==990 and plan[:2]==[3,19]
            and owner.get(IC['I_DISK_FD'])==11 and owner.get(IC['I_NEW_READY'])==0
            and owner.get(IC['I_NEW_FD'])==MASK and owner.get(IC['I_FORCE_REBUILD'])==1)
        status,phase,plan=owner.invoke(990,0,3)
        check('ownership','cleanup-retains-force-full-rebuild',status==6 and owner.get(IC['I_FORCE_REBUILD'])==1
              and owner.get(IC['I_DISK_FD'])==11 and owner.read(IC['I_TREE_STATE'],65536)==old)
        for pending in [0,10,30]:
            for ready in [2,3]:
                owner.reset();state=bytearray(old)
                struct.pack_into('<Q',state,0,pending);struct.pack_into('<Q',state,184,ready)
                owner.write(IC['I_TREE_STATE'],bytes(state))
                status,phase,plan=owner.invoke(0,0,3)
                restored=owner.read(IC['I_TREE_STATE'],65536)
                struct.pack_into('<Q',state,0,0);struct.pack_into('<Q',state,184,2)
                check('ownership',f'readonly-continuation-{pending}-ready-{ready}',
                      status==6 and restored==bytes(state) and owner.get(IC['I_DISK_FD'])==11
                      and owner.get(IC['I_FORCE_REBUILD'])==0)
        owner.reset();owner.write(IC['I_TREE_STATE'],old)
        owner.put(IC['I_TREE_STATE'],10);owner.put(C['INPUT']+256,99)
        status,phase,plan=owner.invoke(10,64)
        check('ownership','readonly-deadline-retains-committed-identity',
              status==6 and owner.get(96)==37 and owner.get(IC['I_FORCE_REBUILD'])==0
              and owner.get(IC['I_DISK_FD'])==11)
        status,phase,plan=owner.invoke(0,0,3)
        check('ownership','expired-readonly-next-query-can-start',
              status==6 and owner.read(IC['I_TREE_STATE'],65536)==old
              and owner.get(IC['I_FORCE_REBUILD'])==0)
        owner.reset();owner.write(IC['I_TREE_STATE'],old)
        status,phase,plan=owner.invoke(900,MASK-4)
        check('ownership','clock-failure-still-forces-validation-recovery',
              status==6 and owner.get(96)==38 and owner.get(IC['I_FORCE_REBUILD'])==1)
        owner.reset();owner.write(IC['I_TREE_STATE'],old);owner.put(IC['I_TREE_STATE']+80,1)
        expected=owner.read(IC['I_TREE_STATE'],65536)
        status,phase,plan=owner.invoke(0,0,3)
        check('ownership','transactional-old-context-is-never-reset',
              status==6 and owner.get(96)==38 and owner.get(IC['I_FORCE_REBUILD'])==1
              and owner.read(IC['I_TREE_STATE'],65536)==expected)
        for label,ids,count,pointer,root,valid in [
            ('two-watch-ids',[19,21],2,Q_WATCHES,19,True),
            ('full-sharded-watch-ids',list(range(1,260)),259,Q_WATCHES,1,True),
            ('duplicate-watch-id',[19,19],2,Q_WATCHES,19,False),
            ('zero-watch-id',[19,0],2,Q_WATCHES,19,False),
            ('invalid-signed-watch-id',[19,1<<31],2,Q_WATCHES,19,False),
            ('root-mismatch',[19,21],2,Q_WATCHES,7,False),
            ('count-one',[19,21],1,Q_WATCHES,19,False),
            ('count-over-domain',[19,21],260,Q_WATCHES,19,False),
            ('table-outside-workspace',[19,21],2,STATE-8,19,False)]:
            owner.reset();owner.put(IC['I_WATCH'],0);owner.put(IC['I_FORCE_REBUILD'],1)
            for i,x in enumerate(ids):owner.put(Q_WATCHES+i*8,x)
            for at,value in [(owner.frame+64,23),(owner.frame+72,root),(owner.frame+80,pointer),(owner.frame+88,count)]:owner.put(at,value)
            status,phase,plan=owner.invoke(20,0)
            if valid:ok=status==6 and owner.get(IC['I_WATCH'])==23 and owner.get(IC['I_FORCE_REBUILD'])==0 and owner.get(IC['I_WATCH_COUNT'])==count and owner.read(IC['I_WATCH_IDS'],count*8)==struct.pack('<'+'Q'*count,*ids)
            else:ok=status==6 and owner.get(96)==38 and owner.get(IC['I_FORCE_REBUILD'])==1
            check('binding',label,ok)
        report['recovery_native_counts']=recovery_controls(build,output,owner,check)
        for name,pin in construction['sources'].items():assert sha256((ROOT/name).read_bytes()).hexdigest()==pin,name
        report['passed']=True
        return report
    finally:
        (output/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=qualify(a.build.resolve(),a.output.resolve())
    print(json.dumps({'passed':r['passed'],**{k:len(r[k]) for k in ['events','ownership','binding','recovery']}}))

if __name__=='__main__':main()
