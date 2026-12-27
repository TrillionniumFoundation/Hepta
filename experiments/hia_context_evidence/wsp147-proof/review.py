"""Standalone byte and receipt review. No compiler, solver, build or executable loading."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from,iter_unpack,pack

HERE=Path(__file__).resolve().parent
PIN="a9c654edf2efbaf1a527291c11ad72d4c53755bcf1e32663110c317869fd21df"
EXPORT="wsp_f64_147_transaction"


def digest(blob):
    return sha256(blob).hexdigest()


def cstring(blob,off):
    return blob[off:blob.index(b"\0",off)].decode("ascii")


def sections(data,kind):
    assert data[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HH",data,16)==(kind,62)
    start,=unpack_from("<Q",data,40)
    width,n,idx=unpack_from("<HHH",data,58)
    assert width==64 and start+n*width==len(data)
    rows=list(iter_unpack("<IIQQQQIIQQ",data[start:]))
    def content(item):
        return data[item[4]:item[4]+item[5]]
    names=content(rows[idx])
    table={cstring(names,item[0]):content(item) for item in rows}
    text,=[row for row in rows if cstring(names,row[0])==".text"]
    assert text[1:6]==(1,6,0,64,4917) if kind==1 else text[1:6]==(1,6,4128,4128,4917)
    symbols=".dynsym" if kind==3 else ".symtab"
    strings=".dynstr" if kind==3 else ".strtab"
    spec={cstring(table[strings],off):(val,size,kindinfo,sec)
          for off,kindinfo,other,sec,val,size in iter_unpack("<IBBHQQ",table[symbols])}
    assert spec[EXPORT]==(text[3]+4410,507,18,rows.index(text))
    if kind==1:
        assert spec["__hia_native_fn_0"]==(0,4410,2,1)
    return table


def check_listing(data,listing):
    alu={"mov":0x89,"cmp":0x39,"test":0x85,"and":0x21,"add":1,"or":9}
    literals={"push":([5],"55"),"leave":([],"c9"),"ret":([],"c3"),"ud2":([],"0f0b"),
              "load8":([0,0,0],"480fb68000000000"),"store8":([0,0,1],"40888800000000")}
    cursor=0
    cells=[]
    for pc,raw,op,args in listing:
        assert pc==cursor
        if op in literals:
            a,h=literals[op]
            assert args==a
            want=bytes.fromhex(h)
            if op in ("load8","store8"):
                cells.append([pc,op])
        elif op=="immediate_alu":
            assert args[:2]==["sub",4]
            want=bytes.fromhex("4881ec")+pack("<i",args[2])
        elif op=="imm":
            assert 0<=args[0]<=2
            want=bytes([0x48,0xb8+args[0]])+pack("<Q",args[1])
        elif op in alu:
            d,s=args
            assert 0<=s<16 and 0<=d<8
            want=bytes([0x48+4*(s>>3),alu[op],0xc0+(s&7)*8+d])
        elif op in ("lea","load","store"):
            if op=="store":
                base,disp,reg=args
            else:
                reg,base,disp=args
            assert 0<=reg<16 and 0<=base<16
            first=0x48+(base>>3)+4*(reg>>3)
            opcode={"lea":0x8d,"load":0x8b,"store":0x89}[op]
            want=bytes([first,opcode,0x80+8*(reg&7)+(base&7)])
            if (base&7)==4:
                want+=b"\x24"
            want+=pack("<i",disp)
        elif op=="setcc":
            assert args[0] in (2,4) and args[1]==0
            want=bytes([0x40,15,0x90+args[0],0xc0])
        elif op in ("shl","shr"):
            assert args[0]==0 and args[1] in (32,56)
            want=bytes([0x48,0xc1,0xe0 if op=="shl" else 0xe8,args[1]])
        elif op in ("jmp","call"):
            dest,=args
            want=bytes([0xe9 if op=="jmp" else 0xe8])+pack("<i",dest-pc-5)
        else:
            assert op=="jcc" and args[0] in (2,3,4,6,7)
            want=bytes([15,0x80+args[0]])+pack("<i",args[1]-pc-6)
        cursor+=len(want)
        assert want.hex()==raw and data[pc:cursor]==want
    assert cursor==len(data)==4917 and len(listing)==768
    assert cells==[[p,"load8"] for p in (1913,1961,2173,2221,2905,2953,3956)]+[[4011,"store8"]]
    return cells


def main():
    frozen=(HERE/"evidence.json").read_bytes()
    assert digest(frozen)==PIN
    doc=json.loads(frozen)
    for file in ("logic.py","machine.py","core.py","induction.py","replay.py"):
        assert digest((HERE/file).read_bytes())==doc["scripts"][file]
    inputs=doc["inputs"]
    pub=inputs["public_core"].encode()
    obj,current,old=[bytes.fromhex(inputs[name+"_hex"]) for name in ("object","current_elf","legacy_elf")]
    assert digest(pub)=="13cab928b75a7a781cbc9e30c9151b9c9cd82f7420b2559722836ea2942381c1"
    assert digest(obj)=="a962fb92c3a972016298918d0ab179c9ad73003943f70d73d5dbc12611f7f55f"
    assert digest(current)=="84fe2ec9f9b0bb6ff7cd4d65581cebfe2fea73a799b3f25dcba43d744618ee4a"
    assert digest(old)=="3507d518815d36aaab6ef3b9665a90a726b9d5ed0d41040dac27bcab1b1081fb"
    f,=json.loads(pub)["functions"]
    blocks=f["blocks"]
    assert f["name"]==EXPORT and len(blocks)==doc["core"]["blocks"]==11
    assert {b["id"]:b["term"] for b in blocks}==doc["core"]["cfg"]
    assert sum(len(b["ops"]) for b in blocks)==doc["core"]["operations"]==58
    assert [b["id"] for b in blocks for op in b["ops"] if op["op"]=="buffer.store"]==["write_byte"]
    src,cur,prior=[sections(raw,kind) for raw,kind in ((obj,1),(current,3),(old,3))]
    assert ".hash" not in prior and ".hash" in cur and all(".gnu.hash" in table for table in (prior,cur))
    assert doc["legacy_binding_refused"]=="E_HIA_SAFE_CORE_ELF: missing section .hash"
    assert list(iter_unpack("<QQq",src[".rela.text"]))==[(4404,4<<32|4,-4),(4848,2<<32|4,-4)]
    linked=bytearray(src[".text"])
    for pc,dest in [(4403,-16),(4847,0)]:
        assert linked[pc:pc+5]==bytes.fromhex("e800000000")
        linked[pc+1:pc+5]=pack("<i",dest-pc-5)
    assert linked==cur[".text"]==prior[".text"]
    assert digest(linked)==doc["current_binding"]["linked_text_sha256"]
    assert check_listing(linked,doc["listing"])==doc["x64"]["sites"]
    assert all(not v for v in doc["scope"].values())
    queries=doc["checks"]
    assert len(set(q["name"] for q in queries))==len(queries)==79
    for row in queries:
        assert len(bytes.fromhex(row["query_sha256"]))==32
        assert row["z3"]==row["cvc5"]==("sat" if row["name"].startswith("witness_") else "unsat")
    counts=Counter(row["z3"] for row in queries)
    assert counts=={"sat":6,"unsat":73}
    print(json.dumps(dict(receipt="matched",decoded=768,bytes=len(linked),recorded=counts,
                          solved_here=False,loaded_target=False),sort_keys=True))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("run without -O")
    main()
