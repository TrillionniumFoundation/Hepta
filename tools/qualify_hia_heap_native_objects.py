"""Real native object operations and old exact-wire comparisons.

The test driver copies captured requests to the actual native Value and
integer entries.  All choices, custody transfers, exception construction and
wire encoding under test execute the native object image.  This is a private
component gate; complete heap analysis and installation are separate gates.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ast, ctypes as C, json, struct, sys, time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_objects as objects
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_value_protocol import Value, frame

ORIGINAL_HEAP='cf0c1ebdedc96bff20d8d3c7074faec13b953ef980d5bd1bfd990b0cd8179628'
ORIGINAL_STATIC='6b838220703fdda0f9d5063f16416ee86518cc0be80ef9dd281fc3d9c04bef41'
ORIGINAL_TRANSPORT='73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23'

PROBE=r'''
def heap_object_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    operation=hword(s,0)
    if operation==0 and length(s)==24:
        return heffect(o,hword(s,8),hword(s,16),0,0,0,0,0,20001)
    if operation==6 and length(s)==32:
        return heffect(o,hword(s,8),hword(s,16),hword(s,24),0,0,0,0,20001)
    if operation==1 and length(s)==8:
        return ho_step(o)
    if operation==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if operation==3 and length(s)==8:
        if hi_enter(o):
            return 0
        return 1
    if operation==4 and length(s)==16:
        if hcompletion(o,hword(s,8),20001):
            return 0
        return 1
    if operation==5 and length(s)==16:
        identifier=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,identifier)
        if identifier==HMC_MAX:
            return 1
        return 0
    return HMC_BAD
'''


def source_program():
    return objects.bind(PROBE,common,protocol,pool,wire)


def original_functions(directory):
    result={}
    for name,expected,selected in (
        ('hia_heap_bound_native.py',ORIGINAL_HEAP,{'_metadata','_wire'}),
        ('hia_static_budget_native.py',ORIGINAL_STATIC,{'_metadata','_binary_integer'}),
        ('hia_instruction_policy_native.py',ORIGINAL_TRANSPORT,{'transport'}),
    ):
        raw=(directory/name).read_bytes();assert sha256(raw).hexdigest()==expected
        tree=ast.parse(raw)
        body=[node for node in tree.body if isinstance(node,ast.FunctionDef)and node.name in selected]
        assert {node.name for node in body}==selected
        scope=dict(struct=struct,MASK=(1<<64)-1,
                   rejected=lambda detail:(_ for _ in()).throw(ValueError(detail)))
        exec(compile(ast.Module(body=body,type_ignores=[]),name,'exec'),scope)
        result[name]=scope
    return result


class ActualValues(Value):
    def __init__(self,raw=None,*,parent=None):
        self.parent=parent
        if parent is None:
            super().__init__(raw)
        else:
            self.calls=[];self.owned=set()
            self.initial_live=word(self.request(47,magic=b'HIABVQ04'),48)

    def call(self,request):
        if self.parent is None:
            code,out=super().call(request)
        else:
            code,out=self.parent.invoke(request,on=16384)
            self.calls.append(dict(op=word(request,8),magic=request[:8].decode('ascii'),
                                   request_bytes=len(request),request_sha256=sha256(request).hexdigest(),
                                   request_header=request[:128].hex(),
                                   native_returncode=code,status=word(out,8),
                                   reply_sha256=sha256(out).hexdigest(),reply_header=out[:176].hex()))
        if code==0 and out[:8]in(b'HIABVR01',b'HIABVR02'):
            op=word(request,8)
            if out[:8]==b'HIABVR02'and word(out,88)==1 and word(out,96)==1:
                self.owned.discard(struct.unpack_from('<3Q',request,24))
            else:
                self.capture(out)
                if word(out,8)==0 and op in(23,28)and request[:8]!=b'HIAHVP01':
                    for index in range(word(out,64)):
                        for offset in(16,40):
                            cap=struct.unpack_from('<3Q',out,8192+index*64+offset)
                            if cap[0]:self.owned.add(cap)
                if word(out,8)==0 and op==26:
                    # The controlled exceptions below have the original
                    # three whole parts in one exact diagnostic row.
                    for offset in(8224,8248,8272):
                        cap=struct.unpack_from('<3Q',out,offset)
                        if cap[0]:self.owned.add(cap)
        return code,out

    def close(self):
        if self.parent is None:
            return super().close()
        for cap in list(self.owned):self.release(cap)
        assert not self.owned
        assert word(self.request(47,magic=b'HIABVQ04'),48)==self.initial_live
        self.parent.close()

    def release(self,cap):
        code,out=self.call(frame(29,magic=b'HIABVQ02',a=cap))
        assert code==0 and out[:8]==b'HIABVR02'and word(out,88)==word(out,96)==1
        self.owned.discard(cap)

    def request(self,op,**kwargs):
        code,out=self.call(frame(op,**kwargs));assert code==0 and word(out,8)==0,(op,code,out[:176].hex())
        return out

    def cap(self,op,**kwargs):
        return struct.unpack_from('<3Q',self.request(op,**kwargs),24)

    def scalar(self,value):
        if value is None:return self.cap(2,magic=b'HIABVQ06',arg0=0)
        if type(value)is bool:return self.cap(2,magic=b'HIABVQ06',arg0=1,arg1=int(value))
        if type(value)is int:return self.cap(2,magic=b'HIABVQ06',arg0=2,tail=str(value).encode())
        if type(value)is float:return self.cap(2,magic=b'HIABVQ06',arg0=3,tail=struct.pack('<d',value))
        if type(value)is str:return self.cap(2,magic=b'HIABVQ06',arg0=4,tail=value.encode('utf-8','surrogatepass'))
        raise AssertionError(type(value))

    def container(self,kind,pairs=()):
        result=self.cap(4 if kind==6 else 3,magic=b'HIABVQ06'if kind==6 else b'HIABVQ07')
        for item in pairs:
            if kind==6:
                key,value=item;self.request(10,a=result,b=key,c=value)
            else:self.request(16,a=result,b=item)
        if kind==11:result=self.cap(40,magic=b'HIABVQ11',a=result)
        return result

    def text(self,cap):
        meta=self.request(7,magic=b'HIABVQ06',a=cap);assert word(meta,16)==4
        n=word(meta,72);raw=bytearray()
        for at in range(0,n,8192):
            size=min(8192,n-at);reply=self.request(19,magic=b'HIABVQ06',a=cap,arg0=at,arg1=size)
            raw.extend(reply[8192:8192+size])
        return raw.decode('utf-8','surrogatepass')

    def exception(self,cap,classid=26,typename='RuntimeError'):
        actual=self.cap(36,magic=b'HIABVQ06',a=cap)
        expected=self.cap(32,magic=b'HIABVQ06',arg0=classid)
        assert word(self.request(8,a=actual,b=expected),48)==1
        parts=self.request(26,magic=b'HIABVQ02',a=cap)
        namespace,args,name=[struct.unpack_from('<3Q',parts,at)for at in(8224,8248,8272)]
        for item in(namespace,args,name):self.owned.add(item)
        assert self.text(name)==typename
        meta=self.request(7,a=args);assert word(meta,16)==11 and word(meta,48)==1
        row=self.request(23,a=args,arg0=0,arg1=1)
        message=struct.unpack_from('<3Q',row,8232)
        return self.text(message)


class Driver:
    def __init__(self,native,integer,value):
        self.native=native;self.integer=integer;self.value=value
        self.k={**common.C,**protocol.C,**objects.C};self.state=initial(1<<20)
        self.integer_calls=[];self.history=[];self.resize_events=[]

    def adopt(self,cap):
        s=self.state;k=self.k;at=k['HMC_TEMP']
        assert cap in self.value.owned and s[at:at+32]==bytes(32)
        struct.pack_into('<4Q',s,at,*cap,1)
        code=self.native.call(s,5,at)
        if code==1:
            needed=word(s,k['HMC_RESIZE_NEEDED']);assert needed>len(s)
            s.extend(bytes(needed-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0)
            code=self.native.call(s,5,at)
        assert code==0
        return word(s,k['HMC_VALUE'])

    def capability(self,identifier):
        s=self.state;k=self.k;assert identifier<word(s,k['HMC_POOL_N'])
        at=word(s,k['HMC_POOL'])+identifier*32;assert word(s,at+24)==1
        return struct.unpack_from('<3Q',s,at)

    def begin(self,primitive,identifier,profile=1,other=None):
        s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        command=(0,k[primitive],identifier) if other is None else (6,k[primitive],identifier,other)
        assert self.native.call(s,*command)==k['HMC_EFFECT']

    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(100000):
            code=self.native.call(s,1)
            if hook is not None:hook(self,code)
            if code==k['HMC_CONTINUE']:continue
            if code==k['HMC_RESIZE']:
                needed=word(s,k['HMC_RESIZE_NEEDED']);assert needed>len(s)
                self.resize_events.append(dict(phase=word(s,k['HO_PHASE']),pending=word(s,k['HV_PENDING']),
                                               sequence=word(s,k['HV_SEQUENCE']),old_bytes=len(s),needed=needed))
                s.extend(bytes(needed-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0);continue
            if code==k['HV_CALL']:
                assert self.native.call(s,2)==0
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                request=bytes(s[at:at+n]);rc,out=self.value.call(request)
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                put(s,k['HV_RETURN'],rc);put(s,k['HV_RETURNED'],1);continue
            if code==k['HO_INTEGER_CALL']:
                assert self.native.call(s,3)==0
                at,n=word(s,k['HI_INPUT']),word(s,k['HI_INPUT_N'])
                output,on=word(s,k['HI_OUTPUT']),word(s,k['HI_OUTPUT_N'])
                work,wn=word(s,k['HI_WORK']),word(s,k['HI_WORK_N'])
                buffer=(C.c_ubyte*len(s)).from_buffer(s);base=C.addressof(buffer)
                request=bytes(s[at:at+n])
                rc=int(self.integer.entry(base+at,n,base+output,on,base+work,wn))
                del buffer
                assert bytes(s[at:at+n])==request
                self.integer_calls.append(dict(input_bytes=n,input_sha256=sha256(request).hexdigest(),
                                               output_sha256=sha256(s[output:output+on]).hexdigest(),returncode=rc))
                put(s,k['HI_RETURN'],rc);put(s,k['HI_RETURNED'],1);continue
            assert code==0,(code,word(s,k['HO_PHASE']),word(s,k['HMC_DETAIL']),word(s,k['HV_STATUS']))
            sequence=word(s,k['HMC_SEQUENCE'])
            assert word(s,k['HMC_OBJECT_FINISHED'])==sequence and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N'])
            result=dict(outcome=word(s,k['HMC_OBJECT_OUTCOME']),identifier=word(s,k['HMC_VALUE']),wire=bytes(s[at:at+n]))
            self.history.append(dict(primitive=word(s,k['HMC_PRIMITIVE']),profile=word(s,k['HMC_PROFILE']),
                                     sequence=sequence,outcome=result['outcome'],wire_bytes=n,wire_sha256=sha256(result['wire']).hexdigest()))
            # This observation bridge records a completion only after the
            # actual native object state has finished its permission.
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],sequence,result['outcome'],at,n,result['identifier'],1)
            assert self.native.call(s,4,word(s,k['HMC_PRIMITIVE']))==0
            return result
        raise AssertionError('native object continuation did not terminate')

    def run(self,primitive,identifier,profile=1,other=None):
        self.begin(primitive,identifier,profile,other);return self.execute()


def controls(native,integer,value,original):
    d=Driver(native,integer,value);rows=[]
    value.observations=dict(cases=rows,objects=d.history,integer_calls=d.integer_calls,resize_events=d.resize_events)
    h=original['hia_heap_bound_native.py'];s=original['hia_static_budget_native.py']
    static_wire=original['hia_instruction_policy_native.py']['transport']
    def record(case,**facts):rows.append(dict(case=case,passed=True,**facts))
    set_ids=[]
    set_rows=[(),('inputs','outputs','functions','entry'),('entry','functions','outputs','inputs'),('entry','functions'),('extra',)]
    for index,keys in enumerate(set_rows):
        payload=value.scalar(None)
        source=value.container(6,[(value.scalar(key),payload) for key in keys])
        source_id=d.adopt(source)
        result=d.run('HP_KEY_SET',source_id,2)
        assert result['outcome']==0 and result['wire']==static_wire(result['identifier'])
        cap=d.capability(result['identifier']);set_ids.append(result['identifier'])
        meta=value.request(7,magic=b'HIABVQ06',a=cap)
        assert word(meta,16)==13 and word(meta,48)==len(set(keys))
        snapshot=value.cap(128,magic=b'HIABVQ05',a=cap)
        actual=[]
        for i in range(word(value.request(7,a=snapshot),48)):
            item=value.cap(12,magic=b'HIABVQ07',a=snapshot,b=value.scalar(i))
            actual.append(value.text(item))
        assert set(actual)==set(keys)
        record('actual-cached-dictionary-key-set-'+str(index),keys=len(keys))
    for left in range(len(set_rows)):
        for right in range(len(set_rows)):
            result=d.run('HP_NOT_EQUAL',set_ids[left],2,other=set_ids[right])
            assert result['outcome']==0 and result['wire']==static_wire(set(set_rows[left])!=set(set_rows[right]))
            record('actual-private-set-inequality-'+str(left)+'-'+str(right))
    unhashable=value.container(5,[])
    argument=d.adopt(value.container(5,[unhashable]))
    raised=d.run('HP_KEY_SET',argument,2)
    assert raised['outcome']==1 and raised['wire']==b''
    assert value.exception(d.capability(raised['identifier']),23,'TypeError')=="unhashable type: 'list'"
    record('actual-general-exception-identity-delivered-through-object-bridge')
    samples=[None,False,True,0,1,-1,2**63-1,-2**63,2**64-1,-2**64,2**64,-2**65]
    for bits in(127,128,129,4096,8192,100000):samples.extend([2**bits,-2**bits])
    samples.extend(['','hello','字\ud800😀','α'*10001,0.0,-0.0,float('inf'),float('nan')])
    for index,item in enumerate(samples):
        identifier=d.adopt(value.scalar(item))
        for profile,scope,encode in((1,h,h['_wire']),(2,s,static_wire)):
            actual=d.run('HP_METADATA',identifier,profile)
            assert actual['outcome']==0 and actual['wire']==encode(scope['_metadata'](item)),(index,profile,actual)
            record('exact-original-metadata-'+str(index)+'-'+str(profile),bits=item.bit_length()if type(item)is int else None)
            if type(item)is int:
                actual=d.run('HP_BINARY_INT',identifier,profile)
                assert actual['outcome']==0 and actual['wire']==s['_binary_integer'](item)
                record('full-width-original-binary-'+str(index)+'-'+str(profile))
            if type(item)is str:
                actual=d.run('HP_STRING',identifier,profile)
                assert actual['wire']==encode(item)
                actual=d.run('HP_LENGTH',identifier,profile)
                assert actual['wire']==encode(len(item))
                record('exact-wtf8-and-codepoint-length-'+str(index)+'-'+str(profile),bytes=len(item.encode('utf-8','surrogatepass')))
    one,two=[value.scalar(x)for x in(1,2)]
    for kind,expected in((5,[1,2]),(11,(1,2)),(6,{'a':1,'b':2})):
        pairs=[one,two]if kind!=6 else[(value.scalar('a'),one),(value.scalar('b'),two)]
        identifier=d.adopt(value.container(kind,pairs))
        for profile,scope,encode in((1,h,h['_wire']),(2,s,static_wire)):
            assert d.run('HP_METADATA',identifier,profile)['wire']==encode(scope['_metadata'](expected))
            assert d.run('HP_LENGTH',identifier,profile)['wire']==encode(2)
            record('exact-container-type-and-length-'+str(kind)+'-'+str(profile))
    keys=[value.scalar(x)for x in('a','b','c')]
    values=[value.scalar(x)for x in(101,202,303)]
    dictionary=value.container(6,list(zip(keys[:2],values[:2])));identifier=d.adopt(dictionary)
    copied=d.run('HP_COPY',identifier,2);copycap=d.capability(copied['identifier'])
    assert copied['wire']==static_wire(copied['identifier'])
    assert word(value.request(8,a=dictionary,b=copycap),48)==0
    value.request(10,a=dictionary,b=keys[0],c=values[2])
    got=value.cap(9,a=copycap,b=keys[0]);assert word(value.request(8,a=got,b=values[0]),48)==1
    record('real-private-cached-dict-copy-is-independent-and-retains-value-identity')
    for primitive,is_keys in(('HP_ITER_VALUES',False),('HP_ITER_KEYS',True)):
        result=d.run(primitive,identifier,2);iterator=result['identifier']
        # A later replacement is visible through the actual live dictionary.
        value.request(10,a=dictionary,b=keys[1],c=values[2])
        for index in range(2):
            actual=d.run('HP_NEXT',iterator,2);assert actual['outcome']==0
            assert actual['wire']==static_wire([False,actual['identifier']])
            expected=keys[index]if is_keys else values[2]
            assert word(value.request(8,a=d.capability(actual['identifier']),b=expected),48)==1
        for _ in range(2):assert d.run('HP_NEXT',iterator,2)['wire']==static_wire([True,0])
        record('live-next-and-repeated-real-exhaustion-'+primitive)
    iterator=d.run('HP_ITER_VALUES',identifier,2)['identifier']
    value.request(10,a=dictionary,b=keys[2],c=values[2])
    d.begin('HP_NEXT',iterator,2)
    resized=[];call_start=len(value.calls);resize_start=len(d.resize_events)
    def force_drop_boundary(driver,code):
        k=driver.k;s=driver.state
        if not resized and code==k['HV_CALL'] and word(s,k['HV_OPERATION'])==78:
            used=word(s,k['HMC_DATA_NEXT']);assert used<=len(s)
            resized.append(dict(before=len(s),used=used,
                                buffer=word(s,k['HV_BUFFER']),capacity=word(s,k['HV_CAPACITY']),
                                resize_events=len(driver.resize_events)))
            del s[used:]
    actual=d.execute(force_drop_boundary)
    assert actual['outcome']==1 and actual['wire']==b''
    assert value.exception(d.capability(actual['identifier']))=='dictionary changed size during iteration'
    record('size-change-produces-real-canonical-RuntimeError-with-original-message')
    # The captured transfer region is now reused after complete consumption.
    # Even with no unused byte left, the four cleanup calls must finish without
    # allocation or replay.  Actual resize-at-issue and preserved-reply alias
    # failures are exercised separately by the complete protocol controls.
    assert len(resized)==1 and not d.resize_events[resized[0]['resize_events']:]
    assert word(d.state,d.k['HMC_DATA_NEXT'])==resized[0]['used']
    assert word(d.state,d.k['HV_BUFFER'])==resized[0]['buffer']
    assert word(d.state,d.k['HV_CAPACITY'])==resized[0]['capacity']
    dropped=[bytes.fromhex(row['request_header'])[24:48]for row in value.calls[call_start:]if row['op']==78]
    assert len(dropped)==4 and len(set(dropped))==4
    record('real-drop-reuse-after-consumption-does-not-replay-completion-or-token',drops=len(dropped),
           unused_bytes=0,transfer_buffer_reused=True)
    changed=value.container(6,list(zip(keys[:2],values[:2])));changed_id=d.adopt(changed)
    iterator=d.run('HP_ITER_KEYS',changed_id,2)['identifier']
    first=d.run('HP_NEXT',iterator,2);value.request(11,a=changed,b=d.capability(first['identifier']))
    value.request(10,a=changed,b=keys[2],c=values[2])
    d.run('HP_NEXT',iterator,2)
    actual=d.run('HP_NEXT',iterator,2)
    assert actual['outcome']==1 and value.exception(d.capability(actual['identifier']))=='dictionary keys changed during iteration'
    record('keys-change-produces-real-canonical-RuntimeError-with-original-message')
    # An interrupted real integer call retains its permission.  The pure leaf
    # is not replayed or converted into a successful object receipt.
    huge=d.adopt(value.scalar(2**4096));d.begin('HP_METADATA',huge,2)
    def stop_at_integer(driver,code):
        if code==driver.k['HO_INTEGER_CALL']:raise StopIteration
    try:d.execute(stop_at_integer)
    except StopIteration:pass
    else:raise AssertionError('integer leaf was not actually requested')
    before=bytes(d.state);k=d.k
    for offset in(0,8,16,24,32,word(d.state,k['HI_INPUT_N'])-1):
        mutated=bytearray(before);mutated[word(mutated,k['HI_INPUT'])+offset]^=1
        assert native.call(mutated,3)==1
        record('integer-original-request-byte-'+str(offset)+'-refused-before-call')
    for field in('HI_INPUT','HI_INPUT_N','HI_SNAPSHOT','HI_OUTPUT','HI_OUTPUT_N',
                 'HI_WORK','HI_WORK_N','HI_SEQUENCE','HI_OUTER'):
        mutated=bytearray(before);put(mutated,k[field],word(mutated,k[field])+8)
        assert native.call(mutated,3)==1
        record('integer-full-captured-descriptor-'+field+'-refused-before-call')
    for offset in range(128):
        mutated=bytearray(before)
        mutated[k['HMC_EFFECT_AT']+offset]^=1;mutated[k['HMC_ISSUED']+offset]^=1
        assert native.call(mutated,3)==1
        record('integer-original-outer-permission-byte-'+str(offset)+'-refused-before-call')
    assert native.call(d.state,3)==0
    assert native.call(d.state,3)==1
    unknown=bytearray(d.state);put(unknown,k['HI_RETURNED'],1);put(unknown,k['HI_RETURN'],9)
    assert native.call(unknown,1)==k['HMC_BAD']
    assert word(unknown,k['HMC_UNKNOWN'])==1 and word(unknown,k['HMC_OBJECT_FINISHED'])==0
    assert word(unknown,k['HI_PENDING'])==2 and word(unknown,k['HMC_PENDING'])==1
    record('unknown-integer-return-is-quarantined-not-completed-or-replayed')
    # No state containing a pending actual call is reused after this control.
    return rows,d.history,d.integer_calls


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path,required=True)
    parser.add_argument('--integer-image',type=Path,required=True)
    parser.add_argument('--value-image',type=Path,required=True)
    parser.add_argument('--generation-root',type=Path)
    parser.add_argument('--generation-helper',type=Path)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(mode=0o700)
    files={name:path.read_bytes()for name,path in(('objects',args.image),('integer',args.integer_image),('value',args.value_image))}
    report=dict(schema='hia.heap-native-objects.private.v1',passed=False,
                public_heap_qualified=False,installed_native_product_qualified=False,
                images={name:dict(bytes=len(raw),sha256=sha256(raw).hexdigest())for name,raw in files.items()})
    old_limit=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    native=Native(files['objects']);integer=NativeImage(files['integer']);value=None;client=None
    bound_files={}
    start=time.monotonic()
    try:
        if args.generation_root is not None:
            assert args.generation_helper is not None
            import importlib.util
            helper_raw=args.generation_helper.read_bytes()
            assert len(helper_raw)==9905 and sha256(helper_raw).hexdigest()=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
            spec=importlib.util.spec_from_file_location('heap_actual_parent_transport',args.generation_helper)
            helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
            helper.check(args.generation_root,helper.PARENT_PIN)
            bound_files={str(args.generation_helper):helper.pin(args.generation_helper),str(args.generation_root):helper.pin(args.generation_root)}
            for row in json.loads((helper.BUILD/'current-resource-catalog.json').read_bytes()):
                path=args.generation_root.parent/row['artifact']
                bound_files[str(path)]=helper.check(path,(row['words'][2],row['sha256']))
            path=args.generation_root.parent/'hia-result-value-extension.so'
            bound_files[str(path)]=helper.check(path,helper.EXT_PIN)
            client=helper.ParentExtension(args.generation_root).initialize()
            report['bound_parent_inputs']=bound_files
            report['binding_events']=client.rows
            value=ActualValues(parent=client)
        else:
            assert args.generation_helper is None
            value=ActualValues(files['value'])
        report['cases'],report['objects'],report['integer_calls']=controls(native,integer,value,original_functions(args.reference))
        value.close();report['value_calls']=list(value.calls);value=None
        report.update(passed=True,elapsed_seconds=time.monotonic()-start)
    finally:
        if value is not None:
            try:value.close()
            except BaseException as error:report['cleanup_error']=repr(error)
            report['value_calls']=list(value.calls)
            report.update(getattr(value,'observations',{}))
        native.close();integer.close();sys.set_int_max_str_digits(old_limit)
        report['inputs_unchanged']=all(path.read_bytes()==files[name]for name,path in(('objects',args.image),('integer',args.integer_image),('value',args.value_image)))
        if bound_files:
            report['bound_inputs_unchanged']=all(helper.pin(path)==held for path,held in bound_files.items())
            assert report['bound_inputs_unchanged']
        (args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True,cases=len(report['cases']),objects=len(report['objects']),integer_calls=len(report['integer_calls']))),flush=True)


if __name__=='__main__':main()
