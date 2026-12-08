"""Independent byte-level admission cases; no import of the HIA implementation."""
from pathlib import Path
import hashlib
import struct

HERE = Path(__file__).resolve().parent
BAD = 4294967295
CAPACITY = 4294967294
WORKSPACE = 4294967293
MAX = (1 << 64) - 1
TRACE_SIZE = 3968
Z = 3456
PINS = {
    "positive.request": "d49cf1310bd4fa2f346e8bde13b849a5c8ceea8035c399e5053568a189ce526f",
    "positive.trace": "cc3057d2bff23f969a1092ee9bf117b19d465a004323480bf347550311428b44",
}

def word(raw, offset):
    return struct.unpack_from("<Q", raw, offset)[0]

def put(raw, offset, value):
    struct.pack_into("<Q", raw, offset, value)

def fixture():
    request = (HERE / "fixtures/positive.request").read_bytes()
    trace = (HERE / "fixtures/positive.trace").read_bytes()
    assert len(request) == 224 and len(trace) == TRACE_SIZE
    assert hashlib.sha256(request).hexdigest() == PINS["positive.request"]
    assert hashlib.sha256(trace).hexdigest() == PINS["positive.trace"]
    return request, trace

def bind(request, trace, repair_request=True):
    trace = bytearray(trace)
    if repair_request:
        trace[Z + 416:Z + 448] = hashlib.sha256(request).digest()
    return hashlib.sha256(trace).digest() + bytes(request) + bytes(trace)

def expected_output(raw):
    request, trace = raw[32:256], raw[256:]
    return b"HIDCAD01" + struct.pack("<7Q", 1, word(trace, Z + 24),
        word(trace, Z + 32), 6, 4, word(trace, Z + 72), word(trace, Z + 88)
    ) + hashlib.sha256(request).digest() + hashlib.sha256(trace).digest()

