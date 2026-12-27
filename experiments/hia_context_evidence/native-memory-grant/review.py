"""Offline integrity and single-case review. Never opens a shared object as executable code."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack_from
import sys

HERE=Path(__file__).resolve().parent
PIN="bdb86fbd109660e703cb130802fd01b72e50fffb252b7f71f67cba30a7457ddf"


def need(value,reason):
    if not value:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def exports(image):
    need(image[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HH",image,16)==(3,62),"x64 shared ELF")
    off,=unpack_from("<Q",image,40)
    size,count=unpack_from("<HH",image,58)
    need(size==64 and off+count*size<=len(image),"section table")
    sections=[unpack_from("<IIQQQQIIQQ",image,off+size*i) for i in range(count)]
    sym,=[row for row in sections if row[1]==11]
    strings=sections[sym[6]]
    names=image[strings[4]:strings[4]+strings[5]]
    need(sym[9]==24 and not sym[5]%24 and strings[1]==3,"dynsym")
    out=[]
    for pos in range(sym[4],sym[4]+sym[5],24):
        name,info,other,section,_,_=unpack_from("<IBBHQQ",image,pos)
        if section and info>>4 in (1,2) and other==0:
            out.append(names[name:names.index(0,name)].decode("ascii"))
    return out


def image(d):
    obj,final=bytes.fromhex(d["object_hex"]),bytes.fromhex(d["linked_hex"])
    need(digest(obj)==d["object_sha256"] and digest(final)==d["linked_sha256"],"ELF digests")
    need(exports(final)==[d["symbol"]],"one distinct export")
    count=d["text_size"]
    a,b=d["object_text_offset"],d["linked_text_offset"]
    body=bytearray(obj[a:a+count])
    for pc,dest in d["calls"]:
        need(body[pc:pc+5]==bytes.fromhex("e800000000"),"call slot")
        body[pc+1:pc+5]=pack("<i",dest-pc-5)
    need(len(d["calls"])==17 and len(body)==count and digest(body)==d["text_sha256"]
         and body==final[b:b+count],"whole text")
    return body


def verify():
    raw=(HERE/"evidence.json").read_bytes()
    need(digest(raw)==PIN,"receipt")
    d=json.loads(raw)
    for k,pin in {**d["sources"],**d["scripts"]}.items():
        need(digest((HERE/k).read_bytes())==pin,"project input "+k)
    need(not any(d[k] for k in ("loaded","invoked","hardware_atomicity","whole_official_smt","production_authority")),
         "scope")
    a,b=d["selector"],d["grant"]
    need([a["symbol"],a["arity"],b["symbol"],b["arity"]]==["hia_memory_select_v2",14,"hia_memory_grant_v1",22],
         "identities")
    left,right=image(a),image(b)
    split=a["function_spans"][a["symbol"]][0]
    need(split==b["function_spans"][b["symbol"]][0] and left[:split]==right[:split]
         and a["text_sha256"]==d["prior"]["text"],"old worker eligibility bridge")
    need(len(d["abi_refusals"])==8 and len(d["vm"]["input_refusals"])==6,"incompatible interfaces")
    checks=Counter()
    labels=set()
    for row in d["queries"]:
        name=row["name"]
        want="sat" if name.startswith("witness_") else "unsat"
        need(row["cvc5"]==row["z3"]==want and name not in labels,"solver outcomes")
        labels.add(name)
        checks[want]+=1
    need(dict(checks)==d["totals"] and {"grant_uses_actual_ready_set","no_aba_on_success",
         "original_tickets_commute_after_cas_retry"}<=labels,"proof inventory")
    sys.path.insert(0,str(HERE))
    import contract as c
    need(c.exhaustive()==d["vm"]["model_sweep"] and c.races()==d["races"],"integer state model")
    for row in d["vm"]["examples"]:
        need(row["proposal"]==c.decision(c.Words(*row["words"]),row["plan"]),"decision")
    for row in d["vm"]["cas"]:
        need((row["after"],row["won"])==c.cas(row["resident"],row["expected"],row["proposal"]),"CAS model")
    return d


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--example")
    args=cli.parse_args()
    report=verify()
    if args.example:
        result,=[r for r in report["vm"]["examples"] if r["name"]==args.example]
    else:
        result=dict(abi=[report[k]["symbol"] for k in ("selector","grant")],proofs=report["totals"],
                    VM_pairs=report["vm"]["paired_calls"],cases=report["vm"]["model_sweep"]["cases"],
                    race_orders=report["races"]["two_actor_cases"],hardware_atomicity=False)
    print(json.dumps(result,sort_keys=True))
