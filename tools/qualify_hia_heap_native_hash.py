"""Actual graph -> installed native freezer -> HIA SHA complete-byte controls."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes as C,importlib.util,json,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_graph as graph
from tools import generate_hia_heap_native_hash as hashing
from tools import generate_hia_heap_native_hash_exception as exceptions
from tools import generate_hia_heap_native_objects as objects
from tools.qualify_hia_heap_native_graph import PROBE as GRAPH_PROBE,Driver as GraphDriver,encoded,python_value,node
from tools.qualify_hia_heap_native_mechanics import Native,put,word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues,original_functions
from tools.qualify_hia_heap_native_fresh import Frontend,request

PROBE=r'''
def heap_hash_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=8 or length(o)<HMC_DATA:
        return HMC_BAD
    op=hword(s,0)
    if op==1:
        return hr_step(o,w)
    if op==2:
        if hr_enter(o,w):
            return 0
        return 1
    if op==4:
        if hcompletion(o,HP_HASH,20001):
            return 0
        return 1
    return HMC_BAD
'''


def source_program():return hashing.bind(PROBE,common,protocol,pool,wire,graph)


def exception_source_program():
    source=PROBE.replace('hr_step(o,w)','hre_step(o,w)').replace('hr_enter(o,w)','hre_enter(o,w)')
    return exceptions.bind(source,common,protocol,pool,wire,graph,hashing,objects)


def graph_source_program():
    assert GRAPH_PROBE.count('heffect(o,HP_POOL_ADD,')==1
    assert GRAPH_PROBE.count('return hg_pool_add(o)')==1
    assert GRAPH_PROBE.count('hcompletion(o,HP_POOL_ADD,')==1
    source=GRAPH_PROBE.replace('heffect(o,HP_POOL_ADD,','heffect(o,HP_HASH,')
    source=source.replace('return hg_pool_add(o)','return hg_materialize(o)')
    source=source.replace('hcompletion(o,HP_POOL_ADD,','hcompletion(o,HP_HASH,')
    return graph.bind(source,common,protocol,pool,wire)


class Materialized(Exception):pass
class Rejected(Exception):pass


class Driver:
    def __init__(self,native,error_native,graph_native,index,integer,sha,front,values):
        self.native=native;self.sha=sha;self.front=front;self.values=values
        self.error_native=error_native;self.error_mode=False
        self.graph=GraphDriver(graph_native,index,integer,values)
        self.state=self.graph.state;self.k={**self.graph.k,**hashing.C,**objects.C,**exceptions.C}
        self.calls=[];self.resizes=[];self.actual_payloads=set()
        self.freezer=C.CFUNCTYPE(C.c_uint32,*([C.c_void_p,C.c_uint64]*3))(word(front.yc,128))

    def materialize(self,value,profile=1,*,pooled=False):
        if pooled:
            identifier=self.graph.adopt(self.values.scalar(value))
            query=node(13,struct.pack('<Q',identifier))
        else:query=encoded(value,profile==1)
        self.graph.begin(query,encoded([],False),profile)
        def observed(driver,rc):
            if rc==0:raise Materialized()
        try:self.graph.execute(observed)
        except Materialized:pass
        else:raise AssertionError('graph failed to deliver its actual owned Value')
        s=self.state;k=self.k
        assert word(s,k['HG_READY'])==word(s,k['HMC_SEQUENCE']) and word(s,k['HG_PHASE'])==33900
        assert word(s,k['HMC_TEMP']+24)==1 and word(s,k['HMC_OBJECT_FINISHED'])==0

    def call(self,op):
        raw=struct.pack('<Q',op);src=C.create_string_buffer(raw)
        out=(C.c_char*len(self.state)).from_buffer(self.state)
        image=self.error_native if self.error_mode else self.native
        rc=int(image.entry(src,len(raw),out,len(out),self.front.front,len(self.front.front)))
        assert src.raw==raw+b'\0';return rc

    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(10000):
            rc=self.call(1)
            if hook:hook(self,rc)
            if rc==k['HMC_CONTINUE']:continue
            if rc==k['HR_EXCEPTION']:
                assert not self.error_mode
                self.error_mode=True;continue
            if rc==k['HMC_RESIZE']:
                n=word(s,k['HMC_RESIZE_NEEDED']);assert n>len(s)
                self.resizes.append(dict(phase=word(s,k['HR_PHASE']),old=len(s),new=n))
                s.extend(bytes(n-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0);continue
            if rc==k['HV_CALL']:
                assert self.error_mode
                if self.call(2)!=0:raise Rejected('native exception Value call custody differs')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                raw=bytes(s[at:at+n]);code,out=self.values.call(raw)
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                self.calls.append(dict(kind='Value',request=raw[:128].hex(),returncode=code,reply=out[:128].hex()))
                put(s,k['HV_RETURN'],code);put(s,k['HV_RETURNED'],1)
                if hook:hook(self,-2)
                continue
            if rc==k['HR_CALL']:
                if self.call(2)!=0:raise Rejected('native hash call custody differs')
                kind=word(s,k['HR_KIND']);at,n=word(s,k['HR_CALL_IN']),word(s,k['HR_CALL_IN_N'])
                out,on=word(s,k['HR_CALL_OUT']),word(s,k['HR_CALL_OUT_N'])
                work,wn=word(s,k['HR_CALL_WORK']),word(s,k['HR_CALL_WORK_N'])
                if kind==3:
                    actual=C.string_at(at,n);s[out:out+n]=actual;code=0
                    self.calls.append(dict(kind=kind,bytes=n,sha256=sha256(actual).hexdigest()))
                else:
                    actual=bytes(s[at:at+n]);view=(C.c_char*len(s)).from_buffer(s);address=C.addressof(view)
                    if kind==1:fn=self.freezer;ctx=address+work
                    elif kind==2:fn=self.front.payload;ctx=word(self.front.yc,48)
                    else:assert kind==4;fn=self.sha.entry;ctx=address+work
                    code=int(fn(address+at,n,address+out,on,ctx,wn));del view
                    assert bytes(s[at:at+n])==actual
                    head=bytes(s[out:out+min(on,128)])
                    self.calls.append(dict(kind=kind,input_bytes=n,input_sha256=sha256(actual).hexdigest(),
                                           returncode=code,reply=head.hex(),phase=word(s,k['HR_PHASE'])))
                    if kind==1 and code==0 and head[:8]==b'HIABFZR2'and word(head,8)==1:
                        error_n=word(head,48);assert error_n<=896
                        self.calls[-1]['error_message_hex']=bytes(s[out+128:out+128+error_n]).hex()
                    if kind==1 and code==0 and head[:8]==b'HIABFZR2'and word(head,8)==0 and word(head,16):
                        cap=struct.unpack_from('<3Q',head,16);self.actual_payloads.add(cap);self.front.payloads.add(cap)
                    if kind==2 and word(actual,8)==3 and code==0 and head[:8]==b'HIABPYR1'and word(head,8)==0:
                        cap=struct.unpack_from('<3Q',actual,24);self.actual_payloads.remove(cap);self.front.payloads.remove(cap)
                put(s,k['HR_RETURN'],code);put(s,k['HR_RETURNED'],1)
                if hook:hook(self,-1)
                continue
            if rc!=0:raise Rejected((rc,word(s,k['HR_PHASE']),word(s,k['HMC_DETAIL'])))
            seq=word(s,k['HMC_SEQUENCE']);assert word(s,k['HMC_OBJECT_FINISHED'])==seq and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N']);identifier=word(s,k['HMC_VALUE'])
            raw=bytes(s[at:at+n]);frozen_at=word(s,k['HR_BYTES']);frozen_n=word(s,k['HR_PAYLOAD_N'])
            frozen=bytes(s[frozen_at:frozen_at+frozen_n]);assert not self.actual_payloads
            outcome=word(s,k['HMC_OBJECT_OUTCOME'])
            assert outcome==int(self.error_mode)
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],seq,outcome,at,n,identifier,1)
            assert self.call(4)==0
            return identifier,raw,frozen
        raise AssertionError('native hash continuation did not terminate')


def controls(images,front,values,original):
    rows=[];calls=[];resizes=[];graph_calls=[];drivers=[]
    values.hash_observations=dict(cases=rows,native_calls=calls,resizes=resizes,graph_calls=graph_calls,drivers=drivers)
    def record(name,**facts):rows.append(dict(name=name,passed=True,**facts))
    def new():
        d=Driver(images['hash'],images['exception'],images['graph'],images['index'],images['integer'],images['sha'],front,values)
        drivers.append(dict(native_calls=d.calls,resizes=d.resizes,graph_calls=d.graph.foreign))
        return d
    samples=[None,False,True,0,1,-1,2**64,-2**513,2**100000,float('nan'),float('inf'),float('-inf'),'','\u0000\b\n\r\t"\\字😀',[],{},
             {'z':1,'a':2,'字':{'z':False,'a':True}},[None,True,-2**513,{'z':1,'a':[1,2]}],
             {'a':'x'*100001,'b':['字😀']*1000},{'key'+str(i):i for i in range(256,-1,-1)}]
    for profile,encode in((1,original['hia_heap_bound_native.py']['_wire']),(2,original['hia_instruction_policy_native.py']['transport'])):
        for i,value in enumerate(samples):
            # The old graph literal rejects nonfinite float spelling. Its
            # independently owned pool-reference form can still carry a real
            # native float to the freezer; exercise that actual public Value.
            pooled=type(value)is float
            d=new();d.materialize(value,profile,pooled=pooled)
            identifier,raw,frozen=d.execute()
            # Configure only the independent Python oracle to the already
            # captured native Global limit. The native owner is never written.
            original_limit=sys.get_int_max_str_digits();native_limit=word(front.front,16472)
            expected_error=None
            try:
                sys.set_int_max_str_digits(native_limit)
                expected=json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
            except ValueError as error:expected_error=str(error)
            finally:sys.set_int_max_str_digits(original_limit)
            if expected_error is not None:
                assert d.error_mode and raw==b''and frozen==b''
                actual_error=values.exception(d.graph.capability(identifier),24,'ValueError')
                assert actual_error==expected_error,(actual_error,expected_error)
                facts=dict(native_digits_limit=native_limit,exception='ValueError',message=expected_error)
            else:
                assert not d.error_mode
                assert frozen==expected,(profile,i,len(frozen),len(expected),frozen[:100],expected[:100])
                assert raw==encode([identifier,sha256(expected).hexdigest()])
                assert python_value(values,d.graph.capability(identifier))==value
                facts=dict(bytes=len(expected),sha256=sha256(expected).hexdigest())
            calls.extend(d.calls);resizes.extend(d.resizes);graph_calls.extend(d.graph.foreign)
            record('original-complete-canonical-json-and-wire-'+str(profile)+'-'+str(i),input_domain='native-owned-pool-reference'if pooled else'complete-typed-graph',**facts)
    # All failures leave the real outer permission uncompleted.  The native
    # frontend's separately observed lease is retired by external QA only.
    for selected in('outer','graph-source','query-source','owned-slot','front','verify-binding','call-input','call-kind','call-copy','call-sequence','payload-pointer-38122','payload-pointer-38123','read-request','read-reply','read-shadow','late-bytes','late-shadow','late-slot','late-graph','sha-state','unknown-return'):
        d=new();d.materialize({'z':[1,2],'a':'bytes'});changed=[]
        def drift(obj,rc):
            if changed:return
            s=obj.state;k=obj.k
            if selected.startswith('payload-pointer-') or selected.startswith('read-'):
                phase=38122 if selected.endswith('38122') else 38123
                if rc!=k['HMC_CONTINUE']or word(s,k['HR_PHASE'])!=phase:return
                if selected.startswith('payload-pointer-'):at=k['HR_PAYLOAD_PTR']
                else:
                    held=word(s,k['HR_READ_CAPTURE'])
                    at=held+{'read-request':24,'read-reply':128+64,'read-shadow':256+128+64}[selected]
            elif selected.startswith('late-'):
                if rc!=k['HMC_CONTINUE']or word(s,k['HR_PHASE'])!=38140:return
                if selected=='late-bytes':at=word(s,k['HR_BYTES'])
                elif selected=='late-shadow':at=word(s,k['HR_BYTES_SHADOW'])
                elif selected=='late-slot':at=word(s,k['HMC_POOL'])+word(s,k['HR_IDENTIFIER'])*32+8
                else:at=obj.graph.query_at+16
            elif selected=='sha-state':
                if rc!=k['HR_CALL']or word(s,k['HR_KIND'])!=4 or not word(s,k['HR_SHA_STARTED']):return
                at=word(s,k['HR_SHA_WORK'])
            elif selected=='unknown-return':
                if rc!=-1:return
                at=k['HR_RETURN']
            else:
                if rc!=k['HR_CALL']:return
                at={'outer':k['HMC_EFFECT_AT']+8,'graph-source':obj.graph.source_at+8,
                    'query-source':obj.graph.query_at+8,'owned-slot':word(s,k['HMC_POOL'])+word(s,k['HR_IDENTIFIER'])*32+8,
                    'front':k['HR_FRONT_COPY']+8,'verify-binding':k['HR_VERIFY_COPY']+128,
                    'call-input':k['HR_REQUEST']+24,'call-kind':k['HR_KIND'],
                    'call-copy':k['HR_CALL_COPY'],'call-sequence':k['HR_CALL_SEQUENCE']}[selected]
            s[at]^=1;changed.append(at)
        try:d.execute(drift)
        except Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed physical hash input accepted',selected))
        if selected.startswith('payload-pointer-') or selected.startswith('read-'):
            assert not any(call['kind']==3 for call in d.calls),'changed payload address reached a native memory read'
        if selected=='unknown-return':
            assert word(d.state,d.k['HR_PENDING'])==2 and word(d.state,d.k['HMC_PENDING'])==1
            assert word(d.state,d.k['HMC_UNKNOWN'])==1
        for cap in list(d.actual_payloads):
            out=C.create_string_buffer(512);assert front.call(2,request(b'HIABPY01',3,cap),out)==0
            d.actual_payloads.remove(cap)
        calls.extend(d.calls);resizes.extend(d.resizes);graph_calls.extend(d.graph.foreign)
        record('strict-native-hash-custody-'+selected)
    for selected in('message','shadow','class','length','message-pointer','late-source','late-exception-cap','unknown-Value-return'):
        d=new();d.materialize(2**100000);changed=[]
        def error_drift(obj,rc):
            if changed:return
            s=obj.state;k=obj.k;held=word(s,k['HR_OUTPUT'])+17044594
            if selected in('message','shadow','class','length'):
                if rc!=k['HMC_CONTINUE']or word(s,k['HR_PHASE'])!=38160:return
                at=held+{'message':128,'shadow':1024+128,'class':64,'length':48}[selected]
            elif selected in('message-pointer','late-source'):
                if rc!=k['HV_CALL']:return
                at=k['HO_ERROR_MESSAGE']if selected=='message-pointer'else k['HR_SOURCE_COPY']+8
            elif selected=='late-exception-cap':
                if not obj.error_mode or rc!=k['HMC_CONTINUE']or word(s,k['HO_PHASE'])!=32999:return
                at=word(s,k['HMC_POOL'])+word(s,k['HRE_IDENTIFIER'])*32+8
            else:
                if rc!=-2:return
                at=k['HV_RETURN']
            s[at]^=1;changed.append(at)
        try:d.execute(error_drift)
        except Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed native error accepted',selected))
        if selected=='unknown-Value-return':
            assert word(d.state,d.k['HV_PENDING'])==2 and word(d.state,d.k['HMC_UNKNOWN'])==1
        assert not d.actual_payloads
        calls.extend(d.calls);resizes.extend(d.resizes);graph_calls.extend(d.graph.foreign)
        record('strict-native-freeze-error-custody-'+selected)
    return dict(cases=rows,native_calls=calls,resizes=resizes,graph_calls=graph_calls)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('hash','exception','graph','index','integer','sha'):p.add_argument('--'+key+'-image',type=Path,required=True)
    for key in('generation-root','generation-helper','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(mode=0o700);sys.dont_write_bytecode=True
    limit=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[getattr(a,k+'_image')for k in('hash','exception','graph','index','integer','sha')]
    paths += [a.generation_helper,*sorted(p for p in a.generation_root.parent.rglob('*')if p.is_file())]
    paths += [a.reference/n for n in('hia_heap_bound_native.py','hia_static_budget_native.py','hia_instruction_policy_native.py')]
    before={str(p):pin(p)for p in paths}
    assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('actual_hash_parent_transport',a.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    images={};values=front=None;report=dict(schema='hia.heap-native-hash.component.v1',passed=False,whole_heap_qualified=False,error_conversion_qualified=False,before=before)
    start=time.monotonic()
    try:
        for k in('hash','exception','graph','index','integer','sha'):
            images[k]=(Native if k=='graph'else NativeImage)(getattr(a,k+'_image').read_bytes())
        parent=helper.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent);front=Frontend(parent)
        report['binding_events']=parent.rows
        report.update(controls(images,front,values,original_functions(a.reference)))
        report['value_calls']=values.calls
        for cap in list(values.owned):values.release(cap)
        front.close();front=None;values.close();values=None
        report.update(passed=True,fully_retired=True)
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc())
        raise
    finally:
        if values is not None:
            report.update(getattr(values,'hash_observations',{}));report['value_calls']=values.calls
            try:
                for cap in list(values.owned):values.release(cap)
                if front is not None:front.close()
                values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for image in images.values():image.close()
        report.update(after={str(p):pin(p)for p in paths},elapsed_seconds=time.monotonic()-start)
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        sys.set_int_max_str_digits(limit)
    print(json.dumps({k:report[k]for k in('passed','fully_retired','elapsed_seconds')},sort_keys=True),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
