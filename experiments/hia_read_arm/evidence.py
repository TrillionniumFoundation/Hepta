"""Local bit-vector checks for two decoded AArch64 images and the masked HIA Core."""
from pathlib import Path
import json
import re
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from generate import snapshot,source,ANDROID
from images import load,body,digest,require
from decode import decode
sys.path.insert(0,str(HERE.parent/"hia_read_leaf_length"))
import model
import check_tuned
from check_next import z,DATA,COUNT,STOP,PRIOR,C,N,P,READ,VALID,prove,operations,masks,until,ZERO

U8=lambda i:z.BitVecVal(i,8)


def decoded(raw,name,plan):
    """Use independent instruction operands. Resolve branch offsets to label names."""
    labels=plan["labels"]
    reverse={v:k for k,v in labels.items()}
    require(len(reverse)==len(labels) and plan["frame_bytes"]==0,"unexpected plan")
    rows=[]
    for i,line in enumerate(decode(body(raw,name))):
        if re.match(r"(b[ .]|cbn?z )",line):
            ins,off=line.split("#")
            target=4*i+int(off)
            line=ins+reverse.get(target,f"@{target}")
        rows.append(line)
    return rows,{key:v//4 for key,v in labels.items()}


def guards(rows,labels):
    require(rows[:6]==["cmp x1, #256, lsl #12","b.hi too_long","cbz x1, empty","cbz x0, null",
                       "cmn x0, x1","b.hs overflow"],"changed external guard")
    for status,label in enumerate(("empty","too_long","null","overflow")):
        expected=["mov x0, #0"]+([f"movk x0, #{status}, lsl #32"] if status else [])+["ret"]
        i=labels[label]
        require(rows[i:i+len(expected)]==expected,"changed status")
    require(rows[labels["trap"]:] == ["brk #0"],"changed trap")
    reads=[]
    for i,line in enumerate(rows):
        require(not re.search(r"\b(?:[xw](?:18|19|2\d|30)|sp|[vqd](?:[89]|1[0-5]))\b",line),
                "reserved, stack or nonvolatile register")
        if "[" not in line or line in ("ldr q0, [x0, x2]","umov w6, v7.b[0]"):
            continue
        m=re.fullmatch(r"ldr(b?) [xw]\d+, \[x0, (x\d+)\]",line)
        require(m,"unexpected memory access")
        n=1 if m[1] else 8
        require(rows[i-5:i]==[f"cmp x1, #{n}","b.lo trap",f"sub x15, x1, #{n}",f"cmp {m[2]}, x15",
                             "b.hi trap"],"different scalar extent guard")
        reads.append(n)
    require(rows.count("ldr q0, [x0, x2]")==2*int("paired" in labels),"vector read count")
    return {"byte":reads.count(1),"word":reads.count(8)}


def shape(rows,l):
    require(rows[l["bulk"]:l["paired"]]==["cmp x1, #16","b.lo trap","sub x9, x1, #16","movi v4.16b, #0",
             "cmp x2, x9","b.hi trap","cbnz x4, trap","movi v5.16b, #0"]+["nop"]*5,"hot load guard")
    h=l["paired"]
    tail=l["nonempty_tail"]
    require(rows[tail:tail+12]==["cmp x1, #16","b.lo trap","sub x9, x1, #16","movi v4.16b, #0",
             "sub x8, x2, x9","cbz x8, trap","cmp x8, #15","b.hi trap","lsl x8, x8, #2",
             "mov x7, #-1","lsl x8, x7, x8","mov x2, x9"],"suffix extent")
    t=tail+12
    j=rows.index("shrn v7.8b, v6.8h, #4",h)
    require(rows[h:j]==rows[t:t+j-h],"classifier discrepancy")
    flush=["addv s5, v5.4s","fmov w6, s5","add x3, x3, x6"]
    marker=["shrn v7.8b, v6.8h, #4","fmov x4, d7"]
    flags=["shrn v7.8b, v2.8h, #4","fmov x5, d7"]
    count=["neg x6, x4","and x6, x4, x6","sub x6, x6, #1","and x6, x5, x6","fmov d7, x6",
           "cnt v7.8b, v7.8b","addv b7, v7.8b","umov w6, v7.b[0]","lsr x6, x6, #2","add x3, x3, x6"]
    index=["rbit x6, x4","clz x6, x6","lsr x6, x6, #2","b known_index"]
    require(rows[j:l["partial_word"]]==marker+["cbnz x4, partial_word","and v2.16b, v2.16b, v19.16b",
            "uaddlp v2.8h, v2.16b","uadalp v5.4s, v2.8h","add x2, x2, #16","cmp x2, x9","b.ls paired"]+
            flush+["cmp x2, x1","b.lo nonempty_tail","mov x2, x3","b done"],"clean accumulation")
    require(rows[l["partial_word"]:l["partial"]]==flush+flags+count+index,"partial reduction")
    require(rows[t+j-h:l["last_stop"]]==marker+["and x4, x4, x8"]+flags+
            ["and x5, x5, x8"]+count+["cbnz x4, last_stop","mov x2, x3","b done"],"suffix reduction")
    require(rows[l["last_stop"]:l["first_bad"]]==index,"different stop index")
    require(rows[l["known_index"]:l["known_index"]+2]==["mov x4, x6","add x5, x2, x4"],"index handoff")
    return rows[6:l["entry"]],rows[h:j]


def gen_masks(init,loop,carry):
    """Execute the straight-line classifier from LLVM disassembly with symbolic input bytes."""
    regs={"v4.16b":[U8(0)]*15+[carry]}
    for line in init:
        m=re.fullmatch(r"movi (v\d+.16b), #(\d+)",line)
        require(m and m[1] not in regs,"invalid constant")
        regs[m[1]]=[U8(int(m[2]))]*16
    require(all(b.as_long()==1 for b in regs["v19.16b"]),"missing reduction mask")
    require(loop[0]=="ldr q0, [x0, x2]","bad word address")
    regs["v0.16b"]=DATA
    for line in loop[1:]:
        op,rest=line.split(" ",1)
        dst,*args=rest.split(", ")
        require(dst in {f"v{n}.16b" for n in range(7)},"changed immutable register")
        x=regs[args[0]]
        if op=="sshr":
            require(args[1:]==["#7"],"changed byte sign replication")
            values=[a>>7 for a in x]
        elif op=="mvn":
            values=[~a for a in x]
        elif op=="mov":
            values=x
        elif op=="ext":
            require(args[2:]==["#15"],"changed predecessor lane")
            values=x[-1:]+regs[args[1]][:-1]
        else:
            def lane(a,b):
                return {"and":lambda:a&b,"cmhi":lambda:z.If(z.UGT(a,b),U8(255),U8(0)),
                        "sub":lambda:a-b,"cmeq":lambda:z.If(a==b,U8(255),U8(0)),
                        "orr":lambda:a|b,"eor":lambda:a^b,"bic":lambda:a&~b}[op]()
            values=[lane(a,b) for a,b in zip(x,regs[args[1]],strict=True)]
        regs[dst]=values
    return regs["v6.16b"],regs["v2.16b"],regs["v4.16b"][-1]


def pack(bits):
    return z.Concat(*(z.RepeatBitVec(4,z.Extract(j,j,bits)) for j in reversed(range(16))))


def shrn(values):
    # SHRN v7.8b, v?.8h, #4 on little-endian lanes followed by FMOV.
    return z.Concat(*(z.Extract(11,4,z.Concat(values[i+1],values[i])) for i in reversed(range(0,16,2))))


def obligations(blocks,init,loop):
    a=z.BitVec("pointer",64)
    out=[prove("unsigned carry on pointer plus extent",True,z.ULT(a+N,a)==z.UGT(a,~N))]
    for n in (1,8,16):
        out.append(prove(f"extent {n}",True,
            z.And(z.UGE(N,n),z.ULE(P,N-n))==z.And(z.ULE(P,N),z.UGE(N-P,n))))
    bulk=blocks["bulk"]
    env,checks=masks(bulk)
    stops,counts,carry=gen_masks(init,loop,z.If((PRIOR&128)!=0,U8(255),U8(0)))
    out.append(prove("word extent and shifts",VALID,*checks))
    out.append(prove("carry on clean back edge",env["stop_flags"]==0,
                     env["zv_next_prior"]==z.If(carry==255,ZERO+128,ZERO)))
    for tag,lanes,key in (("stops",stops,"stop_flags"),("counts",counts,"candidate_flags")):
        bits=env[key]
        out.append(prove(tag,True,shrn(lanes)==pack(bits),z.ULT(bits,65536),
                  *(byte==z.If((bits&(1<<i))!=0,U8(255),U8(0)) for i,byte in enumerate(lanes))))
    cursor=z.BitVec("cursor",64)
    skip=cursor-(N-16)
    pre=z.And(z.UGE(cursor,16),z.UGT(N,cursor),z.ULT(N-cursor,16),z.ULE(N,1<<20))
    out.append(prove("bounded overlapping load",pre,z.UGE(N,16),z.UGE(skip,1),z.ULE(skip,15),
                     N-16+skip==cursor,z.ULT(cursor-1,N),z.ULE(N-16,cursor-1)))
    q=blocks["nonempty_tail"]
    s=z.BitVec("skip",64)
    mask=(~ZERO)<<s
    wide=(~ZERO)<<(s<<2)
    ctx=dict(last_prior=PRIOR,last_pidx=P,last_psrc=READ,last_ptotal=C,suffix_mask=mask)
    proof=[]
    operations(q["ops"][until(q,"suffix_mask"):until(q,"last_candidate_flags")],ctx,proof)
    bounded=z.And(VALID,z.UGE(s,1),z.ULE(s,15))
    stops,counts,_=gen_masks(init,loop,U8(0))
    out.append(prove("suffix stops",bounded,*proof,z.ULT(s<<2,64),
                     (shrn(stops)&wide)==pack(ctx["last_stop_flags"])))
    out.append(prove("suffix counts",bounded,(shrn(counts)&wide)==pack(ctx["last_candidate_flags"])))
    return out


def reductions(blocks):
    bulk=blocks["bulk"]
    env=dict(psrc=READ,pidx=P,ptotal=C,stop_flags=STOP,candidate_flags=COUNT)
    checks=[]
    operations(bulk["ops"][until(bulk,"candidate_flags"):],env,checks)
    bits=[z.ZeroExt(63,z.Extract(i,i,COUNT)) for i in range(16)]
    partial=[sum(bits[i:i+4],ZERO) for i in range(0,16,4)]
    acc=[z.BitVec(f"acc{i}",32) for i in range(4)]
    delta=[z.BitVec(f"quad{i}",32) for i in range(4)]
    pre=z.And(*(z.ULE(a,1<<20) for a in acc),*(z.ULE(d,4) for d in delta))
    total=sum((z.ZeroExt(32,a) for a in acc),ZERO)
    inc=sum((z.ZeroExt(32,d) for d in delta),ZERO)
    final=sum((a+b for a,b in zip(acc,delta,strict=True)),z.BitVecVal(0,32))
    out=[prove("ADDV accumulator width",pre,z.ZeroExt(32,final)==total+inc),
         prove("clean UADDLP and UADALP",STOP==0,*checks,*(z.ULE(x,4) for x in partial),
               sum(partial,ZERO)==env["v_increment"]),
         prove("cursor and clean branch",VALID,env["v_next_offset"]==P+16,
               z.And(STOP==0,z.ULE(P+16,N-16))==env["v_again"],z.ULE(P+16,N),z.UGT(P+16,P))]
    markers=pack(STOP)
    prefix=(markers&-markers)-1
    values=pack(COUNT)&prefix
    out.append(prove("prefix nibble cutoff",True,values==pack(env["valid_flags"])))
    # First show CNT on a single packed byte gives four times the
    # original population. Reuse this identity for each of the 8 bytes.
    byte=z.Extract(7,0,pack(COUNT))
    pop=sum((z.ZeroExt(7,z.Extract(i,i,byte)) for i in range(8)),U8(0))
    out.append(prove("packed-byte CNT",True,pop==z.Extract(7,0,4*(bits[0]+bits[1]))))
    count=sum(bits,ZERO)
    out.append(prove("prefix ADDV and LSR",True,z.ULE(4*count,64),
                     z.ZeroExt(56,z.LShR(z.Extract(7,0,4*count),2))==count))
    first=blocks["first_bad"]
    idx={"all_stops":env["first_marker"]}
    checks=[]
    operations(first["ops"][:until(first,"first_index")],idx,checks)
    ctz=ZERO+64
    for i in reversed(range(64)):
        ctz=z.If(z.Extract(i,i,markers)==1,ZERO+i,ctz)
    out.append(prove("RBIT CLZ and stop handoff",True,*checks,
                     z.LShR(ctz,2)==idx["first_index"],(STOP==0)==(markers==0)))
    tail=blocks["nonempty_tail"]
    ctx=dict(last_ptotal=C,last_v_nil=ZERO,last_v_unit=ZERO+1,last_stop_flags=STOP,last_candidate_flags=COUNT)
    checks=[]
    operations(tail["ops"][until(tail,"last_candidate_flags"):],ctx,checks)
    out.append(prove("tail reducer matches pair",True,*checks,ctx["last_first_marker"]==env["first_marker"],
                     ctx["last_v_next_count"]==env["v_next_count"],ctx["last_ok"]==(STOP==0)))
    return out


def run(tmp):
    snapshot(tmp)
    p=source()
    fn,=p.as_dict()["functions"]
    blocks={b["id"]:b for b in fn["blocks"]}
    obj=load()
    manifest=json.loads((ANDROID/"objects.json").read_bytes())
    counts={}
    for name in ("hia_scalar","hia_neon"):
        rows,l=decoded(obj[name],name,manifest["objects"][name]["plan"])
        counts[name]=guards(rows,l)
    init,loop=shape(rows,l)
    rejected=[]
    for before,after in (("cmp x8, #15","cmp x8, #16"),("and x4, x4, x8","and x4, x4, x9"),
                         ("b.ls paired","b.ls done"),("uadalp v5.4s, v2.8h","uadalp v6.4s, v2.8h")):
        changed=rows.copy()
        changed[changed.index(before)]=after
        try:
            shape(changed,l)
        except ValueError:
            rejected.append([before,after])
        else:
            raise ValueError("mutation survived")
    claims=obligations(blocks,init,loop)+reductions(blocks)
    return {"program_sha256":p.sha256,"solver":z.get_version_string(),"guarded_scalar_sites":counts,
            "objects":{k:digest(obj[k]) for k in counts},"claims":claims,"decoder_negatives":rejected}


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        print(json.dumps(run(Path(work)),indent=2,sort_keys=True))
