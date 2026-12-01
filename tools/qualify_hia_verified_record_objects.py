"""Actual CPython objects versus the exact retained VerifiedProgram class.

The native lane executes no old dataclass body. This gate admits the record
protocols named below, not verification, reporting, pickle, function reflection,
Python traceback frames, or the interpreter's complete GC scheduling.
"""
from pathlib import Path
import argparse,ast,__future__,builtins,copy,dataclasses,gc,hashlib,importlib.util,json,math,sys,time,traceback,types,weakref

SOURCE_SHA='9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d'
def pin(p):
    b=Path(p).read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def reference(source):
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise AssertionError('exact original source differs')
    module=types.ModuleType('hepta.hia_program');module.__dict__.update(dataclass=dataclasses.dataclass)
    node=next(n for n in ast.parse(raw,filename=str(source)).body if isinstance(n,ast.ClassDef) and n.name=='VerifiedProgram')
    previous=sys.modules.get(module.__name__)
    sys.modules[module.__name__]=module
    try:
        exec(compile(ast.Module(body=[copy.deepcopy(node)],type_ignores=[]),str(source),'exec',flags=__future__.annotations.compiler_flag),module.__dict__)
    finally:
        if previous is None:sys.modules.pop(module.__name__,None)
        else:sys.modules[module.__name__]=previous
    return module.VerifiedProgram

def snapshot(v,depth=0):
    if v is NotImplemented:return {'special':'NotImplemented'}
    if v is None or type(v) in (bool,int,str):return v
    if isinstance(v,bytes):return {'bytes':bytes(v).hex(),'class':type(v).__name__}
    if type(v) is float:return {'float':v.hex()}
    if type(v) in (list,tuple):return {'kind':type(v).__name__,'items':[snapshot(x,depth+1) for x in v]} if depth<4 else '<nested>'
    if type(v) is dict:return {'dict':[[snapshot(k,depth+1),snapshot(x,depth+1)] for k,x in v.items()]}
    return {'class':type(v).__name__,'role':getattr(v,'role',None)}

