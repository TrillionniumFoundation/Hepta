"""Local bit-vector obligations for the selected profile and its two concrete vector loops."""
from pathlib import Path
import json
import re
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import HERE,plan,require,run
from common import tree
import agent
import check_tuned as old
from check_next import z,DATA,COUNT,STOP,PRIOR,C,N,P,READ,VALID,prove,operations,masks,until,parsed,execute
from check_next import old as scalar

ZERO=z.BitVecVal(0,64)
U8=lambda n:z.BitVecVal(n,8)


def validate_entry(rows):
    hits={a:i for i,(a,_,_) in enumerate(rows)}
    expected=[("cmp","rsi,0x100000"),("ja",1),("test","rsi,rsi"),("je",0),("test","rdi,rdi"),("je",2),
              ("mov","rax,rdi"),("add","rax,rsi"),("jb",3)]
    for (_,op,arg),(need,dst) in zip(rows,expected):
        require(op==need,"guard instruction changed")
        if isinstance(dst,str):
            require(arg==dst,"guard operand changed")
        else:
            j=hits[old.target(arg)]
            require(rows[j][1:] in (("mov","eax,0x0"),("movabs","rax,"+hex(dst<<32)))
                    and rows[j+1][1]=="ret","wrong status path")
            require((rows[j][2].split(",")[1]=="0x0")==bool(dst==0),"wrong empty status")
    a=z.BitVec("pointer",64)
    bad=z.ULT(a+N,a)
    direct=z.If(z.UGT(N,run.LIMIT),1,z.If(N==0,0,z.If(a==0,2,z.If(bad,3,4))))
    reference=z.If(z.UGT(N,run.LIMIT),1,z.If(N==0,0,z.If(a==0,2,z.If(z.UGT(a,~N),3,4))))
    return [prove("u64 length routing",True,z.ULE(N-64,959)==z.And(z.UGE(N,64),z.ULE(N,1023))),
            prove("guard status and pointer overflow",True,direct==reference)]


def pool(rows,text):
    first_jump=next(i for i,(_,op,_) in enumerate(rows) if op=="jmp")
    start=old.target(rows[first_jump][2])
    first=next(i for i,(a,_,_) in enumerate(rows) if a==start)
    constants={}
    for i in range(10):
        _,op,args=rows[first+i]
        reg,mem=args.split(",")
        require(reg==f"xmm{i+5}" and op=="movdqu","unexpected constant")
        constants[reg]=literal(text,mem)
    begin=first_jump+1
    for _,op,args in rows[:begin]+rows[first:]:
        if op.startswith("j"):
            require(not rows[first_jump][0]<old.target(args)<start,"jump into pool")
    return constants


def literal(text,mem):
    require(mem.startswith("XMMWORD PTR [rip+"),"wrong pool reference")
    a=int(mem.split("#")[1].split()[0],16)
    require(a%16==0 and a+16<=len(text),"unaligned pool reference")
    return [U8(b) for b in text[a:a+16]]


def section(rows,start,end):
    i,=[i for i,r in enumerate(rows) if r[1:]==start]
    j=next(j for j in range(i,len(rows)) if rows[j][1:]==end)
    return rows[i:j+1]


def simd(rows,reg,source,text):
    for a,op,args in rows:
        d,s=args.split(",")
        require(d in ("xmm0","xmm1","xmm2","xmm3","xmm4","ebx","ecx","esi","rbx"),"vector destination")
        if op=="movdqu":
            require(d=="xmm0" and s=="XMMWORD PTR [r10+"+source+"*1]","unexpected indexed load")
            reg[d]=DATA
        elif op=="pmovmskb":
            reg["r"+d[1:]]=z.ZeroExt(48,z.Concat(*[z.Extract(7,7,b) for b in reversed(reg[s])]))
        elif op=="paddb":
            reg[d]=[x+y for x,y in zip(reg[d],reg[s],strict=True)]
        elif op=="psrldq":
            require(s=="0xf","wrong carry extraction")
            reg[d]=reg[d][-1:]+[U8(0)]*15
        else:
            if "rip" in s:
                reg["constant"]=literal(text,s)
                args=d+",constant"
            require(not execute([(a,op,args)],reg),"branch inside classifier")
    return reg


