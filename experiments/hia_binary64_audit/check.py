"""Compare pinned HIA and main outputs, two x86 scalar profiles and two GEMM libraries."""
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exact

MAIN='632c7a928a762b2de842fed56f4d658ad07ff675'
U=c.c_uint64
B=c.c_uint32
P=c.c_void_p
OBJECT='bc35433be291ba8120807b6f71c2a7425cd90388898541da57ad2888c8e36cdb'
SHARED='ecc17a5a278ea7808fa752102b541143c9163a59000276646e2adb786761a282'


def need(value,reason):
    if not value:
        raise ValueError(reason)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def produce(d):
    from hepta import hia_binary64_gemm as g,hia_binary64_sse2 as s
    from hepta.hia_program_native import emit_program_machine,compile_program_machine,HIAProgramNativeRejected
    files={}
    results={}
    refused=[]
    for module,base in [(s,'scalar'),(g,'gemm')]:
        p=module.reference_program()
        opts=getattr(module,'BUFFER_EXPORTS',())
        for selection in [module.SELECTION,None]:
            key=base+('_sse2' if selection else '_base')
            a=emit_program_machine(p,binary64_sse2=selection,foreign_buffer_exports=opts)
            lib=d/(key+'.so')
            rc=compile_program_machine(a,program=p,output=lib,kind='shared',linker='ld',binary64_sse2=selection)
            if selection:
                check=s.verify_binary64_library if module is s else g.verify_gemm_library
                check(p,library=lib,receipt=rc,binary64_sse2=selection)
            if key=='scalar_sse2':
                need(a.sha256==OBJECT and digest(lib)==SHARED,'independent scalar artifact')
            files[key]=lib
            results[key]=dict(core=p.sha256,profile=selection,object=a.sha256,image=digest(lib),
                              text_bytes=len(a.text_bytes),bytes=lib.stat().st_size)
        for label,extra in [('unknown',dict(binary64_sse2='other')),
            ('incorrect',dict(binary64_sse2=g.SELECTION if module is s else s.SELECTION)),
            ('mixed',dict(binary64_sse2=module.SELECTION,scan_simd='sse2'))]:
            try:
                emit_program_machine(p,foreign_buffer_exports=opts,**extra)
            except HIAProgramNativeRejected:
                refused.append(base+'_'+label)
            else:
                raise ValueError('expected refusal')
    return files,results,refused


