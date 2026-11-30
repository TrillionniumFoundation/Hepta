"""Real native fixed-container item operations and original bridge oracles."""
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
import argparse,ast,importlib.util,json,struct,sys,time
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_wire as wire
from tools import generate_hia_heap_native_graph as graph
from tools import generate_hia_heap_native_items as items
from tools.qualify_hia_heap_native_graph import PROBE as GRAPH_PROBE,Driver as GraphDriver,encoded,python_value,node
from tools.qualify_hia_heap_native_mechanics import Native,put,word
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_objects import ActualValues,original_functions,ORIGINAL_HEAP,ORIGINAL_STATIC

PROBE=r'''
def heap_item_probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)!=8 or length(o)<HMC_DATA:
        return HMC_BAD
    op=hword(s,0)
    if op==1:
        return hj_step(o)
    if op==2:
        if hj_enter(o):
            return 0
        return 1
    if op==4:
        if hcompletion(o,hget(o,HMC_PRIMITIVE),20001):
            return 0
        return 1
    return HMC_BAD
'''


def source_program(role):
    source=PROBE
    if role=='graph':
        source=GRAPH_PROBE.replace('length(s)==40','length(s)==56')
        source=source.replace('heffect(o,HP_POOL_ADD,0,0,0,0,','heffect(o,hword(s,40),hword(s,48),0,0,0,')
        source=source.replace('return hg_pool_add(o)','return hj_materialize(o)')
    elif role!='items':raise ValueError(role)
    return items.bind(source,common,protocol,pool,wire,graph)


class Materialized(Exception):pass
class Rejected(Exception):pass


class Driver:
    def __init__(self,images,values):
        self.native=images['items'];self.values=values
        self.graph=GraphDriver(images['graph'],images['index'],images['integer'],values)
        self.state=self.graph.state;self.k={**self.graph.k,**items.C};self.calls=[];self.resizes=[]

    def prepare(self,target,query,setting,profile=1,query_raw=None):
        self.target=self.graph.adopt(target)
        raw=encoded(query,profile==1) if query_raw is None else query_raw
        original=encoded([],False);s=self.state;k=self.k
        put(s,k['HMC_PROFILE'],profile);put(s,k['HMC_FLAGS'],profile)
        self.graph.source_at=self.graph.append(original);self.graph.query_at=self.graph.append(raw)
        primitive=k['HP_SET_ITEM'if setting else'HP_GET_ITEM']
        assert self.graph.native.call(s,0,self.graph.source_at,len(original),self.graph.query_at,len(raw),primitive,self.target)==k['HMC_EFFECT']
        def observed(driver,rc):
            if rc==0:raise Materialized()
        try:self.graph.execute(observed)
        except Materialized:pass
        else:raise AssertionError('graph did not yield its actual materialized Value')
        assert word(s,k['HG_READY'])==word(s,k['HMC_SEQUENCE'])and word(s,k['HG_PHASE'])==33910
        assert word(s,k['HMC_OBJECT_FINISHED'])==0
        self.before_pool_n=word(s,k['HMC_POOL_N'])

    def execute(self,hook=None):
        s=self.state;k=self.k
        for turn in range(10000):
            rc=self.native.call(s,1)
            if hook:hook(self,rc)
            if rc==k['HMC_CONTINUE']:continue
            if rc==k['HMC_RESIZE']:
                n=word(s,k['HMC_RESIZE_NEEDED']);assert n>len(s)
                self.resizes.append(dict(old=len(s),needed=n,phase=word(s,k['HJ_PHASE'])))
                s.extend(bytes(n-len(s)));put(s,k['HMC_RESIZE_NEEDED'],0);continue
            if rc==k['HV_CALL']:
                if self.native.call(s,2)!=0:raise Rejected('item Value call custody changed')
                at,n=word(s,k['HV_REQUEST']),word(s,k['HV_REQUEST_N'])
                request=bytes(s[at:at+n]);code,out=self.values.call(request)
                s[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY']+len(out)]=out
                put(s,k['HV_RETURN'],code);put(s,k['HV_RETURNED'],1)
                self.calls.append(dict(request=request[:128].hex(),returncode=code,reply=out[:128].hex()))
                if hook:hook(self,-1)
                continue
            if rc!=0:raise Rejected((rc,word(s,k['HJ_PHASE']),word(s,k['HMC_DETAIL']),word(s,k['HV_STATUS'])))
            seq=word(s,k['HMC_SEQUENCE']);assert word(s,k['HMC_OBJECT_FINISHED'])==seq
            at,n=word(s,k['HMC_RESULT']),word(s,k['HMC_RESULT_N']);identifier=word(s,k['HMC_VALUE'])
            outcome=word(s,k['HMC_OBJECT_OUTCOME']);raw=bytes(s[at:at+n])
            assert word(s,k['HMC_UNKNOWN'])==0 and outcome<=1
            struct.pack_into('<7Q',s,k['HMC_RECEIPT_AT'],k['HMC_RECEIPT'],seq,outcome,at,n,identifier,1)
            assert self.native.call(s,4)==0
            return outcome,identifier,raw
        raise AssertionError('native item continuation did not terminate')


class OraclePool:
    def __init__(self,n,target,value):self.items=[None]*n;self.items[target]=value
    def add(self,value):self.items.append(value);return len(self.items)-1
    def get(self,index):return self.items[index]


def old_invokes(reference):
    functions=original_functions(reference);out={}
    for profile,name,cls,pin in((1,'hia_heap_bound_native.py','HeapContext',ORIGINAL_HEAP),(2,'hia_static_budget_native.py','BudgetContext',ORIGINAL_STATIC)):
        raw=(reference/name).read_bytes();assert sha256(raw).hexdigest()==pin
        tree=ast.parse(raw);owner=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name==cls)
        method=next(n for n in owner.body if isinstance(n,ast.FunctionDef)and n.name=='_invoke')
        scope=dict(functions[name]);scope['transport']=functions['hia_instruction_policy_native.py']['transport']
        exec(compile(ast.Module(body=[method],type_ignores=[]),name,'exec'),scope)
        out[profile]=scope['_invoke']
    return out