def checked_masks(rows,constants,text,blocks):
    carry=z.If((PRIOR&128)==0,U8(0),U8(255))
    regs=[]
    for index in ("r8","rdi"):
        body=section(rows,("movdqu","xmm0,XMMWORD PTR [r10+"+index+"*1]"),("or","rbx,rcx"))
        regs.append(simd(body,dict(constants,xmm4=[carry]+[U8(0)]*15),index,text))
    hot,tail=regs
    env,checks=masks(blocks["bulk"])
    # Eliding the ASCII projection may change lanes after the first
    # non-ASCII stop. Only the prefix and first marker are observed.
    out=[prove("paired word extent and shifts",VALID,*checks)]
    # Check the emitted low-bit AND constant consumed by PSADBW.
    out.append(prove("byte mask constant",True,*(b==1 for b in constants["xmm8"])))
    prefix=z.BoolVal(True)
    active=(PRIOR&128)!=0
    for i,b in enumerate(DATA):
        repeated=z.And(active,scalar.name(b))
        blank=scalar.among(b,b" \n")
        accept=z.Or(scalar.first(b),blank,scalar.among(b,b"(),-:=>}"),repeated)
        bit=1<<i
        slow=(hot["rbx"]&bit)!=0
        counted=(hot["rsi"]&bit)!=0
        out.append(prove(f"projected and raw prefix lane {i}",prefix,
            slow==z.Not(accept),slow==((env["stop_flags"]&bit)!=0),
            z.Implies(accept,z.And(counted==z.Not(z.Or(blank,repeated)),counted==((env["candidate_flags"]&bit)!=0))),
            hot["xmm2"][i]==z.If(counted,U8(255),U8(0))))
        prefix=z.And(prefix,accept)
        active=scalar.name(b)
    out.append(prove("live carry on clean re-entry",prefix,
               hot["xmm4"][0]==z.If(active,U8(255),U8(0)),
               env["zv_next_prior"]==z.If(active,ZERO+128,ZERO),
               *(b==0 for b in hot["xmm4"][1:])))
    # A last overlapping word must skip at least one previously consumed
    # byte. Its first active lane sees a predecessor within the same load.
    cursor=z.BitVec("next_cursor",64)
    skip=cursor-(N-16)
    pre=z.And(z.UGE(cursor,16),z.UGT(N,cursor),z.ULT(N-cursor,16),z.ULE(N,run.LIMIT))
    out.append(prove("bounded overlap",pre,z.UGE(N,16),z.UGE(skip,1),z.ULE(skip,15),
               (N-16)+skip==cursor,z.ULT(cursor-1,N),z.ULE(N-16,cursor-1)))
    q=blocks["nonempty_tail"]
    s=z.BitVec("skip",64)
    mask=(~ZERO)<<s
    ctx=dict(last_prior=PRIOR,last_pidx=P,last_psrc=READ,last_ptotal=C,suffix_mask=mask)
    proof=[]
    operations(q["ops"][until(q,"suffix_mask"):until(q,"last_candidate_flags")],ctx,proof)
    bounded=z.And(VALID,z.UGE(s,1),z.ULE(s,15))
    out.append(prove("decoded final stops",bounded,*proof,(tail["rbx"]&mask)==ctx["last_stop_flags"]))
    out.append(prove("decoded final candidates",bounded,(tail["rsi"]&mask)==ctx["last_candidate_flags"]))
    for i in range(1,16):
        prev=scalar.name(DATA[i-1])
        b=DATA[i]
        repeat=z.And(prev,scalar.name(b))
        blank=scalar.among(b,b" \n")
        ok=z.Or(scalar.first(b),blank,scalar.among(b,b"(),-:=>}"),repeat)
        out.append(prove(f"suffix lane {i} after an ASCII predecessor",z.ULT(DATA[i-1],128),
                 ((tail["rbx"]&(1<<i))!=0)==z.Not(ok),
                 z.Implies(ok,((tail["rsi"]&(1<<i))!=0)==z.Not(z.Or(blank,repeat)))))
    return out


def reductions(rows,blocks):
    count=section(rows,("psadbw","xmm2,xmm1"),("jbe",next(args for _,op,args in rows if op=="jbe")))
    require([r[1:] for r in count[:-1]]==[("psadbw","xmm2,xmm1"),("paddq","xmm15,xmm2"),
            ("add","r8,0x10"),("cmp","r8,rdx")],"changed accumulator")
    first=next(i for i,r in enumerate(rows) if r==count[0])
    require([r[1:] for r in rows[first-2:first]]==[("pxor","xmm1,xmm1"),("pand","xmm2,xmm8")],"not isolated 0/1")
    flush=[("movdqa","xmm2,xmm15"),("movdqa","xmm1,xmm2"),("psrldq","xmm1,0x8"),("paddq","xmm2,xmm1"),
           ("movq","rax,xmm2"),("add","r9,rax")]
    require(sum([r[1:] for r in rows[i:i+6]]==flush for i in range(len(rows)))==2,"missing flush")
    lo,hi=z.BitVecs("acc_lo acc_hi",64)
    bits=[z.ZeroExt(63,z.Extract(i,i,COUNT)) for i in range(16)]
    lower=sum(bits[:8],ZERO)
    upper=sum(bits[8:],ZERO)
    env={"valid_flags":COUNT,"v_unit":ZERO+1}
    proof=[]
    bulk=blocks["bulk"]
    operations(bulk["ops"][until(bulk,"valid_flags"):until(bulk,"v_increment")],env,proof)
    out=[prove("running clean population",True,*proof,z.ULE(lower,8),z.ULE(upper,8),
               C+(lo+lower)+(hi+upper)==C+lo+hi+env["v_increment"])]
    positions=[i for i,r in enumerate(rows) if r[1:]==("mov","r12,rbx") and rows[i+1][1:]==("neg","r12")]
    require(len(positions)==2,"wrong partial population count")
    prefix=[]
    for i in positions:
        end=next(j+1 for j in range(i,len(rows)) if rows[j][1:]==("add","r8,0x10"))
        prefix.append(rows[i:end])
    require([r[1:] for r in prefix[0]]==[r[1:] for r in prefix[1]],"different suffix reducers")
    return out+old.suffix(prefix[0],bulk)


