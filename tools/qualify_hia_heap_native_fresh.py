"""Actual fresh verification and complete source-custody controls.

Only the observed transport executes fixed already-bound native entries.
Verification, result classification, canonical capture and Value construction
execute the HIA component. Python's verifier is a comparison oracle only.
"""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes as C,importlib.util,json,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_fresh as fresh
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_mechanics import initial,put,word
from tools.qualify_hia_heap_native_objects import ActualValues
from tools.qualify_hia_heap_native_export import make

PROBE=r'''
def heap_fresh_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    op=hword(s,0)
    if op==0 and length(s)==16:
        return heffect(o,HP_VERIFY,hword(s,8),0,0,0,0,0,20001)
    if op==1 and length(s)==8:
        return hf_step(o,w)
    if op==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if op==3 and length(s)==8:
        if hf_enter(o,w):
            return 0
        return 1
    if op==4 and length(s)==8:
        if hcompletion(o,HP_VERIFY,20001):
            return 0
        return 1
    if op==5 and length(s)==16:
        value=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,value)
        if value==HMC_MAX:
            return 1
        return 0
    return HMC_BAD
'''

def source_program():return fresh.bind(PROBE,common,protocol,pool,wire)


def request(magic,op=0,cap=(0,0,0),format=0):
    raw=bytearray(128);raw[:8]=magic;struct.pack_into('<2Q',raw,8,op,format)
    struct.pack_into('<3Q',raw,24,*cap);return bytes(raw)


class Frontend:
    """Actual current native installation/binding; no native state writes."""
    def __init__(self,parent):
        self.parent=parent;self.owner=parent.owner;self.rows=[];self.payloads=set();self.error_active=False
        self.front=C.create_string_buffer(1<<20)
        self.output=C.create_string_buffer(524288)
        self.yc=(C.c_char*8192).from_buffer(self.front,16384)
        self.side=C.create_string_buffer(3145728);self.install=C.create_string_buffer(3145728)
        self.before=word(self.owner.context,72)
        self.installed(0,True);self.installed(0)
        self.binding(0)
        self.payload=C.CFUNCTYPE(C.c_uint32,*([C.c_void_p,C.c_uint64]*3))(word(self.yc,40))
    def entry(self,name):
        fn=getattr(self.owner.lib,name);fn.argtypes=[C.c_void_p,C.c_uint64]*3;fn.restype=C.c_uint32;return fn
    def invoke(self,name,fn,raw,out,context,n):
        source=C.create_string_buffer(raw);rc=int(fn(source,len(raw),out,len(out),context,n))
        assert source.raw==raw+b'\0'
        self.rows.append(dict(name=name,request=raw.hex(),returncode=rc,reply=out.raw[:128].hex()))
        return rc
    def installed(self,op,side=False):
        magic=b'HIASBIQ1'if side else b'HIARTIQ1';expected=b'HIASBIR1'if side else b'HIARTIR1'
        name='hia_generation_sidecar_bind'if side else 'hia_generation_runtime_frontend_install'
        out=self.side if side else self.install
        rc=self.invoke(name,self.entry(name),request(magic,op),out,self.owner.context,2048)
        assert rc==0 and out.raw[:8]==expected and word(out,8)==0 and word(out,24)==1 and word(out,32)==0,out.raw[:128].hex()
        assert word(out,16)==(2 if op==0 else 4)
        if op==1:assert word(out,40)==1
    def binding(self,op):
        name='hia_generation_runtime_frontend_bind'
        rc=self.invoke(name,self.entry(name),request(b'HIARTBQ1',op),self.front,self.owner.context,2048)
        raw=self.front.raw[1024:1152]
        assert rc==0 and raw[:8]==b'HIARTBR1'and word(raw,8)==0 and word(raw,88)==1,raw.hex()
        if op==1:assert word(raw,104)==1
    def call(self,kind,raw,out):
        if kind==1:
            fn=self.entry('hia_generation_runtime_verify');context=self.yc;n=8192
        else:
            assert kind==2;fn=self.payload;context=C.c_void_p(word(self.yc,48));n=256
        rc=self.invoke('verify'if kind==1 else 'payload',fn,raw,out,context,n)
        head=out.raw[:128]
        if kind==1 and head[:8]==b'HIARTVR1'and word(head,24):self.payloads.add(struct.unpack_from('<3Q',head,24))
        if kind==1 and raw[:8]==b'HIARTXQ1':self.error_active=word(raw,8)==0
        if kind==2 and word(raw,8)==3 and rc==0 and head[:8]==b'HIABPYR1'and word(head,8)==0:
            self.payloads.remove(struct.unpack_from('<3Q',raw,24))
        return rc
    def close(self):
        # Fault cases retain unknown state in their private controller. This
        # external QA cleanup uses independently observed actual receipts; it
        # never fabricates a completion or resumes that quarantined state.
        for cap in list(self.payloads):
            out=C.create_string_buffer(512)
            assert self.call(2,request(b'HIABPY01',3,cap),out)==0
        if self.error_active:
            assert self.call(1,request(b'HIARTXQ1',1),self.output)==0
        assert self.call(1,request(b'HIARTVQ1',1),self.output)==0
        self.binding(1);self.installed(1);self.installed(1,True)
        assert word(self.owner.context,72)==self.before and not self.payloads