def qualify(source,extension,output):
    original=reference(source)
    spec=importlib.util.spec_from_file_location('_hia_verified_record_mechanical',extension)
    native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
    output.mkdir(mode=0o700,exist_ok=False)
    rows=[];start=time.monotonic_ns()
    report=dict(schema='hepta.verified-record-object-qualification.v1',passed=False,python=sys.version,
        python_binary=pin(Path(sys.executable).resolve()),source=pin(source),extension=pin(extension),cases=rows,
        public_import_replacement=False,program_verification_authority=False,program_reports_qualified=False,
        pickle_and_state_protocol_qualified=False,complete_reflection_qualified=False,
        traceback_equivalence_qualified=False,full_GC_schedule_equivalence_qualified=False)
    def save():(output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,ensure_ascii=True)+'\n')
    save()
    old_codes=set()
    for item in vars(original).values():
        if isinstance(item,property):item=item.fget
        if isinstance(item,types.FunctionType):
            old_codes.add(item.__code__)
            wrapped=getattr(item,'__wrapped__',None)
            if wrapped:old_codes.add(wrapped.__code__)
    body_calls=[]
    def profile(frame,event,arg):
        if event=='call' and frame.f_code in old_codes:body_calls.append((frame.f_code.co_name,frame.f_code.co_filename))

    values=[None,True,False,0,-1,1<<200,-(1<<200),0.0,-0.0,float('nan'),float('inf'),
            '', 'abc', '\ud800','汉字𝄞',b'',b'{}',b'\xff\x00',[],[1,'x'],{}, {'x':1},(),(1,'x')]
    def observe(kind,lane):
        V=original if lane=='original' else native.VerifiedProgram
        events=[];marker=RuntimeError('original-marker');other_marker=KeyboardInterrupt('original-baseexception')
        class Result:
            role='comparison-result'
            def __bool__(self):
                events.append('truth-result')
                if kind=='eq-truth-error':raise marker
                return kind!='eq-false-result'
            def __del__(self):events.append('drop-result')
        class Text(str):
            def __new__(cls,value,role):x=str.__new__(cls,value);x.role=role;return x
            def __format__(self,spec):events.append(('format',self.role,spec));return str(self)
            def __del__(self):events.append(('drop-text',self.role))
        class Value:
            def __init__(self,role):self.role=role
            def __eq__(self,other):
                events.append(('eq',self.role,getattr(other,'role',type(other).__name__)))
                if kind=='eq-error':raise marker
                if kind=='eq-baseexception':raise other_marker
                if kind=='eq-notimplemented':return NotImplemented
                return Result()
            def __hash__(self):
                events.append(('hash',self.role))
                if kind=='hash-error':raise marker
                if kind=='hash-baseexception':raise other_marker
                if kind=='hash-invalid':return 'bad'
                if kind=='hash-mutates-second' and self.role=='left':object.__setattr__(obj,'structured_bytes',Value('replacement'))
                return (1<<150)+7
            def __repr__(self):
                events.append(('repr',self.role))
                if kind=='repr-error':raise marker
                if kind=='repr-baseexception':raise other_marker
                if kind=='repr-invalid':return 7
                if kind=='repr-reentrant' and self.role=='left':return repr(obj)
                if kind=='repr-mutates-second' and self.role=='left':object.__setattr__(obj,'structured_bytes',Value('replacement'))
                return Text(self.role.upper(),self.role)
            def __del__(self):events.append(('drop-value',self.role))
        class Observed(V):
            def __getattribute__(self,name):
                events.append(('get',name))
                if kind=='attribute-error' and name=='canonical_bytes':raise marker
                if kind=='class-error' and name=='__class__':raise marker
                if kind=='class-proxy' and name=='__class__':return V
                return object.__getattribute__(self,name)
        Observed.__name__=Observed.__qualname__='Observed'
        class Reflected:
            def __eq__(self,other):events.append('reflected-eq');return 'reflected'
        cleanup=[]
        try:
            if kind.startswith('fields-'):
                _,i,j=kind.split('-');a=values[int(i)];b=values[int(j)];obj=V(a,b)
                result=(obj.canonical_bytes is a,obj.structured_bytes is b)
            elif kind.startswith('eq-basic-'):
                _,_,i,j=kind.split('-');a=values[int(i)];b=values[int(j)]
                left=V(a);right=V(b);result=(left==right,V.__eq__(left,right),left==left)
            elif kind.startswith('hash-basic-'):
                a=values[int(kind.split('-')[-1])];result=hash(V(a))
            elif kind.startswith('repr-basic-'):
                a=values[int(kind.split('-')[-1])];result=repr(V(a))
            elif kind in ('metadata','slots'):
                obj=V(b'{}');fields=dataclasses.fields(V)
                result=dict(name=V.__name__,qualname=V.__qualname__,module=V.__module__,slots=V.__slots__,match_args=V.__match_args__,
                    basicsize=V.__basicsize__,dictoffset=V.__dictoffset__,weakrefoffset=V.__weakrefoffset__,
                    fields=[(f.name,str(f.type),f.default is dataclasses.MISSING,f.default is None,f.init,f.repr,f.hash,f.compare,f.kw_only) for f in fields],
                    tracked=gc.is_tracked(obj),hasdict=hasattr(obj,'__dict__'))
            elif kind=='subclass-identity':
                A=type('Same',(V,),{});B=type('Same',(V,),{})
                result=(V(b'x')==A(b'x'),A(b'x')==A(b'x'),A(b'x')==B(b'x'),isinstance(A(b'x'),V))
            elif kind=='mutable-alias':
                a=[];obj=V(a,a);a.append(9);result=(obj.canonical_bytes is a,obj.structured_bytes is a,list(obj.canonical_bytes))
            elif kind=='record-cycle':
                class Cycle(V):pass
                a=[];obj=Cycle(a);a.append(obj);ref=weakref.ref(obj);del obj,a;gc.collect();result=ref() is None
            elif kind=='field-finalization-order':
                obj=V(Value('left'),Value('right'));del obj;result=list(events)
            elif kind=='subclass-class-lifetime':
                C=type('Retained',(V,),{});r=weakref.ref(C);obj=C(1);del C;gc.collect();alive=r() is not None;del obj;gc.collect();result=(alive,r() is None)
            elif kind=='weakref-base':result=weakref.ref(V(1))
            elif kind in ('eq-self-no-load','eq-cross-class','eq-reflection','eq-subclass-get'):
                obj=Observed(Value('left'),Value('right'))
                if kind=='eq-self-no-load':result=V.__eq__(obj,obj)
                elif kind=='eq-cross-class':result=V.__eq__(obj,V(1))
                elif kind=='eq-reflection':result=obj==Reflected()
                else:result=V.__eq__(obj,Observed(Value('other-left'),Value('other-right')))
            elif kind.startswith('eq-'):
                a=Value('left');b=Value('right');obj=V(a,b)
                result=V.__eq__(obj,V(Value('other-left'),Value('other-right')))
                if isinstance(result,Result):result=('result-object',result.role)
            elif kind.startswith('hash-'):
                obj=Observed(Value('left'),Value('right'));result=V.__hash__(obj)
            elif kind.startswith('repr-'):
                obj=Observed(Value('left'),Value('right'));result=V.__repr__(obj)
            elif kind in ('attribute-error','class-error','class-proxy'):
                obj=Observed(1,2);result=V.__eq__(obj,Observed(1,2))
            elif kind in ('set-field','set-other','delete-field','delete-other'):
                obj=V(1,2);name='canonical_bytes' if kind.endswith('field') else 'extra'
                if kind.startswith('set'):result=setattr(obj,name,3)
                else:result=delattr(obj,name)
            elif kind in ('subclass-set-field','subclass-set-other','subclass-delete-field','subclass-delete-other'):
                obj=Observed(1,2);name='canonical_bytes' if kind.endswith('field') else 'extra'
                if '-set-' in kind:result=setattr(obj,name,3)
                else:result=delattr(obj,name)
            elif kind=='object-set-bypasses-frozen':
                obj=V(1,2);object.__setattr__(obj,'canonical_bytes',3);result=(obj.canonical_bytes,obj.structured_bytes)
            elif kind=='reinitialize-partial':
                class Setter(V):
                    @property
                    def structured_bytes(self):return 17
                    @structured_bytes.setter
                    def structured_bytes(self,value):events.append(('set-second',snapshot(value)));raise marker
                obj=object.__new__(Setter)
                try:V.__init__(obj,11,12)
                except RuntimeError as error:result=(error is marker,object.__getattribute__(obj,'canonical_bytes'),obj.structured_bytes)
            elif kind.startswith('bind-'):
                case=int(kind.split('-')[-1]);calls=[
                    lambda:V(),lambda:V(1,2,3),lambda:V(1,canonical_bytes=2),lambda:V(1,wrong=3),
                    lambda:V(canonical_bytes=1),lambda:V(structured_bytes=2),lambda:V(1,self=3),
                    lambda:V.__init__(),lambda:V.__init__(object.__new__(V)),
                    lambda:V.__eq__(),lambda:V.__eq__(1),lambda:V.__hash__(1,2),
                    lambda:V.__setattr__(),lambda:V.__delattr__(1,2,3),lambda:V.__repr__(self=V(1)),
                    lambda:V(1,2,3,wrong=3),lambda:V.__init__(object.__new__(V),1,structured_bytes=2),
                    lambda:V.__eq__(other=V(1),self=V(1))]
                result=calls[case]()
                if isinstance(result,V):result=(result.canonical_bytes,result.structured_bytes)
            elif kind.startswith('decode-'):
                case=int(kind.split('-')[-1])
                class Decoder:
                    def decode(self,*args):events.append(('decode',args));return 'provider-result'
                choices=[b'',b'{}','汉字'.encode(),b'\xff',1,None,bytearray(b'x'),Decoder()]
                obj=V(choices[case]);result=obj.canonical_json
            else:raise AssertionError(kind)
            result={'value':snapshot(result)}
        except BaseException as error:
            result={'error':type(error).__name__,'args':snapshot(error.args),'marker':error is marker,'base_marker':error is other_marker}
        captured=list(events)
        return {'result':result,'events':captured}

    cases=['metadata','slots','subclass-identity','mutable-alias','record-cycle','field-finalization-order','subclass-class-lifetime','weakref-base',
        'eq-self-no-load','eq-cross-class','eq-reflection','eq-subclass-get','eq-value-result','eq-false-result','eq-truth-error',
        'eq-error','eq-baseexception','eq-notimplemented','hash-value','hash-error','hash-baseexception','hash-invalid','hash-mutates-second',
        'repr-value','repr-error','repr-baseexception','repr-invalid','repr-reentrant','repr-mutates-second',
        'attribute-error','class-error','class-proxy','set-field','set-other','delete-field','delete-other',
        'subclass-set-field','subclass-set-other','subclass-delete-field','subclass-delete-other','object-set-bypasses-frozen','reinitialize-partial']
    cases += [f'fields-{i}-{j}' for i in range(len(values)) for j in range(len(values))]
    cases += [f'eq-basic-{i}-{j}' for i in range(len(values)) for j in range(len(values))]
    cases += [f'{kind}-basic-{i}' for kind in ('hash','repr') for i in range(len(values))]
    cases += [f'bind-{i}' for i in range(18)]+[f'decode-{i}' for i in range(8)]
    try:
        for case in cases:
            expected=observe(case,'original');before=len(body_calls)
            old=sys.getprofile();sys.setprofile(profile)
            try:actual=observe(case,'native')
            finally:sys.setprofile(old)
            row=dict(case=case,passed=expected==actual,expected=expected,actual=actual)
            rows.append(row)
            if len(body_calls)!=before:raise AssertionError(('old body executed',body_calls[before:]))
            if expected!=actual:save();raise AssertionError(row)
        report.update(passed=True,pairs=len(rows),old_dataclass_body_calls=body_calls,
            record_protocols=['init','equality','hash','repr','frozen-setattr','frozen-delattr','canonical-json'],
            field_alias_and_gc_cycle_qualified=True,total_wall_ns=time.monotonic_ns()-start)
        save();print(json.dumps(dict(passed=True,pairs=len(rows),old_body_calls=0)),flush=True)
    except BaseException as error:
        report.update(error=repr(error),traceback=traceback.format_exc());save();raise

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('source','extension','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();qualify(a.source,a.extension,a.output)
