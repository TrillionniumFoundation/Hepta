"""Independent AMD64 COFF, unwind, actual instruction and word-window validation."""
from __future__ import annotations
from collections import Counter
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA
IMPORTS={"abort":0,"free":1,"calloc":2,"memcpy":3,"memset":3}
PUBLIC={"final_response_owner_128k","final_response_owner_1m"}
WORD_OPS={"buffer.load.u64.le","buffer.load.u64.be","buffer.store.u64.le","buffer.store.u64.be"}

def need(v,msg):
    if not v:raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()

def parse(raw):
    magic,nsec,time,symoff,num,opt,flags=struct.unpack_from("<HHIIIHH",raw)
    need((magic,nsec,time,opt,flags)==(0x8664,3,0,0,0),"ordinary AMD64 ET_REL COFF only")
    need(symoff+18*num+4<=len(raw),"bounded COFF symbols")
    stroff=symoff+18*num;strsize=struct.unpack_from("<I",raw,stroff)[0]
    need(strsize>=4 and stroff+strsize==len(raw),"exact COFF string table")
    strings=raw[stroff:]
    def name(field):
        if field[:4]==bytes(4):
            offset=struct.unpack_from("<I",field,4)[0]
            need(4<=offset<len(strings),"exact long name")
            return strings[offset:strings.index(0,offset)].decode("ascii")
        return field.rstrip(b"\0").decode("ascii")
    symbols=[]
    for field,value,sec,typ,storage,aux in struct.iter_unpack("<8sIhHBB",raw[symoff:stroff]):
        need(aux==0 and 0<=sec<=3,"explicit no aux symbol")
        symbols.append((name(field),value,sec,typ,storage))
    by={s[0]:s for s in symbols};need(len(by)==len(symbols),"unique symbol names")
    sections={};relocations={};ranges=[]
    for i in range(3):
        row=struct.unpack_from("<8sIIIIIIHHI",raw,20+40*i)
        n=row[0].rstrip(b"\0").decode();vs,va,size,off,ro,lo,rc,lc,ch=row[1:]
        need(vs==va==lo==lc==0 and off>=140 and off+size<=symoff,"actual section offset")
        need(ch=={".text":0x60500020,".xdata":0x40300040,".pdata":0x40300040}[n],"exact permissions/align")
        need(n not in sections,"unique COFF section")
        sections[n]=raw[off:off+size];ranges.append((off,off+size))
        rel={}
        if rc:
            need(ro>=off+size and ro+rc*10<=symoff,"relocation extent")
            ranges.append((ro,ro+rc*10))
            for at,index,kind in struct.iter_unpack("<IIH",raw[ro:ro+rc*10]):
                need(index<num and at not in rel and at+4<=size,"bounded unique actual relocation")
                rel[at]=(symbols[index][0],kind)
        else:need(ro==0,"absent relocation")
        relocations[n]=rel
    need(set(sections)=={".text",".pdata",".xdata"} and all(a[1]<=b[0] for a,b in zip(sorted(ranges),sorted(ranges)[1:])),"disjoint COFF sections")
    text,xdata,pdata=(sections[n] for n in (".text",".xdata",".pdata"))
    funcs={n:(v,storage==2) for n,v,sec,typ,storage in symbols if sec==1 and typ==0x20}
    need(len(funcs)==203 and {n for n,(v,g) in funcs.items() if g}==PUBLIC,"exact two public and 201 internal functions")
    need({n for n,v,sec,typ,storage in symbols if sec==0 and storage==2}==set(IMPORTS),"exact unresolved C imports")
    need(len(pdata)==203*12 and pdata==bytes(len(pdata)),"all .pdata image RVAs explicit zero addends")
    pr=relocations[".pdata"];tr=relocations[".text"]
    need(len(pr)==609 and len(tr)==1207 and not relocations[".xdata"],"exact COFF relocation count")
    rows=[];next_text=next_xdata=0
    for i in range(203):
        a,b,c=(pr[i*12+j] for j in (0,4,8))
        need(a[1]==b[1]==c[1]==3 and b[0]=="__hia_win_end_"+str(i) and c[0]=="__hia_win_unwind_"+str(i),"actual ADDR32NB function table slots")
        name=a[0]
        need(name==("__hia_win_fn_"+str(i) if i<201 else ("final_response_owner_128k" if i==201 else "final_response_owner_1m")),"exact function table ordering")
        begin,global_=funcs[name];_,end,sec,_,_=by[b[0]];_,uw,us,_,_=by[c[0]]
        need(sec==1 and us==2 and begin==next_text and begin<end<=len(text) and uw==next_xdata,"full text and unwind partition")
        need(uw+4<=len(xdata),"unwind header")
        ver,prolog,count,frame_reg=xdata[uw:uw+4]
        need(ver==1 and frame_reg==0 and count in (4,5) and 0<prolog<end-begin,"unwind v1 no handler/frame register")
        codes=xdata[uw+4:uw+4+2*count]
        need(codes[0]==prolog and codes[-6:]==bytes((3,0x50,2,0x60,1,0x70)),"unwind exact push offsets/registers")
        if count==4:
            need(codes[1]&15==2,"UWOP_ALLOC_SMALL")
            frame=((codes[1]>>4)+1)*8
        else:
            need(codes[1]==1,"UWOP_ALLOC_LARGE")
            frame=struct.unpack_from("<H",codes,2)[0]*8
        need(frame%16==0 and 32<=frame<=65536 and (frame<=128)==(count==4),"fixed frame and canonical unwind encoding")
        next_xdata=uw+4+2*count+2*(count%2)
        need(xdata[uw+4+2*count:next_xdata]==bytes(2*(count%2)),"unwind alignment")
        expected=b"\x57\x56\x55\x48\x89\xe5"
        for probe in list(range(4096,frame,4096))+[frame]:
            expected+=b"\x4c\x8b\x9c\x24"+struct.pack("<i",-probe)
        expected+=b"\x48\x81\xec"+struct.pack("<I",frame)
        need(len(expected)==prolog and text[begin:begin+prolog]==expected,"actual unwind prologue/probe byte relation")
        need((8-24-frame)%16==0 and frame>=32,"Win64 call stack aligned with home space")
        rows.append((name,begin,end,global_,frame,prolog,uw));next_text=end
    need(next_text==len(text) and next_xdata==len(xdata),"whole .text/.xdata covered")
    for at,(sym,kind) in tr.items():
        need(0<at<=len(text)-4 and text[at-1:at+4]==b"\xe8\0\0\0\0" and kind==4,"actual COFF REL32 call field")
        need(sym in funcs or sym in IMPORTS,"closed actual call target")
    return text,rows,tr

