"""Actual hash refusal -> complete native object -> native five-argument error.

The Python driver only transports the fixed component calls and records their
receipts. Native code selects every Value operation and constructs the error.
Python's original encoder is an independent oracle, never an error producer.
"""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes as C,importlib.util,json,os,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_graph as graph
from tools import generate_hia_heap_native_hash as hashing
from tools import generate_hia_heap_native_hash_unicode as unicode_error
from tools import qualify_hia_heap_native_hash as original_hash
from tools.qualify_hia_heap_native_graph import python_value
from tools.qualify_hia_heap_native_mechanics import Native,put,word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues,original_functions
from tools.qualify_hia_heap_native_fresh import Frontend,request
from tools.qualify_hia_heap_native_unicode_object import original

PROBE=r'''
def heap_hash_unicode_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<128 or length(o)<HMC_DATA or hword(s,0)!=HU_MAGIC:
        return HMC_BAD
    op=hword(s,8)
    if op==1:
        return hu_step(s,o,w)
    if op==2:
        if hu_enter(s,o,w):
            return 0
        return 1
    if op==4:
        if hcompletion(o,HP_HASH,20001):
            return 0
        return 1
    return HMC_BAD
'''


def source_program():
    return unicode_error.bind(PROBE,common,protocol,pool,wire,graph,hashing)


class Driver(original_hash.Driver):
    def __init__(self,images,front,values,raw_native,entry):
        super().__init__(*(images[n]for n in('hash','exception','graph','index','integer','sha')),front,values)
        self.unicode_native=images['unicode'];self.raw_native=raw_native;self.entry=entry
        self.k.update(unicode_error.C);self.unicode_mode=False;self.packet=None
        self.unicode_calls=[];self.unicode_steps=[]

    def capture(self):
        s=self.state;k=self.k
        assert word(s,k['HR_PHASE'])==38200 and not word(s,k['HR_PENDING'])
        assert word(s,k['HMC_PENDING'])==1 and not word(s,k['HMC_OBJECT_FINISHED'])
        cap=self.graph.capability(word(s,k['HR_IDENTIFIER']))
        raw=request(b'HIAHUQ01',0,cap);source=C.create_string_buffer(raw)
        ctx=C.create_string_buffer(2048);ctx[:8]=b'HIAHUC01';physical=self.front.front.raw
        binding=physical[:64]+physical[16384:16640]
        for at,value in{8:word(physical,16392),16:word(physical,16400),24:256,32:word(physical,16480),
                       40:word(physical,16488),48:C.cast(self.raw_native.entry,C.c_void_p).value,
                       56:word(physical,16424),64:word(physical,16432),72:256,
                       80:word(physical,16472),88:word(physical,8)}.items():
            struct.pack_into('<Q',ctx,at,value)
        fixed=ctx.raw[:88];out=C.create_string_buffer(262144);fds=len(os.listdir('/proc/self/fd'))
        code=int(self.entry(source,128,out,len(out),ctx,len(ctx)));reply=out.raw[:128]
        self.unicode_calls.append(dict(kind='complete-object',request=raw.hex(),returncode=code,reply=reply.hex()))
        assert source.raw==raw+b'\0'and ctx.raw[:88]==fixed
        assert code==0 and reply[:8]==b'HIAHUR01'and word(reply,8)==0 and word(reply,64)==5
        assert all(word(ctx,at)==0 for at in(96,104,112))
        assert all(word(reply,at)==0 for at in(48,56,104,112,120))
        assert fds==len(os.listdir('/proc/self/fd'))
        payload=struct.unpack_from('<3Q',reply,16);assert payload[0]
        self.front.payloads.add(payload)
        read=request(b'HIABPY01',6,payload);readout=C.create_string_buffer(512)
        code=self.front.call(2,read,readout);read_reply=readout.raw[:128]
        self.unicode_calls.append(dict(kind='payload-read',request=read.hex(),returncode=code,reply=read_reply.hex()))
        assert code==0 and read_reply[:8]==b'HIABPYR1'and word(read_reply,8)==0
        assert word(read_reply,40)==word(reply,40)and word(read_reply,64)
        copied=C.string_at(word(read_reply,64),word(read_reply,40))
        drop=request(b'HIABPY01',3,payload);dropout=C.create_string_buffer(512)
        code=self.front.call(2,drop,dropout);drop_reply=dropout.raw[:128]
        self.unicode_calls.append(dict(kind='payload-drop',request=drop.hex(),returncode=code,reply=drop_reply.hex(),
                                       copied_bytes=len(copied),copied_sha256=sha256(copied).hexdigest()))
        assert code==0 and drop_reply[:8]==b'HIABPYR1'and word(drop_reply,8)==0
        assert payload not in self.front.payloads
        assert binding==self.front.front.raw[:64]+self.front.front.raw[16384:16640]
        header=bytearray(128);header[:8]=b'HIAHUX01'
        struct.pack_into('<3Q',header,8,1,word(s,k['HMC_SEQUENCE']),len(copied))
        self.packet=bytearray(bytes(header)+raw+reply+read+read_reply+drop+drop_reply+copied)
        assert len(self.packet)==896+len(copied)

    def call(self,op):
        if not self.unicode_mode:
            code=super().call(op)
            if code==self.k['HR_UNICODE']:
                assert op==1 and not self.error_mode
                self.capture();self.unicode_mode=True;self.error_mode=True
                return self.k['HMC_CONTINUE']
            return code
        raw=bytearray(self.packet);struct.pack_into('<Q',raw,8,op)
        source=C.create_string_buffer(bytes(raw));out=(C.c_char*len(self.state)).from_buffer(self.state)
        code=int(self.unicode_native.entry(source,len(raw),out,len(out),self.front.front,len(self.front.front)))
        assert source.raw==bytes(raw)+b'\0'
        self.unicode_steps.append(dict(operation=op,phase=word(self.state,self.k['HU_PHASE']),returncode=code,
                                      pending=word(self.state,self.k['HV_PENDING']),outer_pending=word(self.state,self.k['HMC_PENDING'])))
        return code


