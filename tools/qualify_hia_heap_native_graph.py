"""Real native graph custody and retained decoder comparisons.

Python constructs adversarial input bytes and observes actual native Values.
The graph image alone chooses its traversal, native constructors and links,
alias retention, complete integer conversion and retirement sequence.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ctypes as C, importlib.util, json, math, struct, sys, time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_graph as graph
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues
from tools.qualify_hia_heap_native_value_protocol import frame

PROBE=r'''
def heap_graph_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    operation=hword(s,0)
    if operation==0 and length(s)==40:
        hput(o,HMC_INPUT,hword(s,8))
        hput(o,HMC_INPUT_N,hword(s,16))
        return heffect(o,HP_POOL_ADD,0,0,0,0,hword(s,24),hword(s,32),20001)
    if operation==1 and length(s)==8:
        return hg_pool_add(o)
    if operation==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if operation==3 and length(s)==16:
        if hg_enter(o,hword(s,8)):
            return 0
        return 1
    if operation==4 and length(s)==8:
        if hcompletion(o,HP_POOL_ADD,20001):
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
    return graph.bind(PROBE,common,protocol,pool,wire)


class Rejected(Exception):
    pass


class Driver:
    def __init__(self,native,index,integer,value):
        self.native=native;self.index=index;self.integer=integer;self.value=value
        self.k={**common.C,**protocol.C,**graph.C};self.state=initial(1<<20)
        self.foreign=[];self.rows=[];self.resizes=[]

    def extend(self):
        s=self.state;k=self.k;needed=word(s,k['HMC_RESIZE_NEEDED'])
        assert needed>len(s)
        self.resizes.append(dict(phase=word(s,k['HG_PHASE']),pending=word(s,k['HV_PENDING']),old=len(s),needed=needed))
        s.extend(bytes(needed-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0)

    def append(self,raw):
        s=self.state;k=self.k;at=word(s,k['HMC_DATA_NEXT'])or k['HMC_DATA'];assert at%8==0
        end=(at+len(raw)+7)&~7
        if end>len(s):s.extend(bytes(end-len(s)))
        s[at:at+len(raw)]=raw;put(s,k['HMC_DATA_NEXT'],end)
        return at

    def adopt(self,cap):
        s=self.state;k=self.k;assert cap in self.value.owned
        assert s[k['HMC_TEMP']:k['HMC_TEMP']+32]==bytes(32)
        struct.pack_into('<4Q',s,k['HMC_TEMP'],*cap,1)
        code=self.native.call(s,5,k['HMC_TEMP'])
        if code==1:self.extend();code=self.native.call(s,5,k['HMC_TEMP'])
        assert code==0
        return word(s,k['HMC_VALUE'])

    def capability(self,identifier):
        s=self.state;k=self.k;assert identifier<word(s,k['HMC_POOL_N'])
        at=word(s,k['HMC_POOL'])+identifier*32;assert word(s,at+24)==1
        return struct.unpack_from('<3Q',s,at)

    def begin(self,raw,original,profile=1):
        s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        self.source_at=self.append(original);self.query_at=self.append(raw)
        code=self.native.call(s,0,self.source_at,len(original),self.query_at,len(raw))
        if code!=k['HMC_EFFECT']:raise Rejected(('initial permission',code))

    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(1000000):
            code=self.native.call(s,1)
            if hook is not None:hook(self,code)
            if code==k['HMC_CONTINUE']:continue
            if code==k['HMC_RESIZE']:self.extend();continue
            if code==k['HV_CALL']:
                if self.native.call(s,2)!=0:raise Rejected('Value enter')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                rc,out=self.value.call(bytes(s[at:at+n]))
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                put(s,k['HV_RETURN'],rc);put(s,k['HV_RETURNED'],1);continue
            if code in(k['HG_CALL'],k['HG_INTEGER_CALL']):
                kind=1 if code==k['HG_CALL']else 2
                if self.native.call(s,3,kind)!=0:raise Rejected('foreign enter')
                at,n=word(s,k['HG_INPUT']),word(s,k['HG_INPUT_N'])
                out,on=word(s,k['HG_OUTPUT']),word(s,k['HG_OUTPUT_N'])
                work,wn=word(s,k['HG_WORK']),word(s,k['HG_WORK_N'])
                entry=self.index.entry if kind==1 else self.integer.entry
                held=bytes(s[at:at+n]);buffer=(C.c_ubyte*len(s)).from_buffer(s);address=C.addressof(buffer)
                rc=int(entry(address+at,n,address+out,on,address+work,wn));del buffer
                assert bytes(s[at:at+n])==held
                self.foreign.append(dict(kind=kind,input_bytes=n,input_sha256=sha256(held).hexdigest(),returncode=rc,
                                         output_sha256=sha256(s[out:out+on]).hexdigest()))
                put(s,k['HG_RETURN'],rc);put(s,k['HG_RETURNED'],1)
                if hook is not None:hook(self,-1)
                continue
            if code!=0:
                raise Rejected((code,word(s,k['HG_PHASE']),word(s,k['HMC_DETAIL']),word(s,k['HV_STATUS'])))
            sequence=word(s,k['HMC_SEQUENCE'])
            assert word(s,k['HMC_OBJECT_FINISHED'])==sequence and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N'])
            identifier=word(s,k['HMC_VALUE']);result=bytes(s[at:at+n])
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],sequence,0,at,n,identifier,1)
            assert self.native.call(s,4)==0
            self.rows.append(dict(sequence=sequence,wire_bytes=n,wire_sha256=sha256(result).hexdigest(),identifier=identifier))
            return identifier,result
        raise AssertionError('native graph continuation did not terminate')

    def run(self,raw,original,profile=1,hook=None):
        self.begin(raw,original,profile);return self.execute(hook)


def node(kind,payload=b''):
    return struct.pack('<2Q',kind,len(payload))+payload


def encoded(value,binary=True):
    if value is None:return node(0)
    if type(value)is bool:return node(1,bytes([value]))
    if type(value)is int:
        if binary:
            magnitude=abs(value);return node(12,bytes([int(value<0)])+magnitude.to_bytes((magnitude.bit_length()+7)//8,'little'))
        return node(2,str(value).encode('ascii'))
    if type(value)is float:return node(3,repr(value).encode('ascii'))
    if type(value)is str:return node(4,value.encode('utf-8','surrogatepass'))
    if type(value)is list:return node(5,struct.pack('<Q',len(value))+b''.join(encoded(v,binary)for v in value))
    if type(value)is dict:return node(6,struct.pack('<Q',len(value))+b''.join(encoded(k,binary)+encoded(v,binary)for k,v in value.items()))
    raise TypeError(type(value))


def python_value(values,cap,cache=None):
    if cache is None:cache={}
    metadata=values.request(7,magic=b'HIABVQ06',a=cap);kind=word(metadata,16)
    if kind in(0,1,2,3,4):
        n=word(metadata,72);raw=bytearray()
        for at in range(0,n,8192):
            take=min(n-at,8192);reply=values.request(19,magic=b'HIABVQ06',a=cap,arg0=at,arg1=take)
            assert word(reply,64)==take;raw.extend(reply[8192:8192+take])
        if kind==0:return None
        if kind==1:return bool(raw[0])
        if kind==2:return int(raw)
        if kind==3:return struct.unpack('<d',raw)[0]
        return raw.decode('utf-8','surrogatepass')
    assert kind in(5,6,11),kind
    # Object identity is observed by the native identity primitive, never
    # inferred from different token IDs produced by retained references.
    for other,result in cache.values():
        if word(values.request(8,a=cap,b=other),48):return result
    result={}if kind==6 else[];cache[len(cache)]=(cap,result)
    n=word(metadata,48)
    for i in range(n):
        row=values.request(23,magic=b'HIABVQ01',a=cap,arg0=i,arg1=1)
        assert word(row,64)==1
        valuecap=struct.unpack_from('<3Q',row,8232)
        actual=python_value(values,valuecap,cache)
        if kind==6:
            keycap=struct.unpack_from('<3Q',row,8208)
            result[python_value(values,keycap,cache)]=actual
        else:result.append(actual)
    if kind==11:return tuple(result)
    return result


def controls(native,index,integer,values,reference):
    cases=[];drivers=[]
    values.observations={'cases':cases}
    def record(name,**facts):cases.append(dict(name=name,passed=True,**facts))
    original=encoded([0,1,2,3,4,5],False)
    d=Driver(native,index,integer,values);drivers.append(d)
    samples=[None,False,True,0,1,-1,2**64,-2**100000,2**100000,'','字\ud800😀',0.0,-0.0,1.25,1e200,1e-200,[],{},[1,2,[3,{'x':4}]],{'a':[None,True],'字':'\udfff','b':{'value':-2**513}}]
    for binary in(True,False):
        for i,item in enumerate(samples):
            if not binary and type(item)is int and item.bit_length()>10000:continue
            raw=encoded(item,binary);expected=reference.decode_native_graph(raw,original,binary_integers=True,objects=reference.NativeObjectPool(),extent_bounds=True)
            before=len(values.calls);identifier,result=d.run(raw,original,1 if binary else 2)
            actual=python_value(values,d.capability(identifier));assert actual==expected,(i,actual,expected)
            if type(item)is float:assert struct.pack('<d',actual)==struct.pack('<d',expected)
            record('complete-original-typed-value-'+str(binary)+'-'+str(i),value_calls=len(values.calls)-before,wire_bytes=len(raw),wire_sha256=sha256(raw).hexdigest())
    source=encoded([[11,22],[33],{'x':44}],False)
    child_offsets=[24,24+len(encoded([11,22],False)),24+len(encoded([11,22],False))+len(encoded([33],False))]
    ref=lambda at:node(8,struct.pack('<Q',at))
    source_ref=node(5,struct.pack('<Q',3)+ref(child_offsets[0])+ref(child_offsets[0])+ref(child_offsets[2]))
    expected=reference.decode_native_graph(source_ref,source,binary_integers=True,extent_bounds=True)
    identifier,_=d.run(source_ref,source);actual=python_value(values,d.capability(identifier))
    assert actual==expected and actual[0]is actual[1]and expected[0]is expected[1]
    record('lazy-original-node-aliases-with-whole-source-reference-validation')
    concat=node(9,struct.pack('<3Q',2,*child_offsets[:2]));identifier,_=d.run(concat,source)
    assert python_value(values,d.capability(identifier))==reference.decode_native_graph(concat,source,binary_integers=True,extent_bounds=True)
    record('original-source-array-concatenation-keeps-fresh-outer-list')
    for item in([1,2],{'key':3},'opaque',2**100000):
        if type(item)in(list,dict):
            imported,_=d.run(encoded(item),original);cap=d.capability(imported)
        else:cap=values.scalar(item);imported=d.adopt(cap)
        native_pool=reference.NativeObjectPool()
        for i in range(imported):native_pool.add(None)
        native_pool.add(item)
        raw=node(5,struct.pack('<Q',2)+node(13,struct.pack('<Q',imported))*2)
        expected=reference.decode_native_graph(raw,original,binary_integers=True,objects=native_pool,extent_bounds=True)
        identifier,_=d.run(raw,original);outer=d.capability(identifier)
        first=values.cap(12,magic=b'HIABVQ07',a=outer,b=values.scalar(0));second=values.cap(12,magic=b'HIABVQ07',a=outer,b=values.scalar(1))
        assert word(values.request(8,a=first,b=cap),48)==word(values.request(8,a=first,b=second),48)==1
        assert expected[0]is item and expected[1]is item
        record('actual-opaque-retain-preserves-same-arena-object-'+type(item).__name__)
    invalid=[b'',b'\0'*15,node(99),node(12,b'\x01'),node(12,b'\x00\x00'),node(2,b'-0'),node(2,b'01'),node(4,b'\xff'),node(3,b'NaN'),node(7),node(8,struct.pack('<Q',1)),node(9,struct.pack('<2Q',1,24)),node(10,struct.pack('<Q',0)),node(11,struct.pack('<2Q',1,0)),node(13,struct.pack('<Q',999999)),node(6,struct.pack('<Q',2)+encoded('a')+encoded(1)+encoded('a')+encoded(2)),node(6,struct.pack('<Q',1)+encoded(1)+encoded(2))]
    for i,raw in enumerate(invalid):
        try:reference.decode_native_graph(raw,original,binary_integers=True,objects=reference.NativeObjectPool(),extent_bounds=True)
        except (ValueError,UnicodeError,IndexError,OverflowError):pass
        else:raise AssertionError(('original accepted intended negative control',i))
        child=Driver(native,index,integer,values);drivers.append(child)
        try:child.run(raw,original)
        except Rejected:
            assert word(child.state,child.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('native accepted intended negative control',i))
        record('complete-original-representation-rejection-'+str(i))
    for selected in('source','query','foreign-request','foreign-descriptor','foreign-return','last-value-source'):
        child=Driver(native,index,integer,values);drivers.append(child);changed=[]
        def drift(driver,code):
            if changed:return
            s=driver.state;k=driver.k
            if selected in('source','query')and code==k['HG_CALL']:
                at=driver.source_at if selected=='source'else driver.query_at
                s[at+16]^=1;changed.append(selected)
            elif selected=='foreign-request'and code==k['HG_CALL']:
                s[word(s,k['HG_INPUT'])+16]^=1;changed.append(selected)
            elif selected=='foreign-descriptor'and code==k['HG_CALL']:
                put(s,k['HG_OUTPUT_N'],word(s,k['HG_OUTPUT_N'])+1);changed.append(selected)
            elif selected=='foreign-return'and code==-1:
                put(s,k['HG_RETURNED'],0);changed.append(selected)
            elif selected=='last-value-source'and word(s,k['HG_PHASE'])==33800 and word(s,k['HG_DEPTH'])==0:
                s[driver.query_at+16]^=1;changed.append(selected)
        try:child.run(encoded([1,2]),original,hook=drift)
        except Rejected:
            assert changed and word(child.state,child.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('late physical mutation accepted',selected))
        record('physical-and-completion-custody-'+selected)
    assert len(cases)==67,len(cases)
    return dict(cases=cases,operations=[row for driver in drivers for row in driver.rows],
                native_foreign_calls=[row for driver in drivers for row in driver.foreign],
                resizes=[row for driver in drivers for row in driver.resizes],value_calls=values.calls)


def main():
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True)
    p.add_argument('--index-image',type=Path,required=True);p.add_argument('--integer-image',type=Path,required=True)
    p.add_argument('--generation-root',type=Path,required=True);p.add_argument('--generation-helper',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True);p.add_argument('--reference-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    sys.set_int_max_str_digits(0);sys.dont_write_bytecode=True
    before={str(path):dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),mode=path.stat().st_mode&0o7777)
            for path in(a.image,a.index_image,a.integer_image,a.generation_root,a.generation_helper,a.reference)}
    assert before[str(a.reference)]['sha256']==a.reference_sha256
    spec=importlib.util.spec_from_file_location('retained_complete_heap_graph',a.reference);reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
    spec=importlib.util.spec_from_file_location('actual_parent_extension_transport',a.generation_helper);parentmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(parentmod)
    assert before[str(a.generation_helper)]['bytes']==9905 and before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    bound={str(a.generation_helper):parentmod.pin(a.generation_helper),str(a.generation_root):parentmod.check(a.generation_root,parentmod.PARENT_PIN)}
    for row in json.loads((parentmod.BUILD/'current-resource-catalog.json').read_bytes()):
        path=a.generation_root.parent/row['artifact'];bound[str(path)]=parentmod.check(path,(row['words'][2],row['sha256']))
    path=a.generation_root.parent/'hia-result-value-extension.so';bound[str(path)]=parentmod.check(path,parentmod.EXT_PIN)
    parent=parentmod.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent)
    report=dict(schema='hia.heap-graph.native-control.v1',passed=False,public_heap_qualified=False,installed_native_product_qualified=False,before=before)
    report['bound_parent_inputs']=bound;report['binding_events']=parent.rows
    start=time.monotonic();native=index=integer=None
    try:
        native=Native(a.image.read_bytes());index=NativeImage(a.index_image.read_bytes());integer=NativeImage(a.integer_image.read_bytes())
        report.update(controls(native,index,integer,values,reference))
        values.close();values=None;report['passed']=True
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc())
        raise
    finally:
        if values is not None:
            report['value_calls']=values.calls
            report.update(getattr(values,'observations',{}))
            try:values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for native_image in(native,index,integer):
            if native_image is not None:native_image.close()
        report['elapsed_seconds']=time.monotonic()-start
        report['after']={str(path):dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),mode=path.stat().st_mode&0o7777)
                         for path in(a.image,a.index_image,a.integer_image,a.generation_root,a.generation_helper,a.reference)}
        report['inputs_unchanged']=report['before']==report['after']
        report['bound_inputs_unchanged']=all(parentmod.pin(path)==held for path,held in bound.items())
        report['passed']=report['passed']and report['inputs_unchanged']and report['bound_inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=report['passed'],cases=len(report['cases']),native_foreign_calls=len(report['native_foreign_calls']),value_calls=len(report['value_calls']),elapsed_seconds=report['elapsed_seconds'])),flush=True)
    return 0 if report['passed']else 1


if __name__=='__main__':raise SystemExit(main())
