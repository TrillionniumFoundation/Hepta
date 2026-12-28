"""Read the pinned HIA lexer and previously measured counter objects."""
from pathlib import Path
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"hia_read_arm"
MATCH=HERE.parent/"hia_read_arm_table"
sys.path[:0]=[str(HERE),str(MATCH),str(BASE),str(BASE/"android")]
from images import require,digest,body
from generate import snapshot

REV="93bea8ccc50e7114404e6299920811e754cd39bd"
FILE="examples/hia_bootstrap/components.hepta"


def program(repo):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    content=subprocess.check_output(["git","show",REV+":"+FILE],cwd=repo)
    raw=content.split(b"fn simple_identifier(",1)[0]
    return verify_program(assemble_program(raw)),raw


CORE="90d22647a7e4e3b08a36b538c3edd1933baf660bb8e7b9f0996462458eb33c0d"
SOURCE="61810da94bcfb70aba4cd2dd66312eac62987ffabb1b129c3fb4ad36ba6ab11d"
LIMIT=1<<20
INVALID=0xffffffff
SHORT=INVALID-1
EXPORTED=(("lex_assembly",LIMIT),)


def fixture(tmp,rustc,repo):
    from controls import make
    raw,_,_=make(tmp,rustc)
    require(digest(raw)==json.loads((MATCH/"results/kit.json").read_bytes())["files"]["objects.json"],
            "different measured counter fixtures")
    p,src=program(repo)
    require(p.sha256==CORE and digest(src)==SOURCE,"different pinned bootstrap")
    return p,json.loads(raw)


def stock(tmp,p):
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from hepta.hia_program_native import emit_program_machine
    from pack import REV as BASE_REV
    docs=tmp/"docs"
    docs.mkdir()
    for unit in ("CORE_LOWERING","CORE_EMITTER","BYTE_WRAPPER","MACHINE_OBJECT"):
        name=f"HIA_{unit}_ABI.json"
        (docs/name).write_bytes(subprocess.check_output(["git","show",BASE_REV+":docs/"+name],cwd=HERE))
    arm=emit_program_aarch64_direct(p,foreign_buffer_exports=EXPORTED)
    x86=emit_program_machine(p,foreign_buffer_exports=EXPORTED)
    lib=tmp/"reference.so"
    (tmp/"stock.o").write_bytes(x86.object_bytes)
    subprocess.run(["gcc","-shared","-Wl,-z,noexecstack,-z,defs,-Bsymbolic",tmp/"stock.o","-o",lib],check=True)
    return lib,arm,x86
