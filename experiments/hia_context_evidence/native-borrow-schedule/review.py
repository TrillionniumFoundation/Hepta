"""Standard-library-only integrity and byte-partition review. Does not invoke either solver."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
EVIDENCE="5b730f2ba53f2a0ab2bd87577762777259ebcf74998ffa653667c06329da55ca"


def require(ok,what):
    if not ok:
        raise ValueError(what)


def digest(b):
    return sha256(b).hexdigest()


def review(requested):
    raw=(HERE/"evidence.json").read_bytes()
    require(digest(raw)==EVIDENCE,"frozen evidence identity")
    e=json.loads(raw)
    for name,pin in {**e["scripts"],"borrow_pair.hepta":e["pinned"]["borrow_pair.hepta"]}.items():
        require(digest((HERE/name).read_bytes())==pin,name)
    require(e["loaded"] is e["invoked"] is e["production_authority"] is False,"scope")
    d=e["direct"]
    m=d["meta"]
    obj,final=bytes.fromhex(d["object_hex"]),bytes.fromhex(d["linked_hex"])
    require(digest(obj)==m["object_sha256"] and digest(final)==m["linked_sha256"],"ELF pair")
    size=m["text_bytes"]
    start=m["object_text_offset"]
    old=bytearray(obj[start:start+size])
    start=m["linked_text_offset"]
    body=final[start:start+size]
    require(digest(old)==m["object_text_sha256"] and digest(body)==m["linked_text_sha256"],"text")
    for pc,target in m["calls"]:
        require(old[pc:pc+5]==bytes.fromhex("e800000000"),"rel32 placeholder")
        struct.pack_into("<i",old,pc+1,target-pc-5)
    require(old==body,"exact relocation")
    pos=0
    for pc,h,op in d["listing"]:
        enc=bytes.fromhex(h)
        require(pc==pos and 0<len(enc)<=15 and enc==body[pc:pc+len(enc)] and op,"raw instruction")
        pos+=len(enc)
    require(pos==size and len(d["listing"])==d["model_counts"]["decoded_instructions"] and
            [q["result"] for q in d["checks"]]==["sat"]+["unsat"]*4 and d["official"]=="smt_validated","Safe Core")
    counts=Counter()
    for row in e["queries"]:
        expected="sat" if row["name"].startswith(("witness_","negative_")) else "unsat"
        require(digest(row["smt2"].encode())==row["query_sha256"] and row["z3"]==row["cvc5"]==expected,
                "solver record")
        counts[expected]+=1
    require(dict(counts)==e["dual_counts"] and len(e["queries"])==18,"obligation set")
    pairs=e["prior_pairs"]
    require(len(pairs)==11 and sum(p["schedules"] for p in pairs)==34 and all(
        p["prefix"][-1]["name"]=="no_read_write_or_write_write_conflict"
        and all(q["result"]=="unsat" for q in p["prefix"]) for p in pairs),"earlier pair binding")
    if requested is not None:
        results=[q["smt2"] for q in e["queries"] if q["name"]==requested]
        require(len(results)==1,"unknown query")
        return results[0]
    return dict(text_bytes=size,decoded=len(d["listing"]),core_ops=d["core_operations"],vm=e["vm"]["cases"],
                dual=dict(counts),prior_pairs=len(pairs),prior_schedule_count=34)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--query",help="emit one verified SMT-LIB text")
    data=review(parser.parse_args().query)
    if isinstance(data,str):
        print(data,end="")
    else:
        print(json.dumps(data,sort_keys=True))
