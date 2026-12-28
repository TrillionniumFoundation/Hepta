"""Closed AAPCS64 lowering for the pinned verified lex_assembly Core and its writer."""
from base64 import b64decode
import struct

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_native_aarch64_byte_abi import normalize_exports
from isa import Code
from setup_lex import body,CORE,EXPORTED,INVALID,LIMIT,SHORT,digest,require

TABLE_BODY="7f4d497f58b672b1806cd58dbd917522341408ea3b3729e2e94957edfd578982"


def classes(program):
    # The frozen Core's own scalar predicates determine the byte table.
    # The VM never receives a foreign buffer or executes native code.
    machine=_Machine(program,1000000,0,None,64)
    def test(name,x):
        fn=machine.functions["ascii_"+name]
        flag,=machine.invoke(fn,[x])
        require(type(flag) is bool,"unexpected classification result")
        return flag
    values=[]
    for x in range(256):
        space,head,digit,cont,punct=[test(k,x) for k in ("space","name_first","digit","name_continue","punct")]
        require(sum((space,head,digit,punct))<=1 and cont==(head or digit or x==46),"overlapping classes")
        values.append(0 if space else 1 if head else 2 if digit else 3 if cont else 4 if x==34
                      else x+128 if punct else 255)
    return bytes(values)


def build(program,manifest):
    p=verify_program(program)
    require(p.sha256==CORE and normalize_exports(EXPORTED,p)==EXPORTED,"different lexer or ABI")
    fn=next(f for f in p.as_dict()["functions"] if f["name"]=="lex_assembly")
    require([v["type"] for v in fn["params"]]==["readbuf","mutbuf"] and fn["returns"]==["u32"],"wrong entry")
    source=b64decode(manifest["objects"]["hia_table"]["elf"],validate=True)
    counter=body(source,"hia_table")
    require(digest(counter)==TABLE_BODY,"wrong counting profile")
    table=classes(p)
    c=Code()
    def guard(ptr,size,end,label):
        c.cmp_k(size,LIMIT)
        c.branch("gt","extent")
        c.zero(size,label)
        c.zero(ptr,"null")
        c._word(0xab000000+(size<<16)+(ptr<<5)+end)
        c.branch("ge","overflow")
        c.label(label)
    guard(0,1,4,"input_ok")
    guard(2,3,5,"output_ok")
    c.zero(1,"admitted")
    c.zero(3,"admitted")
    c.cmp_reg(4,2)
    c.branch("le","admitted")
    c.cmp_reg(5,0)
    c.branch("gt","alias")
    c.label("admitted")
    c._word(0xa9bd07e0)  # stp x0, x1, [sp, #-48]!
    c._word(0xa9010fe2)  # stp x2, x3, [sp, #16]
    c._word(0xf90013fe)  # str x30, [sp, #32]
    call=c.offset()
    c._word(0x94000000)
    c.move(4,0)
    c._word(0xf94013fe)
    c._word(0xa9410fe2)
    c._word(0xa8c307e0)
    # Every valid token consumes at least one byte. The invalid status
    # is the sole possible counter value greater than the source size.
    c.cmp_reg(4,1)
    c.branch("gt","invalid")
    c.literal(10,12)
    c.binary("mul",10,4,10)
    c.cmp_reg(3,10)
    c.branch("lt","short")
    c.zero(4,"done")
    c.binary("add",3,2,10)
    c.literal(5,0)
    address=c.offset()
    c._word(0x10000009)  # adr x9, classes
    c.align(32)
    # x0 source, x1 length, x2 next row, x3 exclusive row endpoint,
    # x4 count, x5 cursor, x6 start, x7 kind, x8 byte, x9 classes.
    c.label("next")
    c.cmp_reg(5,1)
    c.branch("ge","trap")
    c.read(8,5,1)
    c.move(6,5)
    c.immediate("add",5,5,1)
    c._word(0x38686927)  # ldrb w7, [x9, x8]
    c.zero(7,"next")
    for number,kind in ((1,"name"),(2,"digit"),(4,"quote")):
        c.cmp_k(7,number)
        c.branch("eq",kind)
    # Remaining admitted starters are punctuation. The low byte already
    # contains its final 128+ASCII Core tag.
    c.label("emit")
    c._word(0x29001847)  # stp w7, w6, [x2]
    c._word(0xb9000845)  # str w5, [x2, #8]
    c.immediate("add",2,2,12)
    c.cmp_reg(2,3)
    c.branch("lt","next")
    c.label("done")
    c.move(0,4)
    c.ret()
    for key,lo,width in (("name",1,3),("digit",48,10)):
        c.label(key)
        c.cmp_reg(5,1)
        c.branch("ge","emit")
        c.read(8,5,1)
        if key=="name":
            c._word(0x38686928)  # ldrb w8, [x9, x8]
        c.immediate("sub",8,8,lo)
        c.cmp_k(8,width)
        c.branch("ge","emit")
        c.immediate("add",5,5,1)
        c.jmp(key)
    c.label("quote")
    c.literal(7,3)
    c.label("string")
    c.cmp_reg(5,1)
    c.branch("ge","trap")
    c.read(8,5,1)
    c.immediate("add",5,5,1)
    c.cmp_k(8,34)
    c.branch("eq","emit")
    c.cmp_k(8,92)
    c.branch("ne","string")
    c.immediate("add",5,5,1)
    c.jmp("string")
    for key,result in (("invalid",INVALID),("short",SHORT),("extent",1<<32),("null",2<<32),
                       ("overflow",3<<32),("alias",4<<32)):
        c.label(key)
        c.literal(0,result)
        c.ret()
    c.label("trap")
    c.ud2()
    c.align(64)
    c.label("classes")
    for word, in struct.iter_unpack("<I",table):
        c._word(word)
    c.label("counter")
    for word, in struct.iter_unpack("<I",counter):
        c._word(word)
    text=bytearray(c.finish())
    delta=c.labels["counter"]-call
    require(delta%4==0 and 0<delta<1<<27,"call target")
    struct.pack_into("<I",text,call,0x94000000+(delta//4))
    delta=c.labels["classes"]-address
    require(delta%4==0 and 0<delta<1<<20,"class table target")
    struct.pack_into("<I",text,address,0x10000009+((delta//4)<<5))
    raw=bytes(text)
    obj=write_elf_object(raw,[{"name":"hia_lex","offset":0,"size":len(raw),"global":True}],[],text_alignment=64)
    require(body(obj,"hia_lex")==raw,"changed emitted bytes")
    return obj,{"object_sha256":digest(obj),"text_sha256":digest(raw),"classes_sha256":digest(table),
                "counter_sha256":digest(counter),"labels":c.labels,"bytes":len(raw)}
