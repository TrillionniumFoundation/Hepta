"""Explicit direct ARM64 binary64 bitpattern experiment, no ordinary typed Core."""
from __future__ import annotations
import struct
from hashlib import sha256
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from hepta.hia_arm64_scalar_module import require_hosted_module_selection
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object

PROFILE="hepta.hia.experimental.arm64.binary64-add-finite-rne.v1"
EXPORT="binary64_add_bits_v1"
TARGETS={"arm64-apple-macos13":"MACHO64","aarch64-linux-android":"ELF64"}


def emit_text():
    words=[];refusals=[]
    for rn in (0,1):
        words.append(0xd3400000 | 52<<16 | 62<<10 | rn<<5 | 11) # UBFX X11,Xn,52,11
        words.append(0xf100001f | 0x7ff<<10 | 11<<5) # CMP X11,#0x7ff
        refusals.append(len(words));words.append(0x54000000) # B.EQ refuse
    words.extend((
        0xd53b4409,  # MRS X9,FPCR
        0xd53b442a,  # MRS X10,FPSR
        0xd293e06b,  # MOVZ X11,#0x9f03
        0xf2a0380b,  # MOVK X11,#0x01c0,LSL #16
        0x8a2b012b,  # BIC X11,X9,X11 (clear relevant mode/trap fields only)
        0xd51b440b,  # MSR FPCR,X11
        0xd5033fdf,  # ISB, private environment established
        0x9e670000,  # FMOV D0,X0
        0x9e670021,  # FMOV D1,X1
        0x1e612800,  # FADD D0,D0,D1
        0x9e660001,  # FMOV X1,D0
        0xd51b442a,  # MSR FPSR,X10 (exact incoming status)
        0xd51b4409,  # MSR FPCR,X9 (exact incoming control)
        0xd5033fdf,  # ISB before caller continuation
        0xd2800000,  # MOVZ X0,#0
        0xd65f03c0,  # RET
    ))
    refuse=len(words);words.extend((0xd2800020,0xd2800001,0xd65f03c0)) # (1,0)
    for site in refusals:words[site]|=(refuse-site)<<5
    return struct.pack("<"+"I"*len(words),*words)


def emit_object(*,target):
    if type(target) is not str or target not in TARGETS:raise ValueError("explicit ARM64 macOS/Android target required")
    require_hosted_module_selection()
    text=emit_text()
    symbols=[{"name":EXPORT,"offset":0,"size":len(text),"global":True}]
    obj=write_macho_object(text,symbols,[],platform="macos") if target=="arm64-apple-macos13" else write_elf_object(text,symbols,[])
    actual,binding=bind_arm64_scalar_module_object(obj,(EXPORT,),target)
    if actual!=text:raise ValueError("complete supplied object binding differs")
    return obj,{"profile":PROFILE,"target":target,"format":TARGETS[target],"export":EXPORT,
                "text_sha256":sha256(text).hexdigest(),"object_sha256":sha256(obj).hexdigest(),"object_binding":binding,
                "external_assembler_used":False,"external_linker_used":False,"llvm_ir_used":False,
                "authority":"DENY_ALL","ordinary_typed_Core":False,"standard_f64_ABI":False,"production_admission":False}
