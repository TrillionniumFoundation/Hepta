"""Execute direct AAPCS64 text with guard pages and preserved-register canaries."""
import unicorn as U
from unicorn import arm64_const as A
from isa import require
from lower import LIMIT

CODE=0x1000000
DATA=0x2000000
END=0x3000000
STACK=0x4000000
PRESERVED={**{getattr(A,"UC_ARM64_REG_X"+str(i)):0x58725401339872+i for i in range(18,30)},
           **{getattr(A,"UC_ARM64_REG_D"+str(i)):0x2811578abd32019+i for i in range(8,16)},
           A.UC_ARM64_REG_SP:STACK+65536,A.UC_ARM64_REG_LR:END}


class Machine:
    def __init__(self,text,offset=0):
        m=self.m=U.Uc(U.UC_ARCH_ARM64,U.UC_MODE_ARM)
        self.entry=CODE+offset
        m.mem_map(CODE,((len(text)+4095)//4096)*4096,U.UC_PROT_EXEC|U.UC_PROT_READ)
        m.mem_write(CODE,text)
        m.mem_map(DATA,LIMIT,U.UC_PROT_READ)
        m.mem_map(STACK,65536,U.UC_PROT_READ|U.UC_PROT_WRITE)
        for reg,value in PRESERVED.items():
            m.reg_write(reg,value)

    def raw(self,addr,n):
        m=self.m
        m.reg_write(A.UC_ARM64_REG_X0,addr)
        m.reg_write(A.UC_ARM64_REG_X1,n)
        m.emu_start(self.entry,END)
        require(m.reg_read(A.UC_ARM64_REG_PC)==END,"unexpected return")
        return m.reg_read(A.UC_ARM64_REG_X0)

    def call(self,data,right):
        addr=DATA+LIMIT-len(data) if right else DATA
        self.m.mem_write(addr,data)
        return self.raw(addr,len(data))

    def preserved(self):
        for reg,value in PRESERVED.items():
            require(self.m.reg_read(reg)==value,"clobbered callee register")

    def guards(self):
        answers=[]
        for ptr,n,code in ((0,0,0),(0,1,2),(0,LIMIT+1,1),(DATA,(1<<64)-1,1),
                           ((1<<64)-1,1,3),((1<<64)-LIMIT,LIMIT,3)):
            answer=self.raw(ptr,n)
            require(answer==code<<32,"status mismatch")
            answers.append(answer)
        self.preserved()
        return answers
