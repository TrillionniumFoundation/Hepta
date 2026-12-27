"""Audit two fixed M3 objects. No system linker, loader or native execution."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import cvc5
import elftools
import unicorn as u
from unicorn import x86_const as r
import z3

sys.path.insert(0,str(Path(__file__).resolve().parent))
from subject import SUMMARY, TRANSCRIPT, PINS, canonical, inputs, decode, core, digest, need
from model import CODE, SAVED, analyze


def emulate(name, text, entry, model, program):
    _,_,expected,depth,_,pin = PINS[name]
    need(type(text) is bytes and digest(text) == pin and entry == expected, "emulation identity")
    vm = u.Uc(u.UC_ARCH_X86,u.UC_MODE_64)
    stack, stop = 0x300000,0x110000
    vm.mem_map(CODE,4096,u.UC_PROT_READ|u.UC_PROT_EXEC)
    vm.mem_write(CODE,text)
    vm.mem_map(stack,4096,u.UC_PROT_READ|u.UC_PROT_WRITE)
    trace, accesses = [], []
    vm.hook_add(u.UC_HOOK_CODE,lambda v,a,n,d: trace.append(a-CODE))
    vm.hook_add(u.UC_HOOK_MEM_READ|u.UC_HOOK_MEM_WRITE,
                lambda v,t,a,n,w,d: accesses.append((trace[-1],"R" if t==u.UC_MEM_READ else "W",a-sp,n)))
    preserved = [getattr(r,"UC_X86_REG_"+reg.upper()) for reg in SAVED]
    saved = {}
    def setup(arg,offset):
        seed = (arg ^ (arg>>8)) & 255
        page = bytearray([seed])*4096
        struct.pack_into("<Q",page,offset,stop)
        vm.mem_write(stack,bytes(page))
        for i,reg in enumerate(preserved):
            saved[reg] = 0xabc00000+seed*0x100+i
            vm.reg_write(reg,saved[reg])
        vm.reg_write(r.UC_X86_REG_EFLAGS,2)
        vm.reg_write(r.UC_X86_REG_RDI,arg)
        vm.reg_write(r.UC_X86_REG_RSP,stack+offset)
        trace.clear()
        accesses.clear()
        return page

    packed = sha256()
    # Exact lower boundary for the 256 u8 calls. Four extra calls at the
    # upper page edge exercise unspecified high RDI bits and stack sentinels.
    highs = [0xffffffffffffff00 | x for x in (0,232,233,255)]
    for i,arg in enumerate([*range(256),*highs]):
        offset = depth if i < 256 else 4096-8
        sp = stack+offset
        before = setup(arg,offset)
        vm.emu_start(CODE+entry, stop, count=len(model["trace"])+1)
        need(vm.reg_read(r.UC_X86_REG_RIP) == stop and vm.reg_read(r.UC_X86_REG_RSP) == sp+8
             and not (vm.reg_read(r.UC_X86_REG_EFLAGS) & 0x400)
             and all(vm.reg_read(k) == v for k,v in saved.items()), "SysV state")
        need(trace == model["trace"] and accesses == model["accesses"], "trace mismatch")
        after = vm.mem_read(stack,4096)
        need(after[:offset-depth] == before[:offset-depth] and after[offset:] == before[offset:],
             "stack write escaped")
        got = vm.reg_read(r.UC_X86_REG_RAX)
        need(got == core(program,arg&255) == (arg&255), "identity mismatch")
        if i < 256:
            packed.update(bytes((arg,got)))
    need(vm.mem_read(CODE,len(text)) == text, "code changed")

    # The same pinned text fails at the probe with one 16-byte unit missing.
    sp = stack+depth-16
    setup(0,depth-16)
    try:
        vm.emu_start(CODE+entry, stop, count=len(model["trace"])+1)
    except u.UcError as exc:
        need(exc.errno == u.UC_ERR_READ_UNMAPPED and vm.reg_read(r.UC_X86_REG_RIP) == CODE+11
             and vm.reg_read(r.UC_X86_REG_RSP) == stack-16, "unexpected stack fault")
    else:
        raise ValueError("short stack was not detected")
    return dict(matched_u8=256,extra_high_bit_calls=len(highs),input_output_sha256=packed.hexdigest(),
                short_stack_control=dict(available=depth-16,failure="unmapped read",offset=11),
                preserved=[*SAVED,"df-clear"],return_and_stack_checked=True)


def run(folder):
    programs, objects = inputs(folder)
    builds = {}
    for name, obj in objects.items():
        text, entry, listing = decode(name,obj)
        program = programs[name]
        depth = PINS[name][3]
        model = analyze(entry,listing,depth,program,programs["wrong"])
        emu = emulate(name,text,entry,model,program)
        accesses = model.pop("accesses")
        trace = model.pop("trace")
        builds[name] = dict(object_bytes=len(obj),object_sha256=digest(obj),text_bytes=len(text),
                            text_sha256=digest(text),core_sha256=digest(canonical(program)),
                            export="identity",entry=entry,wrapper_bytes=len(text)-entry,
                            instruction_count=len(trace),access_count=len(accesses),
                            bytes_below_entry_rsp=depth, lowest_write=min(a[2] for a in accesses if a[1]=="W"),
                            listing=[f"{pc:02x}  {op} {','.join(args)}".rstrip()
                                     for pc,(_,op,*args) in listing.items()],
                            trace=trace, memory_accesses=accesses,model=model,emulation=emu)
    need(builds["original"]["emulation"]["input_output_sha256"] ==
         builds["revised"]["emulation"]["input_output_sha256"], "paired result mismatch")
    return dict(schema="hia.m3-object-check.v1",summary_sha256=SUMMARY,transcript_sha256=TRANSCRIPT,
                tools=dict(unicorn=u.__version__,z3=z3.get_version_string(),cvc5=cvc5.__version__,
                           pyelftools=elftools.__version__,decoder="GNU objdump -dw -Mintel"),
                builds=builds,negative_core=dict(input=0,identity=0,wrong=1),
                system_link=False,native_execution=False,performance_measured=False,
                general_compiler_proof=False,adoption=False)


if __name__ == "__main__":
    need(sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv)==2,
         "run with -I -B and the M3 evidence directory")
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
