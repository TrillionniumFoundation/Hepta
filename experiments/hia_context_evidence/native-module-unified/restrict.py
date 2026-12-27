"""Restrict the same verified ELF object's dynamic exports. Do not rewrite .text."""
from pathlib import Path
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,need,sha,pretty,cli,load
from exercise import prepare,CORE,ENTRY

EXPORTS=b"{ global: source_pair; local: *; };\n"
REFERENCE="bec2b8512e7d8d34042b5d8849daeda03de1dcfe65c14d6d3e5aa0714a9a62f2"


def compile_private(args,verified,folder):
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.clang_capture import run_bounded
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    from hepta.native_tool_identity import digest_executable
    pin=(HERE/"candidate.json").read_bytes()
    need(sha(pin)==REFERENCE,"original native evidence")
    ref=json.loads(pin)
    img=emit_program_machine(verified,foreign_buffer_exports=((ENTRY,16384),))
    need(img.sha256==ref["object_sha256"] and img.core_sha256==CORE and sha(img.text_bytes)==ref["machine_text_sha256"]
         and img.implementation_sha256==ref["implementation_sha256"],"fixed direct object")
    default=folder/"original.so"
    receipt=compile_program_machine(img,program=verified,output=default,linker="ld")
    base=default.read_bytes()
    need(sha(base)==receipt["artifact_sha256"]==ref["artifact_sha256"] and
         inspect_owned_shared_elf(base,img.exports)==ref["abi"],"original direct image")
    ld=Path("/usr/bin/ld").resolve(strict=True)
    tool=digest_executable(ld)
    obj=folder/"program.o"
    obj.write_bytes(img.object_bytes)
    manifest=folder/"visible.list"
    manifest.write_bytes(EXPORTS)
    flags=["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",
           "--build-id=none","--hash-style=both","--version-script=visible.list","program.o","-lc","-o","private.so"]
    result=run_bounded([str(ld),*flags],cwd=folder,timeout=60,stderr_limit=1<<20,stdout_limit=65536)
    need(result.returncode==0 and not result.stderr and not result.stdout and obj.read_bytes()==img.object_bytes
         and manifest.read_bytes()==EXPORTS and digest_executable(ld)==tool,"restricted linkage")
    path=folder/"private.so"
    raw=path.read_bytes()
    abi=inspect_owned_shared_elf(raw,(ENTRY,))
    need(abi["unresolved_imports"]==ref["abi"]["unresolved_imports"],"libc binding")
    elf=load(args.hand_dir/"combine.py")
    old,new=[elf.sections(value,3) for value in (base,raw)]
    exact={}
    for section in (".text",".plt"):
        need(old[section][1]==new[section][1] and old[section][0][3]==new[section][0][3],"executable section "+section)
        exact[section]=dict(address=new[section][0][3],length=len(new[section][1]),sha256=sha(new[section][1]))
    need({k for k,v in new.items() if v[0][2]&4}==set(exact),"all executable sections")
    return path,dict(core=CORE,reference=REFERENCE,object=img.sha256,ld_sha256=tool,flags=flags,
                      export_list=EXPORTS.decode(),abi=abi,identical_code=exact,
                      image_bytes=len(raw),image_sha256=sha(raw))


def run(args):
    c,verified=prepare(args)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        _,evidence=compile_private(args,verified,Path(folder))
    c.parent.checkout(c.h)
    return evidence


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
