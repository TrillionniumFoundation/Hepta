"""Read the two recorded ELF files as data and compare linked lexical paths."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from setup_lex import require,digest,MATCH
from inspect_neon import resolve,classifier
from images import header,symbols
from decode import decode


def inspect(path,build):
    raw=path.read_bytes()
    require(digest(raw)==build["sha256"] and len(raw)==build["bytes"],"wrong file identity")
    sections,_,ph,ps,pn=header(raw,3)
    loads=[struct.unpack_from("<IIQQQQQQ",raw,ph+i*ps) for i in range(pn)]
    loads=[s for s in loads if s[0]==1]
    values={}
    for key,info,idx,addr,width in symbols(raw,sections):
        if key in build["linked"]:
            code=resolve(raw,loads,addr,width)
            require(build["linked"][key]==dict(bytes=width,offset=sections[idx][4]+addr-sections[idx][3],
                    sha256=digest(code)) and info&15==2 and key not in values,"changed code")
            values[key]=addr,code
    require(set(values)==set(build["linked"]),"missing symbol")
    return raw,loads,values


def report(prior,image):
    old=json.loads((MATCH/"results/arm-411-4/build.json").read_bytes())
    new=json.loads((HERE/"results/lex-411-1/build.json").read_bytes())
    raw1,loads1,prev=inspect(prior,old)
    raw2,loads2,cur=inspect(image,new)
    results={}
    ref=json.loads((HERE/"results/verified.json").read_bytes())
    for language,size in (("cpp",596),("rust",492),("hia",428)):
        name=language+"_table"
        key=language+"_lex"
        addr,code=cur[key]
        count_pc,counter=cur[name]
        first=classifier(raw1,loads1,*prev[name],name)
        now=classifier(raw2,loads2,count_pc,counter,name)
        require(now["table_sha256"]==first["table_sha256"],"different counter table")
        if language=="cpp":
            delta=[j for j,(a,b) in enumerate(zip(decode(prev[name][1]),decode(counter),strict=True)) if a!=b]
            require(delta==[17],"C++ counter changed beyond table ADR")
        else:
            require(counter==prev[name][1],"different counter")
            delta=[]
        rows=list(decode(code[:size]))
        def target(prefix):
            value,=[addr+4*j+int(row.split("#")[1]) for j,row in enumerate(rows) if row.startswith(prefix)]
            return value
        entry=target("bl ")
        if language=="cpp":
            require(entry==count_pc,"wrong C++ call target")
        else:
            require(addr<=entry<=addr+len(code)-len(counter),"embedded target outside the symbol")
        require(resolve(raw2,loads2,entry,len(counter))==counter,"embedded count changed")
        table=resolve(raw2,loads2,target("adr "),256)
        require(digest(table)==ref["hia"]["classes_sha256"],"different row classification")
        stores=[s for s in rows if s.startswith(("stp w","str w"))]
        require(len(stores)==2 and stores[0].startswith("stp w") and stores[1].endswith("#8]"),"different row writes")
        results[language]={"symbol_bytes":len(code),"row_path_instructions":len(rows),
                "row_table_sha256":digest(table),"count_table_sha256":now["table_sha256"],
                "count_call_target_offset":entry-addr,"row_stores":stores,"changed_count_instruction_indices":delta}
    return {"new_image":new["sha256"],"prior_image":old["sha256"],"checked":results}


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--image",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(report(args.prior,args.image),indent=2,sort_keys=True))
