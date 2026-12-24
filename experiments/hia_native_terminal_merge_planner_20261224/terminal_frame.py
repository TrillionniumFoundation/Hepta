"""Host framing, independent reference and exact verified-Core readback only."""
import copy,hashlib,json,re,struct
from collections import Counter
MAGIC=int.from_bytes(b"HIA_TMR1","little");OUT_MAGIC=int.from_bytes(b"HIA_TMO1","little")
BLOCK=320;EDGE=176;MAX_BLOCKS=64;MAX_EDGES=128;MASK=(1<<64)-1
INVALID=0xffffffff;NO_SPACE=0xfffffffe
TYPE={"u64":1,"usize":2,"u32":3,"u8":4,"bool":5,"readbuf":6,"mutbuf":7,"buffer":8,"chain":9,"u16":10,"i64":11,"isize":12,"i32":13,"i8":14,"i16":15,"unit":16}
EFFECT={"alloc":1,"read":2,"write":4,"trap":8}
TERM={"ret":1,"jump":2,"branch":3,"trap":4}
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def U(buf,at):return struct.unpack_from("<Q",buf,at)[0]
def put(buf,at,v):struct.pack_into("<Q",buf,at,v)
def frame(doc,selected,opcode_ids):
    """Extract only from the independently verified Core dictionary."""
    from hepta.hia_opcodes import OPCODES
    functions={f["name"]:f for f in doc["functions"]}
    fs=[functions[name] for name in selected];need(len(fs)==len(set(selected)),"unique selected whole functions")
    index={};blocks=[];edges=[];binding=[]
    for f in fs:
        fid=int(f["name"][1:]);need(f["name"]=="f"+str(fid) and 0<=fid<128,"bounded canonical numeric function id")
        symbols={};types={}
        # Function formal parameters share the verified entry block's
        # names. Use the canonical block/operation definition order.
        for block in f["blocks"]:
            for param in block["params"]:
                name=param["name"];need(name not in symbols,"unique verified SSA definition")
                symbols[name]=len(symbols);types[name]=param["type"]
            for op in block["ops"]:
                for v in op["out"]:
                    name=v["name"];need(name not in symbols,"unique verified SSA output")
                    symbols[name]=len(symbols);types[name]=v["type"]
        for block in f["blocks"]:
            bid=int(block["id"][1:]);need(block["id"]=="b"+str(bid) and 0<=bid<256,"bounded exact numeric block label")
            n=len(block["params"]);need(n<=16,"bounded parameter vector")
            row=bytearray(BLOCK);i=len(blocks);index[f["name"],block["id"]]=i
            for at,v in ((0,fid),(8,bid),(16,int(block["id"]==f["entry"])),(24,n)):put(row,at,v)
            for j,param in enumerate(block["params"]):
                row[32+j]=TYPE[param["type"]];put(row,48+8*j,symbols[param["name"]])
            ops=block["ops"];put(row,176,len(ops));mask=0
            for op in ops:
                spec=OPCODES[op["op"]]
                for e in spec.effects:mask|=EFFECT[e]
                if spec.traps:mask|=EFFECT["trap"]
                if op["op"]=="call":
                    for e in functions[op["attrs"]["function"]]["effects"]:mask|=EFFECT[e]
            put(row,264,mask)
            if ops:
                op=ops[0];outs=op["out"]
                for at,v in ((184,opcode_ids[op["op"]]),(192,len(op["args"])),(200,len(outs)),(256,len(op["attrs"]))):put(row,at,v)
                if len(outs)==1:
                    put(row,208,symbols[outs[0]["name"]]);put(row,216,TYPE[outs[0]["type"]])
                if op["op"]=="const":
                    value=op["attrs"]["value"];put(row,224,int(value)&MASK)
            term=block["term"];put(row,232,TERM[term["op"]])
            if term["op"]=="ret":
                vals=term["values"];need(len(vals)<=1,"explicit single-result/void frame")
                put(row,240,len(vals))
                if vals:
                    put(row,248,symbols[vals[0]]);put(row,312,TYPE[types[vals[0]]])
            elif term["op"]=="branch":put(row,304,symbols[term["cond"]])
            body=canonical({"ops":block["ops"],"term":term,"params":block["params"],"function_effects":f["effects"],"function_returns":f["returns"]})
            row[272:304]=hashlib.sha256(body).digest()
            blocks.append(bytes(row))
            binding.append({"index":i,"function":f["name"],"block":block["id"],"canonical_body_sha256":sha(body),"ordered_parameter_names":[x["name"] for x in block["params"]],"ordered_parameter_types":[x["type"] for x in block["params"]]})
            for arm,edge in (([(1,term)] if term["op"]=="jump" else [(2,term["then"]),(3,term["else"])] if term["op"]=="branch" else [])):
                args=edge["args"];need(len(args)<=16,"bounded edge args")
                edges.append((i,(f["name"],edge["target"]),arm,args,symbols,types))
    e_rows=[];edge_bind=[]
    for src,target,arm,args,symbols,types in edges:
        need(target in index,"selected intra-function target")
        dst=index[target];row=bytearray(EDGE)
        for at,v in ((0,src),(8,dst),(16,arm),(24,len(args))):put(row,at,v)
        for j,name in enumerate(args):
            row[32+j]=TYPE[types[name]];put(row,48+8*j,symbols[name])
        e_rows.append(bytes(row));edge_bind.append({"source":src,"target":dst,"arm":arm,"ordered_argument_names":list(args)})
    need(1<=len(blocks)<=MAX_BLOCKS and len(e_rows)<=MAX_EDGES,"bounded graph frame")
    raw=struct.pack("<QQQQ",MAGIC,1,len(blocks),len(e_rows))+b"".join(blocks)+b"".join(e_rows)
    return raw,{"blocks":binding,"edges":edge_bind,"source_frame_sha256":sha(raw),"selected_functions":selected,
                "scope":"exact verified typed Core framing and canonical body digest; no host representative or eligibility labels supplied"}
