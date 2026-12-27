"""Rebuild the closed single Core using the unchanged direct backend."""
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,cli,need,pretty,sha
from exercise import prepare,CORE,ENTRY


def compile_fixed(verified,folder):
    from hepta.hia_program_native import build_program_machine
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    dest=folder/"program.so"
    receipt=build_program_machine(verified,dest,linker="ld",foreign_buffer_exports=((ENTRY,16384),))
    data=dest.read_bytes()
    need(receipt["ok"] and receipt["core_sha256"]==CORE and receipt["artifact_sha256"]==sha(data) and
         receipt["foreign_buffer_exports"]==[[ENTRY,16384]],"fixed source and loan entry")
    abi=inspect_owned_shared_elf(data,tuple(receipt["exports"]))
    fields=("implementation_sha256","machine_text_sha256","object_sha256","artifact_sha256",
            "core_sha256","foreign_buffer_exports","target","artifact_bytes")
    evidence={k:receipt[k] for k in fields}
    evidence["abi"]=abi
    return dest,evidence


def run(args):
    c,verified=prepare(args)
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        _,evidence=compile_fixed(verified,Path(folder))
    c.parent.checkout(c.h)
    return evidence


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run(cli().parse_args())))
