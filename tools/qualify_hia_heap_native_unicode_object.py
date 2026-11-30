"""Actual private canonical Unicode-object role against complete old errors."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes as C,importlib.util,json,os,random,struct,sys,time
from tools.qualify_hia_heap_native_index import Native
from tools.qualify_hia_background_optimizer_freeze import owned_arena,objects

BAD=4294967293
SHORT=4294967294


def word(raw,at):return struct.unpack_from('<Q',raw,at)[0]


def original(value,limit):
    old=sys.get_int_max_str_digits();sys.set_int_max_str_digits(limit)
    try:
        try:
            text=json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
            text.encode('utf-8')
        except BaseException as error:return error
        return None
    finally:sys.set_int_max_str_digits(old)


def frame(raw,arena,root,limit,action=0):
    return struct.pack('<8s15Q',b'HIAHUE01',action,root,len(raw),len(arena),limit,*([0]*10))+raw+arena


def controls(native,observed):
    rows=[];calls=[]
    observed.update(cases=rows,native_calls=calls)
    def invoke(source,wn,on):
        src=C.create_string_buffer(source);out=C.create_string_buffer(on+32);work=C.create_string_buffer(wn+32)
        C.memset(out,0xdb,len(out));C.memset(work,0xa5,len(work))
        started=time.monotonic_ns()
        rc=int(native.entry(src,len(source),C.addressof(out)+16,on,C.addressof(work)+16,wn))
        elapsed=time.monotonic_ns()-started
        assert src.raw==source+b'\0'
        assert out.raw[:16]+out.raw[-16:]==b'\xdb'*32
        assert work.raw[:16]+work.raw[-16:]==b'\xa5'*32
        actual=out.raw[16:16+on]
        calls.append(dict(input_bytes=len(source),input_sha256=sha256(source).hexdigest(),workspace_bytes=wn,
                          output_bytes=on,returncode=rc,output_sha256=sha256(actual).hexdigest(),elapsed_ns=elapsed))
        return rc,actual
    def case(name,value,limit=4300,whole=None,root=0):
        expected=original(value,limit)
        raw,arena=owned_arena(value if whole is None else whole)
        source=frame(raw,arena,root,limit);wn=max(131072,len(arena)+16384)
        rc,head=invoke(source,wn,128)
        if not isinstance(expected,UnicodeEncodeError):
            assert rc==BAD and head==b'\xdb'*128,(name,rc,type(expected))
            rows.append(dict(name=name,passed=True,private_only_rejects_other_outcome=type(expected).__name__));return
        wanted=expected.object.encode('utf-8','surrogatepass')
        assert rc==0 and head[:8]==b'HIAHUER1'and word(head,8)==0 and word(head,16)==5
        assert word(head,24)==len(wanted)and word(head,32)==0 and word(head,40)==len(expected.object)
        assert(word(head,48),word(head,56),word(head,64))==(expected.start,expected.end,ord(expected.object[expected.start]))
        emitted=bytearray(source);struct.pack_into('<Q',emitted,8,1)
        rc,out=invoke(bytes(emitted),wn,128+len(wanted))
        assert rc==0 and out[:128]==head and out[128:]==wanted,(name,rc)
        actual=UnicodeEncodeError('utf-8',out[128:].decode('utf-8','surrogatepass'),word(head,48),word(head,56),'surrogates not allowed')
        assert actual.args==expected.args and str(actual)==str(expected)
        rc,short=invoke(bytes(emitted),wn,127+len(wanted))
        assert rc==SHORT and short==b'\xdb'*len(short),(name,'atomic short',rc)
        rows.append(dict(name=name,passed=True,original_error_args_sha256=sha256(repr(expected.args).encode('utf-8','surrogatepass')).hexdigest(),
                         complete_object_bytes=len(wanted),complete_object_sha256=sha256(wanted).hexdigest(),span=[actual.start,actual.end],subtree=root,limit=limit))
    samples=['\ud800','\udfff','x\ud800y','界\ud800','😀\ud800\udfff','\ud800\udfffX\udc00',
        {'z':'safe','a':'\ud800'},{'\ud800':'x','z':'last'},{'key':[None,{'😀\udfff':['\ud800','tail']}]},
        {'b':'\udfff','a':'\ud800'},['\0\b\t\n\f\r\\"','a\ud800b'],{'a':'x'*100001+'\ud800','b':['界😀']*257}]
    for number,value in enumerate(samples):case('complete-canonical-object-'+str(number),value)
    rng=random.Random(0x20261130)
    for number in range(80):
        prefix=rng.choice(['x','é','中','😀','\x01','"','\\'])*rng.randrange(30)
        bad=''.join(chr(rng.randrange(0xd800,0xe000))for _ in range(rng.randrange(1,8)))
        value={rng.choice(['z','a','中','😀'])+prefix:prefix+bad+rng.choice(['','x','\ud800'])}
        case('complete-random-key-value-'+str(number),value)
    whole={'z':{'safe':'ok'},'a':['nested\ud800',{'\udfff':'value'}]}
    for root,value in enumerate(objects(whole)):
        case('complete-owned-subtree-'+str(root),value,whole=whole,root=root)
    for limit in(0,640,4300,5000):
        for value in({'a':'\ud800','z':10**4301},{'a':10**4301,'z':'\ud800'},
                      {'a':'\ud800','z':float('nan')},{'\ud800':float('inf')},'regular',42,None):
            case('conversion-precedence-'+str(limit)+'-'+str(len(rows)),value,limit)
    case('complete-object-over-original-eight-mib','x'*8388609+'\ud800')
    raw,arena=owned_arena({'a':'\ud800'});source=frame(raw,arena,0,4300);wn=max(131072,len(arena)+16384)
    guards=[('cut-'+str(n),source[:n],wn,128,BAD)for n in(0,1,63,127,len(source)-1)]
    for at,value in[(0,0),(8,2),(16,99),(24,len(raw)+1),(32,len(arena)-1),(40,1),(40,639),(40,2147483648)]+[(i,1)for i in range(48,128,8)]:
        changed=bytearray(source);struct.pack_into('<Q',changed,at,value);guards.append(('header-'+str(at)+'-'+str(value),bytes(changed),wn,128,BAD))
    guards += [('old-public-magic',b'HIABJF01'+source[8:],wn,128,BAD),('extra-byte',source+b'x',wn,128,BAD),
               ('workspace-short',source,131071,128,BAD),('output-short',source,wn,127,SHORT)]
    for name,raw,work_n,out_n,expected in guards:
        rc,out=invoke(raw,work_n,out_n);assert rc==expected and out==b'\xdb'*out_n,(name,rc)
        rows.append(dict(name=name,passed=True))
    return dict(cases=rows,native_calls=calls)


def value_controls(raw_native,entry,front,values,observed):
    from tools.qualify_hia_heap_native_export import make
    from tools.qualify_hia_heap_native_fresh import request
    rows=[];calls=[];observed.update(cases=rows,native_calls=calls)
    binding=front.front.raw[:64]+front.front.raw[16384:16640]
    original_freezer=C.CFUNCTYPE(C.c_uint32,*([C.c_void_p,C.c_uint64]*3))(word(front.yc,128))
    def context(private=True,replacement=None):
        ctx=C.create_string_buffer(2048)
        ctx[:8]=b'HIAHUC01'if private else b'HIABFZC2'
        physical=front.front.raw
        for at,value in{8:word(physical,16392),16:word(physical,16400),24:256,32:word(physical,16480),
                       40:word(physical,16488),48:C.cast(raw_native.entry,C.c_void_p).value if private else word(physical,16496),
                       56:word(physical,16424),64:word(physical,16432),72:256,80:word(physical,16472),88:word(physical,8)}.items():
            struct.pack_into('<Q',ctx,at,value)
        if replacement is not None:struct.pack_into('<Q',ctx,48,C.cast(replacement,C.c_void_p).value)
        return ctx
    def call(cap,ctx,private=True):
        raw=request(b'HIAHUQ01'if private else b'HIABFZQ2',0,cap)
        source=C.create_string_buffer(raw);out=C.create_string_buffer(262144+32);C.memset(out,0xa5,len(out))
        fixed=ctx.raw[:88];fds=len(os.listdir('/proc/self/fd'));started=time.monotonic_ns()
        rc=int((entry if private else original_freezer)(source,128,C.addressof(out)+16,262144,ctx,len(ctx)))
        actual=out.raw[16:-16]
        calls.append(dict(private=private,source=raw.hex(),returncode=rc,reply=actual[:128].hex(),elapsed_ns=time.monotonic_ns()-started))
        assert source.raw==raw+b'\0'and out.raw[:16]+out.raw[-16:]==b'\xa5'*32
        assert ctx.raw[:88]==fixed and binding==front.front.raw[:64]+front.front.raw[16384:16640]
        assert len(os.listdir('/proc/self/fd'))==fds
        assert rc==0 and actual[:8]==(b'HIAHUR01'if private else b'HIABFZR2')
        assert word(actual,56)==0 and word(actual,104)==0 and word(actual,112)==0
        assert word(ctx,96)==0 and word(ctx,104)==0 and word(ctx,112)==0
        if private:assert all(word(actual,at)==0 for at in(184,192,208,232,248))
        return actual
    def consume_payload(out):
        cap=struct.unpack_from('<3Q',out,16);assert cap[0]!=0;front.payloads.add(cap)
        read=C.create_string_buffer(512);assert front.call(2,request(b'HIABPY01',6,cap),read)==0
        assert read.raw[:8]==b'HIABPYR1'and word(read,8)==0 and word(read,40)==word(out,40)and word(read,64)!=0
        actual=C.string_at(word(read,64),word(read,40))
        dropped=C.create_string_buffer(512);assert front.call(2,request(b'HIABPY01',3,cap),dropped)==0
        assert word(dropped,8)==0 and cap not in front.payloads
        return actual
    samples=['\ud800','\udfff','😀\ud800\udfffX\udc00',{'a':['x\ud800y',{'😀\udfff':'\ud800'}],'z':'end'},
        {'\ud800':'key','a':['safe','\udfff']},{'x':'a'*100001+'\ud800','z':'tail'},
        {'a':'\ud800','z':10**4301},{'a':'\ud800','z':float('inf')},'plain']
    for number,value in enumerate(samples):
        expected=original(value,word(front.front,16472));cap=make(values,value)
        old=call(cap,context(False),False);actual=call(cap,context())
        if isinstance(expected,UnicodeEncodeError):
            assert word(old,8)==1 and word(old,64)==5
            old_error=json.loads(old[128:128+word(old,48)])
            assert old_error==dict(type=type(expected).__name__,message=str(expected))
            assert word(actual,8)==0 and word(actual,64)==5
            canonical=consume_payload(actual)
            assert canonical==expected.object.encode('utf-8','surrogatepass')
            assert(word(actual,72),word(actual,80),word(actual,88),word(actual,96))==(len(expected.object),expected.start,expected.end,ord(expected.object[expected.start]))
            rebuilt=UnicodeEncodeError('utf-8',canonical.decode('utf-8','surrogatepass'),word(actual,80),word(actual,88),'surrogates not allowed')
            assert rebuilt.args==expected.args
            fact=dict(complete_object_bytes=len(canonical),complete_object_sha256=sha256(canonical).hexdigest(),args_sha256=sha256(repr(rebuilt.args).encode('utf-8','surrogatepass')).hexdigest())
        else:
            assert word(actual,8)==7 and word(actual,64)==BAD and word(actual,16)==0
            if expected is None:
                assert word(old,8)==0
                assert consume_payload(old)==json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
            else:assert word(old,8)==1
            fact=dict(other_outcome_refused=type(expected).__name__)
        rows.append(dict(name='actual-owned-value-complete-object-'+str(number),passed=True,**fact))
    CALL=C.CFUNCTYPE(C.c_uint32,*([C.c_void_p,C.c_uint64]*3))
    cap=make(values,{'key\ud800':['😀','before\udfffafter']})
    for offset in(40,48,56,64):
        calls_before=len(calls);changed=[]
        @CALL
        def corrupt(source,n,out,on,workspace,wn):
            code=int(raw_native.entry(source,n,out,on,workspace,wn))
            request_bytes=C.string_at(source,n)
            if code==0 and word(request_bytes,8)==1:
                raw=C.string_at(out,128);assert raw[:8]==b'HIAHUER1'and word(raw,8)==0
                C.memmove(out+offset,struct.pack('<Q',word(raw,offset)^1),8);changed.append(offset)
            return code
        result=call(cap,context(replacement=corrupt))
        assert changed==[offset]and word(result,8)==9 and word(result,64)==206 and word(result,16)==0
        assert len(calls)==calls_before+1 and not front.payloads
        rows.append(dict(name='actual-second-serialization-drift-'+str(offset),passed=True))
    return dict(cases=rows,native_calls=calls)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in('raw-image','value-library','generation-root','generation-helper','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();a.output.mkdir(mode=0o700);sys.dont_write_bytecode=True
    old=sys.get_int_max_str_digits();sys.set_int_max_str_digits(0)
    def pin(path):
        st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
        raw=path.read_bytes();return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),mode=st.st_mode&0o7777)
    paths=[a.raw_image,a.value_library,a.generation_helper,*sorted(x for x in a.generation_root.parent.rglob('*')if x.is_file())]
    before={str(path):pin(path)for path in paths};native=Native(a.raw_image.read_bytes())
    assert before[str(a.generation_helper)]['sha256']=='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d'
    lib=C.CDLL(str(a.value_library));entry=lib.hia_background_value_freeze
    entry.argtypes=[C.c_void_p,C.c_uint64]*3;entry.restype=C.c_uint32
    report=dict(schema='hia.heap-native-unicode-object.component.v1',passed=False,whole_heap_qualified=False,
                value_capture_qualified=False,native_exception_qualified=False,before=before,raw={},value={})
    started=time.monotonic()
    front=None;values=None
    try:
        report['raw'].update(controls(native,report['raw']))
        spec=importlib.util.spec_from_file_location('unicode_actual_parent',a.generation_helper)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        from tools.qualify_hia_heap_native_objects import ActualValues
        from tools.qualify_hia_heap_native_fresh import Frontend
        parent=helper.ParentExtension(a.generation_root).initialize();values=ActualValues(parent=parent);front=Frontend(parent)
        report['value'].update(value_controls(native,entry,front,values,report['value']))
        report['binding_events']=parent.rows;report['front_calls']=front.rows;report['value_calls']=values.calls
        front.close();front=None;values.close();values=None
        assert len(report['raw']['cases'])==155 and len(report['value']['cases'])==13
        report.update(passed=True,value_capture_qualified=True,fully_retired=True)
    except BaseException as error:
        import traceback
        report.update(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        if front is not None:
            report['front_calls']=front.rows
            try:front.close()
            except BaseException as error:report['frontend_cleanup_error']=repr(error)
        if values is not None:
            report['value_calls']=values.calls
            try:values.close()
            except BaseException as error:report['value_cleanup_error']=repr(error)
        native.close();report.update(after={str(path):pin(path)for path in paths},elapsed_seconds=time.monotonic()-started)
        report['inputs_unchanged']=report['before']==report['after'];report['passed']=report['passed']and report['inputs_unchanged']
        (a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');sys.set_int_max_str_digits(old)
    print(json.dumps({k:report[k]for k in('passed','elapsed_seconds')},sort_keys=True),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
