"""Standalone byte and receipt review. No compiler, solver, build or executable loading."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from,iter_unpack,pack

HERE=Path(__file__).resolve().parent
PIN="3a61475947a2144b75479cfd755a7c838a6d2bd940b9718c444f2264983f4713"
EXPORT="wsp_f64_196_transaction"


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
    for file in ("logic.py","replay.py"):
        assert digest((HERE/file).read_bytes())==doc["scripts"][file]
    inputs=doc["inputs"]
    pub=inputs["public_core"].encode()
    obj,current,old=[bytes.fromhex(inputs[name+"_hex"]) for name in ("object","current_elf","legacy_elf")]
    assert digest(pub)=="ae765359d02706256d7cb4615f0d3f7d4d27a3ebe89bd2feff51ac2d622e1b47"
    assert digest(obj)=="369aa0a3e1b0662934acde06d3dc343bccd04c194019d1030213be14e3bc5d17"
    assert digest(current)=="89368cd7304c6239ec0877ab8d82ad0258fa1c69e8f605f039d951fc69d0d3e3"
    assert digest(old)=="32e0facb37a3ac76e8da2c5c09e98cdf618d2a78a6e378419c9c4aec4eba0dfd"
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
    assert len(set(q["name"] for q in queries))==len(queries)==82
    for row in queries:
        assert len(bytes.fromhex(row["query_sha256"]))==32
        assert row["z3"]==row["cvc5"]==("sat" if row["name"].startswith("witness_") else "unsat")
    counts=Counter(row["z3"] for row in queries)
    assert counts=={"sat":6,"unsat":76}
    assert len(doc["changed_immediates"])==9 and doc["induction"]["binary64_words"]==196
    assert {q["name"] for q in queries if q["name"].startswith("legacy_")}=={
        "legacy_length_rejected_"+str(i) for i in range(3)}
    prev=(HERE.parent/"wsp147-proof"/"evidence.json").read_bytes()
    host=(HERE.parent/"wsp147-recovery"/"evidence.json").read_bytes()
    assert digest(prev)==doc["reference_147"]
    old=json.loads(prev)
    for name,ref in old["scripts"].items():
        assert digest((HERE.parent/"wsp147-proof"/name).read_bytes())==ref
    delta=[]
    for now,was in zip(doc["listing"],old["listing"],strict=True):
        if now!=was:
            assert now[2]==was[2]=="imm" and now[0]==was[0] and now[3][0]==was[3][0]
            assert now[3][1]=={480:640,1176:1568,1656:2208}[was[3][1]]
            delta.append([now[0],was[3][1],now[3][1]])
    assert delta==doc["changed_immediates"]
    data=(HERE/"recovery.json").read_bytes()
    assert digest(data)=="932a0c28da7ec3cd709f0e9e56a4093bf03d1d12985426097021606aa5fa0399"
    h=json.loads(data)
    assert digest(host)==h["prior"] and h["public"]["proof"]==PIN
    for name,ref in json.loads(host)["scripts"].items():
        assert digest((HERE.parent/"wsp147-recovery"/name).read_bytes())==ref
    for file in ("fixtures.py","recover.py"):
        assert digest((HERE/file).read_bytes())==h["scripts"][file]
    assert h["primary"]+h["interrupted_restarts"]==h["exact_trace_matches"]==209
    assert h["restored_by"]==json.loads(host)["local"]["counts"]["restored_by"]
    assert h["same_directory_chain"]==json.loads(host)["local"]["same_directory_chain"]
    assert h["synthetic"]["all_restored"]==h["synthetic"]["parent"]
    assert len(h["controls"]["legacy_mix"])==8
    for a,e,r,c147,c196 in h["controls"]["legacy_mix"]:
        assert c147==(0 if a==e==r==147 else 1<<32 if a==196 else 1)
        assert c196==(0 if a==e==r==196 else 1)
    print(json.dumps(dict(recovery_trace_matches=209,immediate_changes=9,receipt="matched",decoded=768,bytes=len(linked),recorded=counts,
                          solved_here=False,loaded_target=False),sort_keys=True))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("run without -O")
    main()
