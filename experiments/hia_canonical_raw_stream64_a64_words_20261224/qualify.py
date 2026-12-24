"""Actual canonical raw source → native streamed descriptors → pure A64 target words."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
import argparse,ctypes,hashlib,json,sys,re,random,os,struct,subprocess,itertools
from collections import Counter
from contextlib import ExitStack
import _ctypes
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
wire=lambda x:json.dumps(x,sort_keys=True,separators=(",",":")).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000
OP={1:"int.add.wrap",2:"int.sub.wrap",3:"int.mul.wrap",4:"bit.and",5:"bit.or",6:"bit.xor"}
REGS=[0,1,9,10,11,12,13,14,15]
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def req(x,msg):
    if not x:raise ValueError(msg)
def lexical(x):return bool(re.fullmatch(rb"[A-Za-z_][A-Za-z_0-9]{0,127}",x))
def source_case(version,shorthand,meta,names,ops,ret):
    module,fun,block=meta;params=names[:2]
    header=(f"hia-asm.v{version} hepta.hia.program.v8 ".encode()+module+b"\nexports("+fun+b")\nfn "+fun+b"("+params[0]+b":u64,"+params[1]+b":u64) -> (u64) effects() entry("+block+b")\nblock "+block+b"("+(b"*" if shorthand else params[0]+b":u64,"+params[1]+b":u64")+b")\n")
    body=b"".join(b"  "+names[i+2]+b":u64 = "+OP[o].encode()+b"("+names[a]+b","+names[b]+b")\n" for i,(o,a,b) in enumerate(ops))
    return header+body+b"  ret("+names[ret]+b")\nend\n"
def ordinary(c):
    d=c.as_dict();req(d["schema"]=="hepta.hia.program.v8" and len(d["functions"])==1,"ordinary primitive Core")
    f=d["functions"][0];req(not f["effects"] and f["returns"]==["u64"] and len(f["params"])==2 and all(p["type"]=="u64" for p in f["params"]) and len(f["blocks"])==1 and d["exports"]==[f["name"]],"ordinary exact pure u64 ABI")
    b=f["blocks"][0];req(b["params"]==f["params"] and b["id"]==f["entry"] and b["term"]["op"]=="ret","ordinary single entry block")
    names=[p["name"] for p in f["params"]];ops=[]
    for row in b["ops"]:
        req(row["op"] in OP.values() and not row["attrs"] and len(row["args"])==2 and len(row["out"])==1 and row["out"][0]["type"]=="u64","ordinary pure operation")
        op=next(k for k,v in OP.items() if v==row["op"]);a,cslot=[names.index(x) for x in row["args"]];ops.append((op,a,cslot));names.append(row["out"][0]["name"])
    ret=names.index(b["term"]["values"][0]);req(33<=len(ops)<=64,"ordinary bounded width")
    return f["name"],ops,ret
def numeric(ops,ret,x,y):
    vs=[x,y]
    for op,a,b in ops:
        x,y=vs[a],vs[b];vs.append({1:x+y,2:x-y,3:x*y,4:x&y,5:x|y,6:x^y}[op]&MASK)
    return vs[ret]
def observe(args):
    root=args.source_root.resolve();out=args.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
    from hepta.hia_program_native import build_program_machine
    from hepta.hia_machine_elf import write_elf_object
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_elf import _ELF
    source_pins={"front.hepta":"f11af98afc5b7e49773c5e24e51c828ace2285305965da40d36cc733bd56a7a4","grammar.json":"bca097fead1328e7bbd700ff0d607532158c07c0cb3dbd5e830675e1f3d78b72","lexical.hepta":"210733e280e3006b9f8512b808a37f1b09ba23b0659ce96c3489d746d3aaf677","stream_register_a64_64.hepta":"11768ea760ead83ac5d1603207ff01213209e8a926381b2b631fb16a5014e874"}
    req(all(sha((H/p).read_bytes())==h for p,h in source_pins.items()),"exact source pins")
    def git(*a):return subprocess.check_output(["git","-C",str(root),*a],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact #1702 source")
    counts=Counter();detail=[];refusals=[];controls=[];compiled=[];events_hash=hashlib.sha256();pair_hash=hashlib.sha256();bind_hash=hashlib.sha256()
    live=[]
    # Standalone bounded inspector for this larger pure experiment; the
    # original Safe Core's smaller 32-symbol authority is never changed.
    def symbols(e,name):
        sec=e.section(name);req(sec["type"] in (2,11) and sec["entsize"]==24 and sec["size"]%24==0 and sec["size"]<=24*128,"experiment symbol extent")
        names=e.sections[sec["link"]];req(names["type"]==3,"symbol strings")
        return [{"name":e.string(names["offset"],names["size"],n),"info":i,"other":o,"shndx":sh,"value":v,"size":z} for n,i,o,sh,v,z in struct.iter_unpack("<IBBHQQ",sec["data"])]
    def load(raw,names,expect_text=None):
        fd,seals=_sealed_executable(raw);req(seals&15==15 and os.pread(fd,len(raw)+1,0)==raw,"exact sealed image")
        dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};identity=verify_loaded_symbols(fd,fs)
        for n in names:
            addr=ctypes.cast(fs[n],ctypes.c_void_p).value;off=identity["symbols"][n]["file_offset"]
            # Every symbol's actual extent is checked below for emitted target;
            # compiler images use complete ELF text readback.
        if expect_text is not None:
            elf=_ELF(raw,3);text=elf.section(".text");ds={s["name"]:s for s in symbols(elf,".dynsym") if s["name"] in names}
            anchor=names[0];bias=ctypes.cast(fs[anchor],ctypes.c_void_p).value-ds[anchor]["value"];addr=bias+text["addr"]
            req(text["data"]==expect_text and ctypes.string_at(addr,len(expect_text))==expect_text and os.pread(fd,len(expect_text),text["offset"])==expect_text,"complete exact live text")
        else:addr=0
        live.append((fd,dll,fs,identity,raw,expect_text,addr))
        return fs
    def compile_subject(p,name,names):
        c=assemble_program((H/p).read_bytes());obj=out/(name+".o");so=out/(name+".so")
        a=build_program_machine(c,obj,kind="object");b=build_program_machine(c,so,kind="shared",linker="/usr/bin/ld")
        raw=obj.read_bytes();linked=so.read_bytes();req(a["object_sha256"]==b["object_sha256"]==sha(raw) and b["artifact_sha256"]==sha(linked),"actual native object identity")
        elf=_ELF(raw,1);final=_ELF(linked,3);original=elf.section(".text")["data"];sec=final.section(".text");text=sec["data"]
        # Exact stock direct machine .text has internal call and checked
        # trap/abort PLT32 relocations. Only these displacements may differ.
        req(len(original)==len(text),"exact text extent")
        osyms=symbols(elf,".symtab");lsyms={x["name"]:x for x in symbols(final,".symtab") if x["name"] and x["shndx"]!=0}
        req({x["name"] for x in osyms if x["name"] and x["shndx"]==0}=={"abort"},"closed stock trap import")
        dyn=symbols(final,".dynsym");rel=list(struct.iter_unpack("<QQq",final.section(".rela.plt")["data"]));req(len(rel)==1,"one checked trap PLT slot")
        got,info,ad=rel[0];req(info&0xffffffff==7 and ad==0 and dyn[info>>32]["name"]=="abort","stock abort JUMP_SLOT")
        plt=final.section(".plt");pd=plt["data"];req(len(pd)==32 and pd[16:18]==b"\xff\x25" and plt["addr"]+22+struct.unpack_from("<i",pd,18)[0]==got,"exact abort PLT target")
        patched=bytearray(text);rs=list(struct.iter_unpack("<QQq",elf.section(".rela.text")["data"]));seen=set()
        for off,info,ad in rs:
            req(off not in seen and info&0xffffffff==4 and ad==-4 and 0<off<=len(original)-4 and original[off-1]==0xe8 and original[off:off+4]==b"\0"*4,"exact CALL PLT32 patch");seen.add(off)
            n=osyms[info>>32]["name"];target=plt["addr"]+16 if n=="abort" else lsyms[n]["value"]
            req(sec["addr"]+off+4+struct.unpack_from("<i",text,off)[0]==target,"stock call links exact target")
            patched[off:off+4]=original[off:off+4]
        req(bytes(patched)==original,"all nonrelocation object text exact")
        fs=load(linked,names,text);compiled.append({"source":p,"core_sha256":c.sha256,"object_sha256":sha(raw),"linked_sha256":sha(linked),"exact_text_bytes":len(text),"verified_call_relocations":len(rs),"exact_stock_emitter":True})
        return fs
    names=["lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","raw_start","raw_step","raw_event","raw_finish","lookup_start","lookup_request","lookup_step","lookup_finish","row_word","descriptor_header"]
    front=compile_subject("front.hepta","front",names);planner=compile_subject("stream_register_a64_64.hepta","planner",["frontier","initial","step","finish"])
    def fn(fs,n,size):
        f=fs[n];f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
        def call(*a):counts[n]+=1;return f(*a)
        return call
    ls,lt,lf,ps,pt,pf,rs,rt,revent,rf,bs,br,bt,bf,rw,dh=[fn(front,n,k) for n,k in zip(names,[1,3,2,1,4,2,1,3,3,2,4,2,4,2,5,3])]
    frontier,initial,step,finish=[fn(planner,n,k) for n,k in [("frontier",6),("initial",0),("step",6),("finish",4)]]
    def rawrun(src):
        st=rs(28);req(st==1,"raw start");names={};ops={};digest=hashlib.sha256()
        for i,b in enumerate(src):
            ns=rt(28,st,b);ev=revent(29,st,b);req((ev==MASK)==(ns==0),"native raw event refusal coupling")
            digest.update(struct.pack("<5Q",i,b,st,ns,ev));st=ns
            if not st:break
            req(((st>>24)&16383)==i+1,"native raw offset")
            if ev:
                role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
                req(0<=start<end==i,"native exact token extent")
                if kind==1:req(role not in names and op==0 and lexical(src[start:end]),"native identifier extent");names[role]=(start,end)
                elif kind==2:req(role not in ops and op in OP and src[start:end]==OP[op].encode(),"native opcode extent");ops[role]=(start,end,op)
                else:raise ValueError("native event kind")
        n=rf(28,st);events_hash.update(digest.digest());counts["raw_streams"]+=1
        if n:
            short=bool(st&(1<<46));wanted=set(range(1,8))|({8,9} if not short else set())|set(range(10,10+3*n))|{202}
            req(set(names)==wanted and set(ops)==set(range(1,n+1)),"native complete role roster")
        return names,ops,n,st,digest.hexdigest()
    def lexraw(name):
        st=ls(21)
        for i,ch in enumerate(name):
            ns=lt(21,st,ch);req(ns==(LEX+i+1 if lexical(name[:i+1]) else 0),"native lexical prefix");st=ns
            if not st:break
        result=lf(21,st);req(result==(len(name) if lexical(name) else 0),"native lexical finish");counts["lexical_streams"]+=1
        return st if result else 0
    def pair(left,right):
        st=ps(22);dig=hashlib.sha256()
        for i in range(max(len(left),len(right))+1):
            a=left[i] if i<len(left) else 256;b=right[i] if i<len(right) else 256
            ns=pt(22,st,a,b);lp=left[:i+1];rp=right[:i+1]
            expected=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(left))<<16)|(int(i>=len(right))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0
            req(ns==expected,"native pair prefix");dig.update(struct.pack("<5Q",i,a,b,st,ns));st=ns
            if not st:break
        result=pf(22,st);req(result==((1 if left==right else 2) if lexical(left) and lexical(right) else 0),"native full raw pair equality")
        pair_hash.update(dig.digest());counts["pair_streams"]+=1;return st,result
    def lookup(scope,cand,mode):
        cs=lexraw(cand);st=bs(30,mode,len(scope),cs);start=st;match=0;dig=hashlib.sha256()
        for i,(name,lstate) in enumerate(scope):
            if not st:break
            slot=br(30,st);req(slot==i+1,"native requested prior slot")
            p,res=pair(scope[slot-1][0],cand);ns=bt(30,st,lstate,p)
            if res==1 and match:want=0
            else:
                want=st+(1<<15)
                if res==1:match=i+1;want|=match<<22
            req(ns==want,"native sequential fold");dig.update(struct.pack("<4Q",slot,st,p,ns));st=ns
        if st:req(br(30,st)==0 and bt(30,st,0,0)==0,"native completed lookup has no extra slot")
        result=bf(30,st);names=[x[0] for x in scope]
        want=(names.index(cand)+1 if cand in names else 0) if mode else (len(names)+1 if cand not in names and len(names)<66 else 0)
        req(result==want,"native full exact name lookup");bind_hash.update(dig.digest());counts["lookup_streams"]+=1;return result,cs
    def binding(src,names,ops,n,state):
        def token(role):a,b=names[role];return src[a:b]
        for a,b in [(2,3),(6,7)]+([] if state&(1<<46) else [(4,8),(5,9)]):
            if pair(token(a),token(b))[1]!=1:return None
        scope=[];rows=[]
        def one(role,mode):
            raw=token(role);v,lex=lookup(scope,raw,mode)
            if mode==0 and v:scope.append((raw,lex))
            return v
        for role in (4,5):
            if not one(role,0):return None
        for i in range(n):
            a=one(11+3*i,1);b=one(12+3*i,1)
            if not a or not b:return None
            dest=one(10+3*i,0)
            if not dest:return None
            req(dest==i+3,"exact native SSA destination ordinal")
            row=rw(31,i,ops[i+1][2],a,b);req(0<row<1<<17,"native exact 17-bit streamed descriptor");rows.append(row)
        ret=one(202,1)
        if not ret:return None
        header=dh(31,n,ret);req(header!=MASK,"native descriptor header")
        return header,rows
    # Exact ordered expression interned DAG; no commutative rewrite and
    # no host target instruction selection or hash-based equality.
    intern={};nextid=0
    def node(key):
        nonlocal nextid
        if key not in intern:intern[key]=nextid;nextid+=1
        return intern[key]
    a0,b0=node(("a",)),node(("b",))
    def calc(op,a,b):return node((op,a,b))
    def decode_word(w,regs,move=False):
        req(0<=w<=0xffffffff,"exact A64 word")
        if move:
            req(w&0xffe0ffff==0xaa0003e0 and ((w>>16)&31) in REGS,"exact A64 final MOV")
            v=(w>>16)&31;req(v in regs,"defined final move");regs[0]=regs[v];return
        req((w&0xffe0fc00) in BASE,"exact pure A64 arithmetic encoding")
        op=BASE[w&0xffe0fc00];dst=w&31;left=(w>>5)&31;right=(w>>16)&31
        req(dst in REGS and left in REGS and right in REGS and left in regs and right in regs,"exact defined caller register operands")
        regs[dst]=calc(op,regs[left],regs[right]);return op,dst,left,right
    def fields(m):return [(m>>(7*i))&127 for i in range(9)]
    def plan(header,rows,ordinary_ops,ordinary_ret):
        n=header&127;ret=header>>7;req(n==len(rows) and ret==ordinary_ret,"actual native header equal ordinary")
        vals=[a0,b0];needed={ret};back={};mask=1<<ret
        for slot in range(n,0,-1):
            back[slot]=mask;op,x,y=ordinary_ops[slot-1];lo,hi=mask&MASK,mask>>64
            if slot+1 in needed:needed.remove(slot+1);needed.update((x,y))
            req(frontier(n,slot,rows[slot-1],lo,hi,0)==0,"actual native dual frontier status")
            bl=frontier(n,slot,rows[slot-1],lo,hi,1);bh=frontier(n,slot,rows[slot-1],lo,hi,2)
            got=bl|(bh<<64);req(got==sum(1<<v for v in needed),"native independent dual frontier")
            if hi or bh:counts["high_frontier_steps"]+=1
            req(frontier(n,slot,rows[slot-1]|(1<<17),lo,hi,0)==MASK,"invalid high row");counts["planner_invalid"]+=1
            mask=got
        m=initial();req(fields(m)==[0,1]+[127]*7,"actual native initial map")
        regs={0:a0,1:b0};words=[];trace=[]
        for slot in range(1,n+1):
            op,x,y=ordinary_ops[slot-1];vals.append(calc(op,vals[x],vals[y]));after=back[slot];lo,hi=after&MASK,after>>64
            c=n|(slot<<7);row=rows[slot-1];length=step(c,row,m,lo,hi,0);new=step(c,row,m,lo,hi,256);vmap=fields(m)
            for brw,bm,blo,bhi in ((row&~7,m,lo,hi),(row|(1<<17),m,lo,hi),(row,m|(1<<63),lo,hi),(row,m,lo,hi|4)):
                req(step(c,brw,bm,blo,bhi,0)==MASK,"native malformed A64 planner query");counts["planner_invalid"]+=1
            if length==MASK:
                req(new==MASK and (after>>(slot+1))&1,"native explicit pressure")
                ia=vmap.index(x);ib=vmap.index(y);free=[i for i,v in enumerate(vmap) if i not in (ia,ib) and (v==127 or not (after>>v)&1)]
                req((after>>x)&1 and (after>>y)&1 and not free,"independent nine-register pressure")
                return None,{"slot":slot,"map":vmap,"after":after,"partial_words_not_executed":len(words)}
            req(new!=MASK and length in (0,1),"actual native A64 word count")
            req(step(c,row,m,lo,hi,length+1)==MASK,"native end selector refusal")
            emitted=[]
            if length:
                w=step(c,row,m,lo,hi,1);decoded=decode_word(w,regs);req(decoded[0]==op and decoded[2:]==(REGS[vmap.index(x)],REGS[vmap.index(y)]),"exact native ordered source operation");words.append(w);emitted=[w]
            else:req(not (after>>(slot+1))&1 and new==m,"dead row unchanged native map")
            fm=fields(new);req(len([v for v in fm if v!=127])==len({v for v in fm if v!=127}),"native map injectivity")
            for v in range(slot+2):
                if (after>>v)&1:req(v in fm and regs[REGS[fm.index(v)]]==vals[v],"actual exact ordered live expression")
            counts["high_id_map_observations"]+=sum(v in (64,65) for v in fm)
            trace.append((slot,m,after,new,emitted));m=new
        n_tail=finish(n,ret,m,0);req(n_tail in (1,2),"actual A64 native tail length");tail=[finish(n,ret,m,i) for i in range(1,n_tail+1)];req(finish(n,ret,m,n_tail+1)==MASK,"native tail selector")
        words.extend(tail);req(words[-1]==0xd65f03c0 and 0xd65f03c0 not in words[:-1],"exact final A64 RET")
        regs={0:a0,1:b0}
        for i,w in enumerate(words[:-1]):
            move=(w&0xffe0ffff)==0xaa0003e0;req(not move or i==len(words)-2,"final MOV only");decode_word(w,regs,move)
        req(regs[0]==vals[ret],"complete actual A64 ordered expression")
        return words,{"trace_sha256":sha(wire(trace)),"ordered_exact_expression_equivalence":True,"native_A64_words_sha256":sha(b"".join(struct.pack("<I",w) for w in words))}
    req(frontier(64,64,2|(63<<3)|(64<<10),MASK,3,0)==0 and frontier(64,64,2|(63<<3)|(64<<10),MASK,3,1)==MASK and frontier(64,64,2|(63<<3)|(64<<10),MASK,3,2)==1,"valid all-ones low word distinguished from refusal")
    rng=random.Random(20261224);cases=[]
    for n in range(33,65):
        for j in range(2):
            ops=[(1+n%6,0,1)]+[(1+(i+j)%6,i+1,rng.randrange(i+2)) if j==0 else (1+(i+n)%6,rng.randrange(i+2),rng.randrange(i+2)) for i in range(1,n)]
            ret=n+1 if j==0 else rng.randrange(n+2)
            names=[f"v_{i}".encode() for i in range(n+2)]
            if j==1 and n in (33,48,64):names[:4]=[b"X"*126+f"{i:02d}".encode() for i in range(4)]
            fun=f"f_{n}_{j}".encode();meta=[b"mod",fun,b"entry"];v=1 if j==0 else 2
            cases.append((f"width_{n}_{j}",source_case(v,j==1,meta,names,ops,ret)))
    for n in (18,24,32):
        ops=[(1+i%6,0,1) for i in range(n)];cur=2
        for i in range(1,n):ops.append((1+i%6,cur,2+i));cur=len(ops)+1
        names=[f"p{i}".encode() for i in range(len(ops)+2)]
        cases.append((f"pressure_{n}",source_case(2,True,[b"mod",f"pressure_{n}".encode(),b"e"],names,ops,cur)))
    # Construct exact canonical raw byte cap fixture with bounded distinct
    # names, and next-byte control differing only in module spelling.
    capnames=[f"w{i}".encode() for i in range(66)];capops=[(1,0,1)]+[(1,i+1,i+1) for i in range(1,64)]
    capmeta=[b"m",b"exact_cap_64",b"e"]
    for i in range(len(capnames)):
        while len(capnames[i])<128:
            capnames[i]+=b"X"
            if len(source_case(2,True,capmeta,capnames,capops,65))>8192:
                capnames[i]=capnames[i][:-1];break
    capraw=source_case(2,True,capmeta,capnames,capops,65)
    capmeta[0]+=b"X"*(8192-len(capraw));capraw=source_case(2,True,capmeta,capnames,capops,65)
    req(len(capraw)==8192 and len(capmeta[0])<128,"exact cap fixture")
    capplus=source_case(2,True,[capmeta[0]+b"X",capmeta[1],capmeta[2]],capnames,capops,65);req(len(capplus)==8193,"one past exact cap")
    cases.append(("exact_raw_cap_64",capraw))
    used=[];natively_described=0
    for label,src in cases:
        ne,oe,n,st,digest=rawrun(src);req(n>0,"expected canonical accepted "+label);desc=binding(src,ne,oe,n,st);req(desc is not None,"expected native descriptor")
        # Ordinary grammar/Core/map accepted only after actual native descriptor.
        c,mp=assemble_program_with_map(src);symbol,ops,ret=ordinary(c);header,rows=desc
        req(header==(n|(ret<<7)) and rows==[op|(a<<3)|(b<<10) for op,a,b in ops] and len(ops)==n,"native streamed descriptor exact ordinary graph")
        prefix="/functions/0";block=prefix+"/blocks/0";m={x["path"]:x for x in mp["nodes"]}
        mapping={1:"/module",4:prefix+"/params/0",5:prefix+"/params/1",202:block+"/term/values/0"}
        if not(st&(1<<46)):mapping.update({8:block+"/params/0",9:block+"/params/1"})
        for i in range(n):mapping.update({10+3*i:block+f"/ops/{i}/out/0",11+3*i:block+f"/ops/{i}/args/0",12+3*i:block+f"/ops/{i}/args/1"})
        req(all(ne[k]==(m[path]["byte_start"],m[path]["byte_end"]) for k,path in mapping.items()),"exact actual native identifier source map spans")
        f=c.as_dict()["functions"][0];req(src[slice(*ne[2])].decode()==symbol==src[slice(*ne[3])].decode() and src[slice(*ne[6])].decode()==f["entry"]==src[slice(*ne[7])].decode(),"actual native header names equal ordinary")
        counts["ordinary_map_spans"]+=len(mapping);natively_described+=1
        code,trace=plan(header,rows,ops,ret)
        row={"case":label,"source_hex":src.hex(),"source_sha256":sha(src),"core_sha256":c.sha256,"native_header":header,"native_rows":rows,"raw_event_trace_sha256":digest,"ordinary_ops":ops,"ordinary_ret":ret,"native_name_spans":ne,"native_opcode_spans":oe,"plan":trace}
        if code is None:refusals.append(row);continue
        row["actual_A64_words"]=code;detail.append(row);used.append((symbol,ops,ret,code))
    req(natively_described==68 and any(r["case"].startswith("pressure") for r in refusals),"complete width and pressure corpus")
    # Refusal shape and semantic controls with original grammar still observed.
    base=cases[0][1];names=[f"v{i}".encode() for i in range(67)]
    too_many=source_case(2,True,[b"m",b"f",b"e"],names,[(1,0,1)]*65,66)
    longnames=[b"X"*126+f"{i:02d}".encode() for i in range(66)]
    too_long=source_case(2,True,[b"m",b"f",b"e"],longnames,[(1,i+1,i+1) for i in range(64)],65);req(len(too_long)>8192,"real source cap control")
    for label,src in (("65_rows",too_many),("8192_raw_cap",too_long),("exact_8193_raw_cap",capplus),("CRLF",base.replace(b"\n",b"\r\n")),("extra_space",base.replace(b"  v_2",b"   v_2")),("missing_final_LF",base[:-1]),("name129",base.replace(b"v_0",b"X"*129))):
        _,_,n,_,dig=rawrun(src);req(n==0,"native unsupported source refused")
        try:assemble_program(src);ok=True
        except ValueError:ok=False
        controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":ok,"native_descriptor":False,"trace":dig})
    for label,src in (("export_mismatch",base.replace(b"exports(f_33_0)",b"exports(g)")),("duplicate_dest",base.replace(b"v_2:u64",b"v_0:u64")),("future",base.replace(b"(v_0,v_1)",b"(v_2,v_1)")),("unknown_return",base.replace(b"ret(v_34)",b"ret(ghost)"))):
        ne,oe,n,st,dig=rawrun(src);req(n>0 and binding(src,ne,oe,n,st) is None,"native semantic refusal "+label)
        try:assemble_program(src);ok=True
        except ValueError:ok=False
        req(not ok,"ordinary semantic control");controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":ok,"native_descriptor":False,"trace":dig})
    for n,args,want,f in (("raw_tag",(29,),0,rs),("raw_size",(28,(8192<<24)|1,104),0,rt),("raw_high",(28,1<<63,104),0,rt),("row_65",(31,64,1,1,2),0,rw),("row_future",(31,63,1,66,1),0,rw),("row_high",(31,0,1<<63,1,2),0,rw),("header_65",(31,65,1),MASK,dh),("header_ret",(31,64,67),MASK,dh),("lookup_67",(30,0,67,LEX+1),0,bs)):
        req(f(*args)==want,"explicit malformed transport "+n);controls.append({"case":n,"args":args,"result":want})
    # Original exact 128-byte caller-relayed scope length cap: positive
    # boundary and malformed direct state/control values (not source authority).
    LMARK=0x4c4b000000000000
    req(bs(30,0,0,LEX+128)==(LMARK|128) and bf(30,LMARK|128)==1,"exact positive 128 length boundary")
    for length in (0,129,130,255):
        for state in (LMARK|length,LMARK|length|(1<<8)|(1<<15)|(1<<22)|(1<<29)):
            req(br(30,state)==0 and bf(30,state)==0 and bt(30,state,LEX+1,PAIR)==0,"malformed caller scope length")
            controls.append({"case":"lookup_forged_length","state":state,"result":0})
    for state in (LMARK|1|(67<<8),LMARK|1|(1<<8)|(2<<15),LMARK|1|(1<<8)|(1<<22),LMARK|1|(1<<63),LMARK|1|(1<<30)):
        req(br(30,state)==0 and bf(30,state)==0 and bt(30,state,LEX+1,PAIR)==0,"malformed full-width lookup state");controls.append({"case":"lookup_forged_state","state":state,"result":0})
    for candidate in (LEX+129,LEX+255,LEX+512,(1<<64)-1):
        req(bs(30,0,0,candidate)==0,"malformed lexical state length");controls.append({"case":"lookup_bad_lex","state":candidate,"result":0})
    rawmax=(8192<<24)|1
    req(rt(28,rawmax,104)==0 and rt(28,(8193<<24)|1,104)==0 and rf(28,(8193<<24)|61000|(1<<38))==0,"separate exact raw cap controls")
    controls.append({"case":"raw_count_direct_over_cap","result":0})
    # Target words preserved as actual native planner output. No A64 execution
    # on x64 and no host assembler/code selector. Follow-up QEMU lane separate.
    blob=b"".join(struct.pack("<I",w) for _,_,_,ws in used for w in ws)
    (out/"actual_A64_words.bin").write_bytes(blob)
    for fd,dll,fs,identity,raw,text,addr in live:
        req(verify_loaded_symbols(fd,fs)==identity and os.pread(fd,len(raw)+1,0)==raw,"exact sealed native source/image readback")
        if text is not None:req(ctypes.string_at(addr,len(text))==text,"complete live RX unchanged")
    req(all(sha((H/p).read_bytes())==h for p,h in source_pins.items()),"post source identity")
    result={"schema":"hepta.audit.native-canonical-raw-stream64-a64-word-emission.v1","source_pins":source_pins,"compiled":compiled,"actual_counts":dict(counts),"actual_native_descriptors":natively_described,"actual_target_accepts":len(detail),"actual_target_pressure_refusals":len(refusals),"actual_cases":detail,"pressure_refusals":refusals,"controls":controls,"raw_trace_sha256":events_hash.hexdigest(),"pair_trace_sha256":pair_hash.hexdigest(),"scope_trace_sha256":bind_hash.hexdigest(),"actual_A64_word_stream_sha256":sha(blob),"exact_native_A64_word_bytes":len(blob),"actual_A64_execution":False,"source_domain":"canonical LF v1/v2 pure one exported two-u64 straight-line function, 33–64 verified rows, 66 names, 128 ASCII identifier bytes, 8192 raw bytes","host_stock_emitter":True,"native_B3":False,"original_admission_required":True,"default_changed":False,"production":False}
    (out/"report.json").write_bytes(wire(result));print(json.dumps({k:v for k,v in result.items() if k not in ("actual_cases","pressure_refusals","controls")},sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--child",action="store_true");a=p.parse_args()
    if a.child:return observe(a)
    root=a.source_root.resolve();out=a.output.resolve();out.mkdir(exist_ok=False,mode=0o700);sys.path.insert(0,str(root))
    from tools.hia_selfhost_process_owner import run_owned
    r=run_owned([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--source-root",str(root),"--output",str(out),"--child"],cwd=out,env={"PATH":"/usr/bin:/bin","HOME":str(out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=out/"stdout.json",stderr_path=out/"stderr.raw",receipt_path=out/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    req(r["status"]=="OWNED_PROCESS_COMPLETED" and r["returncode"]==0 and r["cleanup"]["complete"],"actual owned experiment failed")
    print((out/"stdout.json").read_text())
if __name__=="__main__":main()
