"""Actual guarded old/new emitter equivalence, finite explicit research only."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,mmap,os,resource,signal,struct,sys,time,re

LIMIT=1<<20
GUARD=b'\x9d'*32
ORIGINAL_SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
COMPILER="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CANDIDATE_SOURCE="aca99192705e103fb1f4c34b19f7f18a8e9950e697d5ebe7ed7a8f2a22c8e8f7"
def sha(x):return sha256(x).hexdigest()
def require(v,m):
    if not v:raise ValueError(m)
def write(p,x):
    with p.open("xb") as f:f.write(x)
def jwrite(p,x):
    write(p,(json.dumps(x,indent=2,sort_keys=True)+"\n").encode())

def native(image,source,out,work):
    """Fresh owned child per finite case; both writable buffers shared, no signal interception."""
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    require(all(len(x)<=LIMIT for x in (source,out,work)),"original three buffer capacities")
    buffers=[mmap.mmap(-1,64+len(x),flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE) for x in (source,out,work)]
    control=mmap.mmap(-1,32,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    try:
        for b,x in zip(buffers,(source,out,work)):b[:]=GUARD+x+GUARD
        control[:]=bytes(32)
        addresses=[ctypes.addressof(ctypes.c_char.from_buffer(b))+32 for b in buffers]
        pid=os.fork()
        if pid==0:
            try:
                resource.setrlimit(resource.RLIMIT_CORE,(0,0))
                libc=ctypes.CDLL(None,use_errno=True);libc.prctl.argtypes=[ctypes.c_int]+[ctypes.c_ulong]*4
                require(libc.prctl(4,0,0,0,0)==0 and libc.prctl(3,0,0,0,0)==0,"no core dumps")
                for which,bound in ((resource.RLIMIT_CPU,10),(resource.RLIMIT_AS,256<<20),
                    (resource.RLIMIT_STACK,8<<20),(resource.RLIMIT_FSIZE,16<<20),(resource.RLIMIT_NOFILE,32)):
                    resource.setrlimit(which,(bound,bound))
                owner=NativeHiaJsonImage(image,sha(image))
                require(ctypes.string_at(owner._image_address,len(image))==image,"exact pre RX")
                struct.pack_into("<Q",control,0,1)
                value=int(owner._entry(addresses[0],len(source),addresses[1],len(out),addresses[2],len(work)))
                require(ctypes.string_at(owner._image_address,len(image))==image,"exact post RX")
                struct.pack_into("<2Q",control,8,value,1)
                owner._mapping.close()
                os._exit(0)
            except BaseException as exc:
                os.write(2,(repr(exc)+"\n").encode()[:2048]);os._exit(120)
        deadline=time.monotonic()+20
        while True:
            reaped,status=os.waitpid(pid,os.WNOHANG)
            if reaped==pid:break
            if time.monotonic()>=deadline:
                os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise ValueError("native child timeout")
            time.sleep(.001)
        pre,value,post=struct.unpack_from("<3Q",control)
        require(pre==1,"fresh exact B3-native mapped entry reached")
        if os.WIFEXITED(status):
            require(os.WEXITSTATUS(status)==0 and post==1,("native unexpected exit",status,pre,post))
            outcome=("returned",value)
        else:
            require(os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGILL and post==0,
                    ("native unexpected signal",status,pre,post))
            outcome=("trapped","bounds")
        for b in buffers:require(b[:32]==GUARD and b[-32:]==GUARD,"shared guard writes")
        require(buffers[0][32:-32]==source,"source mutation")
        return outcome,buffers[1][32:-32],buffers[2][32:-32]
    finally:
        for b in buffers:b.close()
        control.close()

def vm(p,source,out,work):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    m=_Machine(p,1_000_000,16*1024**2,None,256)
    roots=[_Owner(-1,bytearray(source)),_Owner(-2,bytearray(out)),_Owner(-3,bytearray(work))]
    args=[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)]
    f=next(x for x in p.as_dict()["functions"] if x["name"]=="f0")
    try:
        result=m.invoke(f,args);require(len(result)==1 and result[0]==0,"fixture result")
        result=("returned",0)
        require(not m.owners and not m.chains and m.loans_started==m.loans_ended,"fixture leaked resource")
    except HIAProgramTrap as e:
        require(e.code=="bounds",("unexpected VM trap",e.code))
        result=("trapped","bounds")
    require(bytes(roots[0].data)==source,"VM changed source")
    return result,bytes(roots[1].data),bytes(roots[2].data)

def case_rows():
    rows=[]
    def add(source,beg,other,size,record_size=None,base=600,cap=16):
        row=(source,beg,other,size,size if record_size is None else record_size,base,cap)
        if row not in rows:rows.append(row)
    for n in range(256):
        field=bytes((i*37+11)%256 for i in range(n))
        add(b"x"+field+b"yyy"+field,1,n+4,n)
    for n in (1,7,8,9,15,16,17,31,32,63,64,127,128,255):
        field=bytes((i*19+7)%256 for i in range(n))
        for i in sorted({0,n-1,min(7,n-1),min(8,n-1),min(15,n-1),min(16,n-1)}):
            mutant=bytearray(field);mutant[i]^=255
            add(field+bytes(mutant),0,n,n)
        # In-bounds overlap and equal start.
        add(b"z"*(n+3),0,3,n)
        add(field,0,0,n)
    for n in range(1,9):
        field=bytes(range(n))
        for i in range(n):
            mutant=bytearray(field);mutant[i]^=255
            add(field+bytes(mutant),0,n,n)
    for i in range(8):
        for j in (0,1,7):
            add(b"A"*(i+8+j+8),i,i+8+j,8)
    # malformed ranges: prior mismatch prevents late trap; equality prefix traps.
    for n in (0,1,7,8,9,15,16,255):
        for beg,other in ((0,1),(1,0),(0,8),(8,0),(9,9),(0,0),(4294967295,0),(0,4294967295)):
            add(b"AAAAAAAA",beg,other,n)
            add(b"ABAAAAAA",beg,other,n)
    for size in (0,1,8,128,255):
        add(b"",4294967295,4294967295,size,(size+1)%256)
    add(b"x"*LIMIT,LIMIT-8,LIMIT-16,8);add(b"x"*LIMIT,LIMIT-9,LIMIT-8,9)
    add(b"x"*LIMIT,LIMIT,LIMIT,0);add(b"x"*LIMIT,LIMIT,LIMIT,1)
    # Model malformed private record base as arbitrary u64 for helper proof.
    # Wrapped length-byte access may mismatch and return before offset loads,
    # or match and require the original offset-bounds trap.
    for base in (LIMIT-8,LIMIT-7,LIMIT-1,LIMIT,(1<<64)-8,(1<<64)-1):
        for n in (0,1,4,5,255):
            add(b"abcdefgh"*2,0,8,n,base=base)
            add(b"abcdefgh"*2,0,8,n,(n+1)%256,base=base)
    for cap in (0,3,7):add(b"abcdefgh"*2,0,8,8,cap=cap)
    return rows

def expected(source,size,base,cap,initial,workspace):
    w=workspace
    try:
        def byte(buf,pos):
            if pos>=len(buf):raise IndexError()
            return buf[pos]
        if byte(w,464)!=byte(w,(base+8)&((1<<64)-1)):
            v=0
        else:
            beg=sum(byte(w,456+j)<<(8*j) for j in range(4))
            other=sum(byte(w,(base+j)&((1<<64)-1))<<(8*j) for j in range(4))
            v=1
            for i in range(size):
                if byte(source,beg+i)!=byte(source,other+i):
                    v=0;break
        if cap<8:raise IndexError()
    except IndexError:
        return ("trapped","bounds"),initial,w
    out=bytearray(initial);out[:8]=v.to_bytes(8,"little")
    return ("returned",0),bytes(out),w
def identity(result):
    outcome,out,work=result
    return {"outcome":list(outcome),"output_sha256":sha(out),"workspace_sha256":sha(work),
        "output_bytes":len(out),"workspace_bytes":len(work),"cursor":struct.unpack_from("<I",work,56)[0]}

def capture(a):
    from tools.qualify_hia_hcl2_experimental import capture
    s=capture(a.compiler,a.cold)
    require(sha(s[0])==COMPILER and sha((a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes())==ORIGINAL_SOURCE,
            "exact admitted historical compiler and source")
    gen=a.generated
    require(sha((gen/"selfhost_same_identifier_unroll4_f112.hepta").read_bytes())==CANDIDATE_SOURCE,
            "exact explicit generated candidate")
    manifest=json.loads((gen/"generation.json").read_bytes())
    require(manifest["only_changed_function"]=="f112" and manifest["default_author_unchanged"] is True
            and sha((gen/"new_fixture.hepta").read_bytes())==manifest["new_fixture_sha256"]
            and sha((gen/"old_fixture.hepta").read_bytes())==manifest["old_fixture_sha256"],
            "exact helper source identity")
    return s
def complete(owner):
    return owner.get("status")=="OWNED_PROCESS_COMPLETED" and owner.get("returncode")==0 and owner.get("cleanup",{}).get("complete") is True and owner["cleanup"].get("observed_echild") is True

def child(a):
    from tools.qualify_hia_selfhost import compile_stage
    from tools.qualify_hia_hcl2_experimental import preserved
    from hepta.hia_agent_assembly import assemble_program
    s=capture(a);out=a.output/"candidate";out.mkdir(mode=0o700)
    old,new=(a.generated/(k+"_fixture.hepta") for k in ("old","new"))
    fixture_sources=[p.read_bytes() for p in (old,new)]
    fixture_compiled=[];receipts=[]
    for label,src in zip(("old","new"),fixture_sources):
        p,r=compile_stage(out,label,a.compiler,src)
        fixture_compiled.append(p.read_bytes());receipts.append(r)
    verified=[assemble_program(p) for p in fixture_sources]
    rows=[]
    witness=None
    for source,beg,other,size,record_size,base,cap in case_rows():
        initial=bytes([0xa5])*cap;work=bytearray([0x6b])*LIMIT
        struct.pack_into("<I",work,456,beg);work[464]=size
        if base+4<=len(work):struct.pack_into("<I",work,base,other)
        record_pos=(base+8)&((1<<64)-1)
        if record_pos<len(work):work[record_pos]=record_size
        struct.pack_into("<Q",work,512,base);work=bytes(work)
        exact=expected(source,size,base,cap,initial,work)
        observed=[vm(p,source,initial,work) for p in verified]
        actual=[native(p,source,initial,work) for p in fixture_compiled]
        require(all(x==exact for x in observed+actual),("actual VM/native old/new exact raw mismatch",sha(source),beg,other,size,cap,[identity(x) for x in observed+actual],identity(exact)))
        row={"source_sha256":sha(source),"source_bytes":len(source),"source_prefix_hex":source[:32].hex(),
             "source_suffix_hex":source[-32:].hex(),"begin":beg,"other":other,"size":size,
             "record_size":record_size,"base":base,"capacity":cap,"all_vm_native_output_workspace_bytes_equal":True,**identity(exact)}
        if exact[0][0]=="returned":row["same_identifier_value"]=int.from_bytes(exact[1][:8],"little")
        rows.append(row)
        if witness is None and cap<8:
            witness=row
            for name,x in zip(("old","new"),actual):
                write(out/(name+"-short-output.bin"),x[1]);write(out/(name+"-short-workspace.bin"),x[2])
    require(witness is not None,"real short result SIGILL witness")
    candidate_receipt=compile_stage(out,"candidate-compiler",a.compiler,(a.generated/"selfhost_same_identifier_unroll4_f112.hepta").read_bytes())
    candidate_image=candidate_receipt[0].read_bytes()
    full=[]
    original=(a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    resource_source=(a.root/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
    sample=(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    header,body=sample.split(b"\n",1)
    long_names=header+b"\n"+re.sub(rb"\bv[0-9]+\b",lambda m:b"identifier_long_scoped_"+m.group(),body)
    for label,source,cap in (("long-identifiers",long_names,LIMIT),("original-selfhost",original,LIMIT),("exact-resource",resource_source,LIMIT),
            ("bytesum",sample,LIMIT),("resource-short",resource_source,79199),
            ("malformed",b"hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n",LIMIT),
            ("leading-zero-malformed",sample.replace(b'"value":0}',b'"value":00}',1),LIMIT),
            ("overflow-malformed",sample.replace(b'"value":0}',b'"value":18446744073709551616}',1),LIMIT)):
        initial=bytes([0xa5])*cap;w=bytes(LIMIT)
        a0=native(s[0],source,initial,w);a1=native(candidate_image,source,initial,w)
        require(a0==a1,("actual full compiler output/workspace mismatch",label,identity(a0),identity(a1)))
        if label=="original-selfhost":
            require(a0[0]==("returned",len(s[0])) and a0[1][:len(s[0])]==s[0],"original fixed point exact")
        if label=="long-identifiers":
            require(a0[0][0]=="returned" and a0[0][1] not in (0,4294967295),"real long identifier valid compiler output")
        if label=="exact-resource":
            require(a0[0]==("returned",79200) and sha(a0[1][:79200])=="0c8b3ee420d492f277c1a13f462a0355d1f5b76fd21b43350cc8c0e5c3f1bf03","original resource actual bytes exact")
        if label in ("leading-zero-malformed","overflow-malformed"):
            expected_error=53 if label=="leading-zero-malformed" else 52
            require(a0[0]==("returned",4294967295) and struct.unpack_from("<I",a0[2],40)[0]==expected_error
                    and a0[1]==initial,"exact actual first decimal error/no output")
        full.append({"case":label,"source_sha256":sha(source),"capacity":cap,"all_output_workspace_bytes_equal":True,**identity(a0)})
    preserved(s,a.compiler,a.cold)
    jwrite(out/"correctness.json",{"schema":"hepta.audit.same-identifier-unroll4-f112-correctness.v1","status":"FINITE_EXPLICIT_CORRECTNESS_PASS",
        "authority":"DENY_ALL","original_compiler_sha256":sha(s[0]),"original_cold_report_sha256":sha(s[1]),
        "candidate_source_sha256":CANDIDATE_SOURCE,"candidate_image_sha256":sha(candidate_image),
        "original_fixture_sha256":sha(fixture_compiled[0]),"candidate_fixture_sha256":sha(fixture_compiled[1]),
        "fixture_rows":rows,"fixture_count":len(rows),"vm_native_calls":len(rows)*4,
        "trapped_cases":sum(x["outcome"][0]=="trapped" for x in rows),"short_result_witness":witness,
        "full_compiler_cases":full,"all_full_output_workspace_bytes_equal":True,
        "new_matching_cold_qualified":False,"default_route_changed":False,"runtime_authority":False})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","generated","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true")
    a=p.parse_args()
    for k in ("root","compiler","cold","generated","output"):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    capture(a);a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","generated","output"):cmd.extend(["--"+k,str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",
        stderr_path=a.output/"stderr.log",receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    require(complete(owner),"finite correctness owner failed")
    capture(a);r=(a.output/"candidate"/"correctness.json").read_bytes()
    require(json.loads(r)["status"]=="FINITE_EXPLICIT_CORRECTNESS_PASS","finite child correctness result")
    jwrite(a.output/"qualification.json",{"status":"FINITE_EXPLICIT_CORRECTNESS_PASS","authority":"DENY_ALL",
        "correctness_sha256":sha(r),"owner":owner})
if __name__=="__main__":main()