def word_windows(text,rows,program):
    fs=program.as_dict()["functions"];obs=Counter()
    for i,fn in enumerate(fs):
        name,start,end,_,_,_,_=rows[i]
        body=text[start:end];trap=end-7
        need(text[trap:end]==b"\xe8\0\0\0\0\x0f\x0b","actual abort trap")
        ops=[o for b in fn["blocks"] for o in b["ops"] if o["op"] in WORD_OPS]
        cursor=8;slots={}
        for b in fn["blocks"]:
            for v in b["params"]+[v for o in b["ops"] for v in o["out"]]:
                cursor+=16 if v["type"] in {"buffer","readbuf","mutbuf"} else 8
                slots[v["name"]]=-cursor
        # Delimit only exact word range idiom with full width subtract and eight.
        pattern=b"\x48\x39\xd1\x0f\x87"
        candidates=[]
        for k in range(len(body)):
            if body[k:k+5]==pattern and body[k+9:k+22]==b"\x48\x29\xca\x49\xbb"+struct.pack("<Q",8):
                candidates.append(k)
        need(len(candidates)==len(ops),"word count differs: "+fn["name"])
        def load(prefix,slot):return prefix+struct.pack("<i",slot)
        for k,op in zip(candidates,ops):
            args=op["args"]
            need(body[k-14:k]==load(b"\x48\x8b\x95",slots[args[0]]+8)+load(b"\x48\x8b\x8d",slots[args[1]]),"exact len/offset slot")
            need(start+k+9+struct.unpack_from("<i",body,k+5)[0]==trap,"unsigned first bounds trap")
            need(body[k+22:k+27]==b"\x4c\x39\xda\x0f\x82" and
                 start+k+31+struct.unpack_from("<i",body,k+27)[0]==trap,"unsigned second bounds trap")
            need(body[k+31:k+41]==load(b"\x48\x8b\x85",slots[args[0]])+b"\x48\x01\xc8","actual base+offset after guards")
            j=k+41
            if op["op"].startswith("buffer.load"):
                want=b"\x48\x8b\x80"+bytes(4)
                if op["op"].endswith(".be"):want+=b"\x48\x0f\xc8"
                want+=load(b"\x48\x89\x85",slots[op["out"][0]["name"]])
            else:
                want=load(b"\x48\x8b\x8d",slots[args[2]])
                if op["op"].endswith(".be"):want+=b"\x48\x0f\xc9"
                want+=b"\x48\x89\x88"+bytes(4)
            need(body[j:j+len(want)]==want,"actual word payload value/result/endianness")
            obs[op["op"]]+=1
    need(dict(obs)=={"buffer.load.u64.le":319,"buffer.store.u64.le":250,"buffer.store.u64.be":69},"all 638 original word windows")
    return dict(obs)

