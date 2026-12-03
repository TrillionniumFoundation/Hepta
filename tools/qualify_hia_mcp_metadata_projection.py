"""Actual native controls for member views and disposable index watch events.

Projection compares the complete mutable workspace with the original actual
archive module. Watch decisions are compared with that original native final
namespace fence. These are explicit continuation controls; real kernel and
original three-second public batch gates remain separate requirements.
"""
from __future__ import annotations
import argparse, ctypes, json, struct
from hashlib import sha256
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_request_audit_common import C
from tools.generate_hia_mcp_request_audit_index import C as IC

ROOT=Path(__file__).resolve().parents[1]
STATE=C['STATE_BYTES']
ORIGINAL_ARCHIVE_SHA256='3fbb56f7f7b6fbeea8884c4347ee71b03809dd4b3a5c9209eb26bdbf2ecf03e2'
MASK=(1<<64)-1
Q_RECORD=(17<<20)+16640
Q_WATCHES=(17<<20)+32768
Q_EVENTS=19<<20

def load_image(directory,role):
    raw=(directory/'qualification.json').read_bytes();report=json.loads(raw)
    part=report['parts'][role]
    image=(directory/(role+'.flat')).read_bytes()
    assert sha256(image).hexdigest()==part['flat_sha256']
    assert len(image)==part['flat_bytes']
    return NativeHiaJsonImage(image,sha256(image).hexdigest()),report,part

def put(state,offset,value):
    struct.pack_into('<Q',state,offset,value&MASK)

def get(state,offset):
    return struct.unpack_from('<Q',state,offset)[0]

def record(ident=7,owner=b'a'*64,accepted=10,kind=1):
    raw=bytearray(256);raw[:64]=f'{ident:064x}'.encode();raw[64:128]=owner
    raw[128:140]=b'hia_describe'
    for offset,value in [(192,12),(200,kind),(208,accepted&MASK),(216,accepted>>64),(224,1),(232,1)]:
        put(raw,offset,value)
    return raw

def fixture(kind,active,mode):
    state=bytearray(STATE)
    frame=C['FRAMES']+C['FRAME_BYTES']
    for offset,value in [(0,17),(8,0),(16,16),(32,1),(48,0),
                         (C['CURRENT_PHASE'],kind),(C['B_ACTIVE'],active),
                         (C['B_COUNT'],8),(C['B_KIND'],kind),
                         (C['B_MIN_SEC'],103),(C['B_MIN_NS'],0),
                         (frame,0),(frame+8,0),(frame+16,0),
                         (frame+2048,100),(frame+2056,0)]:
        put(state,offset,value)
    for i in range(8):
        base=C['B_MEMBERS']+i*512
        owner=(b'a' if i%3 else b'b')*64
        state[base+128:base+192]=owner
        for offset,value in [(48,i),(56,100+i),(64,9+i),(88,i+1),(96,0),(256,103),(264,0)]:
            put(state,base+offset,value)
        projection=C['B_PROJECTIONS']+i*C['B_PROJECT_BYTES']
        if mode in ('existing','cursor','u128'):
            put(state,projection+240000,2)
            for j in range(2):
                state[projection+j*256:projection+(j+1)*256]=record(j+1,owner,accepted=j+1)
        if mode=='cursor':
            put(state,base+96,64)
            state[projection+16384:projection+16640]=record(3,owner,accepted=8+i)
        if mode=='local-error' and i in (1,3):
            put(state,C['B_ERRORS']+i*8,38)
    state[C['INPUT']:C['INPUT']+512]=state[C['B_MEMBERS']:C['B_MEMBERS']+512]
    for offset,value in [(C['CURRENT_SLOT'],0),(C['CURRENT_WORKER'],100),(C['CURRENT_GEN'],9)]:
        put(state,offset,value)
    owner=b'b'*64 if mode=='first-owner' else b'c'*64 if mode=='foreign' else b'a'*64
    row=record(owner=owner,accepted=(1<<64)+10 if mode=='u128' else 10,
               kind=3 if mode=='invalid-state' else 0 if mode=='unknown' else 1)
    state[Q_RECORD:Q_RECORD+256]=row
    failing=4 if active else 0
    if mode=='overflow':
        projection=C['B_PROJECTIONS']+failing*C['B_PROJECT_BYTES']
        put(state,projection+(184320 if kind==5 else 240008),MASK)
        state[C['B_MEMBERS']+failing*512+128:C['B_MEMBERS']+failing*512+192]=owner
        if not active:
            state[C['INPUT']+128:C['INPUT']+192]=owner
    return state

