"""Attempt exact authored projection via original historical B3; retain genuine receipt."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,sys,subprocess
def sha(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    p=argparse.ArgumentParser()
    for n in ("source-root","compiler","cold-report","projection-source","output"):p.add_argument("--"+n,required=True,type=Path)
    a=p.parse_args();root=a.source_root.resolve();sys.path.insert(0,str(root))
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.qualify_hia_selfhost import compile_stage,invoke,NO_SPACE,observe_native_tool
    def git(*s):return subprocess.check_output(["git","-C",str(root),*s],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical #1702")
    compiler=a.compiler.resolve();c=compiler.read_bytes();cold=a.cold_report.read_bytes()
    req(sha(c)=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96","exact admitted historical B3")
    req(sha(cold)=="90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5","exact historical cold receipt")
    sources=admit_cold_build(c,cold);src=a.projection_source.read_bytes()
    req(sha(src)=="9a87b0043e4f016fe0dadcfa4674c5f27e319b8808e08a4edf7633fdc7b57068","exact #1851 projection")
    out=a.output.resolve();out.mkdir(exist_ok=False)
    image,r=compile_stage(out,"position-projection",compiler,src,output_extension=".o")
    repeat,r2=compile_stage(out,"repeat",compiler,src,output_extension=".o")
    raw=image.read_bytes();req(raw==repeat.read_bytes() and r["produced_sha256"]==r2["produced_sha256"]==sha(raw),"two exact B3 objects")
    short,_=invoke(out,"short",compiler,src,capacity=len(raw)-1)
    req(short["status"]=="returned" and short["core_u32"]==NO_SPACE and short["output_unchanged"] and short["source_unchanged"],"original no-space transactional behavior")
    linked=out/"position-projection.so"
    link=observe_native_tool(out,"link","ld",["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--build-id=none",image,"-o",linked])
    from hepta.hia_safe_core_elf import _ELF
    eo,el=_ELF(raw,1),_ELF(linked.read_bytes(),3);text=eo.section(".text")["data"]
    req(text==el.section(".text")["data"] and not any(x["type"] in (4,9) and x["size"] for x in eo.sections+el.sections),"complete exact no-relocation text link")
    for sym in (eo.symbols(".symtab"),el.symbols(".dynsym")):
        req(not any(x["name"] for x in sym if x["shndx"]==0),"no import")
    req(compiler.read_bytes()==c and current_sources()==sources and r["produced_sha256"]==sha(image.read_bytes()),"same exact historical custody")
    result={"schema":"hepta.audit.historical-B3-position-projection.v1","actual_B3_compile":True,"historical_cold_sha256":sha(cold),"compiler_sha256":sha(c),"source_sha256":sha(src),"object_sha256":sha(raw),"image_sha256":sha(linked.read_bytes()),"image_text_sha256":sha(text),"image_text_bytes":len(text),"two_exact_native_objects":True,"transactional_short_refusal":True,"exact_text_link":True,"linker_sha256":link["tool_sha256"],"source_tree":"ac8903994ea8e0fb5646b56dea26416c9cecf88b","default_changed":False}
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
