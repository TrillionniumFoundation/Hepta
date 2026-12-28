"""Read the device image as ELF data. Check code bytes, NEON operations and referenced tables."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"hia_read_arm"
sys.path[:0]=[str(OLD),str(OLD/"android")]
from images import header,symbols,require,digest
from decode import decode


def expected(i):
    if i in b" \n":
        return 32
    if i in b".0123456789":
        return 64
    if i in b"(),-:=>}":
        return 128
    if i in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_":
        return 192
    return 0


def resolve(raw,loads,address,width):
    region,=[l for l in loads if l[3]<=address and address+width<=l[3]+l[5]]
    require(region[1] in (4,5),"literal must be read-only")
    offset=region[2]+address-region[3]
    data=raw[offset:offset+width]
    require(len(data)==width,"truncated table")
    return data


def classifier(raw,loads,pc,code,key):
    end={"cpp_table":len(code),"rust_table":1116,"hia_table":3936}[key]
    rows=list(decode(code[:end]))
    counts=Counter(s.split()[0] for s in rows)
    instructions={op:counts[op] for op in ("tbl","tbx","ext","shrn","uaddlp","uadalp","addv","cnt","rbit","clz")}
    require(all(instructions.values()) and counts["tbl"]==counts["tbx"] and
            counts["tbl"]==(2 if key=="hia_table" else 1),"missing NEON control")
    # Inspect the constant-defining instructions preceding the first TBL.
    # Only these three frozen symbol layouts are supported.
    index=next(i for i,line in enumerate(rows) if line.startswith("tbl "))
    def delta(j,op):
        require(rows[j].startswith(op+", #"),"unexpected addressing mode")
        return pc+4*j+int(rows[j].split("#")[1])
    if key=="cpp_table":
        require(rows[19:21]==["ld1 { v0.16b, v1.16b, v2.16b, v3.16b }, [x11], #64",
                "ld1 { v4.16b, v5.16b, v6.16b, v7.16b }, [x11]"],"wrong C++ loads")
        table=resolve(raw,loads,delta(17,"adr x11"),128)
        regs=[0,1,2,3,4,5,6,7]
    elif key=="hia_table":
        table=b"".join(resolve(raw,loads,delta(9+j,f"ldr q{20+j}"),16) for j in range(8))
        regs=list(range(20,28))
    else:
        groups={}
        for adr,load,base,v in ((10,13,9,4),(11,16,10,3),(12,19,11,1),(14,17,9,19),
                                (18,26,9,17),(27,32,9,16)):
            require(rows[load]==f"ldr q{v}, [x{base}]","wrong Rust load")
            groups[v]=resolve(raw,loads,delta(adr,f"adr x{base}"),16)
        require(rows[22]=="movi v2.2d, #0000000000000000" and rows[60]=="mov v18.16b, v16.16b",
                "unexpected LLVM table materialization")
        groups[2]=bytes(16)
        groups[18]=groups[16]
        regs=[1,2,3,4,16,17,18,19]
        table=b"".join(groups[i] for i in regs)
    for part,op in enumerate(("tbl","tbx")):
        want=regs[part*4:part*4+4]
        for line in (s for s in rows if s.startswith(op+" ")):
            operands=line.split("{")[1].split("}")[0]
            require(list(map(int,re.findall(r"v(\d+)\.16b",operands)))==want,"table lookup registers")
    require(table==bytes(expected(x) for x in range(128)),"unexpected ASCII map")
    return {"sha256":digest(code),"symbol_bytes":len(code),"instructions_decoded":len(rows),
            "first_tbl_instruction":index,"neon_and_index_ops":instructions,"table_sha256":digest(table),
            "table_entries":len(table),"calls":counts["bl"]+counts["blr"]}


def inspect(raw,build):
    require(len(raw)==build["bytes"] and digest(raw)==build["sha256"],"different device PIE")
    sections,_,ph,ps,pn=header(raw,3)
    loads=[struct.unpack_from("<IIQQQQQQ",raw,ph+i*ps) for i in range(pn)]
    loads=[row for row in loads if row[0]==1]
    checked={}
    for key,info,idx,pc,width in symbols(raw,sections):
        if key not in ("hia_table","rust_table","cpp_table"):
            continue
        require(key not in checked and info&15==2,"repeated entry")
        code=resolve(raw,loads,pc,width)
        item=build["linked"][key]
        require(item=={"bytes":width,"offset":sections[idx][4]+pc-sections[idx][3],"sha256":digest(code)},
                "different linked body")
        checked[key]=classifier(raw,loads,pc,code,key)
    require(len(checked)==3,"missing implementation")
    require(len({x["table_sha256"] for x in checked.values()})==1,"different constants")
    return {"image_sha256":digest(raw),"symbols":checked}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--image",required=True,type=Path)
    p.add_argument("--build",required=True,type=Path)
    args=p.parse_args()
    print(json.dumps(inspect(args.image.read_bytes(),json.loads(args.build.read_bytes())),indent=2,sort_keys=True))
