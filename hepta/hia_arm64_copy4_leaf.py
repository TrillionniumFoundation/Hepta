"""Explicit hosted Mac/Android guarded disjoint four-byte copy leaf object."""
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
from .hia_arm64_copy4_leaf_validation import admit, validate_arm64_copy4_leaf_object, require, EXTENT
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object

PROFILE="hepta.hia.program.arm64-hosted-guarded-disjoint-four-byte-copy-leaf.v1"
TARGETS={"arm64-apple-macos13":"MACHO64","aarch64-linux-android":"ELF64"}


def _snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def _lower(sentinel):
    # Six LP64 words, src first, dst second, then two independent indices.
    # Neither pointer is read as memory until both ordered range guards,
    # full half-open range disjointness and both complete four-byte range guards pass.
    words=[];labels={};fix=[]
    def word(w):words.append(w)
    def label(n):labels[n]=len(words)
    def branch(base,dest):
        fix.append((len(words),base,dest));word(base)
    word(0xf140043f)           # CMP X1,#4096 source extent
    branch(0x54000008,"extent")
    branch(0xb4000001,"dst")   # CBZ source len, empty range
    branch(0xb4000000,"null")
    word(0xab010009)           # ADDS X9,X0,X1
    branch(0x54000002,"address")
    label("dst")
    word(0xf140047f)           # CMP X3,#4096 destination extent
    branch(0x54000008,"extent")
    branch(0xb4000003,"range") # CBZ destination len
    branch(0xb4000002,"null")
    word(0xab03004a)           # ADDS X10,X2,X3
    branch(0x54000002,"address")
    branch(0xb4000001,"range") # CBZ source len before any end use
    word(0xeb09005f)           # CMP X2,X9 (dst>=src_end)
    branch(0x54000002,"range")
    word(0xeb0a001f)           # CMP X0,X10 (src>=dst_end)
    # B.HS range; other case falls through to alias refusal.
    branch(0x54000002,"range")
    word(0xd2c00080);word(0xd65f03c0) # alias 4<<32
    label("range")
    word(0xf100103f)           # CMP X1,#4
    branch(0x54000003,"miss") # B.LO source too short
    word(0xf100107f)           # CMP X3,#4
    branch(0x54000003,"miss") # B.LO destination too short
    word(0xd1001029)           # SUB X9,X1,#4
    word(0xeb09009f)           # CMP X4,X9
    branch(0x54000008,"miss") # B.HI source index > length-4
    word(0xd100106a)           # SUB X10,X3,#4
    word(0xeb0a00bf)           # CMP X5,X10
    branch(0x54000008,"miss") # B.HI destination index > length-4
    word(0x8b040009)           # ADD X9,X0,X4
    word(0x8b05004a)           # ADD X10,X2,X5
    # Read all four original bytes before the first destination store.
    for i in range(4):word(0x39400000 | i<<10 | 9<<5 | (11+i))
    for i in range(4):word(0x39000000 | i<<10 | 10<<5 | (11+i))
    word(0xd2800000);word(0xd65f03c0)
    label("miss");word(0xd2800000 | sentinel<<5);word(0xd65f03c0)
    label("extent");word(0xd2c00020);word(0xd65f03c0)
    label("null");word(0xd2c00040);word(0xd65f03c0)
    label("address");word(0xd2c00060);word(0xd65f03c0)
    for site,base,dest in fix:
        displacement=labels[dest]-site
        require(0<displacement<(1<<18),"bounded forward branch required")
        words[site]=base | ((displacement&0x7ffff)<<5)
    return struct.pack("<"+"I"*len(words),*words)


def emit_arm64_copy4_leaf_object(source,*,target):
    require(type(target) is str and target in TARGETS,"explicit ARM64 Mac/Android target required")
    before=_snapshot();checked,name,sentinel=admit(source);text=_lower(sentinel)
    symbols=[{"name":name,"offset":0,"size":len(text),"global":True}]
    obj=(write_macho_object(text,symbols,[],platform="macos") if target=="arm64-apple-macos13"
         else write_elf_object(text,symbols,[]))
    actual,binding=bind_arm64_scalar_module_object(obj,(name,),target)
    require(actual==text and binding["exports"][name]["size"]==len(text),"independent complete object binding differs")
    require(_snapshot()==before,"source changed while emitting")
    return obj,{"schema":"hepta.hia.arm64-disjoint-four-byte-copy-leaf-build.v1","profile":PROFILE,
                "target":target,"format":TARGETS[target],"core_sha256":checked.sha256,"input_sha256":sha256(source).hexdigest(),
                "artifact_sha256":sha256(obj).hexdigest(),"artifact_bytes":len(obj),"object_binding":binding,
                "text_sha256":sha256(text).hexdigest(),"source_snapshot_sha256":before,"extent":EXTENT,
                "core_miss_sentinel":sentinel,"copy_count":4,"external_abi":"AAPCS64 (read-only src pointer,u64 src length,exclusive dst pointer,u64 dst length,usize src index,usize dst index)->u64; status high32/Core u32 low32",
                "llvm_ir_used":False,"external_assembler_used":False,"external_linker_used":False,
                "native_execution_observed":False,"self_hosted":False,"whole_native_delivery_qualified":False,
                "pointer_liveness_or_exclusive_ownership_proved":False}


def build_arm64_copy4_leaf_object(source,output,*,target,timeout_ms=15000):
    obj,receipt=emit_arm64_copy4_leaf_object(source,target=target)
    proof=validate_arm64_copy4_leaf_object(source,obj,target=target,timeout_ms=timeout_ms)
    require(proof["ok"] and proof["core_sha256"]==receipt["core_sha256"]
            and proof["input_sha256"]==receipt["input_sha256"]
            and proof["object_binding"]==receipt["object_binding"],"independent actual-object proof unavailable or differs")
    dest=Path(output).absolute()
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir()
            and dest.parent.resolve()==dest.parent,"new output in existing ordinary parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-copy4-leaf-",dir=dest.parent) as root:
        stage=Path(root)/"program.o"
        with stage.open("xb") as stream:
            stream.write(obj);stream.flush();os.fsync(stream.fileno())
        require(_snapshot()==receipt["source_snapshot_sha256"],"source changed before output")
        published=False
        try:
            custody=publish_verified(stage,dest,obj);published=True
            require(_snapshot()==receipt["source_snapshot_sha256"],"source changed during output")
            verify_published(stage,dest,obj)
        except BaseException:
            if published:withdraw_own_link(stage,dest)
            raise
    return {**receipt,"ok":True,"status":"smt_validated_direct_copy4_leaf_not_executed","output":str(dest),
            "validation":proof,"publication_receipt":custody}
