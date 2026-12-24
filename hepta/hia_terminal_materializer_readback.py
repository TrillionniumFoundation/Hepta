"""Typed frame/body binding, independent byte oracle, native-output serialization."""
import copy,hashlib,json,struct
from .hia_terminal_materializer_frame import frame,reference,parse_frame,U,put,need,sha,canonical,BLOCK,EDGE,INVALID,NO_SPACE,MAGIC,OUT_MAGIC
IN_MAGIC=int.from_bytes(b"HIA_TMI2","little");RESULT_MAGIC=int.from_bytes(b"HIA_TMM2","little")
LIMIT=1<<20
def extended(base,bodies,magic=IN_MAGIC):
    n,e=U(base,16),U(base,24)
    need(len(bodies)==n and all(bodies),"body inventory")
    return struct.pack("<Q",magic)+base[8:]+struct.pack("<"+"Q"*n,*(len(x) for x in bodies))+b"".join(bodies)
def build(doc,selected,opcodes):
    base,bind=frame(doc,selected,opcodes)
    fs={f["name"]:f for f in doc["functions"]};bodies=[]
    for b in bind["blocks"]:
        f=fs[b["function"]];x=next(x for x in f["blocks"] if x["id"]==b["block"])
        body=canonical({"ops":x["ops"],"term":x["term"],"params":x["params"],"function_effects":f["effects"],"function_returns":f["returns"]})
        need(sha(body)==b["canonical_body_sha256"],"independent exact body binding")
        bodies.append(body)
    return extended(base,bodies),base,bind,bodies
def decode(raw,magic,opcount,const):
    need(32<=len(raw)<=LIMIT and U(raw,0)==magic,"extended frame header")
    n,e=U(raw,16),U(raw,24);need(1<=n<=64 and e<=128,"extended counts")
    start=32+n*BLOCK+e*EDGE;need(len(raw)>=start+n*8,"length table bounds")
    base=struct.pack("<Q",MAGIC)+raw[8:start]
    blocks,edges=parse_frame(base,opcount,const)
    at=start+n*8;bodies=[]
    for i in range(n):
        size=U(raw,start+i*8);need(0<size<=len(raw)-at,"body span")
        bodies.append(raw[at:at+size]);at+=size
    need(at==len(raw),"body exhaustion")
    return base,blocks,edges,bodies
def oracle(raw,cap,ws,opcount,const):
    try:base,blocks,edges,bodies=decode(raw,IN_MAGIC,opcount,const)
    except ValueError:return INVALID,None,None
    _,plan=reference(base,LIMIT,512,opcount,const)
    need(plan is not None,"independent original plan")
    n,e=len(blocks),len(edges);reps=[U(plan,32+i*8) for i in range(n)]
    keep=[i for i,r in enumerate(reps) if i==r]
    dense={old:i for i,old in enumerate(keep)}
    mapping=[dense[x] for x in reps]
    out=bytearray(struct.pack("<QQQQ",MAGIC,1,len(keep),e))
    out.extend(b"".join(blocks[i] for i in keep))
    for edge in edges:
        x=bytearray(edge);put(x,0,mapping[U(edge,0)]);put(x,8,mapping[U(edge,8)]);out.extend(x)
    expected=extended(out,[bodies[i] for i in keep],RESULT_MAGIC)
    if ws<512 or cap<len(expected) or cap>LIMIT:return NO_SPACE,None,None
    return len(expected),expected,struct.pack("<"+"Q"*n,*mapping)
def serialize_native(doc,selected,raw,result,opcodes):
    # Correspondence is checked independently against verified original Core.
    opcount=len(opcodes);const=opcodes["const"]
    original,base,bind,_=build(doc,selected,opcodes);need(original==raw,"exact original frame binding")
    _,blocks,edges,bodies=decode(result,RESULT_MAGIC,opcount,const)
    original_by_label={(U(base,32+i*BLOCK),U(base,40+i*BLOCK)):i for i in range(len(bind["blocks"]))}
    retained={};labels=[]
    for b,body in zip(blocks,bodies):
        key=(U(b,0),U(b,8));need(key in original_by_label,"native retained label")
        ordinal=original_by_label[key];meta=bind["blocks"][ordinal]
        need(b==base[32+ordinal*BLOCK:32+(ordinal+1)*BLOCK] and sha(body)==meta["canonical_body_sha256"]==b[272:304].hex(),"exact native retained block/body")
        x=json.loads(body);need(canonical(x)==body,"canonical body bytes")
        label=(meta["function"],meta["block"]);labels.append(label)
        retained[label]={"id":label[1],"params":x["params"],"ops":x["ops"],"term":x["term"]}
    original_edges={(bind["blocks"][x["source"]]["function"],bind["blocks"][x["source"]]["block"],x["arm"]):x for x in bind["edges"]}
    for row in edges:
        src,dst,arm=U(row,0),U(row,8),U(row,16)
        label=labels[src];target=labels[dst];old=original_edges[label+(arm,)]
        oldrow=base[32+len(bind["blocks"])*BLOCK+bind["edges"].index(old)*EDGE:32+len(bind["blocks"])*BLOCK+(bind["edges"].index(old)+1)*EDGE]
        need(row[16:]==oldrow[16:] and target[0]==label[0],"exact native edge vectors")
        t=retained[label]["term"];edge=t if arm==1 else t["then" if arm==2 else "else"]
        need(edge["args"]==old["ordered_argument_names"],"immutable argument names")
        edge["target"]=target[1]
    out=copy.deepcopy(doc)
    for f in out["functions"]:
        if f["name"] in selected:
            f["blocks"]=[retained[x] for x in labels if x[0]==f["name"]]
    return out
