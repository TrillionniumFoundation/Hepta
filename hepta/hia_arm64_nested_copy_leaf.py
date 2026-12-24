"""Explicit hosted Mac/Android guarded nested disjoint byte-copy leaf object."""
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
from .hia_arm64_nested_copy_leaf_validation import admit, validate_arm64_nested_copy_leaf_object, require, EXTENT
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object

PROFILE="hepta.hia.program.arm64-hosted-guarded-nested-disjoint-byte-copy-leaf.v1"
TARGETS={"arm64-apple-macos13":"MACHO64","aarch64-linux-android":"ELF64"}


def _snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def _lower(sentinel):
    # Exact closed one-caller/one-private-helper register-only convention.
    # Save public LR in caller-saved X12, then use direct same-section BL;
    # helper's supplied-word verifier independently proves it preserves X12
    # and BL continuation on all admitted and refusal paths.
    from .hia_arm64_copy_leaf import _lower as lower_leaf
    wrapper=struct.pack("<4I",0xaa1e03ec,0x94000003,0xaa0c03fe,0xd65f03c0)
    return wrapper+lower_leaf(sentinel)

def emit_arm64_nested_copy_leaf_object(source,*,target):
    require(type(target) is str and target in TARGETS,"explicit ARM64 Mac/Android target required")
    before=_snapshot();checked,name,helper,sentinel=admit(source);text=_lower(sentinel)
    symbols=[{"name":name,"offset":0,"size":len(text),"global":True}]
    obj=(write_macho_object(text,symbols,[],platform="macos") if target=="arm64-apple-macos13"
         else write_elf_object(text,symbols,[]))
    actual,binding=bind_arm64_scalar_module_object(obj,(name,),target)
    require(actual==text and binding["exports"][name]["size"]==len(text),"independent complete object binding differs")
    require(_snapshot()==before,"source changed while emitting")
    return obj,{"schema":"hepta.hia.arm64-nested-disjoint-byte-copy-leaf-build.v1","profile":PROFILE,
                "target":target,"format":TARGETS[target],"core_sha256":checked.sha256,"input_sha256":sha256(source).hexdigest(),
                "artifact_sha256":sha256(obj).hexdigest(),"artifact_bytes":len(obj),"object_binding":binding,
                "text_sha256":sha256(text).hexdigest(),"source_snapshot_sha256":before,"extent":EXTENT,
                "core_miss_sentinel":sentinel,"private_helper":helper,"private_helper_text_offset":16,"direct_BL_site":4,"external_abi":"AAPCS64 (read-only src pointer,u64 src length,exclusive dst pointer,u64 dst length,usize src index,usize dst index)->u64; status high32/Core u32 low32",
                "llvm_ir_used":False,"external_assembler_used":False,"external_linker_used":False,
                "native_execution_observed":False,"self_hosted":False,"whole_native_delivery_qualified":False,
                "pointer_liveness_or_exclusive_ownership_proved":False}


def build_arm64_nested_copy_leaf_object(source,output,*,target,timeout_ms=15000):
    obj,receipt=emit_arm64_nested_copy_leaf_object(source,target=target)
    proof=validate_arm64_nested_copy_leaf_object(source,obj,target=target,timeout_ms=timeout_ms)
    require(proof["ok"] and proof["core_sha256"]==receipt["core_sha256"]
            and proof["input_sha256"]==receipt["input_sha256"]
            and proof["object_binding"]==receipt["object_binding"],"independent actual-object proof unavailable or differs")
    dest=Path(output).absolute()
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir()
            and dest.parent.resolve()==dest.parent,"new output in existing ordinary parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-nested-copy-leaf-",dir=dest.parent) as root:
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
    return {**receipt,"ok":True,"status":"smt_validated_direct_nested_copy_leaf_not_executed","output":str(dest),
            "validation":proof,"publication_receipt":custody}