def arguments(values,cap):
    actual=values.cap(36,magic=b'HIABVQ06',a=cap)
    expected=values.cap(98,magic=b'HIABVQ11',arg0=44)
    assert word(values.request(8,a=actual,b=expected),48)==1
    parts=values.request(26,magic=b'HIABVQ02',a=cap)
    namespace,args,name=[struct.unpack_from('<3Q',parts,at)for at in(8224,8248,8272)]
    for owned in(namespace,args,name):values.owned.add(owned)
    assert values.text(name)=='UnicodeEncodeError'
    result=python_value(values,args);assert isinstance(result,tuple)and len(result)==5
    return result


def controls(images,front,values,raw_native,entry,observed):
    rows=[];drivers=[];observed.update(cases=rows,drivers=drivers)
    def new():
        d=Driver(images,front,values,raw_native,entry)
        d.prior_identifier=d.graph.adopt(values.scalar('existing opaque identity'))
        held=dict(calls=d.calls,unicode_calls=d.unicode_calls,unicode_steps=d.unicode_steps,graph_calls=d.graph.foreign,resizes=d.resizes)
        drivers.append(held);return d
    samples=['\ud800','\udfff','😀\ud800\udfffX\udc00',
             {'z':'sur\ud800rogate','a':[None,7]},
             {'\ud800':'key','a':['safe','\udfff']},
             {'a':['x\ud800y',{'😀\udfff':'\ud800'}],'z':'end'},
             {'x':'a'*4097+'\ud800','z':'tail'},'\ud800'*9,
             {'a':123,'z':'before\udc00after'},{'a':'\ud800','z':False}]
    for profile in(1,2):
        for number,value in enumerate(samples):
            expected=original(value,word(front.front,16472));assert isinstance(expected,UnicodeEncodeError)
            d=new();d.materialize(value,profile);identifier,raw,frozen=d.execute()
            assert d.unicode_mode and raw==frozen==b''
            actual=arguments(values,d.graph.capability(identifier))
            assert actual==expected.args,(actual,expected.args)
            assert bytes(d.packet[896:])==expected.object.encode('utf-8','surrogatepass')
            assert word(d.state,d.k['HMC_PENDING'])==0 and word(d.state,d.k['HMC_UNKNOWN'])==0
            assert word(d.state,d.k['HV_PENDING'])==0 and word(d.state,d.k['HV_OWNED_REMAINING'])==0
            assert d.state[d.k['HMC_TEMP']:d.k['HMC_TEMP_END']]==bytes(512)
            assert d.call(1)==d.k['HMC_BAD'],'completed Unicode operation replayed'
            rows.append(dict(name=f'complete-native-unicode-error-{profile}-{number}',passed=True,
                             actual_args_sha256=sha256(repr(actual).encode('utf-8','surrogatepass')).hexdigest(),
                             complete_object_bytes=len(d.packet)-896,replay_rejected=True))
    early={'envelope-magic':0,'envelope-sequence':16,'envelope-length':24,'envelope-reserved':120,
           'producer-magic':128,'producer-op':136,'producer-cap':152,'producer-reserved':248,
           'producer-result-magic':256,'producer-result-status':264,'producer-result-length':296,
           'producer-result-detail':320,'producer-result-chars':328,'producer-result-start':336,
           'producer-result-end':344,'producer-result-codepoint':352,
           'reader-magic':384,'reader-op':392,'reader-cap':408,'reader-result-length':552,
           'drop-magic':640,'drop-op':648,'drop-cap':664,'drop-result-status':776}
    for selected in list(early)+['late-packet','late-copy','late-shadow','late-old-error','late-query',
                                'late-input-slot','late-outer','late-frontend','late-temporary',
                                'late-control','late-result','late-prior-pool-slot','late-pool-prefix','late-data-next',
                                'unknown-Value-return']:
        d=new();d.materialize({'nested':['safe','before\ud800after']});changed=[]
        replacement=values.scalar('independently owned replacement')if selected=='late-prior-pool-slot'else None
        def drift(obj,rc):
            if changed or not obj.unicode_mode:return
            s=obj.state;k=obj.k
            if selected in early:
                if rc!=k['HMC_CONTINUE']or word(s,k['HU_PHASE'])!=0:return
                obj.packet[early[selected]]^=1;changed.append(('packet',early[selected]));return
            if selected=='late-result':
                if rc!=k['HMC_CONTINUE']or word(s,k['HU_PHASE'])!=38599:return
                at=word(s,k['HMC_POOL'])+word(s,k['HU_RESULT'])*32+8
            elif selected=='unknown-Value-return':
                if rc!=-2:return
                at=k['HV_RETURN']
            else:
                if rc!=k['HV_CALL']:return
                if selected=='late-packet':obj.packet[-1]^=1;changed.append(('packet',len(obj.packet)-1));return
                if selected=='late-prior-pool-slot':
                    at=word(s,k['HMC_POOL'])+obj.prior_identifier*32
                    struct.pack_into('<4Q',s,at,*replacement,1);changed.append(('owned-pool-slot',at));return
                at={'late-copy':word(s,k['HU_SOURCE'])+896,
                    'late-shadow':word(s,k['HU_CAPTURE'])+896,
                    'late-old-error':word(s,k['HR_OUTPUT'])+17044594+80,
                    'late-query':obj.graph.query_at+16,
                    'late-input-slot':word(s,k['HMC_POOL'])+word(s,k['HR_IDENTIFIER'])*32+8,
                    'late-outer':k['HMC_ISSUED']+32,
                    'late-frontend':k['HR_FRONT_COPY']+8,
                    'late-temporary':k['HMC_TEMP']+8,
                    'late-pool-prefix':word(s,k['HU_POOL_PREFIX'])+8,
                    'late-data-next':k['HMC_DATA_NEXT'],
                    'late-control':k['HU_ARGUMENT']}[selected]
            s[at]^=1;changed.append(('state',at))
        try:d.execute(drift)
        except original_hash.Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed native Unicode input accepted',selected))
        assert word(d.state,d.k['HMC_PENDING'])==1
        if selected=='unknown-Value-return':
            assert word(d.state,d.k['HV_PENDING'])==2 and word(d.state,d.k['HMC_UNKNOWN'])==1
        rows.append(dict(name='native-unicode-custody-'+selected,passed=True))
    assert len(rows)==59
    return observed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('hash','exception','graph','index','integer','sha','unicode','raw'):p.add_argument('--'+key+'-image',type=Path,required=True)
    for key in('value-library','generation-root','generation-helper','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(mode=0o700);sys.dont_write_bytecode=True
    limit=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[getattr(a,k+'_image')for k in('hash','exception','graph','index','integer','sha','unicode','raw')]
    paths += [a.value_library,a.generation_helper,*sorted(p for p in a.generation_root.parent.rglob('*')if p.is_file())]
    paths += [a.reference/n for n in('hia_heap_bound_native.py','hia_static_budget_native.py','hia_instruction_policy_native.py')]
    before={str(path):pin(path)for path in paths}
    assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    assert before[str(a.value_library)]['sha256']=='82e8151b6ae300de448bdb403e62b7d0b9ba8af933a906e2d26be4dbd0df5e8a'
    spec=importlib.util.spec_from_file_location('unicode_exception_actual_parent',a.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    lib=C.CDLL(str(a.value_library));entry=lib.hia_background_value_freeze
    entry.argtypes=[C.c_void_p,C.c_uint64]*3;entry.restype=C.c_uint32
    images={};values=front=None
    report=dict(schema='hia.heap-native-hash-unicode.component.v1',passed=False,whole_heap_qualified=False,
                native_exception_qualified=False,default_selector_enabled=False,before=before,original_hash={},unicode={})
    start=time.monotonic()
    try:
        for name in('hash','exception','graph','index','integer','sha','unicode','raw'):
            images[name]=(Native if name=='graph'else NativeImage)(getattr(a,name+'_image').read_bytes())
        parent=helper.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent);front=Frontend(parent)
        report['binding_events']=parent.rows
        report['original_hash'].update(original_hash.controls(images,front,values,original_functions(a.reference)))
        assert len(report['original_hash']['cases'])==69
        report['unicode'].update(controls(images,front,values,images['raw'],entry,report['unicode']))
        report['value_calls']=values.calls;report['front_calls']=front.rows
        for cap in list(values.owned):values.release(cap)
        front.close();front=None;values.close();values=None
        report.update(passed=True,fully_retired=True,native_exception_qualified=True)
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        if values is not None:
            report['value_calls']=values.calls
            try:
                for cap in list(values.owned):values.release(cap)
                if front is not None:front.close()
                values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for image in images.values():image.close()
        report.update(after={str(path):pin(path)for path in paths},elapsed_seconds=time.monotonic()-start)
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        sys.set_int_max_str_digits(limit)
    print(json.dumps({key:report[key]for key in('passed','fully_retired','elapsed_seconds')},sort_keys=True),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
