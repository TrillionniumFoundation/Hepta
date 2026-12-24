"""Exact original finite authored ARM64 helper Core -> actual stock A64 host object."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
from codegen_custody import argument,enter_source,verify_checkout,owner_guard
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
HEAD="50fa70272c8f5528172b644b21d3d5630890e451";TREE="7525e5bbc2edd81efe5c127950244954aa06df04"
ROLES={"arm64_scalar_packet":("2cf96f2183d454ebafffd79cef19e1292a2b1fa100723e09791fa1fdfa25a897","275c80f250ef7fe298a0afbba8a18e28298e3cd70b27e1a7848758f69975b37d","5f8ed628c824d5749d91b74dbc31aa983fc0012565e00e295969f3bca965df1b"),
"arm64_scalar_lowering":("7971dda45b7e752beb01ed40e035757ee5ffbee8d7f189171b7450f2b76bbeaf","0faee5e8508156528ed5ee6d38ba26987a16c82721e2851910d44e07b61c1e9e","fb6df6ff250ae0748ca3f3222e938db6576380cd08cb874daeabba446af28d8e"),
"arm64_object_container":("bd5c8eeaa9afd8bcea54049acc9c0474bd63f5d4c44485c742d30bc5837736c6","fd156c076f04adfa4a6df382193aae175bcbb25e022144e60a16ec74bbe4d589","1384502644942a8bb290b3d12679a91b8edd24e0f549d444daa8fdc39a9b67a2")}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("checkout","tool-root","output"):a.add_argument("--"+k,type=Path,required=True)
    argument(a)
    n=a.parse_args();repo=n.checkout.resolve();out=n.output.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    identity=enter_source(repo,n.source_profile)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
    root=n.tool_root.resolve();usr=root/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";ld=usr/"bin/aarch64-linux-gnu-ld";gcc=usr/"bin/aarch64-linux-gnu-gcc-14"
    assert (sha(ld.read_bytes()),sha(gcc.read_bytes()),sha((lib/"libc.so.6").read_bytes()))==("bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a","fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131","ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac")
    out.mkdir();rep=[];env=dict(os.environ,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu"))
    def run(label,args):
        z=subprocess.run(args,capture_output=True,env=env,timeout=60);(out/(label+".stdout")).write_bytes(z.stdout);(out/(label+".stderr")).write_bytes(z.stderr);assert z.returncode==0 and not z.stdout and not z.stderr
    vers=out/"exports.map";vers.write_text("{ global: f0; local: *; };\n")
    expected_dsos={"arm64_scalar_packet":"1ceb46f5c28a2f5873117684289e58e93381883de15b1efabd30a5b32abdef21","arm64_scalar_lowering":"14c59ec516c99b637389ff47159fd02954803b971a1260e4c5a7f02559dfd805","arm64_object_container":"7ce773fb37f10a564387f722839ba7419a3bdcc99fd606439661ae338088b374"}
    for role,(source,core,object_sha) in ROLES.items():
        owner_guard()
        raw=(repo/"examples/hia_bootstrap"/(role+".hepta")).read_bytes();assert sha(raw)==source;p=assemble_program(raw);assert p.sha256==core
        image=emit_program_aarch64_direct(p,foreign_buffer_exports=(("f0",1<<20),));assert image.sha256==object_sha
        obj=out/(role+".o");compile_program_aarch64_direct(image,program=p,output=obj)
        dso=out/(role+".so")
        run(role+"-link",[str(ld),"-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--version-script",str(vers),"-soname",role+".so","-rpath-link",str(lib),str(obj),str(lib/"libc.so.6"),"-o",str(dso)])
        assert sha(obj.read_bytes())==object_sha and sha(dso.read_bytes())==expected_dsos[role];owner_guard()
        d=p.as_dict();rep.append({"role":role,"source_sha256":source,"core_sha256":core,"actual_object_sha256":sha(obj.read_bytes()),"actual_object_bytes":len(obj.read_bytes()),"actual_dso_sha256":sha(dso.read_bytes()),"actual_dso_bytes":len(dso.read_bytes()),"actual_text_sha256":sha(image.text_bytes),"actual_text_bytes":len(image.text_bytes),"functions":len(d["functions"]),"blocks":sum(len(f["blocks"]) for f in d["functions"]),"ops":sum(len(b["ops"]) for f in d["functions"] for b in f["blocks"]),"stock_foreign_manifest":[list(x) for x in image.foreign_buffer_exports],"stock_exports":list(image.exports)})
    asm=HERE.parent/"hia_linux_arm64_ndu_emulated_20261224/observer.S";observer=out/"observer"
    assert sha(asm.read_bytes())=="46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b" and sha((HERE/"observer.c").read_bytes())=="e781fccabf9bbba557dfbd23ba5cce13315cc9299b5c5d91b4182f19d0ce6011"
    if n.source_profile=="historical-1549":
        run("observer",[str(gcc),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib),"-O2","-fPIE","-pie","-Wall","-Wextra","-Werror","-Wl,-z,noexecstack,-z,relro,-z,now",str(HERE/"observer.c"),str(asm),"-o",str(observer),"-ldl"])
    else:
        common=[str(gcc),"--sysroot="+str(root),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib)]
        co=out/"observer-c.o";ao=out/"observer-s.o"
        run("observer-c",common+["-O2","-fPIE","-Wall","-Wextra","-Werror","-c",str(HERE/"observer.c"),"-o",str(co)])
        run("observer-s",common+["-fPIE","-c",str(asm),"-o",str(ao)])
        run("observer",common+["-pie","-Wl,-z,noexecstack,-z,relro,-z,now",str(co),str(ao),"-o",str(observer),"-ldl"])
    owner_guard();assert verify_checkout(repo,n.source_profile)==identity
    report={"source_commit":identity["source_head"],"source_tree":identity["source_tree"],"source_contract_sha256":identity["contract_sha256"],"source_members":identity["source_files"],"selected_source_identity":identity,"actual_helpers":rep,"observer_sha256":sha(observer.read_bytes()),"observer_c_sha256":sha((HERE/"observer.c").read_bytes()),"observer_assembly_sha256":sha(asm.read_bytes()),"no_source_change":True,"production":False}
    (out/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