def guards(rows):
    ins=[r[1:] for r in rows]
    idx=ins.index(("movdqu","xmm0,XMMWORD PTR [r10+rdi*1]"))
    shape=[("mov","rdi,r11"),("sub","rdi,0x10"),("jb",None),("mov","rcx,r8"),
           ("sub","rcx,rdi"),("cmp","rcx,0xf"),("ja",None),("test","rcx,rcx"),("je",None),
           ("movabs","r8,0xffffffffffffffff"),("shl","r8,cl")]
    target=set()
    for (op,arg),(kind,need) in zip(ins[idx-len(shape):idx],shape,strict=True):
        require(op==kind and (need is None or need==arg),"bad last-word mask")
        if need is None:
            target.add(old.target(arg))
    trap,=target
    addr={a:i for i,(a,_,_) in enumerate(rows)}
    j=addr[trap]
    require([op for op,arg in ins[j:j+2]]==["call","ud2"],"missing trap body")
    i=ins.index(("or","rbx,rcx"),idx)
    require(ins[i+1:i+3]==[("and","rbx,r8"),("and","rsi,r8")],"missing suffix cut")
    i=ins.index(("pxor","xmm15,xmm15"))
    j=ins.index(("movdqu","xmm0,XMMWORD PTR [r10+r8*1]"))
    require(ins[i-1]==("pxor","xmm4,xmm4") and all(op=="nop" for op,arg in ins[i+1:j]),"uninitialized state")
    require(ins[i-6:i-4]==[("mov","rdx,r11"),("sub","rdx,0x10")] and ins[i-3]==("cmp","r8,rdx")
            and ins[i-4][0]=="jb" and ins[i-2][0]=="ja"
            and old.target(ins[i-4][1])==old.target(ins[i-2][1])==trap,"unguarded vector")
    start=ins.index(("or","rbx,rcx"))
    k=ins.index(("psadbw","xmm2,xmm1"))
    require(ins[start+1]==("test","rbx,rbx") and ins[start+2][0]=="jne" and
            old.target(ins[start+2][1])==rows[k+15][0],"unexpected stop branch")
    require(ins[k+4][0]=="jbe" and old.target(ins[k+4][1])==rows[j][0],"wrong back edge")


def controls(rows):
    negative=[]
    for op,operands,wrong in (("and","rbx,r8","rbx,r9"),("cmp","rcx,0xf","rcx,0x10"),
                              ("pxor","xmm15,xmm15","xmm15,xmm14")):
        altered=[(a,ins,wrong if ins==op and arg==operands else arg) for a,ins,arg in rows]
        try:
            guards(altered)
        except ValueError:
            negative.append([op,operands,wrong])
        else:
            raise ValueError("mutation survived")
    return negative


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        tmp=Path(work)
        tree(tmp,core_only=True)
        import overlap
        policy=agent.derive()
        program,options=plan(True)
        obj=overlap.emit(program,plan=options,mode=policy["profile"])
        require(obj.sha256==policy["short_image"],"unexpected profile")
        fn,=program.as_dict()["functions"]
        blocks={b["id"]:b for b in fn["blocks"]}
        path=tmp/"profile.o"
        path.write_bytes(obj.object_bytes)
        rows=parsed(path)
        guards(rows)
        mutations=controls(rows)
        claims=validate_entry(rows)
        const=pool(rows,obj.text_bytes)
        claims+=checked_masks(rows,const,obj.text_bytes,blocks)
        claims+=reductions(rows,blocks)
        print(json.dumps({"object_sha256":obj.sha256,"program_sha256":program.sha256,
              "solver":z.get_version_string(),"claims":claims,"decoder_negatives":mutations},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