class Rejected(Exception):pass


class Driver:
    def __init__(self,native,frontend,values):
        self.native=native;self.frontend=frontend;self.values=values
        self.k={**common.C,**protocol.C,**fresh.C};self.state=initial(65536);self.calls=[];self.resizes=[]
    def call(self,*words):
        raw=struct.pack('<'+'Q'*len(words),*words);source=C.create_string_buffer(raw)
        target=(C.c_char*len(self.state)).from_buffer(self.state)
        rc=int(self.native.entry(source,len(raw),target,len(target),self.frontend.front,len(self.frontend.front)))
        assert source.raw==raw+b'\0';return rc
    def adopt(self,cap):
        k=self.k;s=self.state;assert cap in self.values.owned and s[k['HMC_TEMP']:k['HMC_TEMP']+32]==bytes(32)
        struct.pack_into('<4Q',s,k['HMC_TEMP'],*cap,1)
        rc=self.call(5,k['HMC_TEMP'])
        if rc==1:
            needed=word(s,k['HMC_RESIZE_NEEDED']);assert needed>len(s)
            self.resizes.append(dict(phase='pool-adopt',old=len(s),new=needed))
            s.extend(bytes(needed-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0)
            rc=self.call(5,k['HMC_TEMP'])
        assert rc==0,(rc,word(s,k['HMC_DETAIL']))
        return word(s,k['HMC_VALUE'])
    def capability(self,identifier):
        s=self.state;k=self.k;at=word(s,k['HMC_POOL'])+identifier*32
        assert word(s,at+24)==1;return struct.unpack_from('<3Q',s,at)
    def begin(self,identifier,profile=1):
        put(self.state,self.k['HMC_PROFILE'],profile);put(self.state,self.k['HMC_FLAGS'],profile)
        assert self.call(0,identifier)==self.k['HMC_EFFECT']
    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(10000):
            rc=self.call(1)
            if hook:hook(self,rc)
            if rc==k['HMC_CONTINUE']:continue
            if rc==k['HMC_RESIZE']:
                n=word(s,k['HMC_RESIZE_NEEDED']);assert n>len(s)
                self.resizes.append(dict(phase=word(s,k['HF_PHASE']),old=len(s),new=n))
                s.extend(bytes(n-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0);continue
            if rc==k['HV_CALL']:
                if self.call(2)!=0:raise Rejected('Value request changed')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                code,out=self.values.call(bytes(s[at:at+n]));s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                put(s,k['HV_RETURN'],code);put(s,k['HV_RETURNED'],1)
                if hook:hook(self,-2)
                continue
            if rc==k['HF_CALL']:
                if self.call(3)!=0:raise Rejected('frontend request changed')
                kind=word(s,k['HF_KIND']);raw=bytes(s[k['HF_REQUEST']:k['HF_REQUEST']+128])
                if kind==3:
                    n=word(s,k['HF_COPY_N']);dest=word(s,k['HF_COPY_DEST']);address=word(s,k['HF_COPY_SOURCE'])
                    actual=C.string_at(address,n);s[dest:dest+n]=actual;code=0
                    self.calls.append(dict(kind=kind,bytes=n,sha256=sha256(actual).hexdigest()))
                else:
                    at=word(s,k['HF_OUTPUT']);n=word(s,k['HF_OUTPUT_N'])
                    out=(C.c_char*n).from_buffer(s,at)
                    code=self.frontend.call(kind,raw,out);head=out.raw[:128];del out
                    if head[:8]==b'HIARTXR1'and word(head,96)==1:
                        self.values.owned.add(struct.unpack_from('<3Q',head,24))
                    self.calls.append(dict(kind=kind,request=raw.hex(),returncode=code,reply=head.hex()))
                put(s,k['HF_RETURN'],code);put(s,k['HF_RETURNED'],1)
                if hook:hook(self,-1)
                continue
            if rc!=0:raise Rejected((rc,word(s,k['HF_PHASE']),word(s,k['HMC_DETAIL'])))
            assert word(s,k['HMC_OBJECT_FINISHED'])==word(s,k['HMC_SEQUENCE'])and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N']);result=dict(outcome=word(s,k['HMC_OBJECT_OUTCOME']),identifier=word(s,k['HMC_VALUE']),wire=bytes(s[at:at+n]))
            seq=word(s,k['HMC_SEQUENCE'])
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],seq,result['outcome'],at,n,result['identifier'],1)
            assert self.call(4)==0
            return result
        raise AssertionError('fresh verifier did not terminate')
    def run(self,cap,profile=1,hook=None):
        identifier=self.adopt(cap);self.begin(identifier,profile);return self.execute(hook)


