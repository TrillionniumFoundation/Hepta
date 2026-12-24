"""Actual raw canonical loop native CFG packet and checked planner."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
import argparse,ctypes,hashlib,json,sys,re,random,os,struct,subprocess,itertools,importlib.util
from collections import Counter
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
wire=lambda x:json.dumps(x,sort_keys=True,separators=(",",":")).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000
OP={2:"int.add.wrap",3:"int.sub.wrap",4:"int.mul.wrap",5:"compare.eq",6:"compare.ne",7:"compare.lt"}
def req(x,msg):
    if not x:raise ValueError(msg)
def lexical(x):return bool(re.fullmatch(rb"[A-Za-z_][A-Za-z_0-9]{0,127}",x))
def source_case(v,m,op,aa,bb,ret):
    def nm(k):return m[k]
    def pdecl(k,n):return b",".join(nm(f"b{k}_p{i}")+b":u64" for i in range(n))
    def slots(k,n,o):return [nm(f"b{k}_p{i}") for i in range(n)]+[nm(f"b{k}_o{i}") for i in range(o)]
    def call(label,items):return label+b"("+b",".join(items)+b")"
    def const(a,v):return a+b':u64 = const() {"value":'+str(v).encode()+b'}\n  '
    def binop(out,typ,op,a,b):return out+b":"+typ+b" = "+call(op,[a,b])+b"\n  "
    d=b"hia-asm.v"+str(v).encode()+b" hepta.hia.program.v8 "+nm("module")+b"\nexports("+nm("function")+b")\nfn "+nm("function")+b"("+pdecl(0,3)+b") -> (u64) effects() entry("+nm("b0_label")+b")\n"
    for k,n,o in ((0,3,0),(1,3,2),(2,3,2),(3,2,3)):
        x=slots(k,n,o);d+=b"block "+nm(f"b{k}_label")+b"("+pdecl(k,n)+b")\n  "
        if k==0:d+=b"jump "+call(nm("b1_label"),x)+b"\n"
        elif k==1:
            d+=const(x[3],0)+binop(x[4],b"bool",b"compare.ne",x[2],x[3])
            d+=b"branch "+x[4]+b" "+call(nm("b2_label"),x[:3])+b" "+call(nm("b3_label"),x[:2])+b"\n"
        elif k==2:
            d+=const(x[3],1)+binop(x[4],b"u64",b"int.sub.wrap",x[2],x[3])
            d+=b"jump "+call(nm("b1_label"),[x[1],x[0],x[4]])+b"\n"
        else:
            d+=const(x[2],1000)+binop(x[3],b"u64",b"int.mul.wrap",x[0],x[2])+binop(x[4],b"u64",OP[op].encode(),x[aa],x[bb])+b"ret("+x[ret]+b")\nend\n"
    return d
def loadmod(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def observe(args):
    root=args.source_root.resolve();out=args.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
    from hepta.hia_program_native import build_program_machine
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.native_mapping_identity import verify_loaded_symbols
    from hepta.hia_safe_core_elf import _ELF
    from hepta.hia_program import execute_program
    def git(*a):return subprocess.check_output(["git","-C",str(root),*a],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical source")
    for n,h in {'experiments/hia_arm64_authored_pure_cfg_20261224/profile.py': 'f0585177d18637877e663673679cbe4678367f0b92a4f6f2d7c0dcb6ed87d78d', 'hepta/hia_agent_assembly.py': 'a999df4459c54b26f1d38a94bb4ff69c8754b3f196f1bd112cd4a462bddfea8a'}.items():req(sha((root/n).read_bytes())==h,"exact original reference")
    req(sha((H/"grammar.json").read_bytes())=="05f3dd87e060dfd46e9000819b94ac6abff37bafcd70c31ad2682b356e811fbe","exact grammar table")
    profile=loadmod(root/"experiments/hia_arm64_authored_pure_cfg_20261224/profile.py","original_cfg_profile")
    grammar=json.loads((H/"grammar.json").read_bytes())
    req(sha((H/"front.hepta").read_bytes())=="6a622ef79c2fa9989cc723ee81a3fd9c09d4c6252cea43d556b923d88953bad9","exact raw source")
    req(sha((H/"arm64_pure_cfg.hepta").read_bytes())=="c33c88273eb2dde5ea2dccf3c5e64559e912276bbd256aba49150d16d2b09fe7","exact original HCFG lowerer")
    counts=Counter();compiled=[];events_hash=hashlib.sha256();pair_hash=hashlib.sha256();bind_hash=hashlib.sha256()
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
    def compile_subject(p,name,names,foreign=()):
        c=assemble_program((H/p).read_bytes());obj=out/(name+".o");so=out/(name+".so")
        a=build_program_machine(c,obj,kind="object",foreign_buffer_exports=foreign);b=build_program_machine(c,so,kind="shared",linker="/usr/bin/ld",foreign_buffer_exports=foreign)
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
    names=["lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","lookup_start","lookup_request","lookup_step","lookup_finish","raw_start","raw_step","raw_event","raw_finish","block_desc","header_word","packet_word"]
    front=compile_subject("front.hepta","front",names)
    lower=compile_subject("arm64_pure_cfg.hepta","lowerer",["f0"],foreign=(("f0",1<<20),))
    def fn(fs,n,size):
        f=fs[n];f.argtypes=[ctypes.c_uint64]*size;f.restype=ctypes.c_uint64
        def call(*a):counts[n]+=1;return f(*a)
        return call
    ls,lt,lf,ps,pt,pf,bs,br,bt,bf,rs,rt,revent,rf,bd,hw,pw=[fn(front,n,k) for n,k in zip(names,[1,3,2,1,4,2,4,2,4,2,1,3,3,2,14,2,4])]
    def rawrun(src):
        st=rs(40);req(st==1,"raw start");names={};ops={};digest=hashlib.sha256()
        for i,b in enumerate(src):
            ns=rt(40,st,b);ev=revent(41,st,b);req((ev==MASK)==(ns==0),"native raw event refusal coupling")
            digest.update(struct.pack("<5Q",i,b,st,ns,ev));st=ns
            if not st:break
            req(((st>>24)&16383)==i+1,"native raw offset")
            if ev:
                role=ev&255;kind=(ev>>8)&255;start=(ev>>16)&65535;end=(ev>>32)&65535;op=(ev>>48)&255
                req(0<=start<end==i,"native exact token extent")
                if kind==1:req(role not in names and op==0 and lexical(src[start:end]),"native identifier extent");names[role]=(start,end)
                elif kind==2:req(role not in ops and op in OP and src[start:end]==OP[op].encode(),"native opcode extent");ops[role]=(start,end,op)
                else:raise ValueError("native event kind")
        n=rf(40,st);events_hash.update(digest.digest());counts["raw_streams"]+=1
        if n:
            req(set(names)=={x["role"] for x in grammar["roles"].values()} and set(ops)=={1},"native complete fixed four-block role roster")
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
    rolemap=grammar["roles"]
    def binding(src,ne,oe):
        def tok(label):a,b=ne[rolemap[label]["role"]];return src[a:b]
        def one(scope,label,mode):
            raw=tok(label);v,ls=lookup(scope,raw,mode)
            if mode==0 and v:scope.append((raw,ls))
            return v
        for a,b in (("export","function"),("entry","b0_label"),("formal0","b0_p0"),("formal1","b0_p1"),("formal2","b0_p2")):
            if pair(tok(a),tok(b))[1]!=1:return None
        labels=[]
        for k in range(4):
            if one(labels,f"b{k}_label",0)!=k+1:return None
        globally=[];blocks=[]
        for k,n,o in ((0,3,0),(1,3,2),(2,3,2),(3,2,3)):
            scope=[];params=[];args=[]
            for j in range(n):
                if one(scope,f"b{k}_p{j}",0)!=j+1 or not one(globally,f"b{k}_p{j}",0):return None
            for j in range(o):
                if j:
                    args.extend(one(scope,f"b{k}_o{j}{v}",1) for v in "ab")
                if one(scope,f"b{k}_o{j}",0)!=n+j+1 or not one(globally,f"b{k}_o{j}",0):return None
            def edge(key,n):
                return [one(labels,key+"_target",1),*[one(scope,key+f"_a{j}",1) for j in range(n)]]
            if k==0:args=edge("jump0",3)
            elif k==1:args+=[one(scope,"cond",1)]+edge("then",3)+edge("else",2)
            elif k==2:args+=edge("jump2",3)
            else:args+=[one(scope,"ret",1),oe[1][2]]
            if not all(args):return None
            desc=bd(42,k,*args,*([0]*(12-len(args))))
            if desc==MASK:return None
            blocks.append(desc)
        packet=[hw(42,i) for i in range(4)]
        for k,desc in enumerate(blocks):
            packet.extend(pw(42,k,desc,j) for j in range(32))
            req(pw(42,k,desc,32)==MASK,"invalid packet selector")
        req(len(packet)==132 and MASK not in packet,"complete actual native packet words")
        return blocks,struct.pack("<132Q",*packet)
    def lower_packet(packet,cap=2480,ws=8):
        f=lower["f0"];f.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;f.restype=ctypes.c_uint64
        def buffer(raw):
            return ctypes.create_string_buffer(b"\x71"*16+raw+b"\x93"*16,len(raw)+32)
        ib=buffer(packet);ob=buffer(b"\xa5"*cap);wb=buffer(b"\x5a"*ws)
        v=f(ctypes.addressof(ib)+16,len(packet),ctypes.addressof(ob)+16,cap,ctypes.addressof(wb)+16,ws);counts["actual_lowerer_calls"]+=1
        req(ib.raw==b"\x71"*16+packet+b"\x93"*16 and ob.raw[:16]==wb.raw[:16]==b"\x71"*16 and ob.raw[-16:]==wb.raw[-16:]==b"\x93"*16,"actual native allocation canaries and original input")
        return v,ob.raw[16:-16],wb.raw[16:-16]
    cases=[];rng=random.Random(20261224)
    for i in range(8):
        keys=["module","function"]+[f"b{b}_label" for b in range(4)]+[f"b{b}_p{p}" for b,n in ((0,3),(1,3),(2,3),(3,2)) for p in range(n)]+[f"b{b}_o{j}" for b,n in ((1,2),(2,2),(3,3)) for j in range(n)]
        names={k:(f"{k}_{i}").encode() for k in keys}
        if i==2:
            for j,k in enumerate(names):names[k]=b"X"*126+f"{j:02d}".encode()
        op=2+i%3;aa=3 if i<4 else i%4;bb=1 if i<4 else (i+1)%4;ret=4 if i<5 else i%5
        cases.append((f"case_{i}",source_case(1+i%2,names,op,aa,bb,ret)))
    results=[];controls=[];packets=[]
    for label,src in cases:
        ne,oe,ok,st,dig=rawrun(src);req(ok==1,"exact canonical raw loop "+label);bound=binding(src,ne,oe);req(bound is not None,"actual native name/CFG packet "+label)
        desc,packet=bound
        # Native raw packet precedes independent original ordinary verification.
        c,mp=assemble_program_with_map(src);cv,expected=profile.admit(c.as_dict());req(cv.sha256==c.sha256 and packet==expected,"actual 132 native packet words equal original independent HCFG6401 profile")
        nodes={x["path"]:x for x in mp["nodes"]};f=c.as_dict()["functions"][0];sym=f["name"];paths=0
        for key,v in rolemap.items():
            if v["path"] is None:continue
            got=ne[v["role"]];node=nodes[v["path"]];req(got==(node["byte_start"],node["byte_end"]),"exact raw event source map: "+key);paths+=1
        for block in range(4):
            a,b=ne[rolemap[f"b{block}_label"]["role"]];req(src[a:b].decode()==f["blocks"][block]["id"],"actual native block label exact ordinary")
        a,b=ne[rolemap["function"]["role"]];req(src[a:b].decode()==sym,"actual public symbol")
        counts["ordinary_map_spans"]+=paths
        v,b,w=lower_packet(packet);req(v==0,"actual original native lowerer accepted HCFG packet")
        size,frame=struct.unpack_from("<2Q",b);req(size==1056 and frame==64 and w==struct.pack("<Q",size+16) and b[16+size:]==b"\xa5"*(2480-16-size),"exact native target extent/canaries")
        code=b[16:16+size];packets.append(packet)
        # Independently original ordinary VM expected values for subsequent
        # native A64 target execution; no host target byte selection.
        vals=(0,1,2,1<<63,MASK)
        inputs=[(x,y,n) for x,y in itertools.product(vals,repeat=2) for n in (0,1,2,3,17,64)]+[(rng.getrandbits(64),rng.getrandbits(64),rng.randrange(65)) for _ in range(16)]
        oracle=[]
        for x,y,n in inputs:
            r=execute_program(c,sym,[x,y,n],max_steps=4096);req(r["status"]=="returned" and len(r["values"])==1,"ordinary executed CFG VM");oracle.append([x,y,n,r["values"][0]])
        results.append({"case":label,"source_hex":src.hex(),"source_sha256":sha(src),"core_sha256":c.sha256,"public_name":sym,"actual_raw_trace_sha256":dig,"native_name_spans":ne,"native_opcode_spans":oe,"native_block_descriptors":desc,"native_packet_hex":packet.hex(),"native_packet_sha256":sha(packet),"actual_lowerer_return":v,"actual_A64_text_hex":code.hex(),"actual_A64_text_sha256":sha(code),"ordinary_VM_cases":oracle,"ordinary_map_spans":paths})
    base=cases[0][1]
    for label,src in (("CRLF",base.replace(b"\n",b"\r\n")),("missing_final_LF",base[:-1]),("extra_space",base.replace(b"  branch",b"   branch")),("unknown_op",base.replace(b"compare.ne",b"compare.gt")),("name129",base.replace(b"module_0",b"X"*129)),("wrong_decrement",base.replace(b'{"value":1}',b'{"value":2}'))):
        ne,oe,v,_,dig=rawrun(src);req(v==0,"native narrow grammar refusal "+label)
        try:assemble_program_with_map(src);accepted=True
        except ValueError:accepted=False
        controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":accepted,"native_packet":False,"trace":dig})
    for label,src in (("export_mismatch",base.replace(b"exports(function_0)",b"exports(other)")),("unknown_branch",base.replace(b"b2_label_0(",b"ghost(",1)),("duplicate_param",base.replace(b"b1_p1_0:u64",b"b1_p0_0:u64")),("no_swap",base.replace(b"b2_p1_0,b2_p0_0,b2_o1_0",b"b2_p0_0,b2_p1_0,b2_o1_0")),("wrong_counter",base.replace(b"int.sub.wrap(b2_p2_0,b2_o0_0)",b"int.sub.wrap(b2_p0_0,b2_o0_0)"))):
        ne,oe,v,_,dig=rawrun(src);req(v==1 and binding(src,ne,oe) is None,"native semantic refusal "+label)
        try:assemble_program_with_map(src);accepted=True
        except ValueError:accepted=False
        controls.append({"case":label,"source_hex":src.hex(),"ordinary_accepted":accepted,"native_packet":False,"trace":dig})
    bad=bytearray(packets[0]);struct.pack_into("<Q",bad,0,0)
    for label,source,cap,ws in (("wrong_magic",bytes(bad),2480,8),("short_input",packets[0][:-1],2480,8),("short_output",packets[0],2479,8),("wrong_workspace",packets[0],2480,7)):
        v,b,w=lower_packet(source,cap,ws);req(v==0xfffffffd and b==b"\xa5"*cap and w==b"\x5a"*ws,"original planner no-write refusal "+label)
        controls.append({"case":label,"packet_sha256":sha(source),"native_status":v,"output_unchanged":True})
    for f,a0,want,label in ((rs,(41,),0,"raw_tag"),(rt,(40,8192<<24|1,104),0,"raw_cap"),(rt,(40,1<<63,104),0,"raw_high"),(pw,(42,2,18,0),MASK,"wrong_block"),(bd,(42,2,3,4,2,1,2,5,0,0,0,0,0,0),MASK,"forged_noswap"),(pw,(42,3,1<<63|20,0),MASK,"forged_high_desc")):
        req(f(*a0)==want,"native malformed control "+label);controls.append({"case":label,"args":a0,"actual":want})
    LMARK=0x4c4b000000000000;req(bs(30,0,0,LEX+128)==LMARK|128 and bf(30,LMARK|128)==1,"exact native name cap")
    for cand in (129,130,255):
        for state in (LMARK|cand,LMARK|cand|(1<<8)):
            req(br(30,state)==0 and bf(30,state)==0 and bt(30,state,LEX+1,PAIR)==0,"malformed caller-relayed name cap");controls.append({"case":"lookup_length","state":state,"actual":0})
    for fd,dll,fs,identity,raw,text,addr in live:
        req(verify_loaded_symbols(fd,fs)==identity and os.pread(fd,len(raw)+1,0)==raw,"exact sealed helper/source identity")
        if text is not None:req(ctypes.string_at(addr,len(text))==text,"same exact live RX")
    result={"schema":"hepta.audit.native-raw-canonical-loop-packet.v1","actual_counts":dict(counts),"compiled":compiled,"actual_native_descriptors":len(results),"actual_native_lowerer_rows":len(results),"cases":results,"controls":controls,"raw_event_trace_sha256":events_hash.hexdigest(),"pair_trace_sha256":pair_hash.hexdigest(),"lookup_trace_sha256":bind_hash.hexdigest(),"actual_A64_execution":False,"host_stock_emitter":True,"native_B3":False,"original_ordinary_admission_required":True,"state_and_scope_unauthenticated":True,"default_changed":False,"production":False}
    (out/"report.json").write_bytes(wire(result));print(json.dumps({k:v for k,v in result.items() if k not in ("cases","controls")},sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--child",action="store_true");a=p.parse_args()
    if a.child:return observe(a)
    root=a.source_root.resolve();out=a.output.resolve();out.mkdir(exist_ok=False,mode=0o700);sys.path.insert(0,str(root))
    from tools.hia_selfhost_process_owner import run_owned
    r=run_owned([sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--source-root",str(root),"--output",str(out),"--child"],cwd=out,env={"PATH":"/usr/bin:/bin","HOME":str(out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=out/"stdout.json",stderr_path=out/"stderr.raw",receipt_path=out/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    req(r["status"]=="OWNED_PROCESS_COMPLETED" and r["returncode"]==0 and r["cleanup"]["complete"],"actual owned experiment failed")
    print((out/"stdout.json").read_text())
if __name__=="__main__":main()
