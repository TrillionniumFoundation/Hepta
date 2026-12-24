"""Actual existing stock pure CFG/calls, explicit selected closure and no backend changes."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,select,shutil,struct,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from cfg_custody import argument,enter_source,verify_checkout,owner_guard,helper_identity,read_ready,ORIGINAL_CORE,ORIGINAL_OBJECT,ORIGINAL_ELF
from resource_all_probe import host_limits,setup
sha=lambda b:hashlib.sha256(b).hexdigest()
TREE="34da867f25882b8562377ec213132a8eafcccb3e";HEAD="bca8590b310e795c38eca7c2dd2e3c5877118846"
EXPORTS={"edge_swap","tuple_call","call_nine","nine_arguments","bool_gate","scalar_mix"}
CLOSURE=EXPORTS|{"pair","no_result"}
TOOLS={"aarch64-linux-gnu-ld":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","aarch64-linux-gnu-gcc-14":"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","qemu-aarch64":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
PACKET_DSO="1ceb46f5c28a2f5873117684289e58e93381883de15b1efabd30a5b32abdef21"
PACKET_OBSERVER="36c9e9ae891bea346fabed223a69eb59563e451106394ee09f0f571fbf5e218f"
GLIBC="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
LOADER="393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"
def caprun(command,out,environment):
    start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment,preexec_fn=setup);host=None;ready=b"";released=False
    try:
        ready=read_ready(proc,start+5)
        if ready==b"ORIGINAL_RESOURCE_GATES_READY\n":
            host=host_limits(proc.pid);released=all(v["exact"] for v in host.values())
        o,e=proc.communicate(input=b"Y" if released else b"",timeout=max(0.1,20-(time.monotonic()-start)))
    except (subprocess.TimeoutExpired,OSError,StopIteration):
        proc.kill();o,e=proc.communicate(timeout=5)
    (out/"guest.stdout").write_bytes(ready+o);(out/"guest.stderr").write_bytes(e)
    gate={"actual_exit":proc.returncode,"actual_guest_ready":ready==b"ORIGINAL_RESOURCE_GATES_READY\n","actual_host_limits":host,"released":released,"stdout_sha256":sha(ready+o),"stderr_sha256":sha(e)}
    (out/"gate.json").write_text(json.dumps(gate,indent=2,sort_keys=True)+"\n")
    assert proc.returncode==0 and released and not e
    return o,gate
def audit(objraw,elfraw):
    from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed
    obj=Elf(objraw,1);elf=Elf(elfraw,2)
    assert set(obj.defs)<=set(elf.defs)
    rel=obj.relocs(".rela.text",obj.symbols) if ".rela.text" in obj.by_name else {}
    matches=set();spans=[];edges=[]
    for name,(val,size,_,_) in sorted(obj.defs.items()):
        linked,lsize,_,_=elf.defs[name];assert lsize==size
        a=bytearray(obj.body(name));b=bytearray(elf.body(name));local=[]
        for off,(kind,target,addend) in sorted(rel.items()):
            if not val<=off<val+size:continue
            i=off-val;assert kind==283 and addend==0 and a[i:i+4]==b"\0\0\0\x94"
            word=struct.unpack_from("<I",b,i)[0];assert word>>26==37 and target in elf.defs and (target in obj.defs or target=="abort")
            assert linked+i+4*signed(word&0x3ffffff,26)==elf.defs[target][0]
            b[i:i+4]=a[i:i+4];matches.add(off);local.append({"offset":i,"target":target})
        assert a==b
        spans.append({"symbol":name,"bytes":size,"object_sha256":sha(bytes(a)),"linked_sha256":sha(elf.body(name)),"calls":local})
    assert matches==set(rel) and all(h[0] not in (2,3) and not(h[0]==1 and h[1]&3==3) for h in elf.phdrs)
    assert [h[1] for h in elf.phdrs if h[0]==0x6474e551]==[6]
    return {"actual_exact_spans":spans,"actual_call_relocations":len(matches),"all_nonrelocation_bytes_equal":True,"no_rwx_or_dynamic_interpreter":True,"nonexec_stack":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tool-root",type=Path,required=True);p.add_argument("--helpers",type=Path,required=True);p.add_argument("--output",type=Path,required=True);argument(p,ROOT);a=p.parse_args();out=a.output.resolve();root=a.tool_root.resolve();helpers=a.helpers.resolve();repo=a.checkout.resolve()
    identity=enter_source(repo,a.source_profile);helper=helper_identity(repo,helpers,a.helper_profile)
    from tools.hia_aarch64_main_fixtures import scenarios,driver,LINKER_SCRIPT
    from tools.qualify_hia_aarch64_main import EMIT_CHILD
    from hepta.hia_program import verify_program,execute_program
    from hepta.hia_json_decode_native import arena_sizes
    from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
    assert platform.machine()=="x86_64" and not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024;assert avail>=1<<30
    tool={k:root/"usr/bin"/k for k in TOOLS};assert all(sha(tool[k].read_bytes())==v for k,v in TOOLS.items())
    out.mkdir();spec=next(s for s in scenarios() if s["name"]=="scalar-abi-multi")
    full=spec["document"];doc={**full,"exports":sorted(EXPORTS),"functions":[f for f in full["functions"] if f["name"] in CLOSURE]}
    assert {f["name"] for f in doc["functions"]}==CLOSURE
    rows=[r for r in spec["rows"] if r["name"] in EXPORTS];assert len(rows)==15
    checked=verify_program(doc);raw=checked.canonical_bytes;assert sha(raw)==ORIGINAL_CORE
    for r in rows:
        answer=execute_program(checked,r["name"],r["arguments"],max_steps=4096)
        assert answer["status"]=="returned" and answer["values"]==[r["expected"]]
    (out/"core.json").write_bytes(raw)
    (out/"original-selected-fixture.json").write_text(json.dumps({"document":doc,"rows":rows},indent=2,sort_keys=True)+"\n")
    call,_=driver(doc,rows,[0,0,0,0],kind=spec["runtime"]);(out/"caller.c").write_text(call);(out/"link.ld").write_text(LINKER_SCRIPT)
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"));guest_env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))};cross=root/"usr/aarch64-linux-gnu";base=[str(tool["aarch64-linux-gnu-gcc-14"]),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(root/"usr/lib/gcc-cross/aarch64-linux-gnu/14")+"/"]
    def run(label,cmd,timeout=35,env=env):
        z=subprocess.run(cmd,cwd=out,capture_output=True,env=env,timeout=timeout);(out/(label+".stdout")).write_bytes(z.stdout);(out/(label+".stderr")).write_bytes(z.stderr);assert z.returncode==0,(label,z.returncode,z.stderr.decode(errors="replace"))
    emit_env=dict(guest_env,PYTHONPATH=str(repo),PYTHONDONTWRITEBYTECODE="1")
    run("emit",[sys.executable,"-B","-c",EMIT_CHILD,str(out),"[]"],60,emit_env)
    meta=json.loads((out/"object.json").read_bytes());obj=(out/"core.o").read_bytes();assert sha(obj)==meta["object_sha256"]==ORIGINAL_OBJECT and meta["external_object_compiler_or_assembler"] is False
    flags=["-ffixed-x18","-mgeneral-regs-only","-ffreestanding","-nostdinc","-fno-builtin","-fno-stack-protector","-fno-pie","-fno-asynchronous-unwind-tables","-fno-unwind-tables","-O2","-Wall","-Wextra","-Werror","-std=c11"]
    gate=HERE.parent/"hia_arm64_guest_scalar_execution_20261224/resource_gate.c";assert sha(gate.read_bytes())=="af74436a8f572939d9e047ef78ff103ca6de6f268e72586b9f9f0cb6983bffec"
    assert sha((HERE/"entry.c").read_bytes())=="ca506aa5a90f8810abda39ebe3fec471b75387a191c525dcb11857a6716d47f0" and sha((HERE/"entry.S").read_bytes())=="36950134bcdef29580e88b67f281010464a945a6727fe183ebfc34259e625497"
    run("caller",base+flags+["-D_start=stock_start","-c","caller.c","-o","caller.o"])
    run("timer",base+flags+["-c",str(HERE/"entry.c"),"-o","entry-c.o"])
    run("gate",base+flags+["-c",str(gate),"-o","gate.o"])
    run("entry",base+["-c",str(HERE/"entry.S"),"-o","entry-s.o"])
    elf=out/"program.elf";run("link",[str(tool["aarch64-linux-gnu-ld"]),"-m","aarch64linux","-static","-z","noexecstack","-z","max-page-size=65536","-T","link.ld","core.o","caller.o","entry-c.o","gate.o","entry-s.o","-o",str(elf)],45)
    image=elf.read_bytes();assert len(image)==9392 and sha(image)==ORIGINAL_ELF;owner_guard();assert verify_checkout(repo,a.source_profile)==identity;link=audit(obj,image);(out/"link-audit.json").write_text(json.dumps(link,indent=2,sort_keys=True)+"\n")
    o,gate_report=caprun([str(tool["qemu-aarch64"]),"-cpu","max",str(elf)],out,guest_env)
    expected=["HIA_DIRECT_AARCH64 case "+str(i)+" "+str(int(r["expected"])&((1<<64)-1)) for i,r in enumerate(rows)]+["HIA_AARCH64 resources 0 0 0 0"]
    assert o.decode().splitlines()==expected and elf.read_bytes()==image and (out/"core.o").read_bytes()==obj
    report={"exact_source_parent":identity["source_head"],"exact_source_tree":identity["source_tree"],"selected_source_identity":identity,"selected_helper_identity":helper,"original_full_fixture_schema":full["schema"],"selected_functions_original_bodies_unchanged":sorted(CLOSURE),"original_stock_rows":rows,"core_sha256":sha(raw),"core_object_sha256":sha(obj),"linked_elf_sha256":sha(image),"linked_elf_bytes":len(image),"actual_target_calls":len(rows),"actual_original_stock_expected_lines":expected,"actual_original_all_guest_host_limits":True,"actual_gate":gate_report,"actual_link_audit":link,"physical_arm64":False,"full_abi_verifier":False,"production":False}
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({"actual_stock_calls":len(rows),"actual_link_spans":len(link["actual_exact_spans"]),"actual_call_relocations":link["actual_call_relocations"],"actual_limited_exit":gate_report["actual_exit"],"elf_sha256":sha(image)},sort_keys=True),flush=True)
    # Valid semantic v8 Core derivatives of the exact stock bodies. The
    # authored HIALOW01 protocol is a different closed representation owner.
    q=tool["qemu-aarch64"];prefix=cross;dso=helpers/"arm64_scalar_packet.so";observer=helpers/"observer";libc=prefix/"lib/libc.so.6";loader=prefix/"lib/ld-linux-aarch64.so.1"
    assert (sha(dso.read_bytes()),sha(observer.read_bytes()),sha(libc.read_bytes()),sha(loader.read_bytes()))==(PACKET_DSO,helper["observer"],GLIBC,LOADER)
    refusal_rows=[]
    from tools.qualify_hia_macos_arm64_scalar import fixtures
    examples=[("multi-block-edge-swap",{"schema":"hepta.hia.program.v8","module":"profile_boundary", "functions":[f for f in doc["functions"] if f["name"]=="edge_swap"]}),
              ("multi-function-call",{"schema":"hepta.hia.program.v8","module":"profile_boundary","functions":[f for f in doc["functions"] if f["name"] in {"tuple_call","pair","no_result"}],"exports":["tuple_call"]}),
              ("nine-argument-mixed-types",{"schema":"hepta.hia.program.v8","module":"profile_boundary","functions":[f for f in doc["functions"] if f["name"]=="nine_arguments"]}),
              ("bool-operations",{"schema":"hepta.hia.program.v8","module":"profile_boundary","functions":[f for f in doc["functions"] if f["name"]=="bool_gate"]}),
              ("signed-checked-select",{"schema":"hepta.hia.program.v8","module":"profile_boundary","functions":[f for f in doc["functions"] if f["name"]=="scalar_mix"]}),
              ("original-positive-control",fixtures()[0]["document"])]
    for name,derivative in examples:
        core=verify_program(derivative);b=core.canonical_bytes;f=out/name;f.mkdir();source=f/"input.bin";source.write_bytes(b);raw_out=f/"output.bin";ws=f/"workspace.bin";w,key=arena_sizes(len(b),CORE_MAX_NODES,CORE_MAX_DEPTH);c=max(MAX_PACKET_BYTES,key);assert 0<c<=1<<20 and 0<w<=1<<20
        o,g=caprun([str(q),"-cpu","max","-L",str(prefix),"-E","LD_LIBRARY_PATH=/lib",str(observer),str(dso),str(source),str(raw_out),str(ws),str(c),str(w),"0","0",str(libc)],f,guest_env)
        actual=json.loads(o);status=actual["core_u32"];assert source.read_bytes()==b and raw_out.stat().st_size==c and ws.stat().st_size==w and actual["abi_status"]==0 and actual["actual_abi_guards"] and actual["x18_unchanged"] and actual["source_unchanged"] and actual["loaded_hia_glibc_before_after"] and actual["actual_original_numeric_process_bounds"]
        if name=="original-positive-control":
            assert status==3216
        else:assert status==0xfffffffb
        refusal_rows.append({"case":name,"canonical_core_sha256":sha(b),"core_bytes":len(b),"actual_status":status,"output_sha256":sha(raw_out.read_bytes()),"workspace_sha256":sha(ws.read_bytes()),"actual_exact_resource_gate":True,"actual_abi_guards":True,"actual_source_unchanged":True,"actual_stdout_sha256":g["stdout_sha256"],"semantic_core_verified":True,"original_profile_target_execution":False})
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity and helper_identity(repo,helpers,a.helper_profile)==helper
    assert all(sha(tool[k].read_bytes())==v for k,v in TOOLS.items())
    report["actual_authored_packet_boundary"]=refusal_rows
    (out/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({"actual_authored_profile_rows":refusal_rows},sort_keys=True))
if __name__=="__main__":main()