def controls(native,front,values):
    from hepta.hia_program import verify_program
    from tests.test_hia_program import m,f,b,c,ret
    rows=[];drivers=[]
    values.fresh_observations=dict(cases=rows,front_calls=front.rows,drivers=drivers)
    def driver():
        d=Driver(native,front,values);drivers.append(d);return d
    def record(case,**facts):rows.append(dict(case=case,passed=True,**facts))
    def raw_bytes(cap):
        meta=values.request(7,magic=b'HIABVQ06',a=cap);assert word(meta,16)==7
        n=word(meta,72);return b''.join(values.request(19,magic=b'HIABVQ06',a=cap,arg0=at,arg1=min(8192,n-at))[8192:8192+min(8192,n-at)]for at in range(0,n,8192))
    doc=m(f('main',[],['u64'],[],[b('entry',[],[c('answer','u64',42)],ret('answer'))]))
    checked=verify_program(doc);canonical=make(values,checked.canonical_bytes)
    valid=values.cap(67,magic=b'HIABVQ05',a=canonical)
    malformed=make(values,b'not HIA');invalid=values.cap(67,magic=b'HIABVQ05',a=canonical,b=malformed)
    d=driver()
    for profile in(1,2):
        for name,cap in(('bytes',canonical),('unicode-text',make(values,checked.canonical_bytes.decode())),('dictionary',make(values,doc)),('actual-program-record',valid)):
            result=d.run(cap,profile);assert result['outcome']==0
            cap=d.capability(result['identifier']);meta=values.request(7,magic=b'HIABVQ06',a=cap)
            assert word(meta,16)==12
            core=values.cap(43,magic=b'HIABVQ04',a=cap,arg0=0)
            original=values.cap(43,magic=b'HIABVQ04',a=cap,arg0=1)
            assert raw_bytes(core)==checked.canonical_bytes
            assert word(values.request(7,magic=b'HIABVQ06',a=original),16)==0
            actual=values.cap(1,magic=b'HIABVQ10',tail=raw_bytes(core))
            snapshot=values.cap(18,magic=b'HIABVQ07',a=actual)
            assert json.loads(raw_bytes(snapshot))==checked.as_dict()
            record('profile-'+str(profile)+'-fresh-'+name,canonical_sha256=sha256(checked.canonical_bytes).hexdigest())
        for name,cap in(('malformed-bytes',malformed),('inconsistent-original-record',invalid),('boolean',make(values,False))):
            result=d.run(cap,profile);assert result['outcome']==1 and result['wire']==b''
            cap=d.capability(result['identifier']);parts=values.request(26,magic=b'HIABVQ02',a=cap)
            typename=struct.unpack_from('<3Q',parts,8272);assert values.text(typename)=='HIAProgramRejected'
            record('profile-'+str(profile)+'-native-reject-'+name)
    # Fresh verification consumes the complete admitted byte input even when
    # most bytes are legal noncanonical whitespace; the original oracle and
    # actual native frontend independently normalize the same source.
    wide_raw=b' '*100000+checked.canonical_bytes+b' '*100000
    wide_checked=verify_program(wide_raw)
    result=d.run(make(values,wide_raw));assert result['outcome']==0
    actual=values.cap(43,magic=b'HIABVQ04',a=d.capability(result['identifier']),arg0=0)
    assert raw_bytes(actual)==wide_checked.canonical_bytes and d.resizes
    record('complete-long-valid-source-and-real-buffer-growth',bytes=len(wide_raw),resizes=len(d.resizes))
    for selected in('outer','source-slot','source-capture','front-capture','request','call-snapshot','call-kind','call-sequence','last-source','last-outer','last-normal','last-normal-profile','last-front-capture'):
        child=driver();cap=make(values,checked.canonical_bytes);identifier=child.adopt(cap);child.begin(identifier);changed=[]
        def drift(obj,code):
            if changed:return
            s=obj.state;k=obj.k
            if selected.startswith('last-'):
                if code!=k['HMC_CONTINUE']or word(s,k['HF_PHASE'])!=35990:return
                if selected=='last-source':at=word(s,k['HMC_POOL'])+identifier*32+8
                elif selected=='last-outer':at=k['HMC_EFFECT_AT']+8
                elif selected=='last-normal':at=word(s,k['HF_BYTES'])+64
                elif selected=='last-normal-profile':at=k['HF_PROFILE']
                else:at=k['HF_FRONT_COPY']+8
            else:
                if code!=k['HF_CALL']:return
                at={'outer':k['HMC_EFFECT_AT']+8,'source-slot':word(s,k['HMC_POOL'])+identifier*32+8,
                    'source-capture':k['HF_POOL_COPY']+8,'front-capture':k['HF_FRONT_COPY']+8,
                    'request':k['HF_REQUEST']+24,'call-snapshot':k['HF_SNAPSHOT']+24,
                    'call-kind':k['HF_KIND'],'call-sequence':k['HF_CALL_SEQUENCE']}[selected]
            s[at]^=1;changed.append(at)
        try:child.execute(drift)
        except Rejected:assert changed and word(child.state,child.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed source accepted',selected))
        record('strict-initial-or-terminal-custody-'+selected)
    return dict(cases=rows,front_calls=front.rows,native_calls=[r for d in drivers for r in d.calls],resizes=[r for d in drivers for r in d.resizes],value_calls=values.calls)


def main():
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True)
    p.add_argument('--generation-root',type=Path,required=True);p.add_argument('--generation-helper',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    sys.dont_write_bytecode=True;sys.set_int_max_str_digits(0)
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[a.image,a.generation_helper,*sorted(a.generation_root.parent.rglob('*'))]
    paths=[path for path in paths if path.is_file()]
    before={str(path):pin(path)for path in paths}
    assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('actual_fresh_parent_transport',a.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    native=NativeImage(a.image.read_bytes());parent=helper.ParentExtension(a.generation_root).initialize()
    values=ActualValues(parent=parent);initial_live=values.initial_live;front=Frontend(parent)
    start=time.monotonic();report=dict(passed=False,whole_heap_qualified=False)
    try:
        report.update(controls(native,front,values))
        for cap in list(values.owned):values.release(cap)
        front.close();values.close();native.close()
        report.update(passed=True,elapsed_seconds=time.monotonic()-start,arena_before=initial_live,fully_retired=True)
    finally:
        if 'cases'not in report and hasattr(values,'fresh_observations'):
            observed=values.fresh_observations;report['cases']=observed['cases'];report['front_calls']=observed['front_calls']
            report['native_calls']=[r for d in observed['drivers']for r in d.calls]
            report['value_calls']=values.calls
        report.update(before=before,after={str(path):pin(path)for path in paths})
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=report['passed'],cases=len(report['cases']),elapsed_seconds=report['elapsed_seconds'])),flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
