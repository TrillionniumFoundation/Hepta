"""Pure stdlib cross-check of archived receipts and reconstruction of the 310 definitions."""
from pathlib import Path
import sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import driver as d
from driver import HERE,need,sha,pretty,q


def check_inventory(folder,pin):
    base=folder.resolve(strict=True)
    inventory=(base/"SHA256SUMS").read_bytes()
    need(sha(inventory)==pin,"prior identity")
    for line in inventory.decode().splitlines():
        expected,key=line.split("  ")
        file=base/key
        need(file.resolve()==file and sha(file.read_bytes())==expected,"prior files")
    return base

def read(folder,name):
    raw=(folder/(name+".json")).read_bytes()
    doc=json.loads(raw)
    need(pretty(doc)==raw,"canonical receipt")
    return doc


def general(row):
    import offline,compose,bridge,model
    raw,_=offline.load()
    doc=compose.snapshot(raw)
    need(sha(raw)==row["source"],"archived source")
    table=bridge.facts(doc)
    need(sha(table)==row["complete_metadata"],"historic facts")
    temp=bytearray(table)
    n=q(table,0)
    pos,limit,calls=14,14+98304,0
    segments=[]
    generated=bytearray()
    for i,fn in enumerate(doc["functions"]):
        r=128+i*192
        temp[r+112:r+176]=bytes(64)
        body=model.wire(fn)
        need(q(table,r)==pos and len(body)==q(table,r+8) and raw[pos:pos+len(body)]==body,
             "whole definitions")
        calls+=sum(op["op"]=="call" for b in fn["blocks"] for op in b["ops"])
        generated.extend(b","+model.wire(compose.witness(fn)))
        pos+=len(body)+(i+1<n)
        if pos>=limit or i+1==n:
            segments.append([i+1,calls,pos])
            limit=pos+98304
    segments.append([n,calls,pos])
    need(segments==[v[2:] for v in row["segments"]] and sha(temp)==row["facts_without_hashes"],
         "all segmentation frontiers and unhashed fields")
    need(sha(generated)==row["identity"]["sha256"] and len(generated)==row["identity"]["bytes"],"witnesses")
    pages=[model.wire(x) for x in compose.project(doc,row["split"])]
    need(list(map(sha,pages))==row["pages"],"issued canonical bytes")
    return dict(facts=sha(table),bytes=len(table),segments=len(segments),witnesses=n,edges=calls)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--partition-dir",type=Path,default=HERE.parent/"native-module-partition")
    p.add_argument("--composition-dir",type=Path,default=HERE.parent/"native-module-composition")
    opts=p.parse_args()
    dep=check_inventory(opts.partition_dir,d.PARTITION)
    archive=check_inventory(opts.composition_dir,
        "1486a560433974bc243c750f90e9b380e776d5bfc27407366bb4b2a46bd2b2dc")
    sys.path[:0]=[str(dep),str(archive)]
    prior=read(dep,"observed")
    need(prior["previous_inventory"]==d.FIX,"fixups version")
    controls=read(HERE,"negative")
    proofs=read(HERE,"lemmas")
    identity=proofs["reader"]
    need(identity==controls["reader"] and identity["source"]==sha((HERE/"facts.hepta").read_bytes())
         and identity["core"]==d.PIN,"actual HIA controller")
    report={}
    for case in ("general","control"):
        doc=read(HERE,case)
        need(doc["reader"]==identity and doc["partition"]==prior["program"]
             and doc["checkout"]==prior["checkout"] and doc["partition_inventory"]==d.PARTITION
             and doc["fixups_inventory"]==d.FIX and doc["previous_static_receipts_only"] is True
             and all(doc[k] is False for k in ("object_emitted","object_executed","object_loaded",
                 "whole_authority_issued")),"scope")
        old=prior["records"][case]
        row,=doc["records"].values()
        need(list(doc["records"])==[case],"case")
        keys={"api":"whole_verdict","source":"source","receipt":"receipt","scratch":"scratch",
              "split":"split","page_nodes":"nodes","page_steps":"split_steps","receipt_steps":"accept_steps",
              "complete_metadata":"facts"}
        need(all(row[i]==old[j] for i,j in keys.items()) and row["pages"]==old["assembly"]["pages"]
             and row["prior_static_object"]==old["assembly"]["layout"]["relocatable_sha256"]
             and row["prior_static_text"]==old["assembly"]["layout"]["linked_text_sha256"],"full binding")
        compare=old["comparison"]
        need(row["definitions"]==compare["counts"]["functions"]==row["identity"]["witnesses"]
             and row["source_bytes"]==compare["bytes"] and row["metadata_bytes"]==65536+16*row["calls"]
             and all(row[k]==compare["counts"][k] for k in ("blocks","calls","instructions"))
             and all(row[k]==compare[k] for k in ("nodes","flow","call_sites")),"semantics")
        trace=row["segments"]
        need([r[0] for r in trace]==[101]*(len(trace)-2)+[100,0] and row["segment_count"]==len(trace)
             and trace[-1][2:]==trace[-2][2:] and trace[-1][2:4]==[row["definitions"],row["calls"]]
             and row["vm_steps"]==sum(r[1] for r in trace)
             and max(r[1] for r in trace)==row["peak_call"]<=10_000_000,"all bounded VM calls")
        report[case]=dict(edges=row["calls"],nodes=row["nodes"],steps=row["vm_steps"],
                          calls=row["segment_count"],peak=row["peak_call"],metadata_bytes=row["metadata_bytes"])
    need(len(controls["reject"])==17 and controls["protocol"]==dict(premature=35,repeated=35,nonzero_padding=2)
         and controls["example"]["source"]==sha((HERE/"examples.hepta").read_bytes())
         and not controls["object_emitted"] and not controls["generated_target_executed"],"controls")
    need({k:v["core"] for k,v in controls["boundaries"].items()}==dict(constant_changed="accepted",
         module_changed="accepted",noncall_undefined="E_HIA_SSA",large_value="E_HIA_TYPE")
         and all(v["replacement_authorized"] is False and v["new_facts"]!=controls["example"]["complete"]
                 for v in controls["boundaries"].values()),"remaining duties")
    need(len(proofs["queries"])==8 and proofs["opcodes"]==34 and not proofs["full_parser_proved"],"proof scope")
    for k,v in proofs["queries"].items():
        altered=k.endswith("_changed")
        need((v["controller"]!=d.PIN)==altered and v["z3"]==v["cvc5"]==("sat" if altered else "unsat")
             and len(v["smt_sha256"])==64 and v["smt_bytes"]>0,"local solver records")
    return dict(summary=report,general_reconstructed=general(read(HERE,"general")["records"]["general"]),
                control_receipts_only=True,static_targets_regenerated=False,vm_rerun=False,solvers_rerun=False,
                reader_refusals=17,protocol_refusals=3,host_boundaries=4,local_queries=8)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