def event(wd,mask,name,*,span=None):
    raw=name+b'\0'
    padded=(len(raw)+15)&~15
    if span is None:span=padded
    return struct.pack('<4I',wd,mask,0,span)+raw+b'\0'*(padded-len(raw))

def event_cases():
    protected=[b'request-archive-v11',b'request-archive-v12',
               b'.request-archive-v11-anchor.json',b'.request-archive-v12-anchor.json',
               b'.request-archive-v12-init.json']
    rows=[('own-modify',event(7,2,b'#31615238')),
          ('own-close',event(7,8,b'#31615238')),
          ('unrelated-create',event(7,256,b'unrelated')),
          ('unrelated-delete',event(7,512,b'unrelated')),
          ('unrelated-directory',event(7,256|0x40000000,b'unrelated')),
          ('two-unrelated',event(7,2,b'#old')+event(7,8,b'#new')),
          ('different-watch',event(8,2,b'#31615238')),
          ('original-record',event(8,2,b'a'*64+b'.json')),
          ('overflow',struct.pack('<4I',0xffffffff,0x4000,0,0)),
          ('unmount',event(7,0x2000,b'unrelated')),
          ('ignored',event(7,0x8000,b'unrelated')),
          ('empty-name',event(7,2,b'')),
          ('zero-span',struct.pack('<4I',7,2,0,0)),
          ('unterminated',struct.pack('<4I',7,2,0,16)+b'a'*16),
          ('overrun-span',event(7,2,b'x',span=4096)),
          ('short-header',bytes(15)),
          ('trailing-byte',event(7,2,b'x')+b'x')]
    for name in protected:
        rows.append(('protected-'+name.decode(),event(7,2,name)))
        rows.append(('protected-prefix-only-'+name.decode(),event(7,2,name+b'.other')))
    return rows