def parse_frame(raw,opcode_count,const_opcode):
    need(32<=len(raw)<=1<<20,"frame length");magic,version,n,e=struct.unpack_from("<QQQQ",raw)
    need(magic==MAGIC and version==1 and 1<=n<=MAX_BLOCKS and e<=MAX_EDGES,"header")
    need(len(raw)==32+n*BLOCK+e*EDGE,"exact length")
    blocks=[raw[32+i*BLOCK:32+(i+1)*BLOCK] for i in range(n)]
    edges=[raw[32+n*BLOCK+j*EDGE:32+n*BLOCK+(j+1)*EDGE] for j in range(e)]
    seen=set();entries=Counter();funcs=set()
    for b in blocks:
        f,l,en,pc=struct.unpack_from("<QQQQ",b);need(f<128 and l<256 and en<=1 and pc<=16,"block header")
        need((f,l) not in seen,"duplicate label");seen.add((f,l));entries[f]+=en;funcs.add(f)
        pt=list(b[32:48]);ids=[U(b,48+j*8) for j in range(16)]
        need(all(1<=t<=16 for t in pt[:pc]) and not any(pt[pc:]) and not any(ids[pc:]) and len(set(ids[:pc]))==pc,"canonical typed params")
        ops,op,args,outs,out_id,out_type,literal,term,ret_count,ret_id,attr_count,effects=struct.unpack_from("<"+"Q"*12,b,176)
        cond,ret_type=struct.unpack_from("<QQ",b,304)
        need(ops<=8192 and 1<=term<=4 and effects<=15 and ret_count<=1,"body/term shape")
        if ops==0:need(not any((op,args,outs,out_id,out_type,literal,attr_count,effects)),"empty op canonical")
        else:
            need(1<=op<=opcode_count and args<=16 and outs<=16 and attr_count<=16,"first op frame")
            need((outs==1 and 1<=out_type<=16) or (outs!=1 and out_id==out_type==0),"op result frame")
            need(outs!=1 or out_id not in ids[:pc],"first output unique from params")
            need(op==const_opcode or literal==0,"literal field")
        if term==1:
            need((ret_count==0 and ret_id==ret_type==0) or (ret_count==1 and 1<=ret_type<=16),"return shape")
        else:need(not any((ret_count,ret_id,ret_type)),"nonreturn shape")
        need(term==3 or cond==0,"condition field")
    need(all(entries[f]==1 for f in funcs),"entry inventory")
    arms=Counter()
    for x in edges:
        src,dst,arm,argc=struct.unpack_from("<QQQQ",x)
        need(src<n and dst<n and 1<=arm<=3 and argc<=16,"edge header")
        sb,db=blocks[src],blocks[dst]
        need(U(sb,0)==U(db,0) and U(db,16)==0 and U(db,24)==argc,"edge target contract")
        need(x[32:32+argc]==db[32:32+argc] and not any(x[32+argc:48]) and not any(x[48+8*argc:]),"edge vector")
        arms[src,arm]+=1
    for i,b in enumerate(blocks):
        term=U(b,232);observed=tuple(arms[i,j] for j in (1,2,3))
        need(observed==((1,0,0) if term==2 else (0,1,1) if term==3 else (0,0,0)),"edge arm inventory")
    return blocks,edges