def native(root,x,a,q,d):
    from hepta.hia_agent_assembly import assemble_program
    reference=root/'hepta/hia_binary64_r50_reference.hepta'
    out=d/'self'
    subprocess.run(['sh',HERE/'rebuild.sh',x,a,q,reference,out],check=True,capture_output=True,timeout=90)
    need(digest(out/'scalar.so')==SHARED and digest(out/'scalar.o')==OBJECT,'pinned')
    counters={}
    for stem,input_path in [('scalar',reference),('shared',out/'scalar.o')]:
        raw=input_path.read_bytes()
        source=out/(stem+'.hepta')
        core=assemble_program(source.read_bytes())
        trials=[b'',raw[:-1],raw+b'\n',b'x'*len(raw)]
        positions=sorted({0,len(raw)-1,*range(0,len(raw),len(raw)//31)})
        for i in positions:
            trials.append(raw[:i]+bytes([raw[i]^1])+raw[i+1:])
        for cmd in [[out/(stem+'-x')],[q,out/(stem+'-a')]]:
            for bad in trials:
                p=subprocess.run(cmd,input=bad,capture_output=True,cwd=d,env={'PATH':''},timeout=10)
                need(p.returncode==2 and not p.stdout and not p.stderr,'noncanonical')
        counters[stem]=dict(rejected_per_host=len(trials),core=core.sha256,source=digest(source),
                 input=digest(input_path),host_x86=digest(out/(stem+'-x')),host_arm=digest(out/(stem+'-a')))
    return out/'scalar.so',counters


def scalar_checks(libs,d):
    helper=d/'observe.so'
    subprocess.run(['cc','-O2','-fPIC','-shared',HERE/'environment.c','-o',helper],check=True,timeout=20)
    observe=c.CDLL(str(helper)).observe
    observe.argtypes=[P,U,U,B,c.POINTER(U)]
    observe.restype=B
    for l in libs:
        for f in [l.add64,l.mul64]:
            f.argtypes=[U,U]
            f.restype=U
    seen=sha256()
    count=0
    for a,b in exact.pairs():
        for multiply in [False,True]:
            answer=exact.exact(a,b,multiply)
            for lib in libs:
                value=(lib.mul64 if multiply else lib.add64)(a,b)
                need(value==answer,'integer oracle')
                count+=1
            seen.update(pack('<3Q',a,b,answer))
    # Rounding modes, sticky flags, and gradual versus flushed underflow.
    env=0
    vals=[0,exact.SIGN,1,exact.HIDDEN-1,1<<52,exact.INF,exact.INF+1,exact.INF-1,exact.NAN,
          1023<<52,970<<52,1022<<52,1024<<52]
    for mode in [0x1f80+(r<<13)+sticky+ftz for r in range(4) for sticky in (0,63) for ftz in (0,32768)]:
        for a in vals:
            for b in vals:
                for mul in [False,True]:
                    answer=exact.exact(a,b,mul)
                    for lib in libs:
                        out=U(0)
                        seen_state=observe(lib.mul64 if mul else lib.add64,a,b,mode,c.byref(out))
                        need(seen_state==mode and out.value==answer,'MXCSR or rounding')
                        env+=1
    return dict(pairs=count//(len(libs)*2),calls=count,oracle=seen.hexdigest(),
                mxcsr_calls=env,incoming_modes=16,libraries=len(libs),probe=digest(HERE/'environment.c'))


def gemm_checks(libs):
    total=0
    refused=0
    digests={}
    for n in [1,2,3,17,128,511,512]:
        a,b,expected=exact.matrix(n)
        digests[n]=sha256(pack('<'+'Q'*len(expected),*expected)).hexdigest()
        for lib in libs:
            f=lib.r17_gemm2x128
            f.argtypes=[P,U]*3+[U]
            f.restype=U
            left=(U*len(a))(*a)
            right=(U*len(b))(*b)
            out=(U*(2*n))()
            status=f(left,c.sizeof(left),right,c.sizeof(right),out,c.sizeof(out),n)
            need(status==0 and list(out)==expected and list(left)==a and list(right)==b,'dot product')
            total+=len(out)
            marker=bytes([0xad])*c.sizeof(out)
            c.memset(out,0xad,c.sizeof(out))
            for dim,trim in [(0,0),(513,0),(n,1)]:
                status=f(left,c.sizeof(left)-trim,right,c.sizeof(right),out,c.sizeof(out),dim)
                need(status==1 and bytes(out)==marker,'shape')
                refused+=1
            for buf in [left,right]:
                for bad in (1,exact.INF,exact.NAN,(1023<<52)+1):
                    keep=buf[-1]
                    buf[-1]=bad
                    status=f(left,c.sizeof(left),right,c.sizeof(right),out,c.sizeof(out),n)
                    need(status==2 and bytes(out)==marker,'domain')
                    buf[-1]=keep
                    refused+=1
    return dict(outputs=total,per_library_calls=len(digests),answers=digests,rejected_without_writes=refused)


def conditions():
    # Elementary obligations only. The CPU instruction and loader semantics are assumed.
    x=z.BitVec('raw_result',64)
    mag=x&0x7fffffffffffffff
    is_nan=z.And(z.Extract(62,52,x)==2047,z.Extract(51,0,x)!=0)
    count=z.Int('columns')
    row,col,k=z.Ints('row col k')
    dims=z.And(count>=1,count<=512,row>=0,row<2,col>=0,col<count,k>=0,k<128)
    exp=z.Int('binary64_exponent')
    obligations=[
        ('NaN classification',z.UGT(mag,exact.INF)!=is_nan),
        ('bounded row',z.And(dims,(row*128+k)*8+8>2048)),
        ('bounded column',z.And(dims,(col*128+k)*8+8>1024*count)),
        ('bounded result',z.And(dims,(row*count+col)*8+8>16*count)),
        ('subnormal shift',z.And(exp>=874,exp<897,z.Or(926-exp<30,926-exp>52)))]
    for name,query in obligations:
        s=z.Solver()
        s.add(query)
        need(s.check()==z.unsat,name)
    s=z.Solver()
    s.add(z.UGE(mag,exact.INF)!=is_nan)
    need(s.check()==z.sat,'comparison control')
    return [name for name,_ in obligations]


def test(root,x,a,q):
    def git(*args):
        return subprocess.check_output(['git','-C',root,*args]).strip()
    need(git('rev-parse','HEAD').decode()==MAIN and not git('status','--porcelain'),'clean exact reference')
    sys.path.insert(0,str(root))
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        files,products,refusals=produce(d)
        direct,counters=native(root,x,a,q,d)
        handles={k:c.CDLL(str(p)) for k,p in files.items()}
        # Load the direct HIA result in place of the byte-identical scalar specialization.
        handles['scalar_sse2']=c.CDLL(str(direct))
        scalars=scalar_checks(list(handles.values()),d)
        matrices=gemm_checks([handles['gemm_base'],handles['gemm_sse2']])
    need(not git('status','--porcelain'),'reference changed')
    return dict(schema='hia.experimental.sse2-checked.v1',reference=MAIN,checker=digest(Path(__file__)),
                sources={n:digest(HERE/n) for n in ('scalar.hia.inc','shared.hia.inc','rebuild.sh','exact.py')},
                direct=counters,libraries=products,scalar=scalars,gemm=matrices,profile_refusals=refusals,
                z3=z.get_version_string(),bounds_unsat=conditions(),control_sat=1,
                gemm_native_selfhost=False,whole_translation_proved=False,production_changed=False)


if __name__=='__main__':
    print(json.dumps(test(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
