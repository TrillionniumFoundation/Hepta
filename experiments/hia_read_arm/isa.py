"""Additional A64 register forms for a small, import-free HIA read leaf."""
import struct

from hepta.hia_machine_aarch64_direct import A64Code


def require(test,message):
    if not test:
        raise ValueError(message)


# Each scalar destination is caller-clobbered. x0 and x1 keep the loan
# base and length. x14..17 are reserved for literal and spill temporaries.
def x(reg):
    require(type(reg) is int and 0<=reg<=17,"reserved GPR")
    return reg


def v(reg):
    require(type(reg) is int and (0<=reg<=7 or 16<=reg<=31),"callee-saved vector")
    return reg


PRED={"eq":0,"ne":1,"ge":2,"lt":3,"gt":8,"le":9}
BIN={"add":0x8b000000,"sub":0xcb000000,"and":0x8a000000,"or":0xaa000000,
     "xor":0xca000000,"mul":0x9b007c00,"shl":0x9ac02000,"shr":0x9ac02400}
VECTOR={"and":0x4e201c00,"or":0x4ea01c00,"xor":0x6e201c00,"bic":0x4e601c00,
        "eq":0x6e208c00,"hi":0x6e203400,"add":0x4e208400,"sub":0x6e208400}


class Code(A64Code):
    def __init__(self):
        super().__init__()
        self.near=[]

    def branch(self,kind,target):
        self.near.append((self.offset(),target))
        self._word(0x54000000+PRED[kind])

    def zero(self,reg,target,nonzero=False):
        self.near.append((self.offset(),target))
        self._word((0xb5000000 if nonzero else 0xb4000000)+x(reg))

    def finish(self):
        b,rel=self.finalize()
        require(not rel and len(b)<1<<20,"unexpected relocation or branch range")
        out=bytearray(b)
        for pos,key in self.near:
            delta=self.labels[key]-pos
            require(delta%4==0 and -(1<<20)<=delta<1<<20,"B.cond out of range")
            word,=struct.unpack_from("<I",out,pos)
            struct.pack_into("<I",out,pos,word | (((delta//4)&0x7ffff)<<5))
        return bytes(out)

    def literal(self,d,n):
        require(type(n) is int and 0<=n<1<<64,"invalid literal")
        if n==(1<<64)-1:
            self._word(0x92800000+x(d))
        else:
            self._constant(x(d),n)

    def move(self,d,a):
        if d!=a:
            self._word(0xaa0003e0+(x(a)<<16)+x(d))

    def cmp_reg(self,a,b):
        self._word(0xeb00001f+(x(b)<<16)+(x(a)<<5))

    def cmp_k(self,a,n):
        if n>=4096:
            require(n%4096==0 and n//4096<4096,"bad comparison literal")
            n=n//4096+(1<<12)
        self._word(0xf100001f+(n<<10)+(x(a)<<5))

    def cset(self,d,pred):
        self._word(0x9a9f07e0+((PRED[pred]^1)<<12)+x(d))

    def select(self,d,cond,t,f):
        self.cmp_k(cond,0)
        self._word(0x9a801000+(x(f)<<16)+(x(t)<<5)+x(d))

    def binary(self,kind,d,a,b):
        self._word(BIN[kind]+(x(b)<<16)+(x(a)<<5)+x(d))

    def immediate(self,kind,d,a,n):
        require(0<=n<4096 and kind in ("add","sub"),"bad immediate")
        self._word((0x91000000 if kind=="add" else 0xd1000000)+(n<<10)+(x(a)<<5)+x(d))

    def truncate(self,d,a,bits):
        require(0<bits<=64,"bad width")
        if bits==64:
            self.move(d,a)
        else:
            self._word(0xd3400000+((bits-1)<<10)+(x(a)<<5)+x(d))

    def shift(self,kind,d,a,n):
        require(0<=n<64 and kind in ("shl","shr"),"invalid shift")
        immr,imms=((-n)%64,63-n) if kind=="shl" else (n,63)
        self._word(0xd3400000+(immr<<16)+(imms<<10)+(x(a)<<5)+x(d))

    def spill(self,r,index,load):
        require(0<=index<512,"spill frame")
        self._word((0xf94003e0 if load else 0xf90003e0)+(index<<10)+x(r))

    def read(self,d,index,size):
        # Indexed, unscaled register offset. The lowering emits explicit
        # unsigned extent checks ahead of every load.
        op={1:0x38606800,8:0xf8606800,16:0x3ce06800}[size]
        self._word(op+(x(index)<<16)+(v(d) if size==16 else x(d)))

    def dup(self,d,byte):
        require(0<=byte<256,"constant outside byte")
        self._word(0x4f00e400+((byte>>5)<<16)+((byte&31)<<5)+v(d))

    def vector(self,kind,d,a,b):
        self._word(VECTOR[kind]+(v(b)<<16)+(v(a)<<5)+v(d))

    def prev(self,d,previous,current):
        self._word(0x6e007800+(v(current)<<16)+(v(previous)<<5)+v(d))

    def compact(self,d,src):
        # SHRN vD.8b,vS.8h,#4 followed by FMOV xD,dD. Each mask byte
        # becomes one nibble in memory order. v7 is a private temporary.
        self._word(0x0f0c8400+(v(src)<<5)+7)
        self._word(0x9e660000+(7<<5)+x(d))

    def trailing(self,d,src):
        self._word(0xdac00000+(x(src)<<5)+x(d))
        self._word(0xdac01000+(x(d)<<5)+x(d))
