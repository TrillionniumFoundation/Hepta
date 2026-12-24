"""Explicit hosted Mac/Android guarded read-only borrowed-byte leaf object."""
from __future__ import annotations
from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_arm64_scalar import _package_source_snapshot
from .hia_arm64_scalar_module import require_hosted_module_selection
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_arm64_readbuf_leaf_validation import admit, validate_arm64_readbuf_leaf_object, require, EXTENT
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object

PROFILE="hepta.hia.program.arm64-hosted-guarded-readonly-byte-leaf.v1"
TARGETS={"arm64-apple-macos13":"MACHO64","aarch64-linux-android":"ELF64"}


def _source_snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def _lower(sentinel):
    # x0 pointer, x1 length, x2 index. x9 is the only scratch. All paths RET
    # without a frame, call, spill, nonvolatile write or caller memory write.
    words=[];labels={};fix=[]
    def word(w):words.append(w)
    def label(n):labels[n]=len(words)
    def branch(base,dest):
        fix.append((len(words),base,dest));word(base)
    word(0xf140043f)  # CMP X1,#4096 (imm12=1, shift12)
    branch(0x54000008,"extent") # B.HI
    branch(0xb4000001,"range")  # CBZ X1
    branch(0xb4000000,"null")   # CBZ X0
    word(0xab010009) # ADDS X9,X0,X1 (carry iff pointer+extent wraps)
    branch(0x54000002,"address") # B.CS
    label("range")
    word(0xeb01005f) # CMP X2,X1 (unsigned index vs len)
    branch(0x54000002,"miss") # B.HS/CS (index >= length)
    word(0x8b020009) # ADD X9,X0,X2
    word(0x39400120) # LDRB W0,[X9] ; W0 zero-extends X0
    word(0xd65f03c0) # RET X30
    label("miss");word(0xd2800000 | sentinel<<5);word(0xd65f03c0)
    label("extent");word(0xd2c00020);word(0xd65f03c0) # ABI status 1 << 32
    label("null");word(0xd2c00040);word(0xd65f03c0) # ABI status 2 << 32
    label("address");word(0xd2c00060);word(0xd65f03c0) # ABI status 3 << 32
    for site,base,dest in fix:
        displacement=labels[dest]-site
        require(0<displacement<(1<<18),"bounded forward branch required")
        words[site]=base | ((displacement&0x7ffff)<<5)
    return struct.pack("<"+"I"*len(words),*words)


def emit_arm64_readbuf_leaf_object(source,*,target):
    require(type(target) is str and target in TARGETS,"explicit ARM64 Mac or Android target required")
    before=_source_snapshot()
    checked,name,sentinel=admit(source)
    text=_lower(sentinel)
    symbols=[{"name":name,"offset":0,"size":len(text),"global":True}]
    obj=(write_macho_object(text,symbols,[],platform="macos") if target=="arm64-apple-macos13"
         else write_elf_object(text,symbols,[]))
    actual,binding=bind_arm64_scalar_module_object(obj,(name,),target)
    require(actual==text and binding["exports"][name]["size"]==len(text),"independent complete object binding differs")
    require(_source_snapshot()==before,"hosted source changed during emission")
    return obj,{"schema":"hepta.hia.arm64-readonly-byte-leaf-build.v1","profile":PROFILE,
                "target":target,"format":TARGETS[target],"core_sha256":checked.sha256,"input_sha256":sha256(source).hexdigest(),
                "artifact_sha256":sha256(obj).hexdigest(),"artifact_bytes":len(obj),"object_binding":binding,
                "text_sha256":sha256(text).hexdigest(),"source_snapshot_sha256":before,"extent":EXTENT,
                "core_miss_sentinel":sentinel,"external_abi":"AAPCS64 (readonly byte pointer,u64 length,usize index)->u64; status high32/Core u32 low32",
                "llvm_ir_used":False,"external_assembler_used":False,"external_linker_used":False,
                "native_execution_observed":False,"self_hosted":False,"whole_native_delivery_qualified":False,
                "pointer_liveness_proved":False}


def build_arm64_readbuf_leaf_object(source,output,*,target,timeout_ms=15000):
    obj,receipt=emit_arm64_readbuf_leaf_object(source,target=target)
    proof=validate_arm64_readbuf_leaf_object(source,obj,target=target,timeout_ms=timeout_ms)
    require(proof["ok"] and proof["core_sha256"]==receipt["core_sha256"]
            and proof["input_sha256"]==receipt["input_sha256"]
            and proof["object_binding"]==receipt["object_binding"],"independent supplied-object proof unavailable or differs")
    dest=Path(output).absolute()
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir()
            and dest.parent.resolve()==dest.parent,"new output in existing ordinary parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-readbuf-leaf-",dir=dest.parent) as root:
        stage=Path(root)/"program.o"
        with stage.open("xb") as f:
            f.write(obj);f.flush();os.fsync(f.fileno())
        require(_source_snapshot()==receipt["source_snapshot_sha256"],"source changed before publication")
        published=False
        try:
            custody=publish_verified(stage,dest,obj);published=True
            require(_source_snapshot()==receipt["source_snapshot_sha256"],"source changed during publication")
            verify_published(stage,dest,obj)
        except BaseException:
            if published:withdraw_own_link(stage,dest)
            raise
    return {**receipt,"ok":True,"status":"smt_validated_direct_readbuf_leaf_not_executed","output":str(dest),
            "validation":proof,"publication_receipt":custody}
