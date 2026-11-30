"""Actual native reference components and retained exact-wire comparisons.

This gate covers the five implemented reference operations.  General user
iteration, document/freezer operations and the whole heap product retain
their separate qualification gates.
"""
from pathlib import Path
from hashlib import sha256
import argparse,importlib.util,json,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_references as references
from tools.qualify_hia_heap_native_mechanics import Native,put,word
from tools.qualify_hia_heap_native_objects import ActualValues,Driver as ObjectDriver,original_functions
from tools.qualify_hia_heap_native_export import make

PROBE=r'''
def heap_reference_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    command=hword(s,0)
    if command==0 and length(s)==32:
        return heffect(o,hword(s,8),hword(s,16),hword(s,24),0,0,0,0,20001)
    if command==1 and length(s)==8:
        return ht_step(o)
    if command==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if command==4 and length(s)==16:
        if hcompletion(o,hword(s,8),20001):
            return 0
        return 1
    if command==5 and length(s)==16:
        identifier=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,identifier)
        if identifier==HMC_MAX:
            return 1
        return 0
    return HMC_BAD
'''


def source_program():
    return references.bind(PROBE,common,protocol,pool,wire)


class Driver(ObjectDriver):
    def __init__(self,native,value):
        super().__init__(native,None,value)
        self.k.update(references.C)
        self.k['HO_PHASE']=self.k['HT_PHASE']

    def begin(self,primitive,identifier,profile=1,other=None):
        s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        assert self.native.call(s,0,k[primitive],identifier,0 if other is None else other)==k['HMC_EFFECT']


