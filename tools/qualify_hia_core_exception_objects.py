"""Compare the native constructor-body owner with the exact retained source.

Only the class definition is extracted, without rewriting its AST or method.
The original callable binding and Python traceback/GC schedule remain separate
admissions.  Each native call is profiled to reject execution of its Python body.
"""
from pathlib import Path
import argparse, ast, builtins, copy, dis, hashlib, importlib.util, json, sys, time, traceback

SOURCE_SHA = '9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d'

def pin(path):
    raw = Path(path).read_bytes()
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def basic_values():
    return ['', 'word', 'a\x00b', 'line\nnext', '\ud800', '汉字é𝄞',
            0, -1, 1<<200, None, True, False, 1.25, float('inf'), float('nan'),
            complex(2,-3), b'\x00x', bytearray(b'x'), [], {'x':1}, (), {1,2}, frozenset({3})]

def qualify(source, extension, output):
    source_pin = pin(source)
    if source_pin['sha256'] != SOURCE_SHA:
        raise AssertionError('original source pin mismatch')
    source_raw = source.read_bytes()
    tree = ast.parse(source_raw, filename=str(source))
    class_node = next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='HIAProgramRejected')
    spec = importlib.util.spec_from_file_location('_hia_core_exception_mechanical',extension)
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    output.mkdir(mode=0o700,exist_ok=False)
    rows=[]
    started=time.monotonic_ns()
    report={'schema':'hepta.core-exception-object-qualification.v1','passed':False,
            'scope':'constructor-body protocol only; callable binding, traceback frames and GC scheduling are not admitted',
            'original_source':source_pin,'extension':pin(extension),'python':sys.version,
            'python_binary':pin(Path(sys.executable).resolve()),'cases':rows,
            'python_api_replacement':False,'traceback_equivalence_qualified':False,'GC_schedule_equivalence_qualified':False}
    def save():
        (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True,ensure_ascii=True)+'\n')
    save()

    def run_case(name,lane,warm):
        namespace={'__name__':'hepta.hia_program','__builtins__':builtins.__dict__.copy()}
        original_class=ast.Module(body=[copy.deepcopy(class_node)],type_ignores=[])
        exec(compile(original_class,str(source),'exec'),namespace)
        Error=namespace['HIAProgramRejected']
        method=Error.__init__
        if warm:
            for _ in range(128):
                method(ValueError.__new__(Error),'warm','W')
        events=[]
        marker=RuntimeError('original-marker')
        marker2=KeyboardInterrupt('original-interrupt')
        marker3=AttributeError('original-attribute')
        body_calls=[]
        def invoke(obj,message,code):
            if lane=='reference':
                return method(obj,message,code)
            return native.initialize(method,obj,message,code)
        class Text(str):
            def __new__(cls,text,role):
                value=str.__new__(cls,text);value.role=role;return value
            def __del__(self):
                events.append('drop-'+self.role)
        class Formatted:
            def __init__(self,role):self.role=role
            def __format__(self,specification):
                events.append('format-'+self.role+':'+specification)
                if name==self.role+'-format-error':raise marker
                if name==self.role+'-format-baseexception':raise marker2
                if name==self.role+'-format-nonstr':return 42
                if name==self.role+'-format-bytes':return b'bad'
                if name=='format-mutates-code' and self.role=='message':obj.code='replaced'
                if name=='reentrant-format' and self.role=='message':
                    inner=ValueError.__new__(Error)
                    result=invoke(inner,'inside','INNER')
                    events.append(('inner',result is None,inner.args))
                return Text(self.role.upper(),self.role)
        message=Formatted('message');code=Formatted('code')
        obj=ValueError.__new__(Error)

        if name.startswith('basic-'):
            _,left,right=name.split('-');values=basic_values()
            code,message=values[int(left)],values[int(right)]
        elif name=='default-code':
            code=method.__defaults__[0]
            if native.DEFAULT_CODE!=code:raise AssertionError('default literal mismatch')
        elif name=='same-object':
            message=code
        elif name.startswith('super-'):
            class Result:
                def __del__(self):events.append('drop-call-result')
            class Callable:
                def __call__(self,value):
                    events.append('call-super:'+value)
                    if name=='super-call-error':raise marker
                    if name=='super-call-baseexception':raise marker2
                    return Result()
                def __del__(self):events.append('drop-super-callable')
            class Descriptor:
                def __get__(self,instance,owner):
                    events.append(('lookup-super-init',instance is obj,owner.__name__))
                    if name=='super-lookup-error':raise marker
                    if name=='super-noncallable':return 17
                    return Callable()
            class Other(ValueError):__init__=Descriptor()
            class Derived(Error,Other):pass
            obj=ValueError.__new__(Derived)
        elif name.startswith('global-'):
            class Callable:
                def __call__(self,value):events.append('custom-call:'+value)
                def __del__(self):events.append('drop-custom-callable')
            class SuperProxy:
                def __getattribute__(self,key):
                    events.append('super-getattr:'+key)
                    if key=='__init__':return Callable()
                    return object.__getattribute__(self,key)
                def __del__(self):events.append('drop-super-proxy')
            def factory():events.append('custom-super');return SuperProxy()
            if name=='global-none':namespace['super']=None
            elif name=='global-missing':namespace['__builtins__'].pop('super')
            elif name=='global-from-builtins':namespace['__builtins__']['super']=factory
            elif name=='global-changes-during-setattr':
                class Assign(Error):
                    def __setattr__(self,key,value):
                        events.append('setattr:'+key)
                        namespace['super']=factory
                        BaseException.__setattr__(self,key,value)
                obj=ValueError.__new__(Assign)
            else:namespace['super']=factory
        elif name.startswith('assign-') or name.startswith('cell-'):
            class Assign(Error):
                def __setattr__(self,key,value):
                    events.append('setattr:'+key)
                    if name=='assign-error':raise marker
                    if name=='assign-baseexception':raise marker2
                    if name=='cell-nontype':method.__closure__[0].cell_contents=42
                    if name=='cell-empty':del method.__closure__[0].cell_contents
                    if name=='assign-reentrant':
                        inner=ValueError.__new__(Error)
                        invoke(inner,'inside','INNER')
                        events.append(('inner',inner.args))
                    BaseException.__setattr__(self,key,value)
            obj=ValueError.__new__(Assign)
        elif name=='bad-self':
            class Dummy:pass
            obj=Dummy()
        elif name.startswith('proxy-'):
            class Proxy:
                @property
                def __class__(self):
                    events.append('get-proxy-class')
                    if name=='proxy-class-error':raise marker
                    if name=='proxy-class-attribute-error':raise marker3
                    return Error
            obj=Proxy()
        elif name=='property-code':
            class Assign(Error):
                @property
                def code(self):return self.stored
                @code.setter
                def code(self,value):
                    events.append('property-code')
                    self.stored=value
            obj=ValueError.__new__(Assign)

        def profile(frame,event,arg):
            if event=='call' and frame.f_code is method.__code__:
                body_calls.append(event)
        previous_profile=sys.getprofile()
        if lane=='native':sys.setprofile(profile)
        try:
            returned=invoke(obj,message,code)
        except BaseException as error:
            outcome={'error_type':type(error).__name__,'args':error.args,
                     'marker_identity':error is marker,'interrupt_identity':error is marker2,
                     'name':getattr(error,'name',None)}
        else:
            outcome={'returned_none':returned is None,'args':getattr(obj,'args',None)}
        finally:
            if lane=='native':sys.setprofile(previous_profile)
        if body_calls:raise AssertionError('native lane executed the original Python body')
        try:stored=obj.code
        except AttributeError:stored=None
        result={'outcome':outcome,'events':events.copy(),'code_is_original':stored is code,
                'code_replaced':stored=='replaced' if type(stored) is str else False,
                'suppressed_attribute_error_name':marker3.name,
                'suppressed_attribute_error_obj_is_self':marker3.obj is obj,
                'native_executed_original_body':bool(body_calls)}
        # Convert tuple/list shape exactly once for a common stable JSON artifact.
        return json.loads(json.dumps(result,ensure_ascii=True)),dis.Bytecode(method,adaptive=True).dis()

    special=['default-code','same-object','code-format-error','message-format-error',
             'code-format-baseexception','message-format-baseexception',
             'code-format-nonstr','message-format-nonstr','code-format-bytes','message-format-bytes',
             'format-mutates-code','reentrant-format','super-custom','super-lookup-error',
             'super-call-error','super-call-baseexception','super-noncallable','global-custom',
             'global-none','global-missing','global-from-builtins','global-changes-during-setattr',
             'assign-normal','assign-error','assign-baseexception','assign-reentrant',
             'cell-nontype','cell-empty','bad-self','proxy-normal','proxy-class-error',
             'proxy-class-attribute-error','property-code']
    cases=['basic-'+str(a)+'-'+str(b) for a in range(len(basic_values())) for b in range(len(basic_values()))]+special
    try:
        for warm in (False,True):
            for name in cases:
                reference,original_dis=run_case(name,'reference',warm)
                actual,_=run_case(name,'native',warm)
                row={'name':name,'original_warmed':warm,'reference':reference,'native':actual,'passed':reference==actual}
                rows.append(row)
                if not row['passed']:
                    row['original_disassembly']=original_dis
                    save()
                    raise AssertionError({'name':name,'warm':warm,'reference':reference,'native':actual})
        if pin(source)!=source_pin:raise AssertionError('original source changed')
        report.update(passed=True,original_source_unchanged=True,actual_pairs=len(rows),
                      native_original_body_calls=0,total_wall_ns=time.monotonic_ns()-started)
    except BaseException:
        report['error']=traceback.format_exc()
        raise
    finally:save()
    print(json.dumps({'passed':True,'actual_pairs':len(rows),'python_api_replacement':False}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--extension',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();qualify(args.source,args.extension,args.output)
