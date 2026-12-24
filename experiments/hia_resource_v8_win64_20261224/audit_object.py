"""Independent exact original scalar resource Win64 COFF/ABI/unwind validation."""
from __future__ import annotations
from collections import Counter
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from emit import SOURCE,CORE,PUBLIC as PUBLIC_ORDER
IMPORTS={"abort":0}
PUBLIC=set(PUBLIC_ORDER)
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
    need(len(funcs)==15 and {n for n,(v,g) in funcs.items() if g}==PUBLIC,"exact three public and 12 internal functions")
    need({n for n,v,sec,typ,storage in symbols if sec==0 and storage==2}==set(IMPORTS),"exact unresolved C imports")
    need(len(pdata)==15*12 and pdata==bytes(len(pdata)),"all .pdata image RVAs explicit zero addends")
    pr=relocations[".pdata"];tr=relocations[".text"]
    need(len(pr)==45 and len(tr)==24 and not relocations[".xdata"],"exact COFF relocation count")
    rows=[];next_text=next_xdata=0
    for i in range(15):
        a,b,c=(pr[i*12+j] for j in (0,4,8))
        need(a[1]==b[1]==c[1]==3 and b[0]=="__hia_win_end_"+str(i) and c[0]=="__hia_win_unwind_"+str(i),"actual ADDR32NB function table slots")
        name=a[0]
        need(name==("__hia_win_fn_"+str(i) if i<12 else PUBLIC_ORDER[i-12]),"exact function table ordering")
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
                  for b in fs[i]["blocks"] for op in b["ops"] if op["op"]=="call"] if i<12 else ["__hia_win_fn_"+str(next(j for j,f in enumerate(fs) if f["name"]==name))]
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
    need(counts["internal"]==12 and {k:counts[k] for k in IMPORTS}=={"abort":12},"exact actual closed import inventory")
    return {"actual_instruction_count":len(ins),"actual_returns":returns,"actual_branches":counts["branch"],
            "internal_calls":counts["internal"],"external_calls":{k:counts[k] for k in IMPORTS},
            "objdump_output_sha256":sha(p.stdout)}

def wrappers(text,rows,rel):
    reports=[]
    for i,(name,start,end,global_,frame,prolog,_) in enumerate(rows[-3:]):
        need(global_ and frame==48,"exact fixed scalar-wrapper frame incl32 home bytes")
        prefix=b"\x48\x89\xc8\x48\x89\x85"+struct.pack("<i",-16) if i==2 else b""
        args=b"\x48\x8d\xbd"+struct.pack("<i",-16)+b"\x48\x8d\xb5"+struct.pack("<i",-8)
        ret=b"\xe8"+bytes(4)+b"\x48\x8b\x85"+struct.pack("<i",-8)+b"\x48\x81\xc4"+struct.pack("<I",frame)+b"\x5d\x5e\x5f\xc3"
        need(text[start+prolog:end]==prefix+args+ret and rel[start+prolog+len(prefix)+len(args)+1]==("__hia_win_fn_"+str(i),4),"complete actual selected 0/1-word Win64 ABI wrapper")
        reports.append({"export":name,"incoming_word_arguments":int(i==2),"full_u64_rax_result":True,"no_stack_arguments":True,"actual_frame_bytes":frame})
    return reports

def audit(path,source):
    raw=path.read_bytes();need(sha(source)==SOURCE,"exact original source");p=assemble_program(source);need(p.sha256==CORE,"exact original Core")
    text,rows,rel=parse(raw);w=wrappers(text,rows,rel);info=instructions(path,text,rows,rel,p)
    return {"object_sha256":sha(raw),"object_bytes":len(raw),"text_sha256":sha(text),"text_bytes":len(text),"function_spans":len(rows),"runtime_function_unwind_rows":len(rows),"pdata_addr32nb":3*len(rows),"max_fixed_frame":max(x[4] for x in rows),"stack_probe_prologue_max":max(x[5] for x in rows),"actual_public_scalar_wrappers":w,"actual_call_relocations":len(rel),**info,"target":"x86_64-pc-windows-msvc","actual_windows_execution":False,"windows_unwind_execution":False}
if __name__=="__main__":print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2]).read_bytes()),sort_keys=True))
