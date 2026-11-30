"""Actual native Value custody through the private heap continuation boundary.

Python supplies observations and explicit fault mutations only.  The protocol
and every Value operation execute their actual native images.  This component
gate does not certify the final heap public composition or native installation.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ctypes as C, json, struct, time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as NativeImage

PROBE = r'''
def heap_value_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    operation=hword(s,0)
    if operation==0 and length(s)==8:
        return heffect(o,HP_METADATA,0,0,0,0,0,0,20001)
    if operation==1 and length(s)==88:
        return hv_issue(o,hword(s,8),hword(s,16),hword(s,24),hword(s,32),hword(s,40),hword(s,48),hword(s,56),hword(s,64),hword(s,72),hword(s,80))
    if operation==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if operation==3 and length(s)==16:
        if hv_complete(o,hword(s,8)):
            return 0
        return 1
    if operation==4 and length(s)==16:
        if hv_take_owned(o,hword(s,8)):
            return 0
        return 1
    if operation==5 and length(s)==16:
        identifier=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,identifier)
        if identifier==HMC_MAX:
            return 1
        return 0
    if operation==6 and length(s)==16:
        if hp_release_begin(o,hword(s,8))!=0:
            return 0
        return 1
    if operation==7 and length(s)==24:
        if hp_release_finish(o,hword(s,8),hget(o,HV_KNOWN),hget(o,HV_CONSUMED),hget(o,HV_LOCAL_PENDING),hword(s,16)):
            return 0
        return 1
    if operation==8 and length(s)==16:
        hput(o,HMC_VALUE,hp_slot(o,hword(s,8)))
        return 0
    if operation==9 and length(s)==32:
        if hv_take_row_owned(o,hword(s,8),hword(s,16),hword(s,24)):
            return 0
        return 1
    if operation==10 and length(s)==8:
        if hv_reply_unchanged(o):
            return 0
        return 1
    if operation==11 and length(s)==8:
        if hcompletion(o,HP_METADATA,20001)==False:
            return 1
        return heffect(o,HP_METADATA,0,0,0,0,0,0,20001)
    return HMC_BAD
'''


def source_program():
    return protocol.bind(PROBE + '\n' + pool.SOURCE, common)


def frame(op, *, magic=b'HIABVQ01', a=(0,0,0), b=(0,0,0), c=(0,0,0), arg0=0, arg1=0, tail=b''):
    raw=bytearray(128)+tail
    raw[:8]=magic
    struct.pack_into('<Q',raw,8,op)
    for at,cap in ((24,a),(48,b),(72,c)):struct.pack_into('<3Q',raw,at,*cap)
    struct.pack_into('<3Q',raw,96,len(tail),arg0,arg1)
    return bytes(raw)


class Value:
    def __init__(self, raw):
        self.image=NativeImage(raw)
        self.context=C.create_string_buffer(256)
        self.calls=[]
        self.owned=set()
        code,out=self.call(frame(0,arg0=65536))
        assert code==0 and out[:8]==b'HIABVR01' and word(out,8)==0,(code,out[:128].hex())

    def call(self,raw):
        source=C.create_string_buffer(raw)
        target=C.create_string_buffer(16384)
        code=int(self.image.entry(source,len(raw),target,len(target),self.context,len(self.context)))
        assert source.raw==raw+b'\0'
        out=target.raw
        self.calls.append(dict(op=word(raw,8),request_bytes=len(raw),request_sha256=sha256(raw).hexdigest(),
                               native_returncode=code,status=word(out,8),reply_sha256=sha256(out).hexdigest()))
        return code,out

    def capture(self,out):
        cap=struct.unpack_from('<3Q',out,24)
        if cap[0]:self.owned.add(cap)
        return cap

    def release(self,cap):
        code,out=self.call(frame(29,magic=b'HIABVQ02',a=cap))
        assert code==0 and out[:8]==b'HIABVR02' and word(out,88)==1 and word(out,96)==1,(code,out[:128].hex())
        self.owned.remove(cap)

    def close(self):
        for cap in list(self.owned):self.release(cap)
        code,out=self.call(frame(47,magic=b'HIABVQ04'))
        assert code==0 and word(out,8)==0 and word(out,48)==0,(code,out[:128].hex())
        code,out=self.call(frame(20));assert code==0 and word(out,8)==0,(code,out[:128].hex())
        self.image.close()


class Driver:
    def __init__(self,native,value):
        self.native=native;self.value=value;self.k={**common.C,**protocol.C}
        self.state=initial(1<<20)
        assert native.call(self.state,0)==self.k['HMC_EFFECT']

    def issue(self,op,*,magic='HV_Q1',a=0,b=0,c=0,arg0=0,arg1=0,tail=b'',resume=31001):
        state=self.state;k=self.k;at=0
        if tail:
            at=word(state,k['HMC_DATA_NEXT'])or k['HMC_DATA']
            assert at+len(tail)<len(state)
            state[at:at+len(tail)]=tail
            put(state,k['HMC_DATA_NEXT'],(at+len(tail)+7)&~7)
        code=self.native.call(state,1,k[magic],op,a,b,c,arg0,arg1,at,len(tail),resume)
        if code==k['HMC_RESIZE']:
            assert word(state,k['HV_PENDING'])==0
            needed=word(state,k['HMC_RESIZE_NEEDED']);assert needed>len(state)
            state.extend(bytes(needed-len(state)))
            put(state,k['HMC_RESIZE_NEEDED'],0)
            code=self.native.call(state,1,k[magic],op,a,b,c,arg0,arg1,at,len(tail),resume)
        assert code==k['HV_CALL'],(op,code,word(state,k['HMC_DETAIL']))
        return resume

    def execute(self,resume,*,keep=False,destination=None):
        s=self.state;k=self.k
        assert self.native.call(s,2)==0
        at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
        actual=bytes(s[at:at+n]);code,out=self.value.call(actual)
        self.value.capture(out)
        if word(out,8)==0 and word(actual,8)in(23,28) and actual[:8]!=b'HIAHVP01':
            for index in range(word(out,64)):
                for offset in(16,40):
                    cap=struct.unpack_from('<3Q',out,8192+index*64+offset)
                    if cap[0]:self.value.owned.add(cap)
        s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
        put(s,k['HV_RETURN'],code);put(s,k['HV_RETURNED'],1)
        assert self.native.call(s,3,resume)==0,(word(actual,8),code,out[:176].hex(),word(s,k['HMC_DETAIL']))
        if keep:
            destination=k['HMC_TEMP']if destination is None else destination
            assert self.native.call(s,4,destination)==0
            assert self.native.call(s,4,destination)==1
        return out

    def send(self,op,*,keep=False,destination=None,**kw):
        resume=self.issue(op,**kw)
        return self.execute(resume,keep=keep,destination=destination)

    def scalar(self,kind,raw=b'',value=0):
        out=self.send(2,magic='HV_Q6',arg0=kind,arg1=value,tail=raw,keep=True)
        assert word(out,8)==0 and word(out,16)==kind
        assert self.native.call(self.state,5,self.k['HMC_TEMP'])==0
        return word(self.state,self.k['HMC_VALUE'])

    def slot(self,identifier):
        assert self.native.call(self.state,8,identifier)==0
        result=word(self.state,self.k['HMC_VALUE']);assert result
        return result

    def adopt_primary(self):
        assert self.native.call(self.state,5,self.k['HMC_TEMP'])==0
        return word(self.state,self.k['HMC_VALUE'])

    def take_row(self,index,kind):
        destination=self.k['HMC_TEMP']
        assert self.native.call(self.state,9,index,kind,destination)==0
        assert self.native.call(self.state,5,destination)==0
        identifier=word(self.state,self.k['HMC_VALUE'])
        assert self.native.call(self.state,9,index,kind,destination)==1
        return identifier


def controls(native,value):
    k={**common.C,**protocol.C};rows=[]
    def record(name,**extra):rows.append(dict(case=name,passed=True,**extra))
    d=Driver(native,value)
    strings=[b'',b'plain','字\ud800'.encode('utf-8','surrogatepass'),b'X'*20001]
    identifiers=[]
    for index,raw in enumerate(strings):
        ident=d.scalar(4,raw);identifiers.append(ident)
        out=d.send(7,magic='HV_Q6',a=d.slot(ident))
        assert word(out,16)==4 and word(out,72)==len(raw)
        assert word(d.state,k['HV_KNOWN'])==k['HMC_MAX']
        actual=bytearray()
        for at in range(0,len(raw),4096):
            n=min(4096,len(raw)-at)
            out=d.send(19,magic='HV_Q6',a=d.slot(ident),arg0=at,arg1=n)
            assert word(out,56)==at and word(out,64)==n and word(out,72)==len(raw)
            actual.extend(out[8192:8192+n])
        assert bytes(actual)==raw
        record('real-native-string-and-complete-immutable-tail-'+str(index),bytes=len(raw))
    for value_number in (0,-1,1,2**64,-2**64,2**4096,-2**4096):
        raw=str(value_number).encode();ident=d.scalar(2,raw);identifiers.append(ident)
        out=d.send(19,magic='HV_Q6',a=d.slot(ident),arg0=0,arg1=len(raw))
        assert out[8192:8192+len(raw)]==raw
        record('real-native-arbitrary-integer-'+str(value_number.bit_length())+'-'+str(value_number<0))
    for kind,flag in ((0,0),(1,0),(1,1)):
        ident=d.scalar(kind,value=flag);identifiers.append(ident)
        out=d.send(7,magic='HV_Q6',a=d.slot(ident));assert word(out,16)==kind
        record('real-native-exact-scalar-'+str(kind)+'-'+str(flag))
    original=d.slot(identifiers[1]);cap=struct.unpack_from('<3Q',d.state,original)
    out=d.send(5,a=original,keep=True)
    alias=struct.unpack_from('<3Q',out,24);assert alias!=cap
    assert native.call(d.state,5,k['HMC_TEMP'])==0
    alias_id=word(d.state,k['HMC_VALUE'])
    same=d.send(8,magic='HV_Q6',a=original,b=d.slot(alias_id))
    assert word(same,48)==1
    record('real-retained-alias-distinct-capability-same-object')
    # The context in this gate contains only ordinary values.  Q02's original
    # drop receipt reports actual completion; no deferred queue is synthesized.
    assert native.call(d.state,6,identifiers[1])==0
    out=d.send(29,magic='HV_Q2',a=original)
    assert word(d.state,k['HV_KNOWN'])==1 and word(d.state,k['HV_CONSUMED'])==1
    assert word(d.state,k['HV_LOCAL_PENDING'])==0
    assert word(d.state,k['HV_QUEUE_PENDING'])==k['HMC_MAX']
    value.owned.remove(cap)
    assert native.call(d.state,7,identifiers[1],0)==0
    assert d.state[original:original+32]==bytes(32)
    out=d.send(7,magic='HV_Q6',a=d.slot(alias_id));assert word(out,16)==4
    record('actual-drop-ack-revokes-only-original-token-alias-survives')
    a=d.scalar(2,b'7');b=d.scalar(2,b'7')
    out=d.send(62,magic='HV_Q13',a=d.slot(a),b=d.slot(b))
    assert word(out,8)==0 and word(out,16)==1 and word(out,48)==1
    assert word(d.state,k['HV_ACK_PROFILE'])==4
    assert word(d.state,k['HV_LOCAL_PENDING'])==word(d.state,k['HV_QUEUE_PENDING'])==0
    record('actual-private-q13-default-equality-and-full-deferred-trailer')
    # An authentic Value refusal is kept as its original status and publishes
    # no token.  A structurally valid response is never a success verdict.
    out=d.send(9,magic='HV_Q6',a=d.slot(a),b=d.slot(b))
    assert word(out,8)!=0 and out[24:48]==bytes(24)
    assert word(d.state,k['HV_STATUS'])==word(out,8)
    assert native.call(d.state,4,k['HMC_TEMP'])==1
    record('actual-native-type-refusal-is-not-success-or-fabricated-exception')
    # Every outer request byte and every captured Value request byte must still
    # match before the real Value function is allowed to execute.
    pending=Driver(native,value);pending.issue(7,magic='HV_Q6')
    baseline=bytes(pending.state);before=len(value.calls)
    for index in range(128):
        state=bytearray(baseline);state[k['HMC_EFFECT_AT']+index]^=1
        assert native.call(state,2)==1
        record('outer-frame-before-native-entry-'+str(index))
    at=word(baseline,k['HV_REQUEST'])
    for index in range(128):
        state=bytearray(baseline);state[at+index]^=1
        assert native.call(state,2)==1
        record('complete-value-frame-before-native-entry-'+str(index))
    assert len(value.calls)==before
    record('all-mutated-permissions-rejected-before-actual-value-call')
    pending=Driver(native,value)
    slot=k['HMC_TEMP'];struct.pack_into('<4Q',pending.state,slot,*alias,2)
    pending.issue(7,magic='HV_Q6',a=slot)
    baseline=bytes(pending.state)
    for index in range(32):
        state=bytearray(baseline);state[slot+index]^=1
        assert native.call(state,2)==1
        record('complete-borrowed-token-before-native-entry-'+str(index))
    assert native.call(pending.state,2)==0
    assert native.call(pending.state,2)==1
    assert word(pending.state,k['HV_PENDING'])==2
    # Drop only the test-side capability record; this is a borrow, not a new
    # independently owned token.  The Value call has not yet been performed.
    record('issued-value-permission-enters-once-only')
    late=Driver(native,value);struct.pack_into('<4Q',late.state,slot,*alias,2)
    resume=late.issue(7,magic='HV_Q6',a=slot)
    assert native.call(late.state,2)==0
    at,n=word(late.state,k['HV_REQUEST']),word(late.state,k['HV_REQUEST_N'])
    code,out=value.call(bytes(late.state[at:at+n]))
    late.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
    put(late.state,k['HV_RETURN'],code);put(late.state,k['HV_RETURNED'],1)
    late.state[at+104]^=1
    assert native.call(late.state,3,resume)==1
    assert word(late.state,k['HMC_UNKNOWN'])==1 and word(late.state,k['HV_PENDING'])==2
    assert word(late.state,k['HV_COMPLETED'])==0
    assert native.call(late.state,2)==1
    record('actual-call-late-source-mutation-preserves-unknown-and-forbids-replay')
    lost=Driver(native,value);struct.pack_into('<4Q',lost.state,slot,*alias,2)
    resume=lost.issue(5,a=slot);assert native.call(lost.state,2)==0
    at,n=word(lost.state,k['HV_REQUEST']),word(lost.state,k['HV_REQUEST_N'])
    code,out=value.call(bytes(lost.state[at:at+n]));returned=value.capture(out)
    assert code==0 and returned[0]
    assert native.call(lost.state,3,resume)==1
    assert word(lost.state,k['HMC_UNKNOWN'])==1 and word(lost.state,k['HV_PENDING'])==2
    assert word(lost.state,k['HV_COMPLETED'])==0
    assert native.call(lost.state,4,k['HMC_TEMP']+32)==1
    check,metadata=value.call(frame(7,a=returned))
    assert check==0 and word(metadata,8)==0
    # QA has the real observed return and can retire that exact capability;
    # the tested owner neither retries nor blindly drops an unknown token.
    value.release(returned)
    record('actual-retain-lost-ack-quarantines-without-replay-or-blind-drop')
    assert word(d.state,k['HMC_OBJECT_OUTCOME'])==k['HMC_MAX']
    assert word(d.state,k['HMC_OBJECT_FINISHED'])==0
    assert word(d.state,k['HMC_OBJECT_CLASSIFICATION'])==k['HMC_MAX']
    record('outer-primitive-starts-with-no-fabricated-object-outcome')
    # Enumeration and live iterator results own capabilities in 64-byte rows,
    # separate from the primary token.  Their complete native output is held
    # before any row transfers to the shared pool.
    e=Driver(native,value);e.send(4,keep=True);dictionary=e.adopt_primary()
    pairs=[]
    for index in range(3):
        key=e.scalar(4,('key-'+str(index)).encode());item=e.scalar(2,str(index).encode())
        e.send(10,a=e.slot(dictionary),b=e.slot(key),c=e.slot(item));pairs.append((key,item))
    enum=e.send(23,a=e.slot(dictionary),arg0=0,arg1=3)
    assert word(enum,64)==3 and word(e.state,k['HV_ROW_COUNT'])==3
    assert word(e.state,k['HV_OWNED_REMAINING'])==6
    baseline=bytes(e.state)
    bad=bytearray(baseline)
    assert native.call(bad,1,k['HV_Q1'],7,e.slot(dictionary),0,0,0,0,0,0,31001)==k['HMC_BAD']
    assert word(bad,k['HV_OWNED_REMAINING'])==6 and word(bad,k['HMC_UNKNOWN'])==1
    record('unconsumed-native-row-caps-forbid-overwriting-the-reply')
    mutations=list(range(8192,8192+3*64))+[128,136,144,152,160,16383]
    for offset in mutations:
        changed=bytearray(baseline);changed[k['HMC_VALUE_REPLY']+offset]^=1
        assert native.call(changed,9,0,0,k['HMC_TEMP'])==1
        assert native.call(changed,10)==1
        record('complete-native-row-or-trailer-drift-refused-'+str(offset))
    for index,kind in((3,0),(0,2),((1<<64)-1,0)):
        assert native.call(e.state,9,index,kind,k['HMC_TEMP'])==1
        record('native-row-selector-outside-actual-owned-result-'+str(index)+'-'+str(kind))
    observed=[]
    for index in range(3):observed.append((e.take_row(index,0),e.take_row(index,1)))
    assert word(e.state,k['HV_OWNED_REMAINING'])==0
    for original,actual in zip(pairs,observed):
        for prior,alias in zip(original,actual):
            out=e.send(8,a=e.slot(prior),b=e.slot(alias));assert word(out,48)==1
    record('all-enumerated-key-and-value-caps-transfer-once-and-retain-identity')
    for mode in(0,1,2):
        e.send(27,magic='HV_Q2',a=e.slot(dictionary),arg0=mode,keep=True)
        iterator=e.adopt_primary()
        # Value iterators read the current value at next, not a frozen snapshot.
        replacement=e.scalar(2,str(100+mode).encode())
        e.send(10,a=e.slot(dictionary),b=e.slot(pairs[0][0]),c=e.slot(replacement))
        out=e.send(28,magic='HV_Q2',a=e.slot(iterator))
        assert word(out,64)==1 and word(out,72)==8256 and out[24:48]==bytes(24)
        expected=(0,)if mode==0 else(0,1)if mode==1 else(1,)
        for kind in(0,1):
            if kind not in expected:assert native.call(e.state,9,0,kind,k['HMC_TEMP'])==1
        owned={kind:e.take_row(0,kind)for kind in expected}
        assert word(e.state,k['HV_OWNED_REMAINING'])==0
        if 0 in owned:assert word(e.send(8,a=e.slot(pairs[0][0]),b=e.slot(owned[0])),48)==1
        if 1 in owned:assert word(e.send(8,a=e.slot(replacement),b=e.slot(owned[1])),48)==1
        for unused in range(2):
            out=e.send(28,magic='HV_Q2',a=e.slot(iterator));assert word(out,64)==1
            for kind in expected:e.take_row(0,kind)
        out=e.send(28,magic='HV_Q2',a=e.slot(iterator))
        assert word(out,8)==0 and word(out,64)==0
        assert native.call(e.state,9,0,0,k['HMC_TEMP'])==1
        assert native.call(e.state,9,0,1,k['HMC_TEMP'])==1
        record('real-live-dictionary-iterator-mode-'+str(mode)+'-owned-row-and-exhaustion')
    # The original native iterator statuses remain facts.  No row or invented
    # exception capability is made from RuntimeError status14/status15.
    e.send(27,magic='HV_Q2',a=e.slot(dictionary),arg0=2,keep=True)
    changed_iterator=e.adopt_primary();newkey=e.scalar(4,b'new-size')
    e.send(10,a=e.slot(dictionary),b=e.slot(newkey),c=e.slot(pairs[0][1]))
    out=e.send(28,magic='HV_Q2',a=e.slot(changed_iterator))
    assert word(out,8)==14 and word(e.state,k['HV_STATUS'])==14
    assert word(e.state,k['HV_OWNED_REMAINING'])==0
    assert native.call(e.state,4,k['HMC_TEMP'])==native.call(e.state,9,0,1,k['HMC_TEMP'])==1
    record('actual-dictionary-size-RuntimeError-has-no-invented-exception-cap')
    e.send(4,keep=True);changed=e.adopt_primary()
    for key,item in pairs[:2]:e.send(10,a=e.slot(changed),b=e.slot(key),c=e.slot(item))
    e.send(27,magic='HV_Q2',a=e.slot(changed),arg0=0,keep=True);iterator=e.adopt_primary()
    e.send(28,magic='HV_Q2',a=e.slot(iterator));first=e.take_row(0,0)
    e.send(11,a=e.slot(changed),b=e.slot(first))
    e.send(10,a=e.slot(changed),b=e.slot(newkey),c=e.slot(pairs[0][1]))
    e.send(28,magic='HV_Q2',a=e.slot(iterator));e.take_row(0,0)
    out=e.send(28,magic='HV_Q2',a=e.slot(iterator))
    assert word(out,8)==15 and word(e.state,k['HV_STATUS'])==15
    assert word(e.state,k['HV_OWNED_REMAINING'])==0
    assert native.call(e.state,4,k['HMC_TEMP'])==native.call(e.state,9,0,0,k['HMC_TEMP'])==1
    record('actual-dictionary-keys-RuntimeError-has-no-invented-exception-cap')
    # The parent's closed HVP profile uses the real current Value arena and
    # deferred ACK, but its hash/found/physical-row fields are not delivery.
    e.send(1,magic='HV_PRIVATE',a=e.slot(dictionary),keep=True);copied=e.adopt_primary()
    e.send(2,magic='HV_PRIVATE',a=e.slot(dictionary),keep=True);keys=e.adopt_primary()
    assert word(e.send(8,a=e.slot(dictionary),b=e.slot(copied)),48)==0
    for target in(copied,keys):
        out=e.send(7,a=e.slot(target));assert word(out,16)==6 and word(out,48)==4
    record('private-real-dictionary-copy-and-cached-key-snapshot-use-shared-pool')
    out=e.send(3,magic='HV_PRIVATE',a=e.slot(keys),arg0=0,keep=True)
    captured=e.adopt_primary();cached_hash=word(out,56);physical_row=word(out,72)
    assert word(out,64)==1 and word(e.state,k['HV_ACK_PROFILE'])==4
    assert word(e.state,k['HV_DELIVERED'])==k['HMC_MAX']
    assert word(e.state,k['HV_KNOWN'])==k['HMC_MAX']
    assert word(e.state,k['HV_LOCAL_PENDING'])==word(e.state,k['HV_QUEUE_PENDING'])==0
    record('private-cached-hash-found-row-and-true-deferred-facts-remain-separate')
    e.send(4,magic='HV_PRIVATE',a=e.slot(keys),b=e.slot(captured),arg0=physical_row,arg1=cached_hash)
    out=e.send(4,magic='HV_PRIVATE',a=e.slot(keys),b=e.slot(captured),arg0=physical_row,arg1=cached_hash)
    assert word(out,8)==3 and word(e.state,k['HV_STATUS'])==3
    assert word(e.send(7,a=e.slot(keys)),48)==3
    assert word(e.send(7,a=e.slot(dictionary)),48)==4
    record('private-exact-physical-row-delete-is-real-and-repeat-is-refused')
    out=e.send(3,magic='HV_PRIVATE',a=e.slot(keys),arg0=(1<<64)-1)
    assert word(out,64)==0 and out[24:48]==bytes(24)
    assert native.call(e.state,4,k['HMC_TEMP'])==1
    record('private-empty-cursor-produces-no-owned-token')
    # A completed inner call may be followed by a new outer primitive, while
    # the previous reply can no longer be consumed under that new permission.
    receipt=k['HMC_RECEIPT_AT']
    struct.pack_into('<7Q',e.state,receipt,k['HMC_RECEIPT'],word(e.state,k['HMC_SEQUENCE']),0,0,0,0,1)
    assert native.call(e.state,11)==k['HMC_EFFECT']
    assert native.call(e.state,10)==1
    out=e.send(7,a=e.slot(dictionary));assert word(out,16)==6
    record('next-outer-permission-accepts-new-call-and-rejects-old-reply-consumption')
    # A completed, fully consumed call can reuse its private transfer area.
    # The old complete request/reply are checked before reuse, and an aliased
    # next input is copied before the old area is overwritten.
    u=Driver(native,value);ident=u.scalar(4,b'reused-value')
    u.send(7,magic='HV_Q6',a=u.slot(ident))
    storage=word(u.state,k['HV_BUFFER']);capacity=word(u.state,k['HV_CAPACITY'])
    extent=word(u.state,k['HMC_DATA_NEXT'])
    for _ in range(64):
        out=u.send(7,magic='HV_Q6',a=u.slot(ident))
        assert word(out,16)==4 and word(out,72)==12
        assert word(u.state,k['HV_BUFFER'])==storage and word(u.state,k['HV_CAPACITY'])==capacity
        assert word(u.state,k['HMC_DATA_NEXT'])==extent
    record('consumed-native-calls-reuse-fixed-transfer-extent',actual_calls=64)
    large=u.scalar(4,b'W'*65537)
    assert word(u.state,k['HV_BUFFER'])!=storage and word(u.state,k['HV_CAPACITY'])>capacity
    before=word(u.state,k['HMC_DATA_NEXT']);new_storage=word(u.state,k['HV_BUFFER'])
    out=u.send(7,magic='HV_Q6',a=u.slot(large));assert word(out,72)==65537
    assert word(u.state,k['HV_BUFFER'])==new_storage and word(u.state,k['HMC_DATA_NEXT'])==before
    record('actual-larger-request-grows-once-and-smaller-request-reuses-capacity')
    raw=b'captured-reply-alias'
    alias_source=u.scalar(4,raw)
    u.send(19,magic='HV_Q6',a=u.slot(alias_source),arg0=0,arg1=len(raw))
    tail=word(u.state,k['HV_REPLY_SNAPSHOT'])+8192
    sequence=word(u.state,k['HV_SEQUENCE'])
    assert bytes(u.state[tail:tail+len(raw)])==raw
    rc=native.call(u.state,1,k['HV_Q6'],2,0,0,0,4,0,tail,len(raw),31001)
    assert rc==k['HV_CALL'] and word(u.state,k['HV_SEQUENCE'])==sequence+1
    at=word(u.state,k['HV_REQUEST']);assert bytes(u.state[at+128:at+128+len(raw)])==raw
    u.execute(31001,keep=True);copied=u.adopt_primary()
    out=u.send(19,magic='HV_Q6',a=u.slot(copied),arg0=0,arg1=len(raw))
    assert out[8192:8192+len(raw)]==raw
    record('native-reply-alias-captured-before-reusing-request-and-reply-storage')
    tail=word(u.state,k['HV_REPLY_SNAPSHOT'])+8192
    put(u.state,k['HMC_DATA_NEXT'],len(u.state)-8)
    held={name:word(u.state,k[name])for name in('HV_SEQUENCE','HV_COMPLETED','HV_BUFFER','HV_CAPACITY','HV_BUFFER_COPY','HV_CAPACITY_COPY')}
    rc=native.call(u.state,1,k['HV_Q6'],2,0,0,0,4,0,tail,len(raw),31001)
    assert rc==k['HMC_RESIZE'] and word(u.state,k['HV_PENDING'])==0
    assert all(word(u.state,k[name])==value for name,value in held.items())
    needed=word(u.state,k['HMC_RESIZE_NEEDED']);assert needed>len(u.state)
    u.state.extend(bytes(needed-len(u.state)));put(u.state,k['HMC_RESIZE_NEEDED'],0)
    rc=native.call(u.state,1,k['HV_Q6'],2,0,0,0,4,0,tail,len(raw),31001)
    assert rc==k['HV_CALL'] and word(u.state,k['HV_SEQUENCE'])==held['HV_SEQUENCE']+1
    u.execute(31001,keep=True);u.adopt_primary()
    record('aliased-input-growth-preserves-previous-consumption-and-issues-once')
    pending=Driver(native,value);pending.issue(7,magic='HV_Q6')
    early=bytes(pending.state)
    for name in('HV_BUFFER','HV_CAPACITY','HV_BUFFER_COPY','HV_CAPACITY_COPY'):
        state=bytearray(early);put(state,k[name],word(state,k[name])+8)
        assert native.call(state,2)==1
        record('transfer-storage-identity-before-native-entry-'+name)
    checked=Driver(native,value);identifier=checked.scalar(4,b'late-storage')
    resume=checked.issue(7,magic='HV_Q6',a=checked.slot(identifier))
    assert native.call(checked.state,2)==0
    at,n=word(checked.state,k['HV_REQUEST']),word(checked.state,k['HV_REQUEST_N'])
    code,out=value.call(bytes(checked.state[at:at+n]));assert code==0
    checked.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
    put(checked.state,k['HV_RETURN'],code);put(checked.state,k['HV_RETURNED'],1)
    for name in('HV_BUFFER','HV_CAPACITY','HV_BUFFER_COPY','HV_CAPACITY_COPY'):
        state=bytearray(checked.state);put(state,k[name],word(state,k[name])+8)
        assert native.call(state,3,resume)==1
        assert word(state,k['HMC_UNKNOWN'])==1 and word(state,k['HV_PENDING'])==2
        record('transfer-storage-identity-after-actual-native-call-'+name)
    assert native.call(checked.state,3,resume)==0
    assert len(rows)==536,len(rows)
    rows.extend(cap_binding_controls(native,value))
    assert len(rows)==982,len(rows)
    return rows


def cap_binding_controls(native,value):
    """Cross-bind actual request caps to retained slots, including paired drift."""
    k={**common.C,**protocol.C};rows=[]
    def record(name,**extra):rows.append(dict(case=name,passed=True,**extra))
    d=Driver(native,value)
    d.send(4,keep=True);dictionary=d.adopt_primary()
    key=d.scalar(4,b'bound-key');item=d.scalar(2,b'17')
    d.send(4,keep=True);other_dictionary=d.adopt_primary()
    other_key=d.scalar(4,b'other-key');other_item=d.scalar(2,b'29')
    slots=[d.slot(x)for x in(dictionary,key,item)]
    substitutes=[bytes(d.state[d.slot(x):d.slot(x)+24])for x in(other_dictionary,other_key,other_item)]
    resume=d.issue(10,a=slots[0],b=slots[1],c=slots[2])
    issued=bytes(d.state)
    mutations=[(position,byte_index,None)for position in range(3)for byte_index in range(24)]
    mutations += [(position,None,substitutes[position])for position in range(3)]
    def paired(original,position,byte_index,replacement):
        state=bytearray(original)
        at=word(state,k['HV_REQUEST'])+24+position*24
        held=word(state,k['HV_SNAPSHOT'])+24+position*24
        if replacement is None:
            state[at+byte_index]^=1;state[held+byte_index]^=1
        else:
            state[at:at+24]=replacement;state[held:held+24]=replacement
        return state
    before=len(value.calls)
    for position,byte_index,replacement in mutations:
        state=paired(issued,position,byte_index,replacement)
        assert native.call(state,2)==1
        assert word(state,k['HV_PENDING'])==1
        assert word(state,k['HV_COMPLETED'])==word(issued,k['HV_COMPLETED'])
        record('paired-request-cap-before-entry-'+str(position)+'-'+str(byte_index),
               actual_replacement_cap=replacement is not None)
    assert len(value.calls)==before
    assert native.call(d.state,2)==0
    at,n=word(d.state,k['HV_REQUEST']),word(d.state,k['HV_REQUEST_N'])
    code,out=value.call(bytes(d.state[at:at+n]))
    assert code==0 and word(out,8)==0 and out[24:48]==bytes(24)
    d.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
    put(d.state,k['HV_RETURN'],code);put(d.state,k['HV_RETURNED'],1)
    returned=bytes(d.state);before=len(value.calls)
    for position,byte_index,replacement in mutations:
        state=paired(returned,position,byte_index,replacement)
        assert native.call(state,3,resume)==1
        assert word(state,k['HMC_UNKNOWN'])==1 and word(state,k['HV_PENDING'])==2
        assert word(state,k['HV_COMPLETED'])==word(returned,k['HV_COMPLETED'])
        record('paired-request-cap-after-real-call-'+str(position)+'-'+str(byte_index),
               actual_replacement_cap=replacement is not None)
    assert len(value.calls)==before
    assert native.call(d.state,3,resume)==0
    completed=bytes(d.state);assert native.call(d.state,10)==0
    for position,byte_index,replacement in mutations:
        state=paired(completed,position,byte_index,replacement)
        assert native.call(state,10)==1
        assert word(state,k['HV_PENDING'])==0 and word(state,k['HV_COMPLETED'])==word(completed,k['HV_COMPLETED'])
        record('paired-completed-request-cap-before-reply-use-'+str(position)+'-'+str(byte_index),
               actual_replacement_cap=replacement is not None)
        state=paired(completed,position,byte_index,replacement)
        assert native.call(state,1,k['HV_Q6'],7,slots[0],0,0,0,0,0,0,31001)==k['HMC_BAD']
        assert word(state,k['HV_SEQUENCE'])==word(completed,k['HV_SEQUENCE'])
        assert word(state,k['HMC_UNKNOWN'])==1
        record('paired-completed-request-cap-before-storage-reuse-'+str(position)+'-'+str(byte_index),
               actual_replacement_cap=replacement is not None)
    assert len(value.calls)==before
    out=d.send(7,magic='HV_Q6',a=slots[0])
    assert word(out,8)==0 and word(out,16)==6 and word(out,48)==1
    record('exact-three-real-caps-execute-and-next-request-reuses-storage')
    empty=Driver(native,value);resume=empty.issue(2,magic='HV_Q6',arg0=0)
    issued=bytes(empty.state);before=len(value.calls)
    for position in range(3):
        for byte_index in range(24):
            state=paired(issued,position,byte_index,None)
            assert native.call(state,2)==1
            record('paired-null-request-cap-before-entry-'+str(position)+'-'+str(byte_index))
    assert len(value.calls)==before
    out=empty.execute(resume)
    assert word(out,8)==0 and word(out,16)==0 and word(empty.state,k['HV_OWNED_REMAINING'])==1
    completed=bytes(empty.state);before=len(value.calls)
    for position in range(3):
        for byte_index in range(24):
            state=paired(completed,position,byte_index,None)
            assert native.call(state,4,k['HMC_TEMP'])==1
            assert word(state,k['HV_OWNED_REMAINING'])==1 and bytes(state[k['HMC_TEMP']:k['HMC_TEMP']+32])==bytes(32)
            record('paired-null-request-cap-before-owned-transfer-'+str(position)+'-'+str(byte_index))
    assert len(value.calls)==before
    assert native.call(empty.state,4,k['HMC_TEMP'])==0
    empty.adopt_primary()
    assert word(empty.state,k['HV_OWNED_REMAINING'])==0
    record('exact-null-cap-constructor-keeps-real-owned-delivery')
    assert len(rows)==446,len(rows)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--value-image',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(mode=0o700)
    inputs={str(p):p.read_bytes()for p in (args.image,args.value_image,Path(__file__),Path(common.__file__),Path(pool.__file__),Path(protocol.__file__))}
    report=dict(schema='hia.heap-real-value-protocol.component.v1',passed=False,
                scope='PRIVATE_TRANSPORT_AND_ACTUAL_ORDINARY_VALUE_CUSTODY',
                public_heap_qualified=False,actual_fixed_machine_bridge_qualified=False,
                arbitrary_foreign_protocols_qualified=False,installed_native_product_qualified=False,
                inputs={p:dict(bytes=len(b),sha256=sha256(b).hexdigest())for p,b in inputs.items()})
    native=Native(inputs[str(args.image)]);value=None;start=time.monotonic()
    try:
        value=Value(inputs[str(args.value_image)])
        report['cases']=controls(native,value)
        value.close();report['value_calls']=value.calls;value=None
        assert all(Path(p).read_bytes()==b for p,b in inputs.items())
        report.update(passed=True,elapsed_seconds=time.monotonic()-start,inputs_unchanged=True,
                      actual_native_value_receipts=True,ordinary_capability_count_retired_to_zero=True)
    finally:
        if value is not None:
            report['value_calls']=value.calls
            try:value.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        native.close()
        (args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=report['passed'],cases=len(report.get('cases',[])),result=str(args.output/'report.json'))),flush=True)


if __name__=='__main__':
    main()
