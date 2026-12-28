"""Opt-in complete A64 lowering of one exact verified decimal_batch Core."""
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_native_aarch64_byte_abi import normalize_exports
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine
from isa import Code
from manifest import CORE,EXPORTED,LIMIT,INVALID,SHORT,body,require

def build(program):
    p=verify_program(program)
    require(p.sha256==CORE and normalize_exports(EXPORTED,p)==EXPORTED,"different program or ABI")
    machine=_Machine(p,100000,0,None,64)
    for b in range(256):
        ok,=machine.invoke(machine.functions["ascii_digit"],[b])
        require(ok is (48<=b<=57),"digit domain")
    c=Code()
    def guard(ptr,size,end,label):
        c.cmp_k(size,LIMIT)
        c.branch("gt","extent")
        c.zero(size,label)
        c.zero(ptr,"null")
        c._word(0xab000000+(size<<16)+(ptr<<5)+end)
        c.branch("ge","overflow")
        c.label(label)
    guard(0,1,6,"input_ok")
    guard(2,3,7,"indices_ok")
    guard(4,5,8,"output_ok")
    c.zero(5,"admitted")
    for ptr,end,label in ((0,6,"first_clear"),(2,7,"admitted")):
        c.zero(ptr+1,label)
        c.cmp_reg(end,4)
        c.branch("le",label)
        c.cmp_reg(8,ptr)
        c.branch("gt","alias")
        c.label(label)
    c.truncate(6,3,3)
    c.zero(6,"invalid",True)
    c.shift("shr",6,3,3)
    c.literal(10,12)
    c.binary("mul",10,6,10)
    c.cmp_reg(5,10)
    c.branch("lt","short")
    c.zero(6,"done")
    c.literal(12,10)
    c.literal(13,1)
    c.literal(14,1844674407370955161)
    # x0/1 source, x2/7 index cursor/end, x4 output cursor, x6 count
    # x8/9 offsets, x10 accumulator, x11 digit, x15 remaining length.
    # Reverse spans subtract to a large unsigned value. Empty spans
    # underflow too when converting their length to a last-byte index.
    c.align(32)
    c.label("row")
    c._word(0x28c12448)  # ldp w8,w9,[x2],#8
    c.cmp_reg(9,1)
    c.branch("gt","bad")
    c.binary("sub",15,9,8)
    c.immediate("sub",15,15,1)
    c.cmp_k(15,19)
    c.branch("gt","bad")
    c.read(10,8,1)
    c.immediate("sub",10,10,48)
    c.cmp_k(10,9)
    c.branch("gt","bad")
    c.zero(15,"good")
    c.zero(10,"bad")
    c.cmp_k(15,19)
    c.branch("eq","twenty")
    c.label("digits")
    c.immediate("add",8,8,1)
    c.read(11,8,1)
    c.immediate("sub",11,11,48)
    c.cmp_k(11,9)
    c.branch("gt","bad")
    c._word(0x9b0c2d4a)  # madd x10,x10,x12,x11
    c.immediate("sub",15,15,1)
    c.zero(15,"digits",True)
    c.label("good")
    c._word(0xb900008d)  # str w13,[x4]
    c.label("value")
    c._word(0xf800408a)  # stur x10,[x4,#4]
    c.immediate("add",4,4,12)
    c.cmp_reg(2,7)
    c.branch("lt","row")
    c.label("done")
    c.move(0,6)
    c.ret()
    c.label("bad")
    c._word(0xb900009f)  # str wzr,[x4]
    c.literal(10,0)
    c.jmp("value")
    # Only the 20th digit needs the original unsigned overflow guard.
    c.label("twenty")
    c.literal(15,18)
    c.label("prefix")
    c.immediate("add",8,8,1)
    c.read(11,8,1)
    c.immediate("sub",11,11,48)
    c.cmp_k(11,9)
    c.branch("gt","bad")
    c._word(0x9b0c2d4a)
    c.immediate("sub",15,15,1)
    c.zero(15,"prefix",True)
    c.immediate("add",8,8,1)
    c.read(11,8,1)
    c.immediate("sub",11,11,48)
    c.cmp_k(11,9)
    c.branch("gt","bad")
    c.cmp_reg(10,14)
    c.branch("gt","bad")
    c.branch("lt","last")
    c.cmp_k(11,5)
    c.branch("gt","bad")
    c.label("last")
    c._word(0x9b0c2d4a)
    c.jmp("good")
    for label,status in (("extent",1<<32),("null",2<<32),("overflow",3<<32),("alias",4<<32),
                         ("invalid",INVALID),("short",SHORT)):
        c.label(label)
        c.literal(0,status)
        c.ret()
    text=c.finish()
    key="hia_decimal"
    obj=write_elf_object(text,[{"name":key,"offset":0,"size":len(text),"global":True}],[],text_alignment=64)
    require(body(obj,key)==text,"body changed")
    return obj,c.labels
