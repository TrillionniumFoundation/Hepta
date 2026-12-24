"""Explicit hosted ARM64 direct internal-call scalar module objects (not leaf v1)."""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_arm64_scalar import _ScalarA64, _package_source_snapshot
from .hia_arm64_scalar_module import require_hosted_module_selection
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_call_module_validation import admit_call_module, validate_arm64_call_module_object, require
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object
from .hia_arm64_object_validation import Budget

TARGETS = {"arm64-apple-macos13": "MACHO64", "aarch64-linux-android": "ELF64"}
PROFILE = "hepta.hia.program.arm64-direct-internal-call-module-hosted.v1"


def _snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def _lower(fn):
    block=fn["blocks"][0]
    values=list(block["params"])+[o["out"][0] for o in block["ops"]]
    slots={v["name"]:8*(i+1) for i,v in enumerate(values)}
    frame=(len(values)*8+15)&-16
    code=_ScalarA64()
    code.word(0xa9bf7bfd)
    code.word(0x910003fd)
    if frame: code.word(0xd10003ff | frame<<10)
    for idx,p in enumerate(block["params"]):
        code.store(slots[p["name"]],idx)
    calls=[]
    for op in block["ops"]:
        name=op["op"];dst=op["out"][0]["name"]
        if name=="call":
            for idx,arg in enumerate(op["args"]):
                code.load(idx,slots[arg])
            calls.append((len(code.data),op["attrs"]["function"]))
            code.word(0x94000000)
            code.store(slots[dst],0)
            continue
        if name=="const":
            code.constant(9,op["attrs"]["value"])
        else:
            code.load(9,slots[op["args"][0]])
            code.load(10,slots[op["args"][1]])
            opcode={"int.add.wrap":0xab000000,"int.sub.wrap":0xeb000000,"int.mul.wrap":0x9b007c00}[name]
            code.word(opcode | 10<<16 | 9<<5 | 9)
        code.store(slots[dst],9)
    code.load(0,slots[block["term"]["values"][0]])
    code.word(0x910003bf)
    code.word(0xa8c17bfd)
    code.word(0xd65f03c0)
    return bytes(code.data),calls,frame


def emit_arm64_call_module_object(source, *, target):
    """One actual module object, direct same-section BL displacement, zero relocs."""
    require(type(target) is str and target in TARGETS,"explicit ARM64 macOS or Android target required")
    before=_snapshot()
    checked,functions,graph=admit_call_module(source,Budget())
    code=bytearray();symbols=[];all_calls=[];frames={}
    for fn in functions.values():
        raw,calls,frame=_lower(fn)
        start=len(code);name=fn["name"]
        symbols.append({"name":name,"offset":start,"size":len(raw),"global":True})
        all_calls.extend((start+at,name,callee) for at,callee in calls)
        frames[name]=frame
        code.extend(raw)
    starts={row["name"]:row["offset"] for row in symbols}
    for pc,caller,callee in all_calls:
        delta=starts[callee]-pc
        require(delta%4==0 and -(1<<27)<=delta<(1<<27),"internal BL displacement out of range")
        struct.pack_into("<I",code,pc,0x94000000 | ((delta//4)&0x03ffffff))
    raw=bytes(code)
    obj=(write_macho_object(raw,symbols,[],platform="macos") if target=="arm64-apple-macos13"
         else write_elf_object(raw,symbols,[]))
    require(len(obj)<=65536,"bounded object extent exceeded")
    text,binding=bind_arm64_scalar_module_object(obj,tuple(functions),target)
    require(text==raw and all(binding["exports"][row["name"]]["offset"]==row["offset"]
            and binding["exports"][row["name"]]["size"]==row["size"] for row in symbols),
            "independent complete object binding differs")
    require(_snapshot()==before,"source changed while emitting")
    receipt={"schema":"hepta.hia.arm64-direct-internal-call-object-build.v1","profile":PROFILE,
             "target":target,"format":TARGETS[target],"core_sha256":checked.sha256,"input_sha256":sha256(source).hexdigest(),
             "artifact_sha256":sha256(obj).hexdigest(),"artifact_bytes":len(obj),"text_sha256":sha256(raw).hexdigest(),
             "source_snapshot_sha256":before,"object_binding":binding,"frames":frames,
             "emitted_calls":[{"caller":caller,"callee":callee,"site":pc,"target_offset":starts[callee]}
                              for pc,caller,callee in all_calls],
             "external_linker_used":False,"external_assembler_used":False,"llvm_ir_used":False,
             "self_hosted":False,"whole_native_delivery_qualified":False}
    return obj,receipt


def build_arm64_call_module_object(source, output, *, target, timeout_ms=15000):
    """Separate proof-gated new-path API. No existing leaf or generic route changed."""
    obj,receipt=emit_arm64_call_module_object(source,target=target)
    proof=validate_arm64_call_module_object(source,obj,target=target,timeout_ms=timeout_ms)
    require(proof["ok"] and proof["core_sha256"]==receipt["core_sha256"]
            and proof["input_sha256"]==receipt["input_sha256"]
            and proof["object_binding"]==receipt["object_binding"],"independent actual-object proof unavailable or differs")
    dest=Path(output).absolute()
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir()
            and dest.parent.resolve()==dest.parent,"new output in existing ordinary parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-call-module-",dir=dest.parent) as root:
        stage=Path(root)/"module.o"
        with stage.open("xb") as stream:
            stream.write(obj);stream.flush();os.fsync(stream.fileno())
        require(_snapshot()==receipt["source_snapshot_sha256"],"source changed before publication")
        published=False
        try:
            custody=publish_verified(stage,dest,obj);published=True
            require(_snapshot()==receipt["source_snapshot_sha256"],"source changed during publication")
            verify_published(stage,dest,obj)
        except BaseException:
            if published: withdraw_own_link(stage,dest)
            raise
    return {**receipt,"ok":True,"status":"smt_validated_direct_call_module_not_executed","output":str(dest),
            "validation":proof,"publication_receipt":custody}
