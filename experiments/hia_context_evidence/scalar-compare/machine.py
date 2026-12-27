"""Closed, register-only x86-64 subset. Dispatch uses bytes, independently checked by GNU objdump."""
import re
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

WIDE = {0:"rax",1:"rcx",2:"rdx",6:"rsi",7:"rdi",8:"r8",9:"r9",10:"r10",11:"r11"}
LOW = {0:"eax",1:"ecx",2:"edx",6:"esi",7:"edi",8:"r8d",9:"r9d",10:"r10d",11:"r11d"}
ABI = (7,6,2,1,8,9)


class Unsupported(ValueError):
    pass


def check(ok, why):
    if not ok:
        raise Unsupported(why)


def extract(obj, names):
    """Require global functions at the start of separate, exact, non-relocated AX sections."""
    h = struct.unpack_from("<16sHHIQQQIHHHHHH",obj)
    check(h[0][:7]==b"\x7fELF\2\1\1" and h[1:6]==(1,62,1,0,0) and h[8:12]==(64,0,0,64)
          and 1<=h[12]<=128 and h[6]+64*h[12]==len(obj),"expected x86-64 ET_REL")
    sections = [struct.unpack_from("<IIQQQQIIQQ",obj,h[6]+i*64) for i in range(h[12])]
    def section(index):
        row = sections[index]
        blob = obj[row[4]:row[4]+row[5]]
        check(row[1]!=8 and len(blob)==row[5],"bad section")
        return blob
    def string(index,offset):
        tab = section(index)
        return tab[offset:tab.index(b"\0",offset)].decode("ascii")
    [syms] = [i for i,s in enumerate(sections) if s[1]==2]
    check(sections[syms][9]==24,"symbol table layout")
    result = {}
    executable = {i for i,s in enumerate(sections) if s[2]&4 and s[5]}
    for sym,info,flags,index,value,size in struct.iter_unpack("<IBBHQQ",section(syms)):
        if info&15!=2:
            continue
        name = string(sections[syms][6],sym)
        check(name in names and name not in result and index in executable and (info,flags,value)==(18,0,0),
              "unexpected global function")
        s = sections[index]
        check(string(h[13],s[0])==".text."+name and s[1:4]==(1,6,0) and 0<size==s[5]<=1024 and
              all(tab[7]!=index for tab in sections if tab[1] in (4,9) and tab[5]),
              "symbol extent, permissions or text relocation")
        executable.remove(index)
        result[name] = section(index)
    check(not executable and set(result)==names,"ELF function inventory")
    return result


def gnu(body):
    with TemporaryDirectory(prefix="compare-u64-decode-") as tmp:
        (Path(tmp)/"raw").write_bytes(body)
        p = subprocess.run(["/usr/bin/objdump","-D","-z","-w","-b","binary","-m","i386:x86-64",
                            "-M","intel","raw"],cwd=tmp,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                           check=True,timeout=5,text=True,capture_output=True)
    rows = []
    for row in p.stdout.splitlines():
        if re.match(r"^\s*[a-f0-9]+:",row):
            pc,data,op = row.split("\t",2)
            rows.append((int(pc.strip()[:-1],16),bytes.fromhex(data)," ".join(op.split())))
    check(not p.stderr,"GNU disassembler warning")
    return rows


def decode(body):
    """Return (op, width, destination, register inputs, integer operand, Intel text)."""
    pos = 0
    def number(n=1, signed=False):
        nonlocal pos
        check(pos+n<=len(body),"partial instruction")
        pos += n
        return int.from_bytes(body[pos-n:pos],"little",signed=signed)
    def reg(index):
        check(index in WIDE,"outside volatile register set")
        return (WIDE if width==64 else LOW)[index]
    def display(n):
        return hex(n%(1<<width))
    rows,trace = [],[]
    while pos<len(body):
        pc = pos
        first = number()
        if first==0xc3:
            check(pos==len(body),"early RET")
            trace.append((pc,b"\xc3","ret"))
            break
        rex = first if 0x40<=first<=0x4f else 0
        width = 64 if rex & 8 else 32
        r,x,b = ((rex & 4)<<1,(rex & 2)<<2,(rex & 1)<<3)
        code = number() if rex else first
        src = ()
        value = None
        if 0xb8<=code<=0xbf:
            op = "movabs" if width==64 else "mov"
            dst = b+(code-0xb8)
            value = number(width//8)
            text = f"{op} {reg(dst)},{display(value)}"
        elif code in (5,0x2d):
            op = "add" if code==5 else "sub"
            dst = 0
            value = number(4,True)
            text = f"{op} {reg(dst)},{display(value)}"
        else:
            if code==15:
                check(number()==0xaf,"unsupported two-byte operation")
            m = number()
            mod,group,rm = m>>6,(m>>3)&7,m&7
            field,dst = r+group,b+rm
            check(mod==3 or code==0x8d,"no memory operands")
            if code==0x8d:
                check(mod!=3,"LEA requires effective address")
                dst = field
                base,index,mult = b+rm,None,1
                if rm==4:
                    sib = number()
                    mult = 1<<(sib>>6)
                    index = x+((sib>>3)&7)
                    base = b+(sib&7)
                    if mod==0 and (sib&7)==5:
                        base = None
                else:
                    check(mod!=0 or rm!=5,"no PC-relative addresses")
                check(base in WIDE or base is None,"invalid base")
                check(index in WIDE or index is None,"invalid index")
                displacement = number(1,True) if mod==1 else number(4,True) if mod==2 or base is None else 0
                address = "" if base is None else WIDE[base]
                if index is not None:
                    address += ("+" if address else "")+WIDE[index]+"*"+str(mult)
                if displacement:
                    address += ("+" if displacement>0 else "-")+hex(abs(displacement))
                text = f"lea {reg(dst)},[{address}]"
                op,src,value = "lea",(base,index),(mult,displacement)
            elif code in (1,0x29,0x31,0x89,15):
                op = {1:"add",0x29:"sub",0x31:"xor",0x89:"mov",15:"imul"}[code]
                if code==15:
                    dst,field = field,dst
                src = (field,)
                check(op!="xor" or field==dst,"only xor reg,reg zeroing")
                text = f"{op} {reg(dst)},{reg(field)}"
            elif code in (0x81,0x83,0xc7,0xc1):
                check((code,group) in ((0x81,0),(0x83,0),(0x81,5),(0x83,5),(0xc7,0),(0xc1,4)),
                      "unsupported immediate group")
                op = ("mov" if code==0xc7 else "shl" if code==0xc1 else "add" if group==0 else "sub")
                value = number(1 if code in (0x83,0xc1) else 4,code!=0xc1)
                text = f"{op} {reg(dst)},{display(value)}"
            elif code==0x69:
                src = (dst,)
                op,dst,value = "imul",field,number(4,True)
                text = f"imul {reg(dst)},{reg(src[0])},{display(value)}"
            elif code in (0xff,0xf7):
                op = {(0xff,0):"inc",(0xff,1):"dec",(0xf7,2):"not",(0xf7,3):"neg"}.get((code,group))
                check(op is not None,"unsupported unary operation")
                text = f"{op} {reg(dst)}"
            else:
                raise Unsupported(f"unsupported opcode {code:#x}")
        rows.append((op,width,dst,src,value,text))
        trace.append((pc,body[pc:pos],text))
    check(trace and trace[-1][2]=="ret","missing terminal RET")
    expected = gnu(body)
    if trace!=expected:
        raise Unsupported("dual decode disagreement: "+str(next(((a,b) for a,b in zip(trace,expected) if a!=b),None)))
    return rows
