"""Decode the final JNI library, including the actual Java-to-Core register moves."""
from __future__ import annotations

from pathlib import Path
from struct import iter_unpack,unpack_from
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from jni_source import src,need
from android_reference import SYMBOL
from qualify_leaf import proof, pin

NAMES = b"\0.dynsym\0.gnu.hash\0.hash\0.dynstr\0.text\0.dynamic\0.relro_padding\0.shstrtab\0"
STRINGS = b"\0"+SYMBOL.encode()+b"\0libhiacombine.so\0"
TRIAL = "6bc37257d2e1be7a2e95d923de690ef901899b10e0a1c8f4a7c91215f49bec49"


def read(image):
    need(1488<=len(image)<=1816,"shared image size")
    f = lambda fmt,at:unpack_from("<"+fmt,image,at)
    table = len(image)-9*64
    need(f("16sHHIQQQIHHHHHH",0)==(b"\x7fELF\2\1\1"+bytes(9),3,183,1,0,64,table,0,64,56,7,64,9,8),
         "ELF64 little endian AArch64 ET_DYN")
    sections = [f("IIQQQQIIQQ",table+64*i) for i in range(9)]
    total,dyn = sections[5][5],sections[6][4]
    need(44<=total<=372 and total%4==0 and dyn==(624+total+7)&-8 and table==dyn+240,"layout bounds")
    need(sections==[
        (0,)*10,(1,11,2,456,456,48,4,1,8,24),(9,0x6ffffff6,2,504,504,32,1,0,8,0),
        (19,5,2,536,536,24,1,0,4,4),(25,3,2,560,560,56,0,0,1,0),
        (33,1,6,17008,624,total,0,0,16,0),(39,6,3,32768+dyn,dyn,160,4,0,8,16),
        (48,8,3,32928+dyn,dyn+160,16224-dyn,0,0,1,0),(63,3,0,0,dyn+160,73,0,0,1,0)],
         "exact nine sections")
    writable = 32768+dyn
    programs = [f("IIQQQQQQ",64+56*i) for i in range(7)]
    need(programs==[
        (6,4,64,64,64,392,392,8),(1,4,0,0,0,616,616,16384),
        (1,5,624,17008,17008,total,total,16384),
        (1,6,dyn,writable,writable,160,16384-dyn,16384),
        (2,6,dyn,writable,writable,160,160,8),
        (0x6474e552,4,dyn,writable,writable,160,16384-dyn,1),
        (0x6474e551,6,0,0,0,0,0,0)],"separate R, RX, RW loads, RELRO and NX stack")
    for page in (4096,16384):
        occupied = set()
        for _,_,off,va,_,_,size,_ in programs[1:4]:
            mapping = set(range(va//page,(va+size+page-1)//page))
            need(va%page==off%page and mapping.isdisjoint(occupied),"page alignment and separation")
            occupied.update(mapping)
    need(image[456:480]==bytes(24) and f("IBBHQQ",480)==(1,18,0,5,17008,28),"single dynamic export")
    need(f("IIIIQII",504)==(1,1,1,26,0x402000000000000,1,0xc6f848fb)
         and f("6I",536)==(2,2,0,1,0,0),"GNU and SysV tables for fixed symbol")
    need(image[560:616]==STRINGS and image[dyn+160:table]==NAMES.ljust(80,b"\0"),"string tables")
    need(not any(image[616:624]+image[652:656]+image[624+total:dyn]),"padding")
    need(list(iter_unpack("<QQ",image[dyn:dyn+160]))==[(14,39),(30,8),(0x6ffffffb,1),(6,456),
         (11,24),(5,560),(10,56),(0x6ffffef5,504),(4,536),(0,0)],"SONAME and NOW, no external dependencies")
    return image[624:652],image[656:624+total]


def bridge(raw,wrapper,text,mode):
    program = src.asm.assemble_program(raw)
    fn, = program.as_dict()["functions"]
    n = len(fn["params"])
    regs = tuple(z.BitVec("incoming_x"+str(i),64) for i in range(31))
    state = list(regs)
    moves = unpack_from("<7I",wrapper)
    for i,word in enumerate(moves[:6]):
        reg = (word>>16) & 31
        need(word & 0xffe0ffff==0x2a0003e0 | i and 2<=reg<=7,"MOV Wi,Wj with integer source")
        state[i] = z.ZeroExt(32,z.Extract(31,0,state[reg]))
    branch = moves[6]
    need(branch>>26==0b000101 and (branch & 0x03ffffff)*4+648==656,"B combine preserves X30")
    if mode=="ordinary":
        actual,_ = proof.scalar.machine(text,state,z)
    else:
        need(mode=="fold","layout")
        actual,_ = proof.register_leaf(text,state)
    expected = proof.scalar.core(fn,regs[2:2+n],z)
    terms = [("x"+str(i),reg) for i,reg in enumerate(regs[2:8],2)]
    terms.extend([("expected",expected),("actual",actual)])
    return proof.query("jni_jint_to_u8_core",actual!=expected,terms)


def verify(raw,obj,image,mode):
    wrapper,text = read(image)
    bound = proof.scalar.bind_arm64_scalar_object(obj,"combine",proof.scalar.OBJECT_TARGET)
    need(text==bound.text,"unchanged function")
    result = proof.prove(raw,text,mode)
    need(all(q["result"]=="unsat" for q in result["queries"]),"Core semantics")
    relation = bridge(raw,wrapper,text,mode)
    need(relation["result"]=="unsat","JNI argument/result semantics")
    need(unpack_from("<6I",wrapper)==tuple(0x2a0003e0|(i+2)<<16|i for i in range(6)),"exact wrapper bytes")
    return dict(result,bridge=relation,wrapper=pin(wrapper),library=pin(image),library_bytes=len(image),
                object=pin(obj),export=SYMBOL)


def harness(elf,image):
    address,offset,body = proof.scalar.linked_symbol(elf,"combine")
    need((address,offset)==(0x400490,1168) and body==image[624:652] and elf[544:544+len(image)]==image,
         "unchanged embedded library and correct JNI entry")
    need(pin(elf[240:532])==TRIAL,"test caller")
    bl, = unpack_from("<I",elf,240+47*4)
    need((bl>>26)==0b100101 and 240+47*4+4*(bl&0x03ffffff)==offset,"actual BL to embedded dynamic export")
