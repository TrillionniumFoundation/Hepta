"""Actual native typed-wire export and complete retained representation oracles."""
from pathlib import Path
from hashlib import sha256
import argparse,ast,ctypes as C,importlib.util,json,random,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_objects as objects
from tools import generate_hia_heap_native_export as exporter
from tools.qualify_hia_heap_native_mechanics import Native,initial,put,word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues,Driver as ObjectDriver,original_functions

PROBE=r'''
def heap_export_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    operation=hword(s,0)
    if operation==0 and length(s)==24:
        return heffect(o,HP_WIRE_TERMINAL,hword(s,8),hword(s,16),0,0,0,0,20001)
    if operation==1 and length(s)==8:
        return he_export(o)
    if operation==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if operation==3 and length(s)==8:
        if hi_enter(o):
            return 0
        return 1
    if operation==4 and length(s)==8:
        if hcompletion(o,HP_WIRE_TERMINAL,20001):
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
    return exporter.bind(PROBE,common,protocol,pool,wire,objects)


class Rejected(Exception):pass


class Driver(ObjectDriver):
    def __init__(self,native,integer,value):
        super().__init__(native,integer,value)
        self.k.update(exporter.C);self.rows=[]

    def begin(self,identifier,profile=1,bindings=False):
        s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        assert self.native.call(s,0,identifier,int(bindings))==k['HMC_EFFECT']

    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(1000000):
            code=self.native.call(s,1)
            if hook is not None:hook(self,code)
            if code==k['HMC_CONTINUE']:continue
            if code==k['HMC_RESIZE']:
                needed=word(s,k['HMC_RESIZE_NEEDED']);assert needed>len(s)
                self.resize_events.append(dict(phase=word(s,k['HE_PHASE']),pending=word(s,k['HV_PENDING']),old=len(s),needed=needed))
                s.extend(bytes(needed-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0);continue
            if code==k['HV_CALL']:
                if self.native.call(s,2)!=0:raise Rejected('Value entry custody')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                rc,out=self.value.call(bytes(s[at:at+n]))
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                put(s,k['HV_RETURN'],rc);put(s,k['HV_RETURNED'],1)
                if hook is not None:hook(self,-1)
                continue
            if code==k['HO_INTEGER_CALL']:
                if self.native.call(s,3)!=0:raise Rejected('integer entry custody')
                at,n=word(s,k['HI_INPUT']),word(s,k['HI_INPUT_N'])
                out,on=word(s,k['HI_OUTPUT']),word(s,k['HI_OUTPUT_N'])
                work,wn=word(s,k['HI_WORK']),word(s,k['HI_WORK_N'])
                held=bytes(s[at:at+n]);buf=(C.c_ubyte*len(s)).from_buffer(s);address=C.addressof(buf)
                rc=int(self.integer.entry(address+at,n,address+out,on,address+work,wn));del buf
                assert bytes(s[at:at+n])==held
                self.integer_calls.append(dict(input_bytes=n,input_sha256=sha256(held).hexdigest(),returncode=rc,
                                               output_sha256=sha256(s[out:out+on]).hexdigest()))
                put(s,k['HI_RETURN'],rc);put(s,k['HI_RETURNED'],1);continue
            if code!=0:raise Rejected((code,word(s,k['HE_PHASE']),word(s,k['HMC_DETAIL']),word(s,k['HV_STATUS'])))
            assert word(s,k['HMC_OBJECT_FINISHED'])==word(s,k['HMC_SEQUENCE'])and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N'])
            raw=bytes(s[at:at+n]);identifier=word(s,k['HMC_VALUE'])
            start,count=word(s,k['HE_BIND_OUT']),word(s,k['HE_BIND_N'])
            bindings=[list(struct.unpack_from('<2Q',s,start+i*16))for i in range(count)]
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],word(s,k['HMC_SEQUENCE']),0,at,n,identifier,1)
            assert self.native.call(s,4)==0
            self.rows.append(dict(profile=word(s,k['HMC_PROFILE']),wire_bytes=n,wire_sha256=sha256(raw).hexdigest(),bindings=bindings))
            return raw,bindings
        raise AssertionError('native exporter did not terminate')

    def run(self,identifier,profile=1,bindings=False,hook=None):
        self.begin(identifier,profile,bindings);return self.execute(hook)


def make(values,item,cache=None):
    if cache is None:cache={}
    if id(item)in cache:return cache[id(item)]
    if type(item)in(list,tuple,dict):
        if type(item)is dict:
            cap=values.container(6);cache[id(item)]=cap
            for key,child in item.items():values.request(10,a=cap,b=make(values,key,cache),c=make(values,child,cache))
        else:
            cap=values.container(5);cache[id(item)]=cap
            for child in item:values.request(16,a=cap,b=make(values,child,cache))
            if type(item)is tuple:cap=values.cap(40,magic=b'HIABVQ11',a=cap);cache[id(item)]=cap
        return cap
    if type(item)is bytes:cap=values.cap(2,magic=b'HIABVQ06',arg0=7,tail=item)
    else:cap=values.scalar(item)
    cache[id(item)]=cap
    return cap


def original(directory):
    scopes=original_functions(directory)
    heap=scopes['hia_heap_bound_native.py'];transport=scopes['hia_instruction_policy_native.py']['transport']
    raw=(directory/'hia_heap_bound_native.py').read_bytes()
    tree=ast.parse(raw);selected=[node for node in tree.body if isinstance(node,ast.FunctionDef)and node.name=='_kernel_packet']
    assert len(selected)==1
    heap['transport']=transport
    exec(compile(ast.Module(body=selected,type_ignores=[]),'whole-original-kernel-packet','exec'),heap)
    return heap,transport


def controls(native,integer,values,heap,transport):
    rows=[];drivers=[]
    components=[]
    values.observations=dict(cases=rows,components=components)
    def record(name,**facts):rows.append(dict(case=name,passed=True,**facts))
    def driver():
        d=Driver(native,integer,values);drivers.append(d)
        components.append(dict(operations=d.rows,resizes=d.resize_events,native_integer_calls=d.integer_calls))
        return d
    d=driver()
    samples=[None,False,True,0,1,-1,2**64,-2**65,2**4096,-2**4096,2**100000,-2**100000,
             '', '字\ud800😀', 'α'*10001, [], (), {},[1,None,True,'x'],(1,False,'t'),
             {'a':[1,2],'tuple':('x',3),'none':None},{None:'n',True:'b',2:'i',1.5:'f'}]
    deep=7
    for _ in range(80):deep=[deep]
    samples.append(deep)
    shared=[1,2];samples.append([shared,shared,{'same':shared}])
    for i,item in enumerate(samples):
        cap=make(values,item);identifier=d.adopt(cap)
        for profile,encode in((1,heap['_wire']),(2,transport)):
            if profile==1 and type(item)is dict and any(type(k)is float for k in item):continue
            actual,bindings=d.run(identifier,profile)
            assert actual==encode(item),(i,profile,len(actual),len(encode(item)),actual[:128].hex(),encode(item)[:128].hex())
            assert not bindings
            record('complete-original-wire-'+str(i)+'-'+str(profile),bytes=len(actual))
    rng=random.Random(7301)
    floats=[0.0,-0.0,1.0,-1.5,1e20,1e-20,float('inf'),-float('inf'),float('nan')]
    floats.extend(struct.unpack('<d',rng.getrandbits(64).to_bytes(8,'little'))[0]for _ in range(32))
    for i,item in enumerate(floats):
        identifier=d.adopt(make(values,item));actual,_=d.run(identifier,2)
        assert actual==transport(item),(i,actual,transport(item))
        record('complete-original-float-representation-'+str(i))
    for item in(b'',b'opaque\x00'):
        identifier=d.adopt(make(values,item));actual,_=d.run(identifier,2)
        assert actual==transport(item)
        record('exact-nontransport-value-is-opaque-tag-seven-'+str(len(item)))
    packets=[(0,{'inputs':[],'outputs':[],'functions':[],'entry':[]},None,[]),
             (1,{'functions':[{'name':'entry','body':['字',1,None,False]}]},'entry',[2,3]),
             (3,{'entry':[2**4096],'functions':[{'name':'f'}]},'f',[2**64,-3])]
    for i,(mode,document,function,arguments)in enumerate(packets):
        original_packet=[mode,document,function,arguments,document]
        source=[mode,document,function,arguments];caps={};identifier=d.adopt(make(values,source,caps))
        first=word(d.state,d.k['HMC_POOL_N'])
        class OriginalPool:
            def __init__(self):self.values=[]
            def add(self,item):self.values.append(item);return first+len(self.values)-1
        old=OriginalPool();expected,held=heap['_kernel_packet'](original_packet,old,source_bindings=True)
        assert held is document
        actual,bindings=d.run(identifier,4,True)
        assert actual==transport(source)
        reconstructed=bytearray(actual);table=transport(bindings)
        struct.pack_into('<Q',reconstructed,8,len(reconstructed)-16+len(table));struct.pack_into('<Q',reconstructed,16,5)
        reconstructed.extend(table)
        assert bytes(reconstructed)==expected
        assert len(bindings)==len(old.values)
        for (_,index),item in zip(bindings,old.values):
            cap=d.capability(index)
            assert word(values.request(8,a=cap,b=caps[id(item)]),48)==1
        record('same-held-original-source-binding-packet-'+str(i),atoms=len(bindings),bytes=len(expected))
    for i,item in enumerate((0.0,b'bytes')):
        child=driver();identifier=child.adopt(make(values,item))
        try:heap['_wire'](item)
        except ValueError:pass
        else:raise AssertionError('original admitted negative heap wire')
        try:child.run(identifier,1)
        except Rejected:assert word(child.state,child.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError('heap admitted non-wire type')
        record('original-heap-exact-type-refusal-'+str(i))
    cyclic=[];cyclic.append(cyclic)
    child=driver();identifier=child.adopt(make(values,cyclic))
    try:child.run(identifier,2)
    except Rejected:assert word(child.state,child.k['HMC_DETAIL'])==34007
    else:raise AssertionError('actual cyclic native container accepted')
    record('actual-active-object-cycle-rejected-without-recursing-forever')
    for selected in('outer','root-slot','root-copy','request','reply','last-root-slot','last-binding-mode'):
        child=driver();identifier=child.adopt(make(values,[1,2]));changed=[]
        def drift(driver,code):
            if changed:return
            s=driver.state;k=driver.k
            if selected=='outer'and code==k['HV_CALL']:
                s[k['HMC_EFFECT_AT']+8]^=1;changed.append(selected)
            elif selected in('root-slot','root-copy')and code==k['HV_CALL']:
                at=word(s,k['HMC_POOL'])+identifier*32 if selected=='root-slot'else k['HE_ROOT_COPY']
                s[at+8]^=1;changed.append(selected)
            elif selected=='request'and code==k['HV_CALL']:
                s[word(s,k['HV_REQUEST'])+8]^=1;changed.append(selected)
            elif selected=='reply'and code==-1:
                put(s,k['HV_RETURNED'],0);changed.append(selected)
            elif selected.startswith('last-')and word(s,k['HE_PHASE'])==34990:
                at=word(s,k['HMC_POOL'])+identifier*32+8 if selected=='last-root-slot'else k['HE_BINDINGS']
                s[at]^=1;changed.append(selected)
        try:child.run(identifier,2,hook=drift)
        except Rejected:assert changed and word(child.state,child.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('export accepted changed physical input',selected))
        record('complete-custody-refusal-'+selected)
    return dict(cases=rows,operations=[r for d in drivers for r in d.rows],
                resizes=[r for d in drivers for r in d.resize_events],
                native_integer_calls=[r for d in drivers for r in d.integer_calls],value_calls=values.calls)


def main():
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True)
    p.add_argument('--integer-image',type=Path,required=True);p.add_argument('--reference',type=Path,required=True)
    p.add_argument('--generation-root',type=Path,required=True);p.add_argument('--generation-helper',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    sys.set_int_max_str_digits(0);sys.dont_write_bytecode=True
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[a.image,a.integer_image,a.generation_root,a.generation_helper]
    paths.extend(a.reference/name for name in('hia_heap_bound_native.py','hia_static_budget_native.py','hia_instruction_policy_native.py'))
    before={str(path):pin(path)for path in paths}
    assert before[str(a.generation_helper)]['bytes']==9905 and before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('actual_parent_extension_transport',a.generation_helper)
    parentmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(parentmod)
    bound={str(a.generation_helper):parentmod.pin(a.generation_helper),str(a.generation_root):parentmod.check(a.generation_root,parentmod.PARENT_PIN)}
    for row in json.loads((parentmod.BUILD/'current-resource-catalog.json').read_bytes()):
        path=a.generation_root.parent/row['artifact'];bound[str(path)]=parentmod.check(path,(row['words'][2],row['sha256']))
    path=a.generation_root.parent/'hia-result-value-extension.so';bound[str(path)]=parentmod.check(path,parentmod.EXT_PIN)
    parent=parentmod.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent)
    report=dict(schema='hia.heap-export.native-control.v1',passed=False,public_heap_qualified=False,
                installed_native_product_qualified=False,before=before,bound_parent_inputs=bound,binding_events=parent.rows)
    start=time.monotonic();native=integer=None
    try:
        native=Native(a.image.read_bytes());integer=NativeImage(a.integer_image.read_bytes())
        heap,transport=original(a.reference);report.update(controls(native,integer,values,heap,transport))
        values.close();values=None;report['passed']=True
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        if values is not None:
            report['value_calls']=values.calls;report.update(getattr(values,'observations',{}))
            try:values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for image in(native,integer):
            if image is not None:image.close()
        report['elapsed_seconds']=time.monotonic()-start
        report['after']={str(path):pin(path)for path in paths}
        report['inputs_unchanged']=report['before']==report['after']
        report['bound_inputs_unchanged']=all(parentmod.pin(path)==held for path,held in bound.items())
        report['passed']=report['passed']and report['inputs_unchanged']and report['bound_inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=report['passed'],cases=len(report['cases']),native_integer_calls=len(report['native_integer_calls']),
                         value_calls=len(report['value_calls']),elapsed_seconds=report['elapsed_seconds'])),flush=True)
    return 0 if report['passed']else 1


if __name__=='__main__':raise SystemExit(main())