def public_wrapper_windows(text,rows,rel):
    """Independently decode every public Win64 register/stack/guard byte."""
    observed=[]
    for name,start,end,global_,frame,prolog,_ in rows[-2:]:
        need(global_ and frame==112,"exact eight-word wrapper frame")
        j=start+prolog
        def take(want):
            nonlocal j
            need(text[j:j+len(want)]==want,"actual public wrapper bytes "+name+" offset "+str(j-start))
            j+=len(want)
        def slot(prefix,index,base=-80):
            take(prefix+struct.pack("<i",base+8*index))
        def branch(op):
            nonlocal j
            take(op)
            target=j+4+struct.unpack_from("<i",text,j)[0];j+=4
            need(start+prolog<=target<end,"actual public branch range")
            return target
        def same(*dest):
            need(all(x==j for x in dest),"actual public admitted/empty/disjoint branch destination")
        failures={i:[] for i in (1,2,3,4)}
        for i,reg in enumerate((b"\x48\x89\xc8",b"\x48\x89\xd0",b"\x4c\x89\xc0",b"\x4c\x89\xc8")):
            take(reg);slot(b"\x48\x89\x85",i)
        for i in range(4,8):
            take(b"\x48\x8b\x85"+struct.pack("<i",64+8*(i-4)))
            slot(b"\x48\x89\x85",i)
        for w in (0,2,4):
            slot(b"\x48\x8b\x8d",w+1)
            take(b"\x48\xba"+struct.pack("<Q",1<<20)+b"\x48\x39\xd1")
            failures[1].append(branch(b"\x0f\x87"))
            slot(b"\x48\x8b\x85",w)
            take(b"\x48\x85\xc9");empty=branch(b"\x0f\x84")
            take(b"\x48\x85\xc0");failures[2].append(branch(b"\x0f\x84"))
            take(b"\x48\x01\xc8");failures[3].append(branch(b"\x0f\x82"))
            same(empty)
        for left,right in ((0,2),(2,4)):
            slot(b"\x48\x8b\x8d",left+1);take(b"\x48\x85\xc9");empty1=branch(b"\x0f\x84")
            slot(b"\x48\x8b\x95",right+1);take(b"\x48\x85\xd2");empty2=branch(b"\x0f\x84")
            slot(b"\x48\x8b\x85",left);take(b"\x48\x01\xc8")
            slot(b"\x48\x8b\x8d",right);take(b"\x48\x39\xc8");sep1=branch(b"\x0f\x86")
            take(b"\x48\x01\xd1");slot(b"\x48\x8b\x85",left)
            take(b"\x48\x39\xc1");sep2=branch(b"\x0f\x86")
            failures[4].append(branch(b"\xe9"));same(empty1,empty2,sep1,sep2)
        take(b"\x48\x8d\xbd"+struct.pack("<i",-80)+b"\x48\x8d\xb5"+struct.pack("<i",-8))
        need(j+1 in rel and rel[j+1][1]==4,"exact public private-call REL32")
        take(b"\xe8"+bytes(4));take(b"\x48\x8b\x85"+struct.pack("<i",-8)+b"\x48\xc1\xe0\x20\x48\xc1\xe8\x20")
        epilog=b"\x48\x81\xc4"+struct.pack("<I",frame)+b"\x5d\x5e\x5f\xc3"
        take(epilog)
        for status in (1,2,3,4):
            same(*failures[status]);take(b"\x48\xb8"+struct.pack("<Q",status<<32));take(epilog)
        need(j==end,"entire wrapper independently decoded")
        observed.append(name)
    return observed

