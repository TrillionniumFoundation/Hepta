"""Build the original four HIA helpers plus a three-loan batch entry."""
from pathlib import Path
import subprocess
import sys
import tempfile
import struct

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"hia_read_arm"
LEX=HERE.parent/"hia_lex_arm"
sys.path[:0]=[str(HERE),str(LEX)]
import setup_lex as lex
from setup_lex import LIMIT,INVALID,SHORT,REV,FILE,snapshot,body,require,digest
from images import header,symbols

EXPORTED=(("decimal_batch",LIMIT),)
CORE="fd24e29bca2bc8adacd27831b52f2cd0c0e6382c873136a266ce7e40931396a6"
SOURCE="4f4c369bc3156e3266d1ad39747b77f0e48a5ecd90473d869d7444e45b93d1e3"


def source_text(repo):
    raw=subprocess.check_output(["git","show",REV+":"+FILE],cwd=repo)
    defs=raw.split(b"\nfn ")
    source=defs[0]+b"\n"
    for fn in (b"ascii_digit",b"write_u32",b"write_u64",b"unsigned_decimal"):
        original,=[x for x in defs[1:] if x.startswith(fn+b"(")]
        source+=b"fn "+original+b"\n"
    source+=(HERE/"batch.hepta.inc").read_bytes()
    require(digest(source)==SOURCE,"unexpected batch source")
    return source


def program(repo):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    source=source_text(repo)
    return verify_program(assemble_program(source)),source


def stock(tmp,p,rustc):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    lex.EXPORTED=EXPORTED
    lib,arm,x86=lex.stock(tmp,p)
    root=Path(subprocess.check_output([rustc,"--print","sysroot"],text=True).strip())
    lld=root/"lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld"
    (tmp/"arm.o").write_bytes(arm.object_bytes)
    require(subprocess.check_output(["nm","-u",tmp/"arm.o"],text=True).split()==["U","abort"],"unexpected import")
    sections,*_=header(arm.object_bytes,1)
    offset,=[r[3] for r in symbols(arm.object_bytes,sections) if r[0]=="decimal_batch"]
    size=len(arm.text_bytes)
    require(size%4==offset%4==0 and 0<=offset<size<1<<20,"invalid entry")
    # Resolve abort to a terminal BRK immediately following the closed code.
    # The one-instruction entry branches to the intact public wrapper.
    subprocess.run([lld,"-flavor","gnu","--oformat=binary",f"--defsym=abort={size}","--image-base=0","-Ttext=0",
                    "-e","decimal_batch","arm.o","-o","reference.bin"],check=True,cwd=tmp)
    code=(tmp/"reference.bin").read_bytes()
    require(len(code)==size,"different linked extent")
    text=struct.pack("<I",0x14000000+(64+offset)//4)+b"\0"*60+code+struct.pack("<I",0xd4200000)
    obj=write_elf_object(text,[{"name":"hia_stock","offset":0,"size":len(text),"global":True}],[],text_alignment=64)
    require(body(obj,"hia_stock")==text,"repack changed official code")
    return lib,obj,{"x86":x86.sha256,"arm":arm.sha256,"arm_text":digest(code),"arm_bytes":size,"offset":offset}


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        snapshot(Path(tmp))
        program_,source=program(sys.argv[1])
        print(program_.sha256,digest(source),len(source))
        print(stock(Path(tmp),program_,Path(sys.argv[2]).resolve())[2])
