"""Raw verified typed Core block framing, and native decision-only relay."""
from copy import deepcopy
import struct
MASK=(1<<64)-1
TYPES={v:i+1 for i,v in enumerate(("u8","u16","u32","u64","usize","i8","i16","i32","i64","isize"))}
MAGIC=int.from_bytes(b"HIAFOLD1","little")
def _require(condition,reason):
 if not condition:raise ValueError("author fold frame: "+reason)
def frame(block):
 _require(len(block["params"])<=16 and len(block["ops"])<=1024,"block bounds")
 # Mechanical original names -> sequential typed SSA slots. No fold, alias,
 # liveness, literal deletion or arithmetic is computed by Python here.
 names=[v["name"] for v in block["params"]];types=[TYPES.get(v["type"],0) if type(v["type"]) is str else 0 for v in block["params"]];rows=[];refs=[]
 for op in block["ops"]:
  outs=op["out"];first=len(names)+1 if outs else 0;count=len(outs)
  tag=TYPES.get(outs[0]["type"],0) if count==1 and type(outs[0]["type"]) is str else 0
  kind=0;val=0
  if tag:
   k=op["op"]
   if k=="const":kind=1;val=op["attrs"]["value"]&MASK
   elif k=="int.cast" and op["attrs"]=={"mode":"wrap"}:kind=2
   elif k in ("int.add.wrap","int.sub.wrap","int.mul.wrap"):kind={"int.add.wrap":3,"int.sub.wrap":4,"int.mul.wrap":5}[k]
  # Raw references only, before extending SSA definitions.
  ri=len(refs);refs.extend(names.index(v)+1 for v in op["args"])
  rows.append((kind,tag,first,count,val,ri,len(op["args"])))
  _require(len(names)+count<=1024 and len(refs)<=8192,"slot/reference bounds")
  names.extend(v["name"] for v in outs);types.extend(TYPES.get(v["type"],0) if type(v["type"]) is str else 0 for v in outs)
 term=block["term"];last=[]
 if term["op"]=="ret":last=term["values"]
 elif term["op"]=="jump":last=term["args"]
 elif term["op"]=="branch":last=[term["cond"]]+term["then"]["args"]+term["else"]["args"]
 # Explicit trap terminators carry no SSA refs; preserve exactly.
 _require(len(last)<=64 and len(refs)+len(last)<=8192,"terminal/reference bounds")
 refs.extend(names.index(v)+1 for v in last)
 header=struct.pack("<8Q",MAGIC,len(block["params"]),len(rows),len(names),len(refs),len(last),0,0)
 return header+b"".join(struct.pack("<Q",t) for t in types)+b"".join(struct.pack("<7Q",*r) for r in rows)+b"".join(struct.pack("<Q",v) for v in refs),names,rows
def apply(block,names,rows,output):
 n=len(names);r=len(rows);size=32+16*r+8*(n+1)
 _require(len(output)==size,"result extent")
 magic,count,slots,term=struct.unpack_from("<4Q",output);_require((magic,count,slots)==(MAGIC,r,n),"result identity")
 alias=list(struct.unpack_from("<"+"Q"*(n+1),output,32+16*r));_require(alias[0]==0 and all(1<=alias[i]<=i and alias[alias[i]]==alias[i] for i in range(1,n+1)),"canonical alias range")
 _require(all(alias[i]==i for i in range(1,len(block["params"])+1)),"parameter alias")
 literals={} # Validate witness structural ownership, not evaluate fold arithmetic.
 def rename(name):return names[alias[names.index(name)+1]-1]
 result=deepcopy(block);ops=[];counts={"keep":0,"literal":0,"duplicate":0,"dead_literal":0}
 for i,(op,row) in enumerate(zip(result["ops"],rows,strict=True)):
  action,val=struct.unpack_from("<2Q",output,32+16*i)
  k,t,first,count,_,_,_=row
  _require(action in (0,1,2,3),"action")
  if action==0:
   _require(val==0 and all(alias[i]==i for i in range(first,first+count)),"preserved output alias");op["args"]=[rename(x) for x in op["args"]];ops.append(op);counts["keep"]+=1
  else:
   # Structural refusal guard only: native decisions cannot remove an effect,
   # checked operation, noninteger output, or control. No value computation.
   _require(k in (1,2,3,4,5) and count==1 and t>0,"action would alter nonfoldable operation")
   if action==1:
    _require(alias[first]==first,"literal alias");literals[first]=t
    if t>5 and val>=1<<63:val-=1<<64
    op.update(op="const",args=[],attrs={"value":val});ops.append(op);counts["literal"]+=1
   elif action==2:
    _require(alias[first]<first and literals.get(alias[first])==t,"duplicate canonical target");counts["duplicate"]+=1
   else:
    _require(alias[first]==first,"dead literal alias");literals[first]=t;counts["dead_literal"]+=1
 result["ops"]=ops
 term=result["term"]
 if term["op"]=="ret":term["values"]=[rename(x) for x in term["values"]]
 elif term["op"]=="jump":term["args"]=[rename(x) for x in term["args"]]
 elif term["op"]=="branch":
  term["cond"]=rename(term["cond"])
  for k in ("then","else"):term[k]["args"]=[rename(x) for x in term[k]["args"]]
 return result,counts
