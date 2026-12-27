"""Emulate the actual final ELF entry. Nothing is linked or loaded in the host."""
from hashlib import sha256
from io import BytesIO
from elftools.elf.elffile import ELFFile
import elftools
import unicorn as uc
from unicorn import x86_const as x

PAGE = 4096
BASE = 0x10000000
STACK = 0x20000000
RETURN = 0x30000000
SLOTS = (0x40000000,0x50000000,0x60000000)
ARGS = (x.UC_X86_REG_RDI,x.UC_X86_REG_RSI,x.UC_X86_REG_RDX,x.UC_X86_REG_RCX,x.UC_X86_REG_R8,x.UC_X86_REG_R9)
SAVED = (x.UC_X86_REG_RBX,x.UC_X86_REG_RBP,x.UC_X86_REG_R12,x.UC_X86_REG_R13,x.UC_X86_REG_R14,x.UC_X86_REG_R15)
LIMIT = 2_000_000


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


class Image:
    def __init__(self,data):
        elf = ELFFile(BytesIO(data))
        check(elf.elfclass==64 and elf.little_endian and elf.header.e_type=="ET_DYN"
              and elf.header.e_machine=="EM_X86_64","wrong ELF profile")
        segment, = [p for p in elf.iter_segments() if p["p_type"]=="PT_LOAD" and p["p_flags"]&1]
        text = elf.get_section_by_name(".text")
        symbol, = elf.get_section_by_name(".dynsym").get_symbol_by_name("object_loop")
        start = text["sh_addr"]
        body = text.data()
        delta = start-segment["p_vaddr"]
        check(segment["p_flags"]==5 and text["sh_flags"]==6 and 0<=delta and
              body==segment.data()[delta:delta+len(body)] and text["sh_offset"]==segment["p_offset"]+delta
              and start<=symbol["st_value"]<symbol["st_value"]+symbol["st_size"]<=start+len(body)
              and symbol["st_info"]["type"]=="STT_FUNC" and symbol["st_info"]["bind"]=="STB_GLOBAL",
              "export outside RX text")
        # Map only .text. Neither the PLT nor dynamic resolution is admitted.
        self.start = BASE+start
        self.entry = BASE+symbol["st_value"]
        self.body = body
        self.identity = {"unicorn":uc.__version__,"pyelftools":elftools.__version__,
             "elf_entry":symbol["st_value"],"text_sha256":sha256(body).hexdigest(),
             "text_vaddr":start,"text_bytes":len(body),"instruction_limit":LIMIT,
             "emulated_stack_bytes":65536,"external_functions_emulated":False,
             "buffer_access_bounds_observed":True}
    def run(self,source,work,out):
        m = uc.Uc(uc.UC_ARCH_X86,uc.UC_MODE_64)
        lo = self.start//PAGE*PAGE
        size = (self.start-lo+len(self.body)+PAGE-1)//PAGE*PAGE
        m.mem_map(lo,size,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        m.mem_write(lo,b"\xcc"*size)
        m.mem_write(self.start,self.body)
        m.mem_map(STACK,65536,uc.UC_PROT_READ|uc.UC_PROT_WRITE)
        sp = STACK+65536-8
        m.mem_write(sp,RETURN.to_bytes(8,"little"))
        m.reg_write(x.UC_X86_REG_RSP,sp)
        for i,reg in enumerate(SAVED):
            m.reg_write(reg,0xA7654321BEEF0000+i)
        pointers = []
        for slot,regptr,reglen,raw in zip(SLOTS,ARGS[::2],ARGS[1::2],(source,work,out),strict=True):
            check(type(raw) is bytes and 1<=len(raw)<=4800,"frame extent")
            first = slot+2*PAGE-len(raw)
            perm = uc.UC_PROT_READ if slot==SLOTS[0] else uc.UC_PROT_READ|uc.UC_PROT_WRITE
            m.mem_map(slot,2*PAGE,perm)
            m.mem_write(first,raw)
            m.reg_write(regptr,first)
            m.reg_write(reglen,len(raw))
            pointers.append(first)
        violation = []
        def memory(machine,access,at,n,value,ctx):
            if ((pointers[0]<=at and at+n<=SLOTS[0]+2*PAGE and access==uc.UC_MEM_READ) or
                (pointers[1]<=at and at+n<=SLOTS[1]+2*PAGE) or
                (pointers[2]<=at and at+n<=SLOTS[2]+2*PAGE)):
                return
            violation.append((access,at,n))
            machine.emu_stop()
        m.hook_add(uc.UC_HOOK_MEM_READ|uc.UC_HOOK_MEM_WRITE,memory,begin=SLOTS[0],end=SLOTS[2]+2*PAGE)
        m.emu_start(self.entry,RETURN,count=LIMIT,timeout=5_000_000)
        check(not violation and m.reg_read(x.UC_X86_REG_RIP)==RETURN and m.reg_read(x.UC_X86_REG_RSP)==sp+8,
              "memory access, timeout or return mismatch")
        check(all(m.reg_read(reg)==0xA7654321BEEF0000+i for i,reg in enumerate(SAVED)),"nonvolatile register")
        check(bytes(m.mem_read(pointers[0],len(source)))==source,"input modified")
        return (m.reg_read(x.UC_X86_REG_RAX),bytes(m.mem_read(pointers[1],len(work))),
                bytes(m.mem_read(pointers[2],len(out))))
