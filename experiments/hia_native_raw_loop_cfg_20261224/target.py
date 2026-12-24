"""Independently prove actual HCFG6401 block words and run capped A64 target."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,sys,subprocess,select,resource,time,shutil,ctypes,importlib.util
H=Path(__file__).resolve().parent
def sha(b):return sha256(b).hexdigest()
def psha(p):return sha(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def req(x,msg):
    if not x:raise ValueError(msg)
def loadmod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def bv(x):return f"(_ bv{x} 64)"
def arithmetic(op,a,b):
    k={"int.add.wrap":"bvadd","int.sub.wrap":"bvsub","int.mul.wrap":"bvmul"}[op];return f"({k} {a} {b})"
class Solver:
    def __init__(self):
        p=Path("/lib/x86_64-linux-gnu/libz3.so.4");self.pin=psha(p);req(self.pin=="7accc397d4ac387468b09489bdaff9d82bfac4ca6a7e339b8fbb2167edf9c1c0","exact system Z3")
        z=self.z=ctypes.CDLL(str(p));z.Z3_get_full_version.restype=ctypes.c_char_p;self.version=z.Z3_get_full_version().decode()
        z.Z3_mk_config.restype=ctypes.c_void_p;z.Z3_mk_context.argtypes=[ctypes.c_void_p];z.Z3_mk_context.restype=ctypes.c_void_p
        z.Z3_del_config.argtypes=[ctypes.c_void_p];z.Z3_del_context.argtypes=[ctypes.c_void_p];z.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];z.Z3_eval_smtlib2_string.restype=ctypes.c_char_p
    def proof(self,got,want,guard="true"):
        q=("(set-logic QF_BV)\n(set-option :timeout 5000)\n"+"".join(f"(declare-const {x} (_ BitVec 64))\n" for x in "abcd")+f"(assert (and {guard} (not (= {got} {want}))))\n(check-sat)\n").encode()
        c=self.z.Z3_mk_config();ctx=self.z.Z3_mk_context(c);self.z.Z3_del_config(c)
        try:result=self.z.Z3_eval_smtlib2_string(ctx,q).decode().strip()
        finally:self.z.Z3_del_context(ctx)
        return result,q
CAPS=[(resource.RLIMIT_CPU,10,"Max cpu time"),(resource.RLIMIT_AS,256<<20,"Max address space"),(resource.RLIMIT_STACK,8<<20,"Max stack size"),(resource.RLIMIT_FSIZE,16<<20,"Max file size"),(resource.RLIMIT_NOFILE,32,"Max open files"),(resource.RLIMIT_CORE,0,"Max core file size")]
def setup():
    for k,n,_ in CAPS:resource.setrlimit(k,(n,n))
def host_caps(pid):
    lines=Path(f"/proc/{pid}/limits").read_text().splitlines();result={}
    for _,n,name in CAPS:
        line=next(x for x in lines if x.startswith(name));req(line[len(name):].split()[:2]==[str(n)]*2,"host caps");result[name]=[n,n]
    return result
def readiness(p,deadline):
    expected=b"READY exact guest caps\n";data=b""
    while len(data)<len(expected):
        wait=deadline-time.monotonic()
        if wait<=0 or not select.select([p.stdout],[],[],wait)[0]:break
        x=os.read(p.stdout.fileno(),1)
        if not x:break
        data+=x
        if not expected.startswith(data):break
    return data
def prove(solver,c,text):
    f=c.as_dict()["functions"][0];blocks=f["blocks"];words=struct.unpack("<"+"I"*(len(text)//4),text)
    req(len(text)==32+256*len(blocks)==1056,"exact fixed CFG text")
    req(words[0]==0xd10103ff and words[5]==0x14000003,"exact original 64-byte frame/entry branch")
    for i in range(1,5):req(words[i]==((0xf90003e0|((i-1)<<10)|(i-1)) if i<=len(f["params"]) else 0xd503201f),"exact parameter stores")
    req(words[6:8]==(0xd503201f,0xd503201f),"exact padding")
    targets={32+i*256:b["id"] for i,b in enumerate(blocks)};proofs=[]
    for bi,b in enumerate(blocks):
        env={p["name"]:v for p,v in zip(b["params"],("a","b","c","d"))}
        for o in b["ops"]:
            op=o["op"]
            if op=="const":
                env[o["out"][0]["name"]]=bv(o["attrs"]["value"]);continue
            a,j=[env[x] for x in o["args"]]
            if op in ("int.add.wrap","int.sub.wrap","int.mul.wrap"):v=arithmetic(op,a,j)
            else:
                cond=f"(= {a} {j})" if op=="compare.eq" else f"(not (= {a} {j}))" if op=="compare.ne" else f"(bvult {a} {j})"
                v=f"(ite {cond} {bv(1)} {bv(0)})"
            env[o["out"][0]["name"]]=v
        start=32+bi*256
        def machine(pc,slots,regs,cmp=None,frame=64,guard="true",steps=0):
            while steps<64:
                req(start<=pc<start+256 and pc%4==0,"exact bounded local block");steps+=1;w=words[pc//4];reg=w&31
                if w==0xd503201f:pass
                elif w&0xffc003e0 in (0xf90003e0,0xf94003e0):
                    slot=(w>>10)&4095;req(slot<8 and reg in (0,9,10,11,12) and frame==64,"closed private frame load/store")
                    if w&0xffc003e0==0xf90003e0:slots[slot]=regs[reg]
                    else:regs[reg]=slots[slot]
                elif w&0xff80001f==0xd280000b:
                    regs[11]=bv(((w>>5)&65535)<<(16*((w>>21)&3)))
                elif w&0xff80001f==0xf280000b:
                    shift=16*((w>>21)&3);regs[11]=f"(bvor (bvand {regs[11]} {bv(((1<<64)-1)^((65535)<<shift))}) {bv(((w>>5)&65535)<<shift)})"
                elif w in (0x8b0a012b,0xcb0a012b,0x9b0a7d2b):
                    op={0x8b0a012b:"int.add.wrap",0xcb0a012b:"int.sub.wrap",0x9b0a7d2b:"int.mul.wrap"}[w];regs[11]=arithmetic(op,regs[9],regs[10])
                elif w==0xeb0a013f:cmp=(regs[9],regs[10])
                elif w in (0x9a9f17eb,0x9a9f07eb,0x9a9f27eb):
                    req(cmp is not None,"actual CSET has ordered CMP");a,z=cmp;cond=f"(= {a} {z})" if w==0x9a9f17eb else f"(not (= {a} {z}))" if w==0x9a9f07eb else f"(bvult {a} {z})";regs[11]=f"(ite {cond} {bv(1)} {bv(0)})"
                elif w&0xff000000==0xb4000000:
                    req(reg==9 and frame==64,"actual CBZ private bool");dest=pc+4*sx((w>>5)&0x7ffff,19);cond=f"(= {regs[reg]} {bv(0)})"
                    return machine(dest,dict(slots),dict(regs),cmp,frame,f"(and {guard} {cond})",steps)+machine(pc+4,dict(slots),dict(regs),cmp,frame,f"(and {guard} (not {cond}))",steps)
                elif w>>26==5:
                    dest=pc+4*sx(w&0x3ffffff,26);req(dest in targets and frame==64,"actual branch exact block target")
                    return [{"kind":"edge","target":targets[dest],"slots":slots,"guard":guard}]
                elif w==0x910103ff:req(frame==64,"actual return frame restore");frame=0
                elif w==0xd65f03c0:req(frame==0,"exact restored stack");return [{"kind":"ret","value":regs[0],"guard":guard}]
                else:raise ValueError("actual instruction outside closed HCFG shape: "+hex(w))
                pc+=4
            raise ValueError("block path exceeds bound")
        actual=machine(start,{i:v for i,v in enumerate(("a","b","c","d")[:len(b["params"])])},{})
        t=b["term"]
        if t["op"]=="ret":expected=[{"kind":"ret","value":env[t["values"][0]],"guard":"true"}]
        elif t["op"]=="jump":expected=[{"kind":"edge","target":t["target"],"args":[env[x] for x in t["args"]],"guard":"true"}]
        else:
            cond=f"(not (= {env[t['cond']]} {bv(0)}))"
            expected=[{"kind":"edge","target":e["target"],"args":[env[x] for x in e["args"]],"guard":g} for e,g in ((t["else"],f"(not {cond})"),(t["then"],cond))]
        req(len(actual)==len(expected),"actual local path count")
        def obligation(x,y,guard="true"):
            status,q=solver.proof(x,y,guard);req(status=="unsat",(bi,status));proofs.append({"block":bi,"result":status,"query_sha256":sha(q),"query":q.decode()})
        for a,e in zip(actual,expected):
            req(a["kind"]==e["kind"],"exact actual term kind");obligation(a["guard"],e["guard"])
            if a["kind"]=="ret":obligation(a["value"],e["value"],a["guard"])
            else:
                req(a["target"]==e["target"],"exact actual edge label")
                for j,v in enumerate(e["args"]):obligation(a["slots"][j],v,a["guard"])
    return proofs
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",required=True,type=Path);p.add_argument("--receipt",required=True,type=Path);p.add_argument("--receipt-sha256",required=True);p.add_argument("--tool-root",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    root=a.source_root.resolve();tool=a.tool_root.resolve();out=a.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
    def git(*a):return subprocess.check_output(["git","-C",str(root),*a],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical source")
    req(psha(root/"experiments/hia_arm64_authored_pure_cfg_20261224/reference.py")=="82a0dc2b626444398ca70481e96fa8edb51c68d4963baba5b128a1ab6c9c751d","original reference assembly pinned")
    profile=loadmod(root/"experiments/hia_arm64_authored_pure_cfg_20261224/profile.py","original_hcfg_profile")
    from hepta.hia_program import execute_program
    ref=loadmod(root/"experiments/hia_arm64_authored_pure_cfg_20261224/reference.py","original_hcfg_reference")
    raw=a.receipt.read_bytes();req(sha(raw)==a.receipt_sha256,"exact supplied native source receipt hash");r=json.loads(raw);req(r["schema"]=="hepta.audit.native-raw-canonical-loop-packet.v1","source-stage schema");req(r["actual_native_descriptors"]==r["actual_native_lowerer_rows"]==len(r["cases"]) and r["actual_A64_execution"] is False,"exact source-stage receipt")
    req(not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),"fresh root capacity");out.mkdir()
    usr=tool/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";gcc=usr/"bin/aarch64-linux-gnu-gcc-14";qemu=usr/"bin/qemu-aarch64";assembler=usr/"bin/aarch64-linux-gnu-as"
    tools={gcc:"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131",usr/"bin/aarch64-linux-gnu-ld.bfd":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a",lib/"libc.a":"804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812",usr/"lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a":"60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50",qemu:"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943",assembler:"4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644"}
    req(all(psha(x)==h for x,h in tools.items()),"exact rootless tools")
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_","PYTHON"))};crossenv=dict(env,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    base=[str(gcc),"--sysroot="+str(tool),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib)]
    def call(cmd,timeout=30,e=crossenv):
        z=subprocess.run(cmd,env=e,capture_output=True,check=True,timeout=timeout);req(not z.stderr,"tool diagnostic");return z.stdout
    abi=out/"abi.o";call(base+["-c",str(H/"abi.S"),"-o",str(abi)])
    solver=Solver();reports=[]
    for i,row in enumerate(r["cases"]):
        source=bytes.fromhex(row["source_hex"]);req(sha(source)==row["source_sha256"],"actual source receipt")
        c,_=assemble_program_with_map(source);req(c.sha256==row["core_sha256"],"original ordinary Core identity")
        packet=bytes.fromhex(row["native_packet_hex"]);code=bytes.fromhex(row["actual_A64_text_hex"]);req(sha(packet)==row["native_packet_sha256"] and sha(code)==row["actual_A64_text_sha256"],"actual native packet/target custody")
        req(profile.admit(c.as_dict())[1]==packet,"receipt packet independently original profile")
        for x,y,n,w in row["ordinary_VM_cases"]:
            req(0<=n<=64 and execute_program(c,row["public_name"],[x,y,n],max_steps=4096)["values"]==[w],"bounded independent ordinary VM")
        d=out/f"case_{i}";d.mkdir();symbol=row["public_name"];req(symbol.isascii() and symbol.isidentifier(),"exact original symbol")
        # Independent original assembly reference never used as actual target.
        asm=d/"reference.s";asm.write_text(ref.assembly(packet,symbol));oracle=d/"reference.o";call([str(assembler),str(asm),"-o",str(oracle)],10)
        req(Elf(oracle.read_bytes(),1).body(symbol)==code,"whole independent reference text exact actual lowerer")
        proofs=prove(solver,c,code);save(d/"proofs.json",proofs)
        obj=d/"actual.o";obj.write_bytes(write_elf_object(code,[{"name":symbol,"offset":0,"size":len(code),"global":True}],[]))
        fixture=d/"target.fixture";vals=[(0,x,y,n,0,0,w) for x,y,n,w in row["ordinary_VM_cases"]];fixture.write_bytes(b"HIADAGA1"+struct.pack("<QQ",len(vals),1)+b"".join(struct.pack("<7Q",*x) for x in vals))
        header=d/"subject.h";header.write_text("extern uint64_t "+symbol+"(uint64_t,uint64_t,uint64_t,uint64_t);\nstatic const uintptr_t funcs[]={(uintptr_t)"+symbol+"};\n")
        observer=d/"observer.o";call(base+["-O2","-Wall","-Wextra","-Werror",'-DSUBJECT_HEADER="'+str(header)+'"','-c',str(H/"observe.c"),"-o",str(observer)])
        exe=d/"target.observer";link=d/"link.json";call(base+["-static","-Wl,-z,noexecstack,--no-relax",str(observer),str(abi),str(obj),"-o",str(exe)]);call([sys.executable,"-B",str(H/"verify_link.py"),str(obj),str(exe),str(link),psha(obj),symbol],15,env)
        l=json.loads(link.read_bytes());req(psha(exe)==l["linked_executable_sha256"],"actual static target link")
        command=[str(qemu),"-cpu","max",str(exe),str(fixture),str(l["linked_text_file_offset"]),str(l["text_bytes"]),str(l["tree_symbol_offset"]),str(len(vals))]
        fsha=psha(fixture);start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        ready=b"";released=False;host=None;failure=None
        try:
            ready=readiness(proc,start+5)
            if ready==b"READY exact guest caps\n":host=host_caps(proc.pid);released=True
            stdout,stderr=proc.communicate(b"Y" if released else b"",timeout=max(.1,20-(time.monotonic()-start)))
        except (subprocess.TimeoutExpired,OSError,ValueError,StopIteration) as err:
            failure=type(err).__name__;proc.kill();stdout,stderr=proc.communicate(timeout=5)
        finally:
            if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        (d/"stdout").write_bytes(ready+stdout);(d/"stderr").write_bytes(stderr)
        marker=f"PASS rows={len(vals)} native_calls={len(vals)} full_loaded_text_equal=1 ABI=1\n".encode()
        passed=proc.returncode==0 and released and host is not None and not stderr and stdout==marker
        gate={"case":row["case"],"status":"PASS" if passed else "REFUSED","released":released,"actual_host_caps":host,"actual_exit":proc.returncode,"failure":failure,"stdout_sha256":sha(ready+stdout),"stderr_sha256":sha(stderr),"actual_source_packet_sha256":sha(packet),"actual_word_sha256":sha(code),"actual_fixture_sha256":fsha,"static_link":l,"proof_count":len(proofs),"proofs_sha256":psha(d/"proofs.json")}
        save(d/"gate.json",gate);req(passed,(row["case"],proc.returncode,stderr,stdout))
        req(psha(exe)==l["linked_executable_sha256"] and psha(fixture)==fsha,"post actual target custody")
        reports.append(gate);save(out/"partial_targets.json",reports);print(row["case"],"PASS",flush=True)
    result={"schema":"hepta.audit.native-canonical-loop-a64-target.v1","source_report_sha256":sha(raw),"actual_cases":reports,"actual_A64_ABI_calls":sum(len(x["ordinary_VM_cases"]) for x in r["cases"]),"actual_block_BV_UNSAT":sum(x["proof_count"] for x in reports),"solver":{"sha256":solver.pin,"version":solver.version,"timeout_ms":5000},"physical_A64":False,"default_changed":False,"production":False}
    save(out/"report.json",result);print(json.dumps({k:v for k,v in result.items() if k!="actual_cases"},sort_keys=True))
if __name__=="__main__":main()
