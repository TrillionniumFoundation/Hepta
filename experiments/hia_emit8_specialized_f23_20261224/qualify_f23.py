"""Actual guarded old/new emitter equivalence, finite explicit research only."""
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,mmap,os,resource,signal,struct,sys,time

LIMIT=1<<20
GUARD=b'\x9d'*32
ORIGINAL_SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
COMPILER="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CANDIDATE_SOURCE="049be402c9b3105220fae9cc5a58ff6c5603ec0f151909510fd343871b8f98a9"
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
    vals=(0,0xffffffffffffffff,0x0123456789abcdef,0x8000000000000000)
    def add(phase,rem,cap,pos,value,src_len=16):
        r=(phase,rem,cap,pos,value,src_len)
        if r not in rows:rows.append(r)
    # Original admitted 0/1/2 phases, rem0..8 and >8; full and deliberately short.
    for phase in (0,1,2):
        for rem in (*range(9),9,12,16):
            add(phase,rem,32,3,vals[(phase+rem)%4])
            add(phase,rem,8,5,vals[(phase+rem+1)%4])
    # Every low-three-bit alignment and every short-prefix length for a qword.
    for align in range(8):
        add(2,8,24,align,vals[align%4])
        add(2,8,align,0,vals[(align+1)%4])
    # Actual 1MiB capacity edge, cursor at/right/outside end, no-byte special case.
    for phase in (0,1,2):
        for cap,pos in ((LIMIT,LIMIT-8),(LIMIT,LIMIT-7),(LIMIT,LIMIT),
                        (LIMIT,LIMIT+1),(0,0),(0,1)):
            add(phase,8,cap,pos,vals[phase])
            add(phase,0,cap,pos,vals[(phase+1)%4])
    # Outside compiler phase invariants unchanged, malformed source bounds traps.
    for phase in (3,255):
        add(phase,8,16,3,vals[2])
        add(phase,8,3,1,vals[0])
    for phase in (0,1,2,3,255):
        add(phase,8,16,(1<<32)-1,vals[3])
        add(phase,8,0,(1<<32)-8,vals[0])
    for n in (0,7,8,15):add(2,8,16,3,vals[2],n)
    return rows

def expected(phase,rem,cap,pos,value,source_len,initial,workspace):
    if source_len<16:return ("trapped","bounds"),initial,workspace
    actual=bytearray(initial);w=bytearray(workspace)
    if rem==0 or phase==0:return ("returned",0),initial,workspace
    if phase==2:
        prefix=min(rem,max(0,cap-pos))
        packed=value.to_bytes(8,"little")+bytes(max(0,rem-8))
        if prefix:actual[pos:pos+prefix]=packed[:prefix]
        struct.pack_into("<I",w,56,pos+prefix)
        return (("returned",0) if prefix==rem else ("trapped","bounds")),bytes(actual),bytes(w)
    struct.pack_into("<I",w,56,(pos+rem)&0xffffffff)
    return ("returned",0),initial,bytes(w)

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
    require(sha((gen/"selfhost_emit8_specialized_f23.hepta").read_bytes())==CANDIDATE_SOURCE,
            "exact explicit generated candidate")
    manifest=json.loads((gen/"generation.json").read_bytes())
    require(manifest["only_changed_function"]=="f23" and manifest["default_author_unchanged"] is True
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
    for phase,rem,cap,pos,value,src_len in case_rows():
        source=struct.pack("<2Q",value,rem)[:src_len]
        initial=bytes([0xa5])*cap;work=bytearray([0x6b])*LIMIT
        work[:256]=bytes(256);work[48]=phase;struct.pack_into("<I",work,56,pos);work=bytes(work)
        exact=expected(phase,rem,cap,pos,value,src_len,initial,work)
        observed=[vm(p,source,initial,work) for p in verified]
        actual=[native(p,source,initial,work) for p in fixture_compiled]
        require(all(x==exact for x in observed+actual),("actual VM/native old/new exact raw mismatch",phase,rem,cap,pos,src_len,[identity(x) for x in observed+actual],identity(exact)))
        rows.append({"phase":phase,"remaining":rem,"capacity":cap,"position":pos,
            "value":str(value),"source_bytes":src_len,"all_vm_native_output_workspace_bytes_equal":True,**identity(exact)})
        if witness is None and phase==2 and rem==8 and pos+8>cap and 0<cap-pos<8:
            witness={"phase":phase,"rem":rem,"capacity":cap,"pos":pos,"value":str(value),**identity(exact)}
            for name,x in zip(("old","new"),actual):
                write(out/(name+"-short-output.bin"),x[1]);write(out/(name+"-short-workspace.bin"),x[2])
    require(witness is not None,"real short prefix SIGILL witness")
    candidate_receipt=compile_stage(out,"candidate-compiler",a.compiler,(a.generated/"selfhost_emit8_specialized_f23.hepta").read_bytes())
    candidate_image=candidate_receipt[0].read_bytes()
    full=[]
    original=(a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    resource_source=(a.root/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
    sample=(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    for label,source,cap in (("original-selfhost",original,LIMIT),("exact-resource",resource_source,LIMIT),
            ("bytesum",sample,LIMIT),("resource-short",resource_source,79199),
            ("malformed",b"hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n",LIMIT)):
        initial=bytes([0xa5])*cap;w=bytes(LIMIT)
        a0=native(s[0],source,initial,w);a1=native(candidate_image,source,initial,w)
        require(a0==a1,("actual full compiler output/workspace mismatch",label,identity(a0),identity(a1)))
        if label=="original-selfhost":
            require(a0[0]==("returned",len(s[0])) and a0[1][:len(s[0])]==s[0],"original fixed point exact")
        if label=="exact-resource":
            require(a0[0]==("returned",79200) and sha(a0[1][:79200])=="0c8b3ee420d492f277c1a13f462a0355d1f5b76fd21b43350cc8c0e5c3f1bf03","original resource actual bytes exact")
        full.append({"case":label,"source_sha256":sha(source),"capacity":cap,"all_output_workspace_bytes_equal":True,**identity(a0)})
    preserved(s,a.compiler,a.cold)
    jwrite(out/"correctness.json",{"schema":"hepta.audit.specialized-f23-word-store-correctness.v1","status":"FINITE_EXPLICIT_CORRECTNESS_PASS",
        "authority":"DENY_ALL","original_compiler_sha256":sha(s[0]),"original_cold_report_sha256":sha(s[1]),
        "candidate_source_sha256":CANDIDATE_SOURCE,"candidate_image_sha256":sha(candidate_image),
        "original_fixture_sha256":sha(fixture_compiled[0]),"candidate_fixture_sha256":sha(fixture_compiled[1]),
        "fixture_rows":rows,"fixture_count":len(rows),"vm_native_calls":len(rows)*4,
        "trapped_cases":sum(x["outcome"][0]=="trapped" for x in rows),"short_prefix_witness":witness,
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
