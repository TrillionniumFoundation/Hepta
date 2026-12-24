"""Exact #1783 native typed receipt → actual A64 conditional planners and targets."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,base64,gzip,json,os,struct,sys,subprocess,select,resource,time,random,shutil,ctypes,itertools
H=Path(__file__).resolve().parent
HEAD="5eeb378bf008d70921eef9cae3702146a9a755a6";TREE="ac8903994ea8e0fb5646b56dea26416c9cecf88b"
MASK=(1<<64)-1;OP={1:"int.add.wrap",2:"int.sub.wrap",3:"int.mul.wrap",4:"bit.and",5:"bit.or",6:"bit.xor"}
def sha(b):return sha256(b).hexdigest()
def psha(p):return sha(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def req(x,msg):
    if not x:raise ValueError(msg)
def ordinary(c):
    d=c.as_dict();req(d["schema"]=="hepta.hia.program.v8" and len(d["functions"])==1,"ordinary exact primitive")
    f=d["functions"][0];req(not f["effects"] and f["returns"]==["u64"] and len(f["params"])==4 and all(p["type"]=="u64" for p in f["params"]) and len(f["blocks"])==1 and d["exports"]==[f["name"]],"ordinary pure four-u64 ABI")
    b=f["blocks"][0];req(b["params"]==f["params"] and b["id"]==f["entry"] and b["term"]["op"]=="ret" and len(b["term"]["values"])==1,"ordinary exact entry and return");names=[p["name"] for p in f["params"]];rows=[];ops=b["ops"];i=0
    def check(z,op,typ,argc,attrs=None):req(z["op"]==op and z["attrs"]==(attrs or {}) and len(z["args"])==argc and len(z["out"])==1 and z["out"][0]["type"]==typ,"ordinary typed operation")
    while i<len(ops):
        z=ops[i];name=z["op"]
        if name in OP.values():
            code=next(k for k,v in OP.items() if v==name);check(z,name,"u64",2)
            a,bv=[names.index(v) for v in z["args"]];rows.append((code,a,bv,0,0));names.append(z["out"][0]["name"]);i+=1;continue
        if name=="int.cast":
            req(i+3<len(ops),"signed pair cast cmp select")
            ca,cb,co,se=ops[i:i+4];check(ca,"int.cast","i64",1,{"mode":"wrap"});check(cb,"int.cast","i64",1,{"mode":"wrap"});check(co,"compare.lt","bool",2);check(se,"select","u64",3)
            req(co["args"]==[ca["out"][0]["name"],cb["out"][0]["name"]] and se["args"][0]==co["out"][0]["name"],"exact signed casts and compare order")
            a=names.index(ca["args"][0]);bv=names.index(cb["args"][0]);code=8;i+=4
        else:
            req(i+1<len(ops),"unsigned pair compare select");co,se=ops[i:i+2];check(co,"compare.lt","bool",2);check(se,"select","u64",3)
            req(se["args"][0]==co["out"][0]["name"],"exact unsigned binding");a,bv=[names.index(v) for v in co["args"]];code=7;i+=2
        cv,dv=[names.index(v) for v in se["args"][1:]];rows.append((code,a,bv,cv,dv));names.append(se["out"][0]["name"])
    ret=names.index(b["term"]["values"][0]);req(1<=len(rows)<=3,"ordinary semantic row cap")
    desc=len(rows)|(ret<<2)|sum((op|(a<<4)|(b<<7)|(c<<10)|(d<<13))<<(5+16*j) for j,(op,a,b,c,d) in enumerate(rows))
    return f["name"],desc,rows,ret
def numeric(rows,ret,v):
    a=list(v)
    for op,x,y,z,w in rows:
        l,r=a[x],a[y]
        if op<=6:val={1:l+r,2:l-r,3:l*r,4:l&r,5:l|r,6:l^r}[op]
        else:
            signed=lambda n:n if n<1<<63 else n-(1<<64)
            cond=l<r if op==7 else signed(l)<signed(r);val=a[z] if cond else a[w]
        a.append(val&MASK)
    return a[ret]
def expr(op,a,b):
    return "("+{1:"bvadd",2:"bvsub",3:"bvmul",4:"bvand",5:"bvor",6:"bvxor"}[op]+" "+a+" "+b+")"
def choose(op,a,b,c,d):return "(ite ("+("bvult" if op==7 else "bvslt")+" "+a+" "+b+") "+c+" "+d+")"
def expected_expr(rows,ret):
    v=["a","b","c","d"]
    for op,a,b,c,d in rows:v.append(expr(op,v[a],v[b]) if op<=6 else choose(op,v[a],v[b],v[c],v[d]))
    return v[ret]
def decode(words,optimized):
    # Independently interpret actual CMP/CSEL and arithmetic word subset.
    regs={0:"a",1:"b",2:"c",3:"d",31:"(_ bv0 64)"};flags=None;records=[]
    for j,w in enumerate(words):
        req(0<=w<1<<32,"actual word")
        if w==0xd65f03c0:
            req(j==len(words)-1,"only terminal RET");return regs[0],records
        dst=w&31;ra=(w>>5)&31;rb=(w>>16)&31
        if w&0xffe0fc1f==0xeb00001f:
            req(ra in regs and rb in regs,"defined CMP args");flags=(regs[ra],regs[rb]);records.append(("cmp",ra,rb));continue
        if w&0xffe00c00==0x9a800000:
            cond=(w>>12)&15;req(cond in (3,11) and ra in regs and rb in regs and dst in ((0,9,10,11) if optimized else (9,10,11)) and flags is not None,"exact CSEL")
            if dst==0:req(j==len(words)-2,"final only x0 write")
            fa,fb=flags;regs[dst]=choose(7 if cond==3 else 8,fa,fb,regs[ra],regs[rb]);records.append(("csel",cond,dst,ra,rb));continue
        base=w&0xffe0fc00;op={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}.get(base)
        req(op is not None and ra in regs and rb in regs,"exact arithmetic word")
        if dst==0:
            req(j==len(words)-2 and (optimized or (op==5 and ra==31)),"final x0 arithmetic")
        else:req(dst in (9,10,11) and ra!=31 and rb!=31,"closed pure arithmetic registers")
        regs[dst]=expr(op,regs[ra],regs[rb]);records.append((op,dst,ra,rb))
    raise ValueError("RET absent")
class Solver:
    def __init__(self):
        p=Path("/lib/x86_64-linux-gnu/libz3.so.4");self.pin=psha(p);req(self.pin=="7accc397d4ac387468b09489bdaff9d82bfac4ca6a7e339b8fbb2167edf9c1c0","exact system Z3")
        z=self.z=ctypes.CDLL(str(p));z.Z3_get_full_version.restype=ctypes.c_char_p;self.version=z.Z3_get_full_version().decode()
        z.Z3_mk_config.restype=ctypes.c_void_p;z.Z3_mk_context.argtypes=[ctypes.c_void_p];z.Z3_mk_context.restype=ctypes.c_void_p
        z.Z3_del_config.argtypes=[ctypes.c_void_p];z.Z3_del_context.argtypes=[ctypes.c_void_p];z.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];z.Z3_eval_smtlib2_string.restype=ctypes.c_char_p
    def proof(self,got,want):
        q=("(set-logic QF_BV)\n(set-option :timeout 10000)\n"+"".join(f"(declare-const {x} (_ BitVec 64))\n" for x in "abcd")+f"(assert (not (= {got} {want})))\n(check-sat)\n").encode()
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
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",required=True,type=Path);p.add_argument("--tool-root",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    root=a.source_root.resolve();tool=a.tool_root.resolve();out=a.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
    from hepta.hia_machine_aarch64_elf import write_elf_object
    from tools.qualify_hia_aarch64_main import EMIT_CHILD
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],timeout=20).decode().strip()
    req(git("rev-parse","HEAD")==HEAD and git("rev-parse","HEAD^{tree}")==TREE,"exact historical root")
    req(psha(root/"tools/qualify_hia_aarch64_main.py")=="4407393a660792d15e6a9d2537b0493add3528d06e57af419d325cfc97b279d9","stock emitter")
    pins={"report.json":"03027d10b3ffa2ae87027ad75804d293155bff684802c7663daabf8ba9a02889","readback.json":"6aee9dac906e9677853ba459ff626ff398f9a3436b3b8a4c8134672b6bf3092a","fixture-manifest.json":"9ba916db69582c478193a401b13e98eb64467c26437e40372d509b7ecd9f781a","fixtures.json.gz":"becab441129dedb3b199ce3e76028f2a28cb4cdaff8b4cdb61c29a178a0276d9","manifest.json":"6076443a450a4d829b66d105238d95c23884643d173af5abdebd46d6e421f5a4","raw-0000-0061.json.gz":"52b25ef7376d5b8a04c94a6f1da3d80bbb2a485792f7427d2b25c99098aa18d9"}
    inp=H/"inputs";req(all(psha(inp/n)==h for n,h in pins.items()),"exact #1783 receipt pins")
    report=json.loads((inp/"report.json").read_bytes());rb=json.loads((inp/"readback.json").read_bytes());req(len(rb["runs"])==2 and rb["runs"][0]==rb["runs"][1] and rb["runs"][0]["report_sha256"]==pins["report.json"] and rb["runs"][0]["actual_descriptors"]==35,"two exact repeat receipt identities")
    manifest=json.loads((inp/"fixture-manifest.json").read_bytes());raw=gzip.decompress((inp/"fixtures.json.gz").read_bytes());req(sha(raw)==manifest["raw_sha256"] and manifest["gzip_sha256"]==pins["fixtures.json.gz"],"archive identity")
    archive={n:base64.b64decode(v,validate=True) for n,v in json.loads(raw).items()};req(set(archive)=={x["path"] for x in manifest["files"]},"exact archive inventory")
    for x in manifest["files"]:req(len(archive[x["path"]])==x["bytes"] and sha(archive[x["path"]])==x["sha256"],"fixture exact member")
    req(sha(archive["controls.json"])==report["controls_sha256"],"exact native descriptor controls")
    ctrl=json.loads(archive["controls.json"]);tm=json.loads((inp/"manifest.json").read_bytes());entry,=[x for x in tm["chunks"] if x["key"]=="raw"]
    tr=gzip.decompress((inp/"raw-0000-0061.json.gz").read_bytes());req(sha(tr)==entry["raw_sha256"] and len(tr)==entry["raw_bytes"] and tm["original_raw_sha256"]==report["raw_trace_sha256"],"exact raw source event provenance")
    trace=json.loads(tr);req(len(trace)==61 and len(ctrl["sources"])==35,"exact unique raw repeat scope")
    cases=[];map_spans=0;typed_count=0
    for s in ctrl["sources"]:
        name=s["name"];source=archive[name+".hepta"];row=trace[s["raw_id"]];native=s["native_descriptor"]
        req(bytes.fromhex(row["raw_hex"])==source and sha(source)==s["source_sha256"]==row["source_sha256"] and row["actual_rows"]==native["actual_row_count"] and not row["partial_discarded"],"actual original native source binding")
        actual=native["actual_descriptor"];last=s["actual_typed_queries"][-1];req(last["query"]=="descriptor_word" and last["actual_result"]==actual,"actual emitted typed descriptor, not host substitute");typed_count+=len(s["actual_typed_queries"])
        c,mp=assemble_program_with_map(source);req(c.canonical_bytes==archive[name+".core.json"] and c.sha256==s["core_sha256"] and mp==s["ordinary_source_map"],"fresh ordinary exact source/Core/map")
        symbol,oracle,rows,ret=ordinary(c);req(actual==oracle==s["ordinary_descriptor_oracle"],"ordinary typed descriptor oracle compares only")
        ne=row["name_events"];f=c.as_dict()["functions"][0];req(source[ne["2"]["start"]:ne["2"]["end"]].decode()==symbol==source[ne["3"]["start"]:ne["3"]["end"]].decode() and source[ne["8"]["start"]:ne["8"]["end"]].decode()==f["entry"]==source[ne["9"]["start"]:ne["9"]["end"]].decode(),"exact native header spans")
        m={x["path"]:x for x in mp["nodes"]};pre="/functions/0";blk=pre+"/blocks/0";paths=["/module"]+[pre+f"/params/{j}" for j in range(4)]+([blk+f"/params/{j}" for j in range(4)] if "10" in ne else [])
        for j,o in enumerate(f["blocks"][0]["ops"]):paths+=[blk+f"/ops/{j}/out/0"]+[blk+f"/ops/{j}/args/{k}" for k in range(len(o["args"]))]
        paths+=[blk+"/term/values/0"];req(sorted((m[path]["byte_start"],m[path]["byte_end"]) for path in paths)==sorted((z["start"],z["end"]) for k,z in ne.items() if k not in ("2","3","8","9")),"complete original native typed-name interval comparison")
        map_spans+=len(paths);cases.append({"name":name,"symbol":symbol,"source_sha256":s["source_sha256"],"core_sha256":c.sha256,"actual_descriptor":actual,"rows":rows,"ret":ret,"native_raw_id":s["raw_id"]})
    req(not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),"fresh output capacity");out.mkdir()
    usr=tool/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";gcc=usr/"bin/aarch64-linux-gnu-gcc-14";qemu=usr/"bin/qemu-aarch64"
    tools={gcc:"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131",usr/"bin/aarch64-linux-gnu-ld.bfd":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a",lib/"libc.a":"804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812",usr/"lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a":"60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50",qemu:"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
    req(all(psha(x)==h for x,h in tools.items()),"pinned rootless tools")
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_","PYTHON"))};crossenv=dict(env,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    base=[str(gcc),"--sysroot="+str(tool),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib)]
    def call(cmd,timeout=30,e=crossenv):
        z=subprocess.run(cmd,env=e,capture_output=True,check=True,timeout=timeout);req(not z.stderr,"tool diagnostic");return z.stdout
    abi=out/"abi.o";call(base+["-c",str(H/"abi.S"),"-o",str(abi)])
    planobs=out/"plan-observe.o";call(base+["-O2","-Wall","-Wextra","-Werror","-DPLAN_MODE","-c",str(H/"observe.c"),"-o",str(planobs)])
    observers={}
    for i,symbol in enumerate(sorted({c["symbol"] for c in cases})):
        req(symbol.isascii() and symbol.isidentifier(),"exact C-compatible original symbol")
        header=out/f"subject{i}.h";header.write_text("extern uint64_t "+symbol+"(uint64_t,uint64_t,uint64_t,uint64_t);\nstatic const uintptr_t funcs[]={(uintptr_t)"+symbol+"};\n")
        observer=out/f"subject{i}.o";call(base+["-O2","-Wall","-Wextra","-Werror",'-DSUBJECT_HEADER="'+str(header)+'"','-c',str(H/"observe.c"),"-o",str(observer)]);observers[symbol]=observer
    solver=Solver();reports=[];target_rows=[];planner_reports=[];query_proofs=[]
    def link_run(label,obj,fixture,observer,anchor,n,capture=False):
        exe=out/(label+".observer");linkfile=out/(label+".link.json");objsha=psha(obj);fixture_sha=psha(fixture)
        call(base+["-static","-Wl,-z,noexecstack,--no-relax",str(observer),str(abi),str(obj),"-o",str(exe)])
        call([sys.executable,"-B",str(H/"verify_link.py"),str(obj),str(exe),str(linkfile),objsha,anchor],15,env)
        link=json.loads(linkfile.read_bytes());req(psha(exe)==link["linked_executable_sha256"],"actual link identity")
        command=[str(qemu),"-cpu","max",str(exe),str(fixture),str(link["linked_text_file_offset"]),str(link["text_bytes"]),str(link["tree_symbol_offset"]),str(n)]
        start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        ready=b"";released=False;host=None;failure=None
        try:
            ready=readiness(proc,start+5)
            if ready==b"READY exact guest caps\n":
                host=host_caps(proc.pid);released=True
            stdout,stderr=proc.communicate(b"Y" if released else b"",timeout=max(.1,20-(time.monotonic()-start)))
        except (subprocess.TimeoutExpired,OSError,ValueError,StopIteration) as error:
            failure=type(error).__name__;proc.kill();stdout,stderr=proc.communicate(timeout=5)
        finally:
            if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        (out/(label+".stdout")).write_bytes(ready+stdout);(out/(label+".stderr")).write_bytes(stderr)
        marker=f"PASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n".encode()
        payload=stdout[:8*n] if capture else b"";tail=stdout[8*n:] if capture else stdout
        passed=proc.returncode==0 and released and host is not None and not stderr and tail==marker and (not capture or len(payload)==8*n)
        gate={"subject":label,"actual_status":"PASS" if passed else "REFUSED","requested_native_calls":n,"fixture_sha256":fixture_sha,"actual_host_caps":host,"actual_guest_ready":ready==b"READY exact guest caps\n","released":released,"actual_exit":proc.returncode,"failure":failure,"stdout_sha256":sha(ready+stdout),"stderr_sha256":sha(stderr),"static_link":link}
        save(out/(label+".gate.json"),gate)
        req(passed,(label,proc.returncode,stderr,tail))
        req(psha(obj)==objsha and psha(fixture)==fixture_sha and psha(exe)==link["linked_executable_sha256"],"observed source/linked image unchanged")
        return payload,{"subject":label,"native_calls":n,"fixture_sha256":fixture_sha,"actual_host_caps":host,"actual_guest_caps_before_calls":True,"actual_exit":proc.returncode,"actual_terminal":marker.decode(),"actual_stdout_sha256":sha(ready+stdout),"actual_capture_sha256":sha(payload) if capture else None,"static_link":link}
    valid={c["actual_descriptor"] for c in cases};invalid={0,7<<2}
    for c in cases:
        desc=c["actual_descriptor"];rows=c["rows"];invalid.update((desc|(1<<(5+16*len(rows))),(desc&~(15<<5))|(15<<5),(desc&~(7<<9))|(7<<9),desc|(1<<15) if rows[0][0]<=6 else (desc&~(7<<15))|(7<<15)))
    invalid-=valid
    queries=[(c["actual_descriptor"],q) for c in cases for q in range(10)]+[(d,q) for d in sorted(invalid) for q in (0,1)]
    rng=random.Random(20261224);inputs=[(x,y,0x123456789abcdef0,MASK) for x,y in itertools.product((0,1,2,1<<63,MASK),repeat=2)]+[tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(32)]
    for variant,source,source_sha,core_pin in (
        ("baseline","conditional_dag_a64.hepta","638337274e863a351b0deb78ea7aaabc13135d0bb4d1aea243d7c817f544412e","3726b33bca411283e979ae7d1963efb0f9877b4efba6d59d9ded47d6cd9cdd4e"),
        ("dependency","conditional_dependency_a64.hepta","64804432f628d50da7cfc20d0fdc2c61ff0e89a91c1790106f1cce414b0fda98","d42ec6549fa93402fe4915998c0feb6e0443c2c5abb87d11470948576c20f4d1")):
        req(psha(H/source)==source_sha,"exact planner source");checked=assemble_program((H/source).read_bytes())
        if core_pin:req(checked.sha256==core_pin,"exact prior planner Core")
        d=out/variant;d.mkdir();(d/"core.json").write_bytes(checked.canonical_bytes)
        emit_env=dict(env,PYTHONPATH=str(root),PYTHONDONTWRITEBYTECODE="1")
        call([sys.executable,"-B","-c",EMIT_CHILD,str(d),"[]"],60,emit_env)
        repeat=d/"repeat";repeat.mkdir();(repeat/"core.json").write_bytes(checked.canonical_bytes);call([sys.executable,"-B","-c",EMIT_CHILD,str(repeat),"[]"],60,emit_env)
        meta=json.loads((d/"object.json").read_bytes());req(meta==json.loads((repeat/"object.json").read_bytes()) and (d/"core.o").read_bytes()==(repeat/"core.o").read_bytes() and meta["external_object_compiler_or_assembler"] is False,"actual same stock object repeated")
        fixture=d/"planner.fixture";fixture.write_bytes(b"HIACOND1"+struct.pack("<QQ",len(queries),1)+b"".join(struct.pack("<QQ",*q) for q in queries))
        payload,pr=link_run(variant+"_planner",d/"core.o",fixture,planobs,"plan_word",len(queries),True)
        (d/"actual_guest_plan_results.bin").write_bytes(payload);values=list(struct.unpack("<"+"Q"*len(queries),payload));results={}
        for q,v in zip(queries,values):
            req(q not in results or results[q]==v,"repeat descriptor exact guest result");results[q]=v
        req(all(results[(x,q)]==0xffffffff for x in invalid for q in (0,1)),"actual guest invalid descriptor refusal")
        pr.update(stock_object=meta,actual_guest_words_from_capture=True,invalid_descriptors=len(invalid));planner_reports.append(pr);save(out/"partial_planners.json",planner_reports)
        for index,c in enumerate(cases):
            desc=c["actual_descriptor"];n=results[desc,0];req((2 if variant=="baseline" else 1)<=n<=8,"original native word cap")
            words=[results[desc,q] for q in range(1,n+1)];req(all(results[desc,q]==0xffffffff for q in range(n+1,10)),"actual guest end selectors")
            got,decoded=decode(words,variant=="dependency");want=expected_expr(c["rows"],c["ret"])
            status,proof=solver.proof(got,want);req(status=="unsat",(variant,c["name"],status))
            (d/f"{index}.smt2").write_bytes(proof);query_proofs.append({"variant":variant,"name":c["name"],"result":status,"query_sha256":sha(proof)})
            # The target object contains only actual captured QEMU words,
            # retaining the original ordinary public function identifier.
            code=b"".join(struct.pack("<I",w) for w in words);obj=d/f"{index}.o";obj.write_bytes(write_elf_object(code,[{"name":c["symbol"],"offset":0,"size":len(code),"global":True}],[]))
            fix=d/f"{index}.fixture";vals=[(0,*v,0,numeric(c["rows"],c["ret"],v)) for v in inputs];fix.write_bytes(b"HIADAGA1"+struct.pack("<QQ",len(vals),1)+b"".join(struct.pack("<7Q",*r) for r in vals))
            _,actual=link_run(variant+"_"+str(index),obj,fix,observers[c["symbol"]],c["symbol"],len(vals))
            target_rows.append({**c,"variant":variant,"actual_guest_words":words,"actual_word_sha256":sha(code),"decoded":decoded,"proof":"unsat","proof_sha256":sha(proof),"actual":actual});save(out/"partial_targets.json",target_rows)
        print(variant,"PASS",len(cases),flush=True)
    req(all(psha(inp/n)==h for n,h in pins.items()) and all(psha(x)==h for x,h in tools.items()),"post pins")
    result={"schema":"hepta.audit.1783.conditional.a64.actual-forward.v1","exact_source_parent":HEAD,"exact_source_tree":TREE,"exact_1783_receipt_pins":pins,"unique_descriptors":35,"original_repeated_receipts":2,"ordinary_map_spans":map_spans,"actual_prior_typed_native_queries_bound":typed_count,"original_refusals_preserved":{"raw":len(ctrl["negative_raw"]),"semantic":len(ctrl["semantic_controls"]),"malformed":len(ctrl["explicit_invalid"])},"planner_reports":planner_reports,"targets":target_rows,"all_input_actual_proofs":query_proofs,"solver":{"sha256":solver.pin,"version":solver.version,"timeout_ms":10000},"actual_a64_guest_target_ABI_calls":sum(x["actual"]["native_calls"] for x in target_rows),"actual_a64_guest_planner_queries":sum(x["native_calls"] for x in planner_reports),"tool_pins":{str(x.relative_to(tool)):h for x,h in tools.items()},"host_native_object_producer":True,"host_target_word_selection":False,"actual_A64_guest_word_capture":True,"physical_A64":False,"default_changed":False,"production":False}
    save(out/"report.json",result);print(json.dumps({k:v for k,v in result.items() if k not in ("planner_reports","targets","all_input_actual_proofs")},sort_keys=True))
if __name__=="__main__":main()