def qualify(before,after,output):
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    old,before_report,before_part=load_image(before,'archive_query')
    new,after_report,after_part=load_image(after,'archive_query')
    index,_,_=load_image(after,'index')
    assert before_part['source_sha256']==ORIGINAL_ARCHIVE_SHA256
    assert before_report['bootstrap_sha256']==after_report['bootstrap_sha256']
    compiler=Path(after_report['bootstrap']).read_bytes()
    assert sha256(compiler).hexdigest()==after_report['bootstrap_sha256']
    report={'schema':'hepta.hia.metadata-projection-watch-native.v1','passed':False,
            'scope':'actual native complete-state differential and original-fence watch controls',
            'real_kernel_results_claimed':False,'whole_cold_qualified':False,
            'before_report_sha256':sha256((before/'qualification.json').read_bytes()).hexdigest(),
            'after_report_sha256':sha256((after/'qualification.json').read_bytes()).hexdigest(),
            'projection':[],'watch':[],'publication':[]}
    storage=ctypes.create_string_buffer(STATE+64)
    address=ctypes.addressof(storage)+32
    source=ctypes.create_string_buffer(1)
    output_buffer=ctypes.create_string_buffer(96)
    def invoke(image,initial,phase):
        ctypes.memset(storage,0xa5,STATE+64)
        ctypes.memmove(address,bytes(initial),STATE)
        ctypes.memset(output_buffer,0xa7,96)
        status=image._entry(source,0,output_buffer,64,address,STATE)
        first=bytes(output_buffer.raw)
        snapshot=ctypes.string_at(address,STATE)
        assert status==1 and get(snapshot,0)==900,(phase,'clock',status,get(snapshot,0))
        mutable=bytearray(snapshot)
        frame=C['FRAMES']+get(mutable,32)*C['FRAME_BYTES']
        put(mutable,8,0);put(mutable,frame+2048,100);put(mutable,frame+2056,0)
        ctypes.memmove(address,bytes(mutable),STATE)
        ctypes.memset(output_buffer,0xa7,96)
        status=image._entry(source,0,output_buffer,64,address,STATE)
        result=bytes(output_buffer.raw)
        assert result[64:]==b'\xa7'*32
        assert storage.raw[:32]==storage.raw[-32:]==b'\xa5'*32
        return status,result,ctypes.string_at(address,STATE),first
    try:
        modes=['empty','existing','cursor','first-owner','foreign','local-error','overflow','unknown','invalid-state','u128']
        for kind in (4,5):
            for active in (0,1):
                for mode in modes:
                    initial=fixture(kind,active,mode)
                    before_result=invoke(old,initial,17)
                    after_result=invoke(new,initial,17)
                    assert before_result==after_result,(kind,active,mode,
                        before_result[0],after_result[0],
                        next((i for i,(a,b) in enumerate(zip(before_result[2],after_result[2])) if a!=b),None))
                    report['projection'].append({'case':f'{kind}-{active}-{mode}','passed':True,
                        'initial_sha256':sha256(initial).hexdigest(),'complete_state_bytes':STATE,
                        'final_sha256':sha256(after_result[2]).hexdigest(),'native_status':after_result[0],
                        'phase':get(after_result[2],0),'reason':get(after_result[2],96),
                        'member':get(after_result[2],C['B_MEMBER']),
                        'slot':get(after_result[2],C['CURRENT_SLOT'])})
        for label,raw in event_cases():
            # The old actual archive module remains the independent predicate.
            original=fixture(4,0,'empty')
            put(original,0,42);put(original,8,len(raw))
            put(original,Q_WATCHES,7);original[Q_EVENTS:Q_EVENTS+len(raw)]=raw
            status,_,state,_=invoke(old,original,42)
            assert status==6 and get(state,0) in (41,980),(label,status,get(state,0))
            unrelated=get(state,0)==41
            observations=[]
            for phase in (3,30):
                initial=fixture(4,0,'empty')
                put(initial,0,phase);put(initial,8,len(raw));put(initial,16,18)
                put(initial,C['FRAMES']+C['FRAME_BYTES'],16)
                put(initial,C['FRAMES']+C['FRAME_BYTES']+8,29 if phase==3 else 44)
                put(initial,IC['I_WATCH'],11);put(initial,IC['I_WATCH_ROOT'],7)
                put(initial,IC['I_WATCH_COUNT'],2)
                put(initial,IC['I_WATCH_IDS'],7);put(initial,IC['I_WATCH_IDS']+8,8)
                initial[IC['I_TREE_INPUT']+64:IC['I_TREE_INPUT']+64+len(raw)]=raw
                status,out,state,_=invoke(index,initial,phase)
                plan=list(struct.unpack('<8Q',out[:64])) if status==1 else None
                if unrelated:
                    assert status==1 and get(state,0)==phase and plan[:4]==[0,11,IC['I_TREE_INPUT']+64,4096],(label,phase,status,plan)
                elif phase==3 and label=='original-record':
                    # A known retained name changed before this new scan.
                    # The initial drain can select COW; the final fence below
                    # must still reject the same event during an observation.
                    assert status==1 and get(state,0)==3 and plan[:4]==[0,11,IC['I_TREE_INPUT']+64,4096]
                    assert get(state,IC['I_EVENT_MODE'])==1
                elif phase==3:
                    assert status==1 and get(state,0)==1 and plan[0]==257
                    assert get(state,IC['I_REBUILD'])==get(state,IC['I_FORCE_REBUILD'])==1
                else:
                    assert status==6 and get(state,0)==44 and get(state,96)==38
                observations.append({'phase':phase,'status':status,'next_phase':get(state,0),'plan':plan})
            report['watch'].append({'case':label,'passed':True,'input_hex':raw.hex(),
                                    'original_native_fence_unrelated':unrelated,'observations':observations})
        # A transferred watch stores its own root descriptor identity, including
        # the close continuation; it never inherits the previous watch's wd.
        for phase in (21,20):
            initial=fixture(4,0,'empty');put(initial,0,phase);put(initial,8,0);put(initial,16,18)
            frame=C['FRAMES']+C['FRAME_BYTES']
            put(initial,frame,16);put(initial,frame+8,44)
            put(initial,frame+64,23);put(initial,frame+72,19)
            put(initial,frame+80,Q_WATCHES);put(initial,frame+88,2)
            put(initial,Q_WATCHES,19);put(initial,Q_WATCHES+8,21)
            put(initial,IC['I_WATCH'],0);put(initial,IC['I_WATCH_ROOT'],7)
            put(initial,IC['I_FORCE_REBUILD'],1)
            status,out,state,_=invoke(index,initial,phase)
            assert status==6 and get(state,IC['I_WATCH'])==23 and get(state,IC['I_WATCH_ROOT'])==19
            assert get(state,IC['I_FORCE_REBUILD'])==0
            assert get(state,IC['I_WATCH_COUNT'])==2
            assert struct.unpack_from('<2Q',state,IC['I_WATCH_IDS'])==(19,21)
            report['publication'].append({'phase':phase,'passed':True,'watch':23,'root_wd':19,'complete_watch_ids':[19,21]})
        report['passed']=True
        return report
    finally:
        (output/'qualification.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    report=qualify(args.before.resolve(),args.after.resolve(),args.output.resolve())
    print(json.dumps({'passed':report['passed'],'projection':len(report['projection']),
                      'watch':len(report['watch']),'publication':len(report['publication'])}))

if __name__=='__main__':
    main()
