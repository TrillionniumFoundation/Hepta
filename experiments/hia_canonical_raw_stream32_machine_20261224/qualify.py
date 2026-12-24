"""Actual canonical raw source → native streamed descriptors → pure register planner."""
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
REGS=[0,1,2,6,7,8,9,10,11]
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
    ret=names.index(b["term"]["values"][0]);req(1<=len(ops)<=32,"ordinary bounded width")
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
    source_pins={"front.hepta":"ff9b5534f0aabe8dc315b42853b3620c964971bbfb66f715dbba4605f0f198bb","grammar.json":"01f77a4b9fe16b19d16a635834e2bba6b928bc2eebfe8bfba94140717776b1da","lexical.hepta":"210733e280e3006b9f8512b808a37f1b09ba23b0659ce96c3489d746d3aaf677","stream_register.hepta":"0832325f95ac941dd7dc4682d76863b1444f5b335c134c95c94bfb0fd45096af","observer.S":"94b4f27bf17cc2e5de7296a24e1ce9134d8cb92ca5bd9a0932941746b1027852"}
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
    front=compile_subject("front.hepta","front",names);planner=compile_subject("stream_register.hepta","planner",["frontier","initial","step","finish"])
    def fn(fs,n,size):
        f=fs[n];f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
        def call(*a):counts[n]+=1;return f(*a)
        return call
    ls,lt,lf,ps,pt,pf,rs,rt,revent,rf,bs,br,bt,bf,rw,dh=[fn(front,n,k) for n,k in zip(names,[1,3,2,1,4,2,1,3,3,2,4,2,4,2,5,3])]
    frontier,initial,step,finish=[fn(planner,n,k) for n,k in [("frontier",4),("initial",0),("step",5),("finish",4)]]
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
            short=bool(st&(1<<45));wanted=set(range(1,8))|({8,9} if not short else set())|set(range(10,10+3*n))|{106}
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
                want=st+(1<<14)
                if res==1:match=i+1;want|=match<<20
            req(ns==want,"native sequential fold");dig.update(struct.pack("<4Q",slot,st,p,ns));st=ns
        if st:req(br(30,st)==0 and bt(30,st,0,0)==0,"native completed lookup has no extra slot")
        result=bf(30,st);names=[x[0] for x in scope]
        want=(names.index(cand)+1 if cand in names else 0) if mode else (len(names)+1 if cand not in names and len(names)<34 else 0)
        req(result==want,"native full exact name lookup");bind_hash.update(dig.digest());counts["lookup_streams"]+=1;return result,cs
    def binding(src,names,ops,n,state):
        def token(role):a,b=names[role];return src[a:b]
        for a,b in [(2,3),(6,7)]+([] if state&(1<<45) else [(4,8),(5,9)]):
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
            row=rw(31,i,ops[i+1][2],a,b);req(0<row<1<<15,"native exact 15-bit streamed descriptor");rows.append(row)
        ret=one(106,1)
        if not ret:return None
        header=dh(31,n,ret);req(header!=MASK,"native descriptor header")
        return header,rows
    # Exact structural algebra uses interned nodes (not digest equality).
    intern={};nextid=0
    def node(key):
        nonlocal nextid
        if key not in intern:intern[key]=nextid;nextid+=1
        return intern[key]
    a0,b0,zero=node(("a",)),node(("b",)),node(("zero",))
    def calc(op,a,b):
        if op in (1,3,4,5,6) and a>b:a,b=b,a
        if op==6 and a==b:return zero
        return node((op,a,b))
    def decode(code,regs,tail=False):
        regs=dict(regs);i=0
        while i<len(code):
            if code[i]==195:
                req(tail and i==len(code)-1 and 0 in regs,"exact terminal return");return regs,True
            rex=code[i];req(rex&0xf8==0x48 and rex&2==0 and i+2<len(code),"exact pure REX")
            opcode=code[i+1];mul=opcode==15
            if mul:req(i+3<len(code) and code[i+2]==175,"exact multiply")
            m=code[i+3 if mul else i+2];req(m>>6==3,"register-only machine")
            r=((m>>3)&7)+(8 if rex&4 else 0);v=(m&7)+(8 if rex&1 else 0);req(r in REGS and v in REGS,"exact caller registers")
            if mul:req(r in regs and v in regs,"operands present");regs[r]=calc(3,regs[r],regs[v]);i+=4;continue
            if opcode==49 and r==v:regs[v]=zero;i+=3;continue
            req(r in regs,"defined machine register")
            if opcode==137:regs[v]=regs[r]
            else:
                req(opcode in (1,41,33,9,49) and v in regs,"exact pure opcode");op={1:1,41:2,33:4,9:5,49:6}[opcode];regs[v]=calc(op,regs[v],regs[r])
            i+=3
        return regs,False
    def fields(m):return [(m>>(6*i))&63 for i in range(9)]
    def plan(header,rows,ordinary_ops,ordinary_ret):
        n=header&63;ret=header>>6;req(n==len(rows) and ret==ordinary_ret,"actual native header equal ordinary oracle")
        vals=[a0,b0];needed={ret};back={};mask=1<<ret
        for slot in range(n,0,-1):
            back[slot]=mask;op,x,y=ordinary_ops[slot-1]
            if slot+1 in needed:needed.remove(slot+1);needed.update((x,y))
            got=frontier(n,slot,rows[slot-1],mask);req(got==sum(1<<v for v in needed),"actual native reverse frontier");mask=got
        m=initial();req(fields(m)==[63,63,63,1,0,63,63,63,63],"native initial register map")
        regs={7:a0,6:b0};blob=bytearray();trace=[]
        for slot in range(1,n+1):
            op,x,y=ordinary_ops[slot-1];vals.append(calc(op,vals[x],vals[y]));after=back[slot];old=m
            c=n|(slot<<6);row=rows[slot-1];length=step(c,row,m,after,0);new=step(c,row,m,after,256);vmap=fields(m)
            if length==MASK:
                req(new==MASK and (after>>(slot+1))&1,"explicit pressure refusal");ia=vmap.index(x);ib=vmap.index(y)
                req((after>>x)&1 and (op==2 or (after>>y)&1) and not any(i not in (ia,ib) and (v==63 or not (after>>v)&1) for i,v in enumerate(vmap)),"independent pressure")
                return None,{"slot":slot,"map":vmap,"after":after,"partial_bytes_not_executed":len(blob)}
            req(new!=MASK and length<=7,"native emitted length");code=bytes(step(c,row,m,after,q) for q in range(1,length+1));req(step(c,row,m,after,length+1)==MASK,"native end selector refusal")
            regs,ended=decode(code,regs);req(not ended,"no early ret");fm=fields(new)
            req(len([x for x in fm if x!=63])==len({x for x in fm if x!=63}),"native map injectivity")
            for v in range(slot+2):
                if (after>>v)&1:req(v in fm and regs[REGS[fm.index(v)]]==vals[v],"actual exact live expression")
            trace.append((slot,m,after,new,code.hex()));m=new;blob.extend(code)
            for brw,bm,ba in ((row&~7,old,after),(row|(1<<15),old,after),(row,old|(1<<54),after),(row,old,after|(1<<63))):req(step(c,brw,bm,ba,0)==MASK,"native invalid planner query");counts["planner_invalid"]+=1
        length=finish(n,ret,m,0);req(length in (1,4),"actual tail length");tail=bytes(finish(n,ret,m,i) for i in range(1,length+1));req(finish(n,ret,m,length+1)==MASK,"native tail end")
        blob.extend(tail);regs,ended=decode(bytes(blob),{7:a0,6:b0},True);req(ended and regs[0]==vals[ret],"complete actual machine expression equals ordinary graph")
        return bytes(blob),{"trace_sha256":sha(wire(trace)),"ordered_exact_expression_equivalence":True}
    rng=random.Random(20261224);cases=[]
    for n in range(9,33):
        for j in range(2):
            ops=[(1+n%6,0,1)]+[(1+(i+j)%6,i+1,rng.randrange(i+2)) if j==0 else (1+(i+n)%6,rng.randrange(i+2),rng.randrange(i+2)) for i in range(1,n)]
            ret=n+1 if j==0 else rng.randrange(n+2)
            names=[f"v_{i}".encode() for i in range(n+2)]
            if j==1 and n in (9,16):names=[b"X"*126+f"{i:02d}".encode() for i in range(n+2)]
            fun=f"f_{n}_{j}".encode();meta=[b"mod",fun,b"entry"];v=1 if j==0 else 2
            cases.append((f"width_{n}_{j}",source_case(v,j==1,meta,names,ops,ret)))
    for n in (9,12,16):
        ops=[(1+i%6,0,1) for i in range(n)];cur=2
        for i in range(1,n):ops.append((1+i%6,cur,2+i));cur=len(ops)+1
        names=[f"p{i}".encode() for i in range(len(ops)+2)]
        cases.append((f"pressure_{n}",source_case(2,True,[b"mod",f"pressure_{n}".encode(),b"e"],names,ops,cur)))
    used=[];natively_described=0
    for label,src in cases:
        ne,oe,n,st,digest=rawrun(src);req(n>0,"expected canonical accepted "+label);desc=binding(src,ne,oe,n,st);req(desc is not None,"expected native descriptor")
        # Ordinary grammar/Core/map accepted only after actual native descriptor.
        c,mp=assemble_program_with_map(src);symbol,ops,ret=ordinary(c);header,rows=desc
        req(header==(n|(ret<<6)) and rows==[op|(a<<3)|(b<<9) for op,a,b in ops] and len(ops)==n,"native streamed descriptor exact ordinary graph")
        prefix="/functions/0";block=prefix+"/blocks/0";m={x["path"]:x for x in mp["nodes"]}
        mapping={1:"/module",4:prefix+"/params/0",5:prefix+"/params/1",106:block+"/term/values/0"}
        if not(st&(1<<45)):mapping.update({8:block+"/params/0",9:block+"/params/1"})
        for i in range(n):mapping.update({10+3*i:block+f"/ops/{i}/out/0",11+3*i:block+f"/ops/{i}/args/0",12+3*i:block+f"/ops/{i}/args/1"})
        req(all(ne[k]==(m[path]["byte_start"],m[path]["byte_end"]) for k,path in mapping.items()),"exact actual native identifier source map spans")
        f=c.as_dict()["functions"][0];req(src[slice(*ne[2])].decode()==symbol==src[slice(*ne[3])].decode() and src[slice(*ne[6])].decode()==f["entry"]==src[slice(*ne[7])].decode(),"actual native header names equal ordinary")
        counts["ordinary_map_spans"]+=len(mapping);natively_described+=1
        code,trace=plan(header,rows,ops,ret)
        row={"case":label,"source_hex":src.hex(),"source_sha256":sha(src),"core_sha256":c.sha256,"native_header":header,"native_rows":rows,"raw_event_trace_sha256":digest,"ordinary_ops":ops,"ordinary_ret":ret,"native_name_spans":ne,"native_opcode_spans":oe,"plan":trace}
        if code is None:refusals.append(row);continue
        row["machine_hex"]=code.hex();detail.append(row);used.append((symbol,ops,ret,code))
    req(natively_described==51 and any(r["case"].startswith("pressure") for r in refusals),"complete width and pressure corpus")
    # Refusal shape and semantic controls with original grammar still observed.
    base=cases[0][1];names=[f"v{i}".encode() for i in range(35)]
    too_many=source_case(2,True,[b"m",b"f",b"e"],names,[(1,0,1)]*33,34)
    longnames=[b"X"*126+f"{i:02d}".encode() for i in range(34)]
    too_long=source_case(2,True,[b"m",b"f",b"e"],longnames,[(1,i+1,i+1) for i in range(32)],33);req(len(too_long)>8192,"real source cap control")
    for label,src in (("33_rows",too_many),("8192_raw_cap",too_long),("CRLF",base.replace(b"\n",b"\r\n")),("extra_space",base.replace(b"  v_2",b"   v_2")),("missing_final_LF",base[:-1]),("name129",base.replace(b"v_0",b"X"*129))):
        _,_,n,_,dig=rawrun(src);req(n==0,"native unsupported source refused")
        try:assemble_program(src);ok=True
        except ValueError:ok=False
        controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":ok,"native_descriptor":False,"trace":dig})
    for label,src in (("export_mismatch",base.replace(b"exports(f_9_0)",b"exports(g)")),("duplicate_dest",base.replace(b"v_2:u64",b"v_0:u64")),("future",base.replace(b"(v_0,v_1)",b"(v_2,v_1)")),("unknown_return",base.replace(b"ret(v_10)",b"ret(ghost)"))):
        ne,oe,n,st,dig=rawrun(src);req(n>0 and binding(src,ne,oe,n,st) is None,"native semantic refusal "+label)
        try:assemble_program(src);ok=True
        except ValueError:ok=False
        req(not ok,"ordinary semantic control");controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":ok,"native_descriptor":False,"trace":dig})
    for n,args,want,f in (("raw_tag",(29,),0,rs),("raw_size",(28,(8192<<24)|1,104),0,rt),("raw_high",(28,1<<63,104),0,rt),("row_33",(31,32,1,1,2),0,rw),("row_future",(31,31,1,34,1),0,rw),("row_high",(31,0,1<<63,1,2),0,rw),("header_33",(31,33,1),MASK,dh),("header_ret",(31,32,35),MASK,dh),("lookup_35",(30,0,35,LEX+1),0,bs)):
        req(f(*args)==want,"explicit malformed transport "+n);controls.append({"case":n,"args":args,"result":want})
    # Native emitted bytes only, independently decoded prior to actual execution.
    blob=bytearray();syms=[]
    for symbol,ops,ret,code in used:syms.append({"name":symbol,"offset":len(blob),"size":len(code),"global":True});blob.extend(code)
    obj=write_elf_object(bytes(blob),syms,[],text_alignment=16);objpath=out/"generated.o";objpath.write_bytes(obj);linked=out/"generated.so"
    subprocess.run(["/usr/bin/ld","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now",str(objpath),"-o",str(linked)],check=True,capture_output=True,timeout=15)
    req(_ELF(obj,1).section(".text")["data"]==bytes(blob),"exact generated object text")
    fs=load(linked.read_bytes(),[x[0] for x in used],bytes(blob))
    observer=out/"observer.so";subprocess.run(["/usr/bin/cc","-shared","-Wl,-z,noexecstack","-o",str(observer),str(H/"observer.S")],capture_output=True,check=True,timeout=15)
    obs=load(observer.read_bytes(),["check_entry"])["check_entry"];obs.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.POINTER(ctypes.c_uint64)];obs.restype=ctypes.c_uint32
    ad=hashlib.sha256()
    for symbol,ops,ret,code in used:
        ptr=ctypes.cast(fs[symbol],ctypes.c_void_p);req(ctypes.string_at(ptr,len(code))==code,"exact native target function text")
        for x,y in list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]:
            outword=ctypes.c_uint64();req(obs(ptr,x,y,0x123456789abcdef0,ctypes.byref(outword))==1 and outword.value==numeric(ops,ret,x,y),"actual compiled target ABI/output")
            counts["target_abi_calls"]+=1;ad.update(struct.pack("<3Q",x,y,outword.value))
        req(ctypes.string_at(ptr,len(code))==code,"actual target text unchanged")
    for fd,dll,fs,identity,raw,text,addr in live:
        req(verify_loaded_symbols(fd,fs)==identity and os.pread(fd,len(raw)+1,0)==raw,"exact sealed native source/image readback")
        if text is not None:req(ctypes.string_at(addr,len(text))==text,"complete live RX unchanged")
    req(all(sha((H/p).read_bytes())==h for p,h in source_pins.items()),"post source identity")
    result={"schema":"hepta.audit.native-canonical-raw-stream32.v1","source_pins":source_pins,"compiled":compiled,"actual_counts":dict(counts),"actual_native_descriptors":natively_described,"actual_target_accepts":len(detail),"actual_target_pressure_refusals":len(refusals),"actual_cases":detail,"pressure_refusals":refusals,"controls":controls,"raw_trace_sha256":events_hash.hexdigest(),"pair_trace_sha256":pair_hash.hexdigest(),"scope_trace_sha256":bind_hash.hexdigest(),"actual_target_abi_sha256":ad.hexdigest(),"target_object_sha256":sha(obj),"target_linked_sha256":sha(linked.read_bytes()),"exact_target_text_bytes":len(blob),"source_domain":"canonical LF v1/v2 pure one exported two-u64 straight-line function, 1–32 rows, 34 names, 128 ASCII identifier bytes, 8192 raw bytes","host_stock_emitter":True,"native_B3":False,"original_admission_required":True,"default_changed":False,"production":False}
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