def controls(native,values,original):
    rows=[];drivers=[]
    values.observations=dict(cases=rows,drivers=drivers)
    def record(case,**facts):rows.append(dict(case=case,passed=True,**facts))
    def driver():
        d=Driver(native,values)
        drivers.append(dict(operations=d.history,resizes=d.resize_events))
        return d
    d=driver();heap_wire=original['hia_heap_bound_native.py']['_wire']
    static_wire=original['hia_instruction_policy_native.py']['transport']
    samples=[None,False,True,0,1,-1,2**100000,'','字\ud800😀',[],(),[1,2],(1,2),{},b'bytes']
    for i,item in enumerate(samples):
        cap=make(values,item);identifier=d.adopt(cap)
        for profile,encode in((1,heap_wire),(2,static_wire)):
            result=d.run('HP_SEQUENCE_TYPE',identifier,profile)
            assert result['outcome']==0 and result['wire']==encode(type(item)in(list,tuple))
            record('original-type-membership-'+str(i)+'-'+str(profile))
    for length in(0,1,2,31,128,257):
        members=[values.scalar(i)for i in range(length)]
        for kind in(5,11):
            cap=values.container(kind,members);identifier=d.adopt(cap)
            for profile,encode in((1,heap_wire),(2,static_wire)):
                result=d.run('HP_TUPLE',identifier,profile)
                assert result['outcome']==0 and result['wire']==encode(result['identifier'])
                tuple_cap=d.capability(result['identifier'])
                meta=values.request(7,magic=b'HIABVQ06',a=tuple_cap)
                assert word(meta,16)==11 and word(meta,48)==length
                if kind==11:assert word(values.request(8,a=tuple_cap,b=cap),48)==1
                for index in sorted({0,length//2,length-1}):
                    if index<0 or index>=length:continue
                    reply=d.run('HP_INDEX',result['identifier'],profile,other=index)
                    assert reply['outcome']==0 and reply['wire']==encode(reply['identifier'])
                    assert word(values.request(8,a=d.capability(reply['identifier']),b=members[index]),48)==1
                    record('actual-index-original-alias-'+str(length)+'-'+str(kind)+'-'+str(profile)+'-'+str(index))
                record('exact-tuple-retains-all-members-'+str(length)+'-'+str(kind)+'-'+str(profile))
    for frozen in(0,1):
        initial=make(values,['entry','functions','字',1,None,False])
        set_cap=values.cap(125,magic=b'HIABVQ21',a=initial,arg0=frozen)
        container=d.adopt(set_cap)
        for key in('entry','missing','字',1,2,None,False,True):
            identifier=d.adopt(make(values,key))
            for profile,encode in((1,heap_wire),(2,static_wire)):
                reply=d.run('HP_CONTAINS',identifier,profile,other=container)
                assert reply['outcome']==0 and reply['wire']==encode(key in {'entry','functions','字',1,None,False})
                record('actual-set-membership-'+str(frozen)+'-'+repr(key)+'-'+str(profile))
        unhashable=d.adopt(values.container(5))
        raised=d.run('HP_CONTAINS',unhashable,1,other=container)
        assert raised['outcome']==1 and raised['wire']==b''
        assert values.exception(d.capability(raised['identifier']),23,'TypeError')=="unhashable type: 'list'"
        record('actual-membership-exception-'+str(frozen))
    for profile,encode in((1,heap_wire),(2,static_wire)):
        source=values.scalar('independently owned alias')
        original_id=d.adopt(source)
        second=values.cap(5,a=source);second_id=d.adopt(second)
        assert source!=second
        result=d.run('HP_RELEASE',original_id,profile)
        assert result['outcome']==0 and result['wire']==encode(None)
        slot=word(d.state,d.k['HMC_POOL'])+original_id*32
        assert d.state[slot:slot+32]==bytes(32)
        assert values.text(d.capability(second_id))=='independently owned alias'
        other=d.run('HP_RELEASE',second_id,profile)
        assert other['wire']==encode(None)
        record('one-real-retirement-preserves-independent-token-'+str(profile))
        bad=bytearray(d.state)
        assert native.call(bad,0,d.k['HP_RELEASE'],original_id,0)==d.k['HMC_EFFECT']
        assert native.call(bad,1)==d.k['HMC_BAD']
        assert word(bad,d.k['HMC_UNKNOWN'])==1 and word(bad,d.k['HMC_OBJECT_FINISHED'])==0
        record('consumed-token-cannot-be-released-again-'+str(profile))
    # Capture a real pending invocation, then exercise every independent
    # source identity and full permission region without making a call.
    late=driver();identifier=late.adopt(make(values,[1,2]))
    late.begin('HP_TUPLE',identifier)
    while True:
        code=native.call(late.state,1)
        if code==late.k['HMC_CONTINUE']:continue
        assert code==late.k['HV_CALL'];break
    k=late.k;before=bytes(late.state);slot=word(before,k['HMC_POOL'])+identifier*32
    for offset in range(0,128,8):
        changed=bytearray(before)
        changed[k['HMC_ISSUED']+offset]^=1;changed[k['HMC_EFFECT_AT']+offset]^=1
        assert native.call(changed,1)==k['HMC_BAD']
        record('whole-permission-word-'+str(offset)+'-cannot-drift')
    for offset in(0,8,16,24):
        changed=bytearray(before);changed[slot+offset]^=1
        assert native.call(changed,1)==k['HMC_BAD']
        record('actual-source-owned-slot-'+str(offset)+'-cannot-drift')
    for name in('HT_IDENTIFIER','HT_SEQUENCE','HT_OPERATION','HT_OTHER'):
        changed=bytearray(before);changed[k[name]]^=1
        assert native.call(changed,1)==k['HMC_BAD']
        record('retained-scope-'+name+'-cannot-drift')
    assert native.call(late.state,2)==0
    assert native.call(late.state,2)==1
    record('actual-value-permission-entered-once')
    # This accepted permission has not executed yet; only its independent
    # shadow is changed. The source program must retain unknown facts.
    unknown=bytearray(late.state);put(unknown,k['HV_RETURN'],17);put(unknown,k['HV_RETURNED'],1)
    assert native.call(unknown,1)==k['HMC_BAD']
    assert word(unknown,k['HV_PENDING'])==2 and word(unknown,k['HMC_PENDING'])==1
    assert word(unknown,k['HMC_UNKNOWN'])==1 and word(unknown,k['HMC_OBJECT_FINISHED'])==0
    record('unknown-return-is-not-a-completion-or-retry')
    # Perform the real pending call exactly once, then resume from its real
    # result through the same driver. This is not a fabricated receipt.
    at,n=word(late.state,k['HV_REQUEST']),word(late.state,k['HV_REQUEST_N'])
    rc,out=values.call(bytes(late.state[at:at+n]))
    late.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
    put(late.state,k['HV_RETURN'],rc);put(late.state,k['HV_RETURNED'],1)
    result=late.execute();assert result['outcome']==0
    record('original-pending-call-resumes-after-actual-return')
    released=driver();identifier=released.adopt(values.scalar('retire'))
    released.begin('HP_RELEASE',identifier)
    while True:
        code=native.call(released.state,1)
        if code==k['HMC_CONTINUE']:continue
        assert code==k['HV_CALL'];break
    slot=word(released.state,k['HMC_POOL'])+identifier*32
    assert word(released.state,slot+24)==3 and word(released.state,k['HMC_POOL_PENDING_ACTIVE'])==1
    assert native.call(released.state,2)==0
    pending=bytes(released.state)
    at,n=word(pending,k['HV_REQUEST']),word(pending,k['HV_REQUEST_N'])
    rc,out=values.call(pending[at:at+n])
    assert rc==0 and word(out,88)==word(out,96)==1
    for field,value in((88,0),(88,2),(96,2),(104,2)):
        changed=bytearray(pending);reply=bytearray(out);put(reply,field,value)
        changed[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(reply)]=reply
        put(changed,k['HV_RETURN'],rc);put(changed,k['HV_RETURNED'],1)
        assert native.call(changed,1)==k['HMC_BAD']
        assert word(changed,slot+24)==3 and word(changed,k['HMC_POOL_PENDING_ACTIVE'])==1
        assert word(changed,k['HMC_OBJECT_FINISHED'])==0
        record('unknown-retirement-fact-'+str(field)+'-'+str(value)+'-retains-slot')
    released.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
    put(released.state,k['HV_RETURN'],rc);put(released.state,k['HV_RETURNED'],1)
    result=released.execute();assert result['wire']==heap_wire(None)
    record('same-real-retirement-receipt-finishes-exactly-once')
    return rows,drivers


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in('image','generation-root','generation-helper','reference','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(mode=0o700)
    raw=args.image.read_bytes()
    report=dict(schema='hia.heap-native-references.private.v1',passed=False,
                complete_heap_qualified=False,general_tuple_protocol_qualified=False,
                image=dict(bytes=len(raw),sha256=sha256(raw).hexdigest()))
    helper_raw=args.generation_helper.read_bytes()
    assert len(helper_raw)==9905 and sha256(helper_raw).hexdigest()=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('heap_actual_parent_transport',args.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    helper.check(args.generation_root,helper.PARENT_PIN)
    inputs={str(args.generation_helper):helper.pin(args.generation_helper),str(args.generation_root):helper.pin(args.generation_root)}
    for row in json.loads((helper.BUILD/'current-resource-catalog.json').read_bytes()):
        path=args.generation_root.parent/row['artifact'];inputs[str(path)]=helper.check(path,(row['words'][2],row['sha256']))
    path=args.generation_root.parent/'hia-result-value-extension.so';inputs[str(path)]=helper.check(path,helper.EXT_PIN)
    report['bound_inputs']=inputs
    native=Native(raw);values=None;start=time.monotonic()
    old_limit=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    try:
        parent=helper.ParentExtension(args.generation_root).initialize()
        report['binding_events']=parent.rows
        values=ActualValues(parent=parent)
        report['cases'],report['drivers']=controls(native,values,original_functions(args.reference))
        values.close();report['value_calls']=list(values.calls);values=None
        report.update(passed=True,fully_retired=True,elapsed_seconds=time.monotonic()-start)
    finally:
        if values is not None:
            report.update(getattr(values,'observations',{}))
            try:values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
            report['value_calls']=list(values.calls)
        native.close();sys.set_int_max_str_digits(old_limit)
        report['image_unchanged']=args.image.read_bytes()==raw
        report['bound_inputs_unchanged']=all(helper.pin(path)==held for path,held in inputs.items())
        (args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        assert report['image_unchanged'] and report['bound_inputs_unchanged']
    print(json.dumps(dict(passed=report['passed'],cases=len(report['cases']),elapsed_seconds=report['elapsed_seconds'])),flush=True)


if __name__=='__main__':main()
