"""Explicit hosted Mac/Android guarded bounded dynamic disjoint copy leaf object."""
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
from .hia_arm64_dynamic_copy_leaf_validation import admit, validate_arm64_dynamic_copy_leaf_object, require, EXTENT
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object

PROFILE="hepta.hia.program.arm64-hosted-guarded-bounded-dynamic-disjoint-copy-leaf.v1"
TARGETS={"arm64-apple-macos13":"MACHO64","aarch64-linux-android":"ELF64"}


def _snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def _lower(sentinel):
    # Seven LP64 words, two descriptors, their indices, bounded variable count.
    # Neither pointer is read as memory until both ordered range guards,
    # full half-open range disjointness and both complete original range guards and explicit count cap pass.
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
    word(0xf10100df)           # CMP X6,#64
    branch(0x54000008,"miss")
    word(0xeb01009f)           # CMP X4,X1
    branch(0x54000008,"miss")
    word(0xeb0300bf)           # CMP X5,X3
    branch(0x54000008,"miss")
    word(0xcb040029)           # SUB X9,X1,X4
    word(0xcb05006a)           # SUB X10,X3,X5
    word(0xeb0900df)           # CMP X6,X9
    branch(0x54000008,"miss")
    word(0xeb0a00df)           # CMP X6,X10
    branch(0x54000008,"miss")
    branch(0xb4000006,"success") # zero count, no pointer/stack access
    # Only on admitted nonzero path: bounded private aligned scratch span.
    word(0x8b040009)           # ADD X9,X0,X4; source start
    word(0x8b05004a)           # ADD X10,X2,X5; destination start
    word(0xd10103ff)           # SUB SP,SP,#64
    word(0x910003ee)           # ADD X14,SP,#0
    word(0xd280000b)           # MOVZ X11,#0
    label("read_loop")
    word(0x8b0b012c)           # ADD X12,X9,X11
    word(0x3940018d)           # LDRB W13,[X12]
    word(0x8b0b01cc)           # ADD X12,X14,X11
    word(0x3900018d)           # STRB W13,[X12]; private scratch only
    word(0x9100056b)           # ADD X11,X11,#1
    word(0xeb06017f)           # CMP X11,X6
    branch(0x54000003,"read_loop") # B.LO
    word(0xd280000b)           # Reset independent write loop index
    label("write_loop")
    word(0x8b0b01cc)           # ADD X12,X14,X11
    word(0x3940018d)           # LDRB W13,[X12]; private scratch only
    word(0x8b0b014c)           # ADD X12,X10,X11
    word(0x3900018d)           # STRB W13,[X12]; exact destination
    word(0x9100056b);word(0xeb06017f)
    branch(0x54000003,"write_loop")
    word(0x910103ff)           # ADD SP,SP,#64
    label("success");word(0xd2800000);word(0xd65f03c0)
    label("miss");word(0xd2800000 | sentinel<<5);word(0xd65f03c0)
    label("extent");word(0xd2c00020);word(0xd65f03c0)
    label("null");word(0xd2c00040);word(0xd65f03c0)
    label("address");word(0xd2c00060);word(0xd65f03c0)
    for site,base,dest in fix:
        displacement=labels[dest]-site
        require(-(1<<18)<=displacement<(1<<18) and displacement!=0,"bounded actual branch required")
        words[site]=base | ((displacement&0x7ffff)<<5)
    return struct.pack("<"+"I"*len(words),*words)


def emit_arm64_dynamic_copy_leaf_object(source,*,target):
    require(type(target) is str and target in TARGETS,"explicit ARM64 Mac/Android target required")
    before=_snapshot();checked,name,sentinel=admit(source);text=_lower(sentinel)
    symbols=[{"name":name,"offset":0,"size":len(text),"global":True}]
    obj=(write_macho_object(text,symbols,[],platform="macos") if target=="arm64-apple-macos13"
         else write_elf_object(text,symbols,[]))
    actual,binding=bind_arm64_scalar_module_object(obj,(name,),target)
    require(actual==text and binding["exports"][name]["size"]==len(text),"independent complete object binding differs")
    require(_snapshot()==before,"source changed while emitting")
    return obj,{"schema":"hepta.hia.arm64-bounded-dynamic-disjoint-copy-leaf-build.v1","profile":PROFILE,
                "target":target,"format":TARGETS[target],"core_sha256":checked.sha256,"input_sha256":sha256(source).hexdigest(),
                "artifact_sha256":sha256(obj).hexdigest(),"artifact_bytes":len(obj),"object_binding":binding,
                "text_sha256":sha256(text).hexdigest(),"source_snapshot_sha256":before,"extent":EXTENT,
                "core_miss_sentinel":sentinel,"maximum_copy_count":64,"scratch_stack_bytes":64,"external_abi":"AAPCS64 (read-only src pointer,u64 src length,exclusive dst pointer,u64 dst length,usize src index,usize dst index,usize count)->u64; status high32/Core u32 low32",
                "llvm_ir_used":False,"external_assembler_used":False,"external_linker_used":False,
                "native_execution_observed":False,"self_hosted":False,"whole_native_delivery_qualified":False,
                "pointer_liveness_or_exclusive_ownership_proved":False}


def build_arm64_dynamic_copy_leaf_object(source,output,*,target,timeout_ms=15000):
    obj,receipt=emit_arm64_dynamic_copy_leaf_object(source,target=target)
    proof=validate_arm64_dynamic_copy_leaf_object(source,obj,target=target,timeout_ms=timeout_ms)
    require(proof["ok"] and proof["core_sha256"]==receipt["core_sha256"]
            and proof["input_sha256"]==receipt["input_sha256"]
            and proof["object_binding"]==receipt["object_binding"],"independent actual-object proof unavailable or differs")
    dest=Path(output).absolute()
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir()
            and dest.parent.resolve()==dest.parent,"new output in existing ordinary parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-dynamic-copy-leaf-",dir=dest.parent) as root:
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
    return {**receipt,"ok":True,"status":"smt_validated_direct_dynamic_copy_leaf_not_executed","output":str(dest),
            "validation":proof,"publication_receipt":custody}
