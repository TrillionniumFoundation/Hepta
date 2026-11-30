"""Actual native program fields, document export and exact-byte SHA controls."""
from pathlib import Path
from hashlib import sha256
from types import MappingProxyType
import argparse,ast,ctypes as C,importlib.util,json,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_objects as objects
from tools import generate_hia_heap_native_export as exporter
from tools import generate_hia_heap_native_record_fields as fields
from tools import generate_hia_heap_native_record_export as exporting
from tools import generate_hia_heap_native_record_digest as digest
from tools import generate_hia_heap_native_scalar_entrypoints as scalars
from tools.qualify_hia_heap_native_mechanics import Native,initial,put,word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues,original_functions
from tools.qualify_hia_heap_native_export import make
from tools.qualify_hia_heap_native_graph import python_value

PROBE=r'''
def record_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    op=hword(s,0)
    if op==0 and length(s)==32:
        return heffect(o,hword(s,8),hword(s,16),hword(s,24),0,0,0,0,20001)
    if op==1 and length(s)==8:
        return ROLE_STEP(o)
    if op==2 and length(s)==8:
        if hv_enter(o):
            return 0
        return 1
    if op==3 and length(s)==8:
        if ROLE_ENTER(o):
            return 0
        return 1
    if op==4 and length(s)==8:
        if hcompletion(o,hget(o,HMC_PRIMITIVE),20001):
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


def source_program(role):
    if role=='fields':
        source=PROBE.replace('ROLE_STEP','hd_record_step').replace('ROLE_ENTER(o)','False')
        return fields.bind(source,common,protocol,pool,wire)
    if role=='export':
        source=PROBE.replace('ROLE_STEP','hd_export').replace('ROLE_ENTER','hi_enter')
        return exporting.bind(source,common,protocol,pool,wire,objects,exporter,fields)
    if role=='scalars':
        source=PROBE.replace('ROLE_STEP','hsc_step').replace('ROLE_ENTER','hsc_enter')
        return scalars.bind(source,common,protocol,pool,wire,fields)
    assert role=='digest'
    source=PROBE.replace('ROLE_STEP','hds_step').replace('ROLE_ENTER','hds_enter')
    return digest.bind(source,common,protocol,pool,wire,fields)


class Rejected(Exception):pass


class Driver:
    def __init__(self,images,values):
        self.images=images;self.values=values;self.state=initial(65536);self.role='fields'
        self.k={**common.C,**protocol.C,**objects.C,**exporter.C,**fields.C,**digest.C,**scalars.C}
        self.calls=[];self.resizes=[];self.routes=[]
    def call(self,*words):return self.images[self.role].call(self.state,*words)
    def grow(self):
        n=word(self.state,self.k['HMC_RESIZE_NEEDED']);assert n>len(self.state)
        self.resizes.append(dict(role=self.role,old=len(self.state),new=n))
        self.state.extend(bytes(n-len(self.state)));put(self.state,self.k['HMC_RESIZE_NEEDED'],0)
    def adopt(self,cap):
        s=self.state;k=self.k
        assert cap in self.values.owned and s[k['HMC_TEMP']:k['HMC_TEMP']+32]==bytes(32)
        struct.pack_into('<4Q',s,k['HMC_TEMP'],*cap,1)
        rc=self.call(5,k['HMC_TEMP'])
        if rc==1:self.grow();rc=self.call(5,k['HMC_TEMP'])
        assert rc==0;return word(s,k['HMC_VALUE'])
    def cap(self,identifier):
        s=self.state;at=word(s,self.k['HMC_POOL'])+identifier*32
        assert word(s,at+24)==1;return struct.unpack_from('<3Q',s,at)
    def begin(self,cap,operation,choice=0,profile=1):
        self.role='fields';identifier=self.adopt(cap);s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        assert self.call(0,operation,identifier,choice)==k['HMC_EFFECT']
    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(1000000):
            rc=self.call(1)
            if hook:hook(self,rc)
            if rc==k['HMC_CONTINUE']:continue
            if rc==k['HMC_RESIZE']:self.grow();continue
            if rc in (k['HD_EXPORT'],k['HD_DIGEST'],k['HD_SCALARS']):
                assert self.role=='fields'
                self.role={k['HD_EXPORT']:'export',k['HD_DIGEST']:'digest',k['HD_SCALARS']:'scalars'}[rc]
                self.routes.append(dict(selector=rc,role=self.role));continue
            if rc==k['HV_CALL']:
                enter=3 if self.role=='scalars'else 2
                if self.call(enter)!=0:raise Rejected('actual Value call changed')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                raw=bytes(s[at:at+n]);code,out=self.values.call(raw)
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                self.calls.append(dict(role=self.role,kind='Value',request=raw[:128].hex(),returncode=code,reply=out[:128].hex()))
                put(s,k['HV_RETURN'],code);put(s,k['HV_RETURNED'],1)
                if hook:hook(self,-1)
                continue
            if rc in (k['HO_INTEGER_CALL'],k['HDS_CALL']):
                if self.call(3)!=0:raise Rejected('actual fixed leaf call changed')
                if rc==k['HO_INTEGER_CALL']:
                    name='integer';at,n=word(s,k['HI_INPUT']),word(s,k['HI_INPUT_N'])
                    out,on=word(s,k['HI_OUTPUT']),word(s,k['HI_OUTPUT_N']);work,wn=word(s,k['HI_WORK']),word(s,k['HI_WORK_N'])
                    returned,ready=k['HI_RETURN'],k['HI_RETURNED']
                else:
                    name='sha';at,n=word(s,k['HDS_INPUT']),word(s,k['HDS_INPUT_N'])
                    out,on=word(s,k['HDS_OUTPUT']),32;work,wn=word(s,k['HDS_WORK']),1184
                    returned,ready=k['HDS_RETURN'],k['HDS_RETURNED']
                captured=bytes(s[at:at+n]);view=(C.c_char*len(s)).from_buffer(s);address=C.addressof(view)
                code=int(self.images[name].entry(address+at,n,address+out,on,address+work,wn));del view
                assert bytes(s[at:at+n])==captured
                self.calls.append(dict(role=self.role,kind=name,input_bytes=n,input_sha256=sha256(captured).hexdigest(),returncode=code,reply=bytes(s[out:out+min(on,128)]).hex()))
                put(s,returned,code);put(s,ready,1)
                if hook:hook(self,-2)
                continue
            if rc!=0:raise Rejected((self.role,rc,word(s,k['HD_PHASE']),word(s,k['HDS_PHASE']),word(s,k['HE_PHASE']),word(s,k['HSC_PHASE']),word(s,k['HMC_DETAIL'])))
            seq=word(s,k['HMC_SEQUENCE']);assert word(s,k['HMC_OBJECT_FINISHED'])==seq and word(s,k['HMC_UNKNOWN'])==0
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N']);identifier=word(s,k['HMC_VALUE'])
            raw=bytes(s[at:at+n]);struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],seq,0,at,n,identifier,1)
            assert self.call(4)==0
            return identifier,raw
        raise AssertionError('actual record continuation did not terminate')


def controls(images,values,reference,original_program):
    rows=[];drivers=[]
    values.record_observations=dict(cases=rows,drivers=drivers)
    def driver():
        d=Driver(images,values);drivers.append(dict(native_calls=d.calls,resizes=d.resizes,routes=d.routes));return d
    def record(name,**facts):rows.append(dict(name=name,passed=True,**facts))
    from hepta.hia_program import verify_program
    from tests.test_hia_program import m,f,b,c,ret
    checked=verify_program(m(f('main',[],['u64'],[],[b('entry',[],[c('answer','u64',42)],ret('answer'))])))
    examples=[(checked.canonical_bytes,None),(checked.canonical_bytes,b''),(checked.canonical_bytes,b' {} \n'),
              (json.dumps({'functions':[],'text':'字😀\\\n\0','values':[True,None,-2**511]},ensure_ascii=False,separators=(',',':')).encode(),None),
              (json.dumps({'functions':[],'text':'x'*100001},separators=(',',':')).encode(),b' '*100003+b'{}')]
    def actual(canonical,structured):
        a=make(values,canonical);bcap=(0,0,0)if structured is None else make(values,structured)
        return values.cap(67,magic=b'HIABVQ05',a=a,b=bcap)
    for profile,encode in((1,reference['hia_heap_bound_native.py']['_wire']),(2,reference['hia_instruction_policy_native.py']['transport'])):
        for i,(canonical,structured)in enumerate(examples):
            value=actual(canonical,structured)
            for operation,choice in((common.C['HP_DOCUMENT'],0),(common.C['HP_ATTRIBUTE'],0),(common.C['HP_ATTRIBUTE'],1),(common.C['HP_ATTRIBUTE'],3)):
                d=driver();d.begin(value,operation,choice,profile);identifier,raw=d.execute()
                if operation==common.C['HP_DOCUMENT']:
                    document=json.loads(canonical);assert raw==encode([identifier,document]);assert python_value(values,d.cap(identifier))==document
                elif choice==3:
                    assert raw==encode(structured is not None)
                else:
                    selected=canonical if choice==0 or structured is None else structured
                    expected=sha256(selected).hexdigest();assert raw==encode(identifier);assert values.text(d.cap(identifier))==expected
                record('complete-record-'+str(profile)+'-'+str(i)+'-'+str(operation)+'-'+str(choice),canonical_bytes=len(canonical),structured_bytes=None if structured is None else len(structured))
    negative=['outer','source-slot','source-copy','raw-bytes','raw-shadow','derived-id','last-program','sha-input','sha-capture','sha-state','digest-output','digest-shadow','hex-output','hex-shadow','sha-unknown']
    for selected in negative:
        d=driver();value=actual(checked.canonical_bytes,None)
        document=selected in('derived-id','last-program')
        d.begin(value,common.C['HP_DOCUMENT']if document else common.C['HP_ATTRIBUTE'],0);changed=[]
        def drift(obj,rc):
            if changed:return
            s=obj.state;k=obj.k
            if selected in('outer','source-slot','source-copy'):
                if rc!=k['HV_CALL']:return
                at={'outer':k['HMC_EFFECT_AT']+8,'source-slot':word(s,k['HMC_POOL'])+word(s,k['HD_IDENTIFIER'])*32+8,'source-copy':k['HD_SOURCE_COPY']+8}[selected]
            elif selected in('raw-bytes','raw-shadow','derived-id'):
                if rc not in(k['HD_EXPORT'],k['HD_DIGEST']):return
                at=k['HD_RESULT_ID']if selected=='derived-id'else word(s,k['HD_BYTES']if selected=='raw-bytes'else k['HD_BYTES_SHADOW'])
            elif selected=='last-program':
                if obj.role!='export'or rc!=k['HMC_CONTINUE']or word(s,k['HE_PHASE'])!=34990:return
                at=k['HD_SOURCE_COPY']+16
            elif selected.startswith('sha-'):
                if selected=='sha-unknown':
                    if obj.role!='digest'or rc!=-2:return
                    at=k['HDS_RETURN']
                else:
                    if rc!=k['HDS_CALL']:return
                    at={'sha-input':word(s,k['HDS_INPUT']),'sha-capture':k['HDS_CAPTURE'],'sha-state':word(s,k['HDS_WORK'])}[selected]
            else:
                if obj.role!='digest'or rc!=k['HMC_CONTINUE']or word(s,k['HDS_PHASE'])!=39421:return
                at=word(s,k['HDS_OUTPUT'])+(32 if selected=='digest-shadow'else 0)if selected.startswith('digest-')else word(s,k['HDS_HEX'])+(64 if selected=='hex-shadow'else 0)
            s[at]^=1;changed.append(at)
        try:d.execute(drift)
        except Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed complete record input accepted',selected))
        if selected=='sha-unknown':assert word(d.state,d.k['HDS_PENDING'])==2 and word(d.state,d.k['HMC_UNKNOWN'])==1
        record('strict-record-custody-'+selected)
    # Execute the full retained property's body as the independent oracle.
    tree=ast.parse(original_program.read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='VerifiedProgram')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='scalar_entrypoints')
    fn.decorator_list=[]
    scope={'MappingProxyType':MappingProxyType}
    opcode_tree=ast.parse((original_program.parent/'hia_opcodes.py').read_text())
    declarations=[n for n in opcode_tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in('WORD_BITS','WIDTHS','SCALARS')for t in n.targets)]
    exec(compile(ast.Module(body=declarations+[fn],type_ignores=[]),str(original_program),'exec'),scope)
    scalar_types=sorted(scope['SCALARS'])
    def function(name,params=(),returns=()):
        return dict(name=name,params=[dict(name='p'+str(i),type=t)for i,t in enumerate(params)],returns=list(returns))
    documents=[{'functions':[]},{'exports':[]},{'exports':['z','a','a','字😀']},
               {'exports':['explicit'], 'functions':[function('hidden',[{'borrow':'u8'}],['u64'])]},
               {'functions':[function('empty'),function('mixed',scalar_types,scalar_types)]}]
    documents += [{'functions':[function('name-'+t,[t],[t])]}for t in scalar_types]
    for wrong in(None,True,1,{'nominal':'i64'},['u64'],'','i640','u8x','float','I64'):
        documents.append({'functions':[function('bad-param',[wrong],['u64']),function('bad-return',['u64'],[wrong]),function('good',['i64'],['unit'])]})
    documents += [{'functions':[function('n'+str(i),['u64']if i%3 else[{'borrow':'u8'}],['bool'])for i in range(271)]},
                  {'functions':[function('many-params',['u64']*263,['i8']*261)]}]
    class Original:
        def __init__(self,document):self.document=document
        def as_dict(self):return self.document
    empty=values.cap(125,magic=b'HIABVQ21',arg0=1)
    frozen_type=values.cap(36,magic=b'HIABVQ06',a=empty)
    for profile,encode in((1,reference['hia_heap_bound_native.py']['_wire']),(2,reference['hia_instruction_policy_native.py']['transport'])):
        for i,document in enumerate(documents):
            canonical=json.dumps(document,ensure_ascii=False,separators=(',',':')).encode()
            value=actual(canonical,None);d=driver();d.begin(value,common.C['HP_ATTRIBUTE'],2,profile)
            identifier,raw=d.execute();cap=d.cap(identifier)
            expected=scope['scalar_entrypoints'](Original(document));assert type(expected)is frozenset
            assert raw==encode(identifier)
            typ=values.cap(36,magic=b'HIABVQ06',a=cap)
            assert word(values.request(8,a=typ,b=frozen_type),48)==1
            snapshot=values.cap(128,magic=b'HIABVQ05',a=cap)
            metadata=values.request(7,magic=b'HIABVQ06',a=snapshot)
            observed=[]
            for at in range(word(metadata,48)):
                item=values.cap(12,magic=b'HIABVQ07',a=snapshot,b=values.scalar(at))
                observed.append(values.text(item))
            assert frozenset(observed)==expected and len(observed)==len(expected),(profile,i,observed,expected)
            record('complete-original-scalar-entrypoints-'+str(profile)+'-'+str(i),entries=len(expected),functions=len(document.get('functions',[])))
    for selected in('document-slot','document-id','temp-cap','temp-shadow','key-literal','call-state','last-program','last-result','unknown-Value-return'):
        d=driver();value=actual(json.dumps(documents[4],separators=(',',':')).encode(),None)
        d.begin(value,common.C['HP_ATTRIBUTE'],2);changed=[]
        def scalar_drift(obj,rc):
            if changed or obj.role!='scalars':return
            s=obj.state;k=obj.k
            if selected=='unknown-Value-return':
                if rc!=-1:return
                at=k['HV_RETURN']
            elif selected.startswith('last-'):
                if rc!=k['HMC_CONTINUE']or word(s,k['HSC_PHASE'])!=40990:return
                at=k['HD_SOURCE_COPY']+8 if selected=='last-program'else k['HSC_RESULT_COPY']+8
            else:
                if rc!=k['HV_CALL']:return
                if selected=='document-slot':at=word(s,k['HMC_POOL'])+word(s,k['HSC_DOCUMENT'])*32+8
                elif selected=='document-id':at=k['HD_RESULT_ID']
                elif selected=='key-literal':at=word(s,k['HSC_BLOCK'])+512
                elif selected=='call-state':at=k['HSC_FUNCTION_INDEX']
                else:
                    if word(s,k['HMC_TEMP']+224+24)!=1:return
                    at=k['HMC_TEMP']+224+8 if selected=='temp-cap'else word(s,k['HSC_BLOCK'])+224+8
            s[at]^=1;changed.append(at)
        try:d.execute(scalar_drift)
        except Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed scalar-entrypoint input accepted',selected))
        if selected=='unknown-Value-return':assert word(d.state,d.k['HV_PENDING'])==2 and word(d.state,d.k['HMC_UNKNOWN'])==1
        record('strict-scalar-entrypoint-custody-'+selected)
    # Reuse the same actual continuation arena across complete operations.
    # The original single-operation controls above remain unchanged.
    sequential_document={'functions':[],'exports':['main','字😀','main'],'text':'integer export','number':-(1<<511)}
    canonical=json.dumps(sequential_document,ensure_ascii=False,separators=(',',':')).encode()
    structured=b' {"source": 1} \n'
    sequence=((common.C['HP_DOCUMENT'],0),(common.C['HP_ATTRIBUTE'],0),
              (common.C['HP_ATTRIBUTE'],1),(common.C['HP_ATTRIBUTE'],2),
              (common.C['HP_ATTRIBUTE'],3),(common.C['HP_DOCUMENT'],0),
              (common.C['HP_ATTRIBUTE'],0))
    for profile,encode in((1,reference['hia_heap_bound_native.py']['_wire']),(2,reference['hia_instruction_policy_native.py']['transport'])):
        value=actual(canonical,structured);d=driver()
        for index,(operation,choice)in enumerate(sequence):
            retained=values.cap(5,a=value)
            d.begin(retained,operation,choice,profile);identifier,raw=d.execute()
            if operation==common.C['HP_DOCUMENT']:
                assert raw==encode([identifier,sequential_document])
                assert python_value(values,d.cap(identifier))==sequential_document
                assert word(d.state,objects.C['HO_PHASE'])==0
            elif choice==3:
                assert raw==encode(True)
            else:
                assert raw==encode(identifier)
                if choice<2:
                    assert values.text(d.cap(identifier))==sha256(canonical if choice==0 else structured).hexdigest()
                else:
                    snapshot=values.cap(128,magic=b'HIABVQ05',a=d.cap(identifier))
                    length=word(values.request(7,magic=b'HIABVQ06',a=snapshot),48)
                    entries=[values.text(values.cap(12,magic=b'HIABVQ07',a=snapshot,b=values.scalar(i)))for i in range(length)]
                    assert len(entries)==2 and frozenset(entries)==frozenset(('main','字😀'))
            assert word(d.state,common.C['HMC_PENDING'])==0
            assert word(d.state,common.C['HMC_COMPLETED'])==index+1
            record('sequential-complete-record-'+str(profile)+'-'+str(index),operation=operation,choice=choice,
                   complete_original_wire_equal=True,actual_sequence=index+1,previous_permission_consumed=True)
    return dict(cases=rows,drivers=drivers)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('fields','export','digest','scalars','integer','sha'):p.add_argument('--'+key+'-image',type=Path,required=True)
    for key in('generation-root','generation-helper','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(mode=0o700);sys.dont_write_bytecode=True
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[getattr(a,k+'_image')for k in('fields','export','digest','scalars','integer','sha')]
    paths += [a.generation_helper,*sorted(p for p in a.generation_root.parent.rglob('*')if p.is_file())]
    paths += [a.reference/n for n in('hia_heap_bound_native.py','hia_static_budget_native.py','hia_instruction_policy_native.py')]
    paths += [a.reference/'hia_program.py',a.reference/'hia_opcodes.py']
    before={str(p):pin(p)for p in paths};assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('actual_record_parent_transport',a.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    images={};values=None;start=time.monotonic()
    report=dict(schema='hia.heap-native-program-record.component.v1',passed=False,whole_heap_qualified=False,scalar_entrypoints_qualified=False,error_conversion_qualified=False,before=before)
    try:
        for k in('fields','export','digest','scalars','integer','sha'):
            images[k]=(NativeImage if k in('integer','sha')else Native)(getattr(a,k+'_image').read_bytes())
        parent=helper.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent)
        report['binding_events']=parent.rows;report.update(controls(images,values,original_functions(a.reference),a.reference/'hia_program.py'))
        report['value_calls']=values.calls
        for cap in list(values.owned):values.release(cap)
        values.close();values=None;report.update(passed=True,fully_retired=True,scalar_entrypoints_qualified=True)
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        if values is not None:
            report.update(getattr(values,'record_observations',{}));report['value_calls']=values.calls
            try:
                for cap in list(values.owned):values.release(cap)
                values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for image in images.values():image.close()
        report.update(after={str(p):pin(p)for p in paths},elapsed_seconds=time.monotonic()-start)
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:report[k]for k in('passed','fully_retired','elapsed_seconds')},sort_keys=True),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
