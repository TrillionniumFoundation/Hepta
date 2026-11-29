"""Native private-frame and pool-ledger controls, not Value ownership admission.

Opaque token words in this narrow unit gate are mechanical test data.  The
final composition must additionally drive the actual native Value receipts.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ctypes as C, json, mmap, struct, time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool

PROBE = r'''
def heap_mechanical_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    op=hword(s,0)
    if op==0 and length(s)==72:
        return heffect(o,hword(s,8),hword(s,16),hword(s,24),hword(s,32),hword(s,40),hword(s,48),hword(s,56),hword(s,64))
    if op==1 and length(s)==24:
        if hcompletion(o,hword(s,8),hword(s,16)):
            return 0
        return 1
    if op==2 and length(s)==16:
        return hfail(o,hword(s,8))
    if op==3 and length(s)==16:
        value=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,value)
        if value==HMC_MAX:
            return 1
        return 0
    if op==4 and length(s)==16:
        value=hp_release_begin(o,hword(s,8))
        if value==0:
            return 1
        return 0
    if op==5 and length(s)==56:
        if hp_release_finish(o,hword(s,8),hword(s,16),hword(s,24),hword(s,32),hword(s,40)):
            return 0
        return 1
    if op==6 and length(s)==24:
        if hp_borrow(o,hword(s,8),hword(s,16)):
            return 0
        return 1
    if op==7 and length(s)==8:
        hput(o,HMC_VALUE,hp_held_count(o))
        return 0
    if op==8 and length(s)==16:
        hput(o,HMC_VALUE,halloc(o,hword(s,8)))
        return 0
    return HMC_BAD
'''


def source_program():
    return common.bind(PROBE + '\n' + pool.SOURCE)


def put(state, at, value):
    struct.pack_into('<Q', state, at, value)


def word(state, at):
    return struct.unpack_from('<Q', state, at)[0]


def initial(size=65536):
    state = bytearray(size)
    for key, value in (('HMC_MAGIC_AT', common.C['HMC_MAGIC']), ('HMC_STATE', 1),
                       ('HMC_PROFILE', common.C['HMC_HEAP']), ('HMC_CLEANUP_KNOWN', 1),
                       ('HMC_FLAGS', common.C['HMC_HEAP'])):
        put(state, common.C[key], value)
    return state


class Native:
    def __init__(self, image):
        self.image = mmap.mmap(-1, len(image), prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
        self.image.write(image)
        self.fn = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint64, C.c_void_p, C.c_uint64,
                             C.c_void_p, C.c_uint64)(C.addressof(C.c_char.from_buffer(self.image)))
    def call(self, state, *words):
        wire = struct.pack('<'+'Q'*len(words), *words)
        source = C.create_string_buffer(wire)
        target = (C.c_ubyte * len(state)).from_buffer(state)
        code = int(self.fn(source, len(wire), target, len(state), None, 0))
        assert source.raw[:len(wire)] == wire
        return code
    def close(self):
        self.fn = None
        self.image.close()


def controls(native):
    k = common.C
    rows = []
    def record(name):
        rows.append(dict(case=name, passed=True))
    def issued():
        state = initial()
        assert native.call(state, 0, k['HP_HASH'], 7, 11, 13, 17, 33000, 16, 10001) == k['HMC_EFFECT']
        expected = struct.pack('<10Q', k['HP_HASH'], 7, 11, 13, 17, 33000, 16, 10001, 1, k['HMC_HEAP']) + bytes(48)
        assert state[k['HMC_EFFECT_AT']:k['HMC_EFFECT_AT']+128] == expected
        assert state[k['HMC_ISSUED']:k['HMC_ISSUED']+128] == expected
        at=k['HMC_RECEIPT_AT']
        for offset, value in ((0,k['HMC_RECEIPT']), (8,1), (16,0), (24,34000), (32,16), (40,0), (48,1)):
            put(state,at+offset,value)
        return state
    baseline=issued()
    for byte in range(128):
        state=bytearray(baseline);state[k['HMC_EFFECT_AT']+byte]^=1
        assert native.call(state,1,k['HP_HASH'],10001)==1
        assert word(state,k['HMC_PENDING'])==1 and word(state,k['HMC_COMPLETED'])==0
        record('full-issued-frame-byte-'+str(byte))
    for offset, value in ((0,0),(8,0),(16,3),(24,32767),(24,65535),(32,65536),(48,2),
                          *((at,1) for at in range(56,128,8))):
        state=bytearray(baseline);put(state,k['HMC_RECEIPT_AT']+offset,value)
        assert native.call(state,1,k['HP_HASH'],10001)==1
        assert word(state,k['HMC_COMPLETED'])==0 and word(state,k['HMC_PENDING'])==1
        record('completion-field-'+str(offset)+'-'+str(value))
    for at, value in ((k['HMC_RECEIPT_AT']+16,2),(k['HMC_RECEIPT_AT']+48,0)):
        state=bytearray(baseline);put(state,at,value)
        assert native.call(state,1,k['HP_HASH'],10001)==1
        assert word(state,k['HMC_UNKNOWN'])==1 and word(state,k['HMC_CLEANUP_KNOWN'])==0
        assert word(state,k['HMC_COMPLETED'])==0 and word(state,k['HMC_PENDING'])==1
        assert native.call(state,0,k['HP_METADATA'],0,0,0,0,0,0,10001)==k['HMC_BAD']
        assert word(state,k['HMC_PENDING'])==1
        record('unknown-outcome-retains-issued-permission-'+str(at))
    for status in (0,1):
        state=bytearray(baseline);put(state,k['HMC_RECEIPT_AT']+16,status)
        assert native.call(state,1,k['HP_HASH'],10001)==0
        assert word(state,k['HMC_COMPLETED'])==1 and word(state,k['HMC_PENDING'])==0
        assert word(state,k['HMC_RESULT'])==34000 and word(state,k['HMC_RESULT_N'])==16
        assert native.call(state,1,k['HP_HASH'],10001)==1
        record('once-only-known-outcome-'+str(status))
    state=issued();assert native.call(state,2,91)==k['HMC_BAD']
    assert word(state,k['HMC_PENDING'])==1 and word(state,k['HMC_UNKNOWN'])==1
    record('failure-does-not-clear-unknown-pending')
    for missing in ('HMC_CLEANUP_KNOWN','HMC_STATE'):
        state=initial();put(state,k[missing],0)
        assert native.call(state,0,k['HP_METADATA'],0,0,0,0,0,0,10001)==k['HMC_BAD']
        record('entry-requires-'+missing)
    state=initial();put(state,k['HMC_UNKNOWN'],1)
    assert native.call(state,0,k['HP_METADATA'],0,0,0,0,0,0,10001)==k['HMC_BAD']
    record('unknown-context-cannot-issue')
    state=initial();cap=k['HMC_TEMP']
    for index in range(65):
        struct.pack_into('<4Q',state,cap,1000+index,2000+index,3000+index,1)
        assert native.call(state,3,cap)==0 and word(state,k['HMC_VALUE'])==index
        assert state[cap:cap+32]==bytes(32)
        assert native.call(state,3,cap)==1
    assert native.call(state,7)==0 and word(state,k['HMC_VALUE'])==65
    assert word(state,k['HMC_POOL_N'])==65 and word(state,k['HMC_POOL_CAP'])==128
    record('append-only-growth-transfers-owned-slots-once')
    assert native.call(state,6,3,cap)==0
    assert struct.unpack_from('<4Q',state,cap)==(1003,2003,3003,2)
    assert native.call(state,3,cap)==1
    state[cap:cap+32]=bytes(32)
    assert native.call(state,4,3)==0 and native.call(state,4,3)==1
    pending=bytearray(state)
    slot=word(state,k['HMC_POOL'])+3*32
    for byte in range(32):
        changed=bytearray(pending);changed[slot+byte]^=1
        assert native.call(changed,5,3,1,1,0,0,0)==1
        assert word(changed,k['HMC_POOL_PENDING_ACTIVE'])==1
        record('pending-token-byte-'+str(byte))
    assert native.call(state,5,3,1,1,0,1,0)==0
    assert state[slot:slot+32]==bytes(32) and word(state,k['HMC_NEEDS_CLEANUP'])==1
    assert native.call(state,6,3,cap)==1 and native.call(state,4,3)==1
    struct.pack_into('<4Q',state,cap,9001,9002,9003,1)
    assert native.call(state,3,cap)==0 and word(state,k['HMC_VALUE'])==65
    record('explicit-drop-revokes-only-one-handle-never-reuses-id')
    state=bytearray(pending)
    assert native.call(state,5,3,0,0,0,0,0)==1
    assert word(state,k['HMC_UNKNOWN'])==1 and word(state,k['HMC_POOL_PENDING_ACTIVE'])==1
    assert word(state,slot+24)==3 and native.call(state,6,3,cap)==1
    record('lost-native-drop-ack-quarantines-token')
    state=bytearray(pending)
    assert native.call(state,5,3,1,0,1,0,0)==1
    assert word(state,slot+24)==1 and word(state,k['HMC_POOL_PENDING_ACTIVE'])==0
    assert word(state,k['HMC_NEEDS_CLEANUP'])==1
    record('known-unconsumed-native-drop-retains-actual-handle')
    small=initial(k['HMC_DATA']+1)
    struct.pack_into('<4Q',small,cap,71,72,73,1)
    assert native.call(small,3,cap)==1
    assert struct.unpack_from('<4Q',small,cap)==(71,72,73,1) and word(small,k['HMC_POOL_N'])==0
    need=word(small,k['HMC_RESIZE_NEEDED']);assert need>len(small)
    small.extend(bytes(need-len(small)))
    assert native.call(small,3,cap)==0 and word(small,k['HMC_VALUE'])==0
    record('real-extent-growth-preserves-unadopted-ownership-slot')
    # Value authenticates both full tag words; zero is an ordinary tag value.
    # Only its capability index is the absent-capability sentinel.  These are
    # still opaque ledger controls, not fabricated native ownership receipts.
    for first,second in ((0,73),(71,0),(0,0)):
        state=initial()
        struct.pack_into('<4Q',state,cap,70,first,second,1)
        assert native.call(state,3,cap)==0 and word(state,k['HMC_VALUE'])==0
        assert native.call(state,6,0,cap)==0
        assert struct.unpack_from('<4Q',state,cap)==(70,first,second,2)
        record('zero-authentication-tag-is-not-absent-'+str(first)+'-'+str(second))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    image=args.image.read_bytes();native=Native(image);args.output.mkdir(mode=0o700)
    names=(Path(common.__file__),Path(pool.__file__),Path(__file__))
    held={str(p):p.read_bytes()for p in names}
    report=dict(schema='hia.heap-native-mechanics.unit.v1',passed=False,
                scope='PRIVATE_ISSUED_FRAME_AND_OPAQUE_POOL_LEDGER_ONLY',
                actual_native_value_ownership_qualified=False,public_heap_qualified=False,
                sources={p:dict(bytes=len(b),sha256=sha256(b).hexdigest())for p,b in held.items()},
                image=dict(bytes=len(image),sha256=sha256(image).hexdigest()))
    start=time.monotonic()
    try:
        report['cases']=controls(native)
        assert all(Path(p).read_bytes()==b for p,b in held.items())and args.image.read_bytes()==image
        report.update(passed=True,elapsed_seconds=time.monotonic()-start,inputs_unchanged=True)
    finally:
        native.close();(args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True,cases=len(report['cases']),result=str(args.output/'report.json'))),flush=True)


if __name__=='__main__':
    main()
