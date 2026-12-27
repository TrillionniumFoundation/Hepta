"""Batch wire format, pinned inputs, and replay cases. No ELF generation."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent/"native-object-loop"
PRIOR = {"corpus.py":"319303211a2c8ed60684c6e381a4b73aec3d8f42264168021657870c0399b1c2",
         "object_loop.hepta":"2a55e85b61b0ca42c2f078807b26822dccb043d306a82ce525d807d9ce93ed85",
         "controlled.json":"2480aa32d71480b11a517bad1ced889c47cc0d3691609586d46a74bfad028baa"}
if sha256((OLDER/"corpus.py").read_bytes()).hexdigest()!=PRIOR["corpus.py"]:
    raise ValueError("frozen corpus changed")
sys.path.append(str(OLDER))
from corpus import PINS,RESERVED,bundle,cases,digest,frozen,read,require,unique,unpack

MAX_IN,WORK,OUT = 17296,7696,3824
AUTO = (1<<64)-1
FRAME = 4296


def snapshot():
    return {**frozen(),**{"native-object-loop/"+k:read(OLDER/k,h) for k,h in PRIOR.items()}}


def packet(items):
    require(1<=len(items)<=4,"batch count")
    wire = bytearray(struct.pack("<8sQ",b"HBATCH01",len(items)))
    for item in items:
        require(len(item["frame"])==FRAME,"component frame")
        wire.extend(struct.pack("<QQQ",item.get("offset",AUTO),item.get("size",AUTO),item["binding"]))
        wire.extend(item["frame"])
    return bytes(wire)


def group(label,name,members,code=None,transform=None,trim=None):
    data = packet(members)
    if transform is not None:
        data = transform(data)
    inputs = [data,b"\xcc"*WORK,b"\xa5"*OUT]
    if trim is not None:
        inputs[trim] = inputs[trim][:-1]
    return dict(category=label,name=name,items=members,inputs=inputs,code=code)


def build_cases(files):
    source = cases(files)
    old = json.loads(files["native-object-loop/controlled.json"],object_pairs_hook=unique)
    sequences = {"original":[],"selected":[]}
    fixture = {}
    for prior,row in zip(old["records"],source,strict=True):
        key = row["category"],row["name"]
        packet = row["inputs"][0]
        require((prior["category"],prior["name"])==key and prior["frame_sha256"]==digest(packet)
                and prior["core_status"]==row["code"],"upstream record")
        item = dict(frame=packet,binding=1,case=key)
        if row["code"]==0:
            require(digest(row["body"])==prior["text_sha256"],"frozen code")
            item.update(body=row["body"],symbol=row["symbol"],earlier=prior["object_sha256"])
        if row.get("pair"):
            item.update(pair=row["pair"])
            sequences[key[0]].append(item)
        fixture[key] = item
    tests = []
    # 49 + 47 pairs. Include both manual variants without merging them with the same names.
    for label,items in sequences.items():
        sizes = [4]*11+([3,2] if label=="original" else [3])
        require(sum(sizes)==len(items),"corpus partition")
        p = 0
        for j,m in enumerate(sizes):
            members = [dict(t,binding=int(j%2==0 or k in (0,m-1))) for k,t in enumerate(items[p:p+m])]
            require(len({v["symbol"] for v in members})==m,"fixture symbol collision")
            tests.append(group(label,f"{label}_{j:02d}",members,0))
            p += m
    weighted,identity,square,constant = sequences["original"][:4]
    maximum = fixture["boundary","maximum_644"]
    def named(item,symbol):
        # Deliberate raw frame exercise, not a source identity claim.
        return dict(binding=1,case=("symbol_extent",symbol.decode("ascii")),body=item["body"],symbol=symbol,
                    frame=item["frame"][:4160]+struct.pack("<Q128s",len(symbol),symbol))
    def insert(name,items,status=0,**kwargs):
        tests.append(group("negative" if status else "example",name,items,status,**kwargs))
    insert("single_weighted",[weighted])
    insert("public_pair",[weighted,identity])
    claimed,off = [],0
    for t,g in zip((square,weighted,identity,constant),(1,0,1,0),strict=True):
        claimed.append(dict(t,binding=g,offset=off,size=len(t["body"])))
        off += len(t["body"])
    insert("mixed_claimed",claimed)
    insert("prefixes",[named(weighted,b"foo"),named(square,b"foo1"),named(identity,b"Foo"),named(constant,b"foo_")])
    largest = [dict(named(maximum,b"X"*127+bytes([65+i])),binding=i%2) for i in (3,0,2,1)]
    insert("maximum_3816",largest)
    insert("same_symbol",[weighted,weighted],16)
    insert("same_mixed",[weighted,dict(weighted,binding=0)],16)
    insert("same_local_late",[weighted,dict(identity,binding=0),square,dict(identity,binding=0)],16)
    insert("same_last_128",largest[:-1]+[dict(largest[0])],16)
    insert("nonzero_start",[dict(weighted,offset=1),identity],17)
    insert("overlap",[weighted,dict(identity,offset=len(weighted["body"])-1)],17)
    insert("late_overlap",claimed[:-1]+[dict(claimed[-1],offset=0)],17)
    insert("gap",[weighted,dict(identity,offset=len(weighted["body"])+1)],17)
    insert("extreme_offset",[weighted,dict(identity,offset=AUTO-1)],17)
    insert("incorrect_size",[weighted,dict(identity,size=len(identity["body"])+1)],17)
    insert("empty_size",[weighted,dict(identity,size=0)],17)
    insert("binding",[weighted,dict(identity,binding=2)],18)
    insert("no_global",[dict(weighted,binding=0),dict(identity,binding=0)],18)
    base = [weighted,identity]
    insert("magic",base,15,transform=lambda x:b"!"+x[1:])
    for count in (0,1,5,AUTO):
        insert("count_"+str(count),base,15,transform=lambda x:x[:8]+struct.pack("<Q",count)+x[16:])
    insert("incomplete_header",base,1,transform=lambda x:x[:15])
    insert("truncated_record",base,15,trim=0)
    insert("short_workspace",base,1,trim=1)
    insert("short_output",base,1,trim=2)
    for n in sorted(RESERVED|{"__hia_","__hia_sentinel"}):
        insert("reserved_"+n,[weighted,identity,square,named(constant,n.encode())],14)
    for label,case,code in (("bad_symbol","late_tail",13),("frame","unknown_magic",2),
                             ("rejected_plan","clobber_live_parameter",7),
                             ("rejected_plan","wrong_return_after_writes",11)):
        insert("last_"+case,[weighted,identity,square,fixture[label,case]],code)
    return tests


def names_and_body(items):
    body = bytearray()
    records = []
    for item in items:
        name = item["symbol"].decode("ascii")
        records.append({"name":name,"global":bool(item["binding"]),"offset":len(body),"size":len(item["body"])})
        body.extend(item["body"])
    return bytes(body),records


def compare_core(program,prior):
    """Prove a syntactic identity modulo passing one new row base with each readbuf."""
    current = {f["name"]:f for f in program.as_dict()["functions"]}
    old = {f["name"]:f for f in prior.as_dict()["functions"]}
    shifted = {"elf_name","reserved_name","copy_name","produce","check_padding",
               "schedule","schedule_one","encode","encode_one"}
    count = 0
    for name in sorted(shifted):
        doc = deepcopy(current[name])
        require(doc["params"].pop()=={"name":"rowbase","type":"u64"},"frame parameter")
        carrying = {b["id"] for b in doc["blocks"] if any(p["type"]=="readbuf" for p in b["params"])}
        for b in doc["blocks"]:
            if b["id"] not in carrying:
                continue
            base = "rowbase" if b["id"]==doc["entry"] else "base_"+b["id"]
            require(b["params"].pop()=={"name":base,"type":"u64"},"frame pass-through")
            term = b["term"]
            edges = [term] if term["op"]=="jump" else [term["then"],term["else"]] if term["op"]=="branch" else []
            for edge in edges:
                if edge["target"] in carrying:
                    require(edge["args"].pop()==base,"frame edge")
            if b["id"]=="loop" and name in ("elf_name","copy_name"):
                a,d = b["ops"][:2]
                require(a==dict(op="const",out=[dict(name="relative",type="u64")],args=[],attrs={"value":4168})
                        and d["op"]=="int.add.wrap" and d["args"]==["relative",base],"name field offset")
                a["out"] = d["out"]
                del b["ops"][1]
                count += 1
            for op in b["ops"]:
                if op["op"]!="call":
                    continue
                target = op["attrs"]["function"]
                if target in shifted|{"fetch_record"}:
                    require(op["args"].pop()==base,"frame call")
                    if target=="fetch_record":
                        op["attrs"]["function"] = "fetch"
                        count += 1
        require(doc==old[name],"adapted function differs: "+name)
    same = sorted(k for k in old if old[k]==current.get(k))
    changed = set(old)-set(same)-shifted
    require(changed=={"object_loop","elf_object","elf_symbols","clear_object","copy_body","elf_sections"},
            "unexpected helper changes")
    return dict(identical=same,row_relative=sorted(shifted),shifted_read_sites=count)