def instructions(object_path,text,rows,rel,program):
    p=subprocess.run(["objdump","-d","-w","-z","-Mintel",str(object_path)],capture_output=True,timeout=30,check=True)
    lines=p.stdout.decode().splitlines();ins={}
    for line in lines:
        match=re.match(r"^\s*([0-9a-f]+):\s*\t([0-9a-f ]+)\t(.+)$",line)
        if match:
            at=int(match[1],16);b=bytes.fromhex(match[2]);description=match[3].strip()
            need(at not in ins and b==text[at:at+len(b)],"actual independent disassembly bytes")
            ins[at]=(b,description)
    cursor=0
    for at,(b,_) in sorted(ins.items()):
        need(at==cursor and len(b)>0,"complete independent instruction partition")
        cursor+=len(b)
    need(cursor==len(text),"all actual text instruction coverage")
    fs=program.as_dict()["functions"];actual_calls=set();counts=Counter();returns=0
    # The literal bytes are the independent decoder's full actual instruction
    # boundaries, then every stack/branch/call/ABI-specific event is verified.
    for i,(name,start,end,global_,frame,prolog,_) in enumerate(rows):
        addresses=[a for a in ins if start<=a<end]
        expected=[("__hia_win_fn_"+str(next(j for j,f in enumerate(fs) if f["name"]==op["attrs"]["function"])))
                  for b in fs[i]["blocks"] for op in b["ops"] if op["op"]=="call"] if i<201 else ["__hia_win_fn_"+str(next(j for j,f in enumerate(fs) if f["name"]==name))]
        actual=[]
        epilog=b"\x48\x81\xc4"+struct.pack("<I",frame)+b"\x5d\x5e\x5f\xc3"
        for a in addresses:
            b,desc=ins[a]
            if a<start+prolog:continue
            if b==b"\xc3":
                need(text[a-len(epilog)+1:a+1]==epilog,"exact recognized Win64 epilogue")
                returns+=1;continue
            if b[0]==0xe8:
                need(a+1 in rel,"actual call relocation");actual_calls.add(a+1)
                callee=rel[a+1][0];counts[callee if callee in IMPORTS else "internal"]+=1
                if callee in IMPORTS:
                    remap=b""
                    if IMPORTS[callee]>=3:remap+=b"\x49\x89\xd0"
                    if IMPORTS[callee]>=2:remap+=b"\x48\x89\xf2"
                    if IMPORTS[callee]>=1:remap+=b"\x48\x89\xf9"
                    need(text[a-len(remap):a]==remap,"actual external Microsoft register remap")
                else:actual.append(callee)
            elif b[0]==0xe9 or b[0]==0x0f and b[1]&0xf0==0x80:
                dest=a+len(b)+struct.unpack_from("<i",b,len(b)-4)[0]
                need(start+prolog<=dest<end and dest in ins,"in-function actual branch target")
                counts["branch"]+=1
            elif desc.startswith(("jmp","call","ret")):
                raise ValueError("unreviewed transfer")
            if re.search(r"\b(rbx|ebx|bx|bl|bh|r1[2-5](?:d|w|b)?|xmm[0-9]+|ymm[0-9]+|zmm[0-9]+)\b",desc):
                raise ValueError("unreviewed callee-save or vector instruction")
            if "rsp" in desc or desc.startswith(("push","pop","leave")):
                need(text[a:a+len(epilog)]==epilog or b in (b"\x5d",b"\x5e",b"\x5f") and
                     any(text[a-j:a-j+len(epilog)]==epilog for j in (7,8,9)),
                     "outside-prologue RSP or save operation")
        need(actual==expected,"actual internal call sequence differs from original Core")
    need(actual_calls==set(a-0 for a in rel),"all actual calls accounted")
    need(counts["internal"]==840 and {k:counts[k] for k in IMPORTS}=={"abort":201,"free":117,"calloc":39,"memcpy":9,"memset":1},"exact actual closed import inventory")
    return {"actual_instruction_count":len(ins),"actual_returns":returns,"actual_branches":counts["branch"],
            "internal_calls":counts["internal"],"external_calls":{k:counts[k] for k in IMPORTS},
            "objdump_output_sha256":sha(p.stdout)}

def audit(path,source):
    raw=path.read_bytes();need(sha(source)==SOURCE_SHA,"exact original source")
    p=assemble_program(source);need(p.sha256==CORE_SHA,"exact original Core")
    text,rows,rels=parse(raw)
    windows=word_windows(text,rows,p)
    wrapper_windows=public_wrapper_windows(text,rows,rels)
    info=instructions(path,text,rows,rels,p)
    return {"object_sha256":sha(raw),"object_bytes":len(raw),"text_sha256":sha(text),"text_bytes":len(text),
            "function_spans":len(rows),"runtime_function_unwind_rows":len(rows),"pdata_addr32nb":3*len(rows),
            "max_fixed_frame":max(x[4] for x in rows),"stack_probe_prologue_max":max(x[5] for x in rows),
            "actual_word_windows":windows,"actual_public_wrapper_full_guard_and_eight_arg_windows":wrapper_windows,"actual_call_relocations":len(rels),**info,
            "target":"x86_64-pc-windows-msvc","object_only":True,"windows_unwind_execution":False,"windows_execution":False}

if __name__=="__main__":print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2]).read_bytes()),sort_keys=True))