def cases(include_byte_binding=True):
    request, trace = fixture()
    original = bind(request, trace)
    assert original[32:256] == request and original[256:] == trace
    rows = []
    def add(label, raw, result=BAD, capacity=160, workspace=8192, category="semantic"):
        rows.append({"label": label, "input": bytes(raw), "result": result,
            "capacity": capacity, "workspace": workspace, "category": category,
            "expected": expected_output(raw) if result == 128 else b""})
    add("original-mac-six-stage-receipt", original, 128, category="original")
    for capacity in (128, 129, 160):
        add("positive-output-capacity-" + str(capacity), original, 128, capacity, category="capacity")
    for workspace in (8192, 8193, 16384):
        add("positive-workspace-" + str(workspace), original, 128, workspace=workspace, category="capacity")
    for capacity in (0, 1, 127):
        add("refuse-output-capacity-" + str(capacity), original, CAPACITY, capacity, category="capacity")
    for workspace in (0, 1, 1088, 8191):
        add("refuse-workspace-" + str(workspace), original, WORKSPACE, workspace=workspace, category="capacity")
    for size in (0, 1, 31, 32, 255, 256, 319, 320, 831, 832, 3711, 3712, 4223):
        add("refuse-input-size-" + str(size), original[:size], category="extent")
    add("refuse-input-trailing-byte", original + b"\0", category="extent")
    for i in range(6):
        add("refuse-absent-stage-" + str(i), original[:256+i*576] + original[256+(i+1)*576:], category="extent")
    if include_byte_binding:
        for i in range(len(original)):
            raw = bytearray(original)
            raw[i] ^= 1
            add("fixed-prior-pin-byte-%04d" % i, raw, category="prior-byte-binding")

    # Every semantic control below recomputes the prior trace digest. Request
    # controls also recompute the summary's request digest, so a hash mismatch
    # cannot mask a missing semantic condition.
    def trace_word(label, offset, value):
        t = bytearray(trace); put(t, offset, value)
        add(label, bind(request, t))
    def request_word(label, offset, value):
        r = bytearray(request); put(r, offset, value)
        add(label, bind(r, trace))
    request_bad = {0: 0, 8: 1, 16: 179, 80: 1007371, 88: 476670,
                   96: 115723, 104: 16777215, 112: 1, 120: 0}
    for offset, value in request_bad.items():
        request_word("request-word-%03d" % offset, offset, value)
    request_word("request-parent-high", 8, 2147483648)
    for i in range(7):
        request_word("request-fd-low-%d" % i, 24+i*8, 2)
        request_word("request-fd-high-%d" % i, 24+i*8, 32)
        for j in range(i):
            request_word("request-fd-alias-%d-%d" % (i,j), 24+i*8, word(request,24+j*8))
    for i in range(128,224):
        r=bytearray(request);r[i]^=1
        add("request-bound-digest-byte-%d" % i,bind(r,trace))
    for stage in range(6):
        b, l = stage*576, stage*576+64
        birth_bad = {0: 0, 8: 2, 16: word(trace,Z+24), 24: 0,
                     32: 1000000, 40: word(trace,Z+24)+1,
                     48: word(trace,l+120), 56: 1}
        for offset, value in birth_bad.items():
            trace_word("stage-%d-birth-%03d" % (stage,offset),b+offset,value)
        trace_word("stage-%d-child-high" % stage,b+16,2147483648)
        trace_word("stage-%d-fork-before-start" % stage,b+48,word(trace,l+112)-1)
        constants = {0:0,8:2,16:1,24:word(trace,Z+24)+1,32:word(request,8)+1,
            40:word(trace,b+16)+1,48:word(trace,b+24)+1,56:word(trace,b+32)+1,
            64:1,72:0,80:0,88:word(trace,Z+96)+1,96:word(trace,Z+104)+1,
            104:19 if stage%2==0 else 14,112:word(trace,Z+72)-1,
            120:word(trace,l+120)+1,128:word(trace,b+48)-1,
            136:word(trace,l+136)+1,144:word(trace,l+136),
            192:word(trace,l+192)-1,200:word(trace,l+200)-1,208:word(trace,l+208)-1,
            216:0,224:9,232:16777215,240:31,248:1,352:0,360:1,368:191,
            376:0,384:0,392:0,400:4194303,408:1048575,416:3}
        for offset,value in constants.items():
            trace_word("stage-%d-terminal-%03d" % (stage,offset),l+offset,value)
        for offset in list(range(152,192))+list(range(472,512)):
            t=bytearray(trace);t[l+offset]=1
            add("stage-%d-reserved-byte-%03d" % (stage,offset),bind(request,t))
        for offset in range(256,352):
            t=bytearray(trace);t[l+offset]^=1
            add("stage-%d-digest-byte-%03d" % (stage,offset),bind(request,t))
        for field in range(3):
            trace_word("stage-%d-device-high-%d" % (stage,field),l+424+field*16,1<<32)
            trace_word("stage-%d-inode-zero-%d" % (stage,field),l+432+field*16,0)
        for left,right in ((0,1),(0,2),(1,2)):
            t=bytearray(trace);t[l+424+right*16:l+440+right*16]=t[l+424+left*16:l+440+left*16]
            add("stage-%d-file-role-alias-%d-%d" % (stage,left,right),bind(request,t))
        if stage:
            t=bytearray(trace)
            t[b+16:b+40]=t[16:40]
            t[l+40:l+64]=t[16:40]
            add("stage-%d-reused-pid-start" % stage,bind(request,t))
            trace_word("stage-%d-start-before-prior-end" % stage,l+112,word(trace,l-576+144)-1)
    # Break the required equality of reused source, packer and constructed
    # executable identities while retaining every code and input digest.
    for stage,field in ((2,1),(4,1),(3,0),(5,0),(2,0),(4,0)):
        at=stage*576+64+424+field*16
        trace_word("stage-%d-required-file-identity-%d" % (stage,field),at+8,word(trace,at+8)+100000)
    for a,b in ((0,1),(0,4),(1,5),(2,3)):
        t=bytearray(trace)
        t[a*576+64+456:a*576+64+472]=t[b*576+64+456:b*576+64+472]
        add("cross-stage-output-alias-%d-%d"%(a,b),bind(request,t))
    summary_bad={0:0,8:2,16:1,24:word(request,8),32:word(request,8)+1,
        40:7,48:3,56:179,64:2,72:word(trace,Z+88)+1,
        80:word(trace,Z+80)-1,88:word(trace,Z+80),96:0,104:0,
        112:4,120:1048575,448:1007371,456:476670,464:115723,472:1007371}
    for offset,value in summary_bad.items():
        trace_word("summary-word-%03d" % offset,Z+offset,value)
    for offset in list(range(128,416))+list(range(448,512)):
        # Size words already have word controls; include all reserved bytes.
        if 448<=offset<480:
            continue
        t=bytearray(trace);t[Z+offset]^=1
        add("summary-byte-%03d" % offset,bind(request,t))
    for offset in range(416,448):
        t=bytearray(trace);t[Z+offset]^=1
        add("summary-request-digest-byte-%03d"%offset,bind(request,t,False))
    for label,numer,denom in (("zero-numerator",0,3),("zero-denominator",125,0),
        ("wide-numerator",1<<32,3),("wide-denominator",125,1<<32),
        ("duration-overflow",1,(1<<32)-1)):
        t=bytearray(trace);put(t,Z+96,numer);put(t,Z+104,denom)
        for stage in range(6):
            put(t,stage*576+64+88,numer);put(t,stage*576+64+96,denom)
        add(label,bind(request,t))
    trace_word("construction-start-add-overflow",Z+72,MAX-1)
    for stage in range(6):
        trace_word("stage-%d-start-add-overflow"%stage,stage*576+64+112,MAX-1)
        trace_word("stage-%d-cleanup-add-overflow"%stage,stage*576+64+128,MAX-1)

    # Additional accepted data controls vary all dynamic identities, timebase,
    # timestamps and descriptor numbers. They prove that this is a profile
    # validator, not a frozen receipt cache; they do not assert OS execution.
    for label,numer,denom,clamped in (("unit-timebase",1,1,False),
        ("ceil-timebase",7,3,False),("deadline-clamped",125,3,True)):
        r,t=bytearray(request),bytearray(trace)
        put(r,8,12001)
        for i in range(7):put(r,24+i*8,20+i)
        put(t,Z+24,12002);put(t,Z+32,12001)
        put(t,Z+72,100000)
        def dur(seconds):return (seconds*1000000000*denom+numer-1)//numer
        deadline=100000+dur(180)
        put(t,Z+80,deadline);put(t,Z+96,numer);put(t,Z+104,denom)
        previous=100000
        for stage in range(6):
            b,l=stage*576,stage*576+64
            start=100000+dur(stage*2+1)
            if clamped and stage==5:start=100000+dur(178)
            end=start+dur(1)
            put(t,b+16,13000+stage);put(t,b+24,1700000000+stage);put(t,b+32,stage)
            put(t,b+40,12002);put(t,b+48,start+1)
            put(t,l+24,12002);put(t,l+32,12001)
            t[l+40:l+64]=t[b+16:b+40]
            put(t,l+88,numer);put(t,l+96,denom);put(t,l+112,start)
            put(t,l+120,min(start+dur(20 if stage%2==0 else 15),deadline))
            put(t,l+128,end-1);put(t,l+136,end-1+dur(3));put(t,l+144,end)
            for field in range(3):
                at=l+424+field*16;put(t,at,2);put(t,at+8,word(t,at+8)+10000000)
            previous=end
        put(t,Z+88,previous+1)
        add("accepted-rebound-data-"+label,bind(r,t),128,category="rebound-data")
    labels=[r["label"] for r in rows]
    assert len(labels)==len(set(labels))
    return rows