def reference(raw,cap,workspace,opcode_count,const_opcode):
    try:blocks,edges=parse_frame(raw,opcode_count,const_opcode)
    except ValueError:return INVALID,None
    n,e=len(blocks),len(edges);size=32+8*n+EDGE*e
    if workspace<512 or cap<size or cap>1<<20:return NO_SPACE,None
    groups={};mapping=[]
    for i,b in enumerate(blocks):
        pc=U(b,24);typ=bytes(b[32:32+pc]);ids=[U(b,48+j*8) for j in range(pc)]
        key=None
        if U(b,16)==0 and U(b,232)==1 and U(b,240)==1 and U(b,312)==1 and U(b,264)==0:
            if U(b,176)==0 and U(b,248) in ids:
                slot=ids.index(U(b,248))
                if typ[slot]==1:key=(U(b,0),typ,"parameter",slot)
            elif U(b,176)==1 and (U(b,184),U(b,192),U(b,200),U(b,216),U(b,256))==(const_opcode,0,1,1,1) and U(b,208)==U(b,248):
                key=(U(b,0),typ,"constant",U(b,224))
        rep=i if key is None else groups.setdefault(key,i)
        mapping.append(rep)
    result=bytearray(struct.pack("<QQQQ",OUT_MAGIC,n,e,sum(i!=r for i,r in enumerate(mapping))))
    result.extend(struct.pack("<"+"Q"*n,*mapping))
    for x in edges:
        row=bytearray(x);put(row,8,mapping[U(x,8)]);result.extend(row)
    return size,bytes(result)
def apply_native(doc,binding,result,raw):
    """Materialize only the native discovered mapping; independently verify it."""
    n=len(binding["blocks"]);e=len(binding["edges"])
    need(len(result)==32+8*n+EDGE*e and struct.unpack_from("<QQQ",result)==(OUT_MAGIC,n,e),"native result header")
    maps=struct.unpack_from("<"+"Q"*n,result,32)
    need(all(0<=x<=i for i,x in enumerate(maps)),"earliest map range")
    redirects={}
    for i,r in enumerate(maps):
        if i==r:continue
        a,b=binding["blocks"][i],binding["blocks"][r]
        need(a["function"]==b["function"] and a["ordered_parameter_types"]==b["ordered_parameter_types"],"native same function/type signature")
        redirects.setdefault(a["function"],{})[a["block"]]=b["block"]
    base=32+n*BLOCK
    for j,edge in enumerate(binding["edges"]):
        original=raw[base+j*EDGE:base+(j+1)*EDGE];new=result[32+8*n+j*EDGE:32+8*n+(j+1)*EDGE]
        expected=bytearray(original);put(expected,8,maps[edge["target"]])
        need(bytes(expected)==new,"exact native output edge vector preserved")
    result_doc=copy.deepcopy(doc)
    for f in result_doc["functions"]:
        r=redirects.get(f["name"],{})
        f["blocks"]=[b for b in f["blocks"] if b["id"] not in r]
        for b in f["blocks"]:
            t=b["term"]
            if t["op"]=="jump":t["target"]=r.get(t["target"],t["target"])
            elif t["op"]=="branch":
                for k in ("then","else"):t[k]["target"]=r.get(t[k]["target"],t[k]["target"])
    return result_doc,redirects