def controls(images,values,reference):
    rows=[];drivers=[];calls=[];resizes=[]
    values.item_observations=dict(cases=rows,drivers=drivers,native_calls=calls,resizes=resizes)
    invokes=old_invokes(reference)
    def record(name,**facts):rows.append(dict(name=name,passed=True,**facts))
    def new():
        d=Driver(images,values);drivers.append(dict(native_calls=d.calls,resizes=d.resizes,graph_calls=d.graph.foreign));return d
    def native(value):
        if type(value)in(list,tuple):return values.container(11 if type(value)is tuple else 5,[native(x)for x in value])
        if type(value)is dict:return values.container(6,[(native(k),native(v))for k,v in value.items()])
        return values.scalar(value)
    def exception(cap):
        typ=values.cap(36,magic=b'HIABVQ06',a=cap);name=values.cap(38,magic=b'HIABVQ06',a=typ)
        parts=values.request(26,magic=b'HIABVQ02',a=cap)
        namespace,args,spelling=[struct.unpack_from('<3Q',parts,at)for at in(8224,8248,8272)]
        for item in(namespace,args,spelling):values.owned.add(item)
        return values.text(name),python_value(values,args)
    get_samples=[({'x':1},'x'),({'字😀':[1,2]},'字😀'),({0:'zero',True:'one'},False),
        ({'x':None},'missing'),([1,{'x':2},None],0),([1,{'x':2},None],-2),
        ((1,2,3),-1),([],0),((1,),1),([1],2**513),([1],-2**513),
        ([1],2**63-1),([1],2**63),((1,),-2**63),((1,),-2**63-1),
        ({'':2**10000},''),({'a':{'b':[1,2]}},'a'),({False:False},0),
        ([1,2],True),([None]*257,256)]
    set_samples=[({},['x',1]),({'x':1},['x',{'nested':[2,3]}]),({False:0},[0,7]),
        ({},['字\ud800😀',2**513]),([1,2,3],[1,9]),([1,2,3],[-1,None]),
        ([1,2],[True,4]),([],[0,1]),([1],[-2,1]),([1],[2**513,1]),
        ([1],[2**63-1,1]),([1],[2**63,1]),([1],[-2**63,1]),([1],[-2**63-1,1]),
        ({str(i):i for i in range(257)},['256',[]]),({'x':[]},['new',{'x':[1,2]}])]
    for profile in(1,2):
        for setting,samples in((False,get_samples),(True,set_samples)):
            for index,(target,query)in enumerate(samples):
                import copy
                expected=copy.deepcopy(target);actual_target=native(copy.deepcopy(target));d=new();d.prepare(actual_target,query,setting,profile)
                pool=OraclePool(d.before_pool_n,d.target,expected)
                request=(25 if setting else 27)if profile==1 else(13 if setting else 7)
                frame=SimpleNamespace(request=request,words=(d.target,0,0,0),value=query)
                error=None
                try:expected_wire=invokes[profile](SimpleNamespace(pool=pool),frame)
                except BaseException as caught:error=caught
                outcome,identifier,raw=d.execute()
                if error is None:
                    assert outcome==0 and raw==expected_wire,(profile,setting,index,raw,expected_wire)
                    if not setting:
                        result=python_value(values,d.graph.capability(identifier));assert result==pool.get(identifier)
                    assert python_value(values,actual_target)==expected
                    facts=dict(mutated=setting,wire_sha256=sha256(raw).hexdigest())
                else:
                    assert outcome==1 and raw==b''
                    name,args=exception(d.graph.capability(identifier))
                    assert(name,args)==(type(error).__name__,error.args),(name,args,type(error).__name__,error.args)
                    assert python_value(values,actual_target)==expected
                    facts=dict(exception=name,args=repr(args))
                calls.extend(d.calls);resizes.extend(d.resizes)
                record('original-full-item-bridge-'+str(profile)+'-'+str(setting)+'-'+str(index),**facts)
    for selected in('outer','target-slot','query-slot','original-source','query-source','temp-key','temp-shadow',
                     'phase','operation','call-input','call-shadow','last-target','last-query','last-wire','last-wire-shadow',
                     'late-result','unknown-return'):
        d=new();d.prepare(native({'x':[1,2]}),'x',False);changed=[]
        def drift(obj,rc):
            if changed:return
            s=obj.state;k=obj.k
            if selected.startswith('last-')or selected=='late-result':
                if rc!=k['HMC_CONTINUE']or word(s,k['HJ_PHASE'])!=41999:return
                if selected=='last-target':at=word(s,k['HMC_POOL'])+word(s,k['HJ_TARGET'])*32+8
                elif selected=='last-query':at=word(s,k['HMC_POOL'])+word(s,k['HJ_QUERY'])*32+8
                elif selected=='late-result':at=word(s,k['HMC_POOL'])+word(s,k['HJ_RESULT'])*32+8
                elif selected=='last-wire':at=word(s,k['HJ_WIRE'])+16
                else:at=word(s,k['HJ_BUFFER'])+768+16
            elif selected=='unknown-return':
                if rc!=-1:return
                at=k['HV_RETURN']
            elif selected in('temp-key','temp-shadow'):
                if rc!=k['HV_CALL']or word(s,k['HJ_PHASE'])!=41901:return
                active=word(s,k['HJ_DROP'])
                assert word(s,active+24)==1
                at=active+8 if selected=='temp-key'else word(s,k['HJ_BUFFER'])+active-k['HMC_TEMP']+8
            else:
                if rc!=k['HV_CALL']:return
                at={'outer':k['HMC_EFFECT_AT']+8,'target-slot':word(s,k['HMC_POOL'])+word(s,k['HJ_TARGET'])*32+8,
                    'query-slot':word(s,k['HMC_POOL'])+word(s,k['HJ_QUERY'])*32+8,
                    'original-source':d.graph.source_at+8,'query-source':d.graph.query_at+16,
                    'phase':k['HJ_PHASE'],'operation':k['HJ_OPERATION'],'call-input':word(s,k['HV_REQUEST'])+8,
                    'call-shadow':word(s,k['HV_SNAPSHOT'])+8}[selected]
            s[at]^=1;changed.append(at)
        # A successful get has no temporary left to retire; use the real
        # IndexError construction to exercise all temporary-drop boundaries.
        if selected in('temp-key','temp-shadow'):
            d=new();d.prepare(native([]),0,False)
        try:d.execute(drift)
        except Rejected:assert changed and word(d.state,d.k['HMC_OBJECT_FINISHED'])==0
        else:raise AssertionError(('changed item input accepted',selected))
        if selected=='unknown-return':assert word(d.state,d.k['HV_PENDING'])==2 and word(d.state,d.k['HMC_UNKNOWN'])==1
        calls.extend(d.calls);resizes.extend(d.resizes);record('strict-item-custody-'+selected)
    return dict(cases=rows,native_calls=calls,resizes=resizes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('items','graph','index','integer'):p.add_argument('--'+key+'-image',type=Path,required=True)
    for key in('generation-root','generation-helper','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(mode=0o700);sys.dont_write_bytecode=True
    old=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[getattr(a,k+'_image')for k in('items','graph','index','integer')]
    paths += [a.generation_helper,*sorted(p for p in a.generation_root.parent.rglob('*')if p.is_file())]
    paths += [a.reference/n for n in('hia_heap_bound_native.py','hia_static_budget_native.py','hia_instruction_policy_native.py')]
    before={str(p):pin(p)for p in paths}
    assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    spec=importlib.util.spec_from_file_location('actual_items_parent_transport',a.generation_helper)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    images={};values=None;report=dict(schema='hia.heap-native-items.component.v1',passed=False,whole_heap_qualified=False,
        general_user_protocols_qualified=False,error_conversion_qualified=False,before=before)
    started=time.monotonic()
    try:
        for k in('items','graph','index','integer'):
            images[k]=(Native if k in('items','graph')else NativeImage)(getattr(a,k+'_image').read_bytes())
        parent=helper.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent)
        report['binding_events']=parent.rows;report.update(controls(images,values,a.reference));report['value_calls']=values.calls
        values.close();values=None;report.update(passed=True,fully_retired=True)
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        if values is not None:
            report.update(getattr(values,'item_observations',{}));report['value_calls']=values.calls
            try:values.close()
            except BaseException as error:report['cleanup_error']=repr(error)
        for image in images.values():image.close()
        report.update(after={str(p):pin(p)for p in paths},elapsed_seconds=time.monotonic()-started)
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');sys.set_int_max_str_digits(old)
    print(json.dumps({k:report[k]for k in('passed','fully_retired','elapsed_seconds')},sort_keys=True),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
