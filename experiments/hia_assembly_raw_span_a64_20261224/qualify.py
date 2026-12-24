"""Exact #1745 general raw UTF-8 span source: independent stock A64 emulated parity."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,sys,subprocess,select,resource,time,random,shutil
HERE=Path(__file__).resolve().parent
SOURCE="cc96df2358a1f3d0b5ccaae54f63bfe90ab27fce0ce9bc57c5d3cbb91651c266"
CORE="49fe003575e1f5a3c758db0da55a04c6789f0f7f0c1dba5aee9bd4baab9d9eb0"
HEAD="5eeb378bf008d70921eef9cae3702146a9a755a6"
TREE="ac8903994ea8e0fb5646b56dea26416c9cecf88b"
def sha(b):return sha256(b).hexdigest()
def psha(p):return sha(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def need(x,msg):
    if not x:raise ValueError(msg)
CAPS=[(resource.RLIMIT_CPU,10,"Max cpu time"),(resource.RLIMIT_AS,256<<20,"Max address space"),(resource.RLIMIT_STACK,8<<20,"Max stack size"),(resource.RLIMIT_FSIZE,16<<20,"Max file size"),(resource.RLIMIT_NOFILE,32,"Max open files"),(resource.RLIMIT_CORE,0,"Max core file size")]
def setup():
    for k,n,_ in CAPS:resource.setrlimit(k,(n,n))
def check_host(pid):
    lines=Path(f"/proc/{pid}/limits").read_text().splitlines();result={}
    for _,n,name in CAPS:
        row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();need(tail[:2]==[str(n)]*2,"host cap differs");result[name]=[n,n]
    return result
def ready(p,deadline):
    expected=b"READY exact guest caps\n";data=b""
    while len(data)<len(expected):
        wait=deadline-time.monotonic()
        if wait<=0 or not select.select([p.stdout],[],[],wait)[0]:break
        b=os.read(p.stdout.fileno(),1)
        if not b:break
        data+=b
        if not expected.startswith(data):break
    return data
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",required=True,type=Path)
    p.add_argument("--raw-span-source",required=True,type=Path)
    p.add_argument("--coordinate-source",required=True,type=Path)
    p.add_argument("--tool-root",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();root=a.source_root.resolve();coord=a.coordinate_source.resolve();rawspan=a.raw_span_source.resolve();tool=a.tool_root.resolve();out=a.output.resolve()
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],timeout=20).decode().strip()
    need(git("rev-parse","HEAD")==HEAD and git("rev-parse","HEAD^{tree}")==TREE,"exact base required")
    need(psha(rawspan/"raw_span.hepta")==SOURCE,"exact raw span source required")
    need(psha(rawspan/"qualify.py")=="f6755d3de567d5d01cc2d59c4858822b9c9a05a40229fbe3ad1102e3ac4cbac4" and psha(rawspan/"author.py")=="5a2224129930a044808e3fd9ba91706436b3299303d732329472ae6087675c90","exact raw span reference experiment required")
    need(psha(coord/"author.py")=="ed06de36354e7829c38939e29ed202db6c7332a76262a51b2e30c738670d7493" and psha(coord/"qualify.py")=="f319ced0669b505cc3af18e023ae9a86b8b51166e54bd433008611e784fb6b13","exact corpus source required")
    need(psha(root/"tools/qualify_hia_aarch64_main.py")=="4407393a660792d15e6a9d2537b0493add3528d06e57af419d325cfc97b279d9","exact stock object entry required")
    need(not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),"fresh output/capacity")
    for file,h in (("hepta/hia_agent_assembly.py","a999df4459c54b26f1d38a94bb4ff69c8754b3f196f1bd112cd4a462bddfea8a"),("hepta/hia_assembly_source_positions.py","2478ec226eab60db26ca5b1d0544b3fa2fa2e06220d3bac3be4c465895339b10")):
        need(psha(root/file)==h,"reference changed")
    # The pinned author's corpus is optional input data, not the expected result.
    sys.path[:0]=[str(root),str(coord)]
    from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
    from hepta.hia_assembly_source_positions import _coordinates,decode_positions
    from tools.qualify_hia_aarch64_main import EMIT_CHILD
    EXPORTS={"raw_start","raw_step","raw_query","raw_finish","span_field","declared_line_matches"}
    import importlib.util
    spec=importlib.util.spec_from_file_location("coordinate_x64_reference",coord/"qualify.py")
    ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    checked=assemble_program((rawspan/"raw_span.hepta").read_bytes())
    need(sha(checked.canonical_bytes)==CORE and set(checked.as_dict()["exports"])==set(EXPORTS),"exact inspected core required")
    out.mkdir();(out/"core.json").write_bytes(checked.canonical_bytes)
    usr=tool/"usr";cross=usr/"aarch64-linux-gnu";lib=cross/"lib";gcc=usr/"bin/aarch64-linux-gnu-gcc-14";qemu=usr/"bin/qemu-aarch64"
    pins={gcc:"fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131",usr/"bin/aarch64-linux-gnu-ld.bfd":"bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a",lib/"libc.a":"804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812",usr/"lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a":"60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50",qemu:"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"}
    need(all(psha(x)==h for x,h in pins.items()),"tool pins differ")
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_","PYTHON"))}
    emit_env=dict(env,PYTHONPATH=str(root),PYTHONDONTWRITEBYTECODE="1")
    def emit(d):
        d.mkdir(exist_ok=True);(d/"core.json").write_bytes(checked.canonical_bytes)
        z=subprocess.run([sys.executable,"-B","-c",EMIT_CHILD,str(d),"[]"],env=emit_env,capture_output=True,timeout=60,check=True)
        need(not z.stderr,"stock emitter diagnostic")
        meta=json.loads((d/"object.json").read_bytes());need(meta["external_object_compiler_or_assembler"] is False and meta["object_sha256"]==psha(d/"core.o"),"stock emission identity")
        return meta
    m=emit(out);m2=emit(out/"repeat");need(m==m2 and (out/"core.o").read_bytes()==(out/"repeat/core.o").read_bytes(),"two actual stock object emissions differ")
    exe=out/"observer";cmd=[str(gcc),"--sysroot="+str(tool),"-B",str(cross/"bin")+"/","-B",str(usr/"lib/gcc-cross/aarch64-linux-gnu/14")+"/","-isystem",str(cross/"include"),"-L",str(lib),"-O2","-static","-Wall","-Wextra","-Werror","-Wl,-z,noexecstack,--no-relax",str(HERE/"observe.c"),str(HERE/"abi.S"),str(out/"core.o"),"-o",str(exe)]
    z=subprocess.run(cmd,env=dict(env,LD_LIBRARY_PATH=str(usr/"lib/x86_64-linux-gnu")),capture_output=True,check=True,timeout=30);need(not z.stdout and not z.stderr,"observer compilation diagnostics")
    z=subprocess.run([sys.executable,"-B",str(HERE/"verify_link.py"),str(out/"core.o"),str(exe),str(out/"link.json"),m["object_sha256"],"raw_start"],capture_output=True,check=True,timeout=15)
    link=json.loads((out/"link.json").read_bytes());need(link["linked_executable_sha256"]==psha(exe) and link["all_exact_function_spans"]==15,"nine stock local bodies and six exported stubs")
    # Independent pinned original raw decoder, with exact #1745 corpus
    # and record geometry cases carried as input rather than native state.
    MISSING=(1<<64)-1;ordinary=0
    def row(name,src,large=False):
        try:pos=_coordinates(src) if len(src)<=1048576 else None
        except ValueError:pos=None
        ok=pos is not None
        qs=[(i,pos[i]) for i in sorted({0,len(src)//2,len(src)})] if ok and large else [(i,v) for i,v in enumerate(pos)] if ok else []
        return [name,src,ok,qs,[]]
    def record(start,end,line):
        return struct.pack("<16Q",1,1,MISSING,MISSING,MISSING,0,start,end,0,0,line,0,MISSING,MISSING,MISSING,MISSING)
    def pair(r,start,end,declared):
        name,src,ok,qs,ranges=r;positions=dict(qs);need(ok,"record source accepted")
        try:
            result=decode_positions(src,record(start,end,declared));need(len(result)==1,"one original record");accepted=True
        except ValueError:accepted=False
        line=positions.get(start,0)>>32
        try:g=decode_positions(src,record(start,end,line))[0]
        except ValueError:g=None
        fields=tuple(g[k] for k in ("line","column","end_line","end_column")) if g else (0,0,0,0)
        ranges.append((start,end,declared,int(accepted),*fields));return fields
    corpus={"empty":b"","LF_CR":b"A\r\nB\rC\n","all_C0":bytes(range(32)),"DEL":b"\x7f","BOM":b"\xef\xbb\xbf",
            "UTF8_widths":"αé水😀𐀀\u2028β".encode(),"UTF8_edges":"\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff".encode(),
            "BOM_C0_mix":"\ufeff\x00α\r\n😀\ufeff".encode()}
    normal=[]
    for n,s in corpus.items():
        r=row(n,s);normal.append(r);pos=dict(r[3]);need(r[2],"raw permissive valid")
        for start in range(len(s)+1):
            for end in range(len(s)+1):
                line=pos.get(start,0)>>32;pair(r,start,end,line);pair(r,start,end,line+1)
        for bad in (len(s)+1,1<<32,1<<63,MISSING):
            pair(r,bad,len(s),1);pair(r,0,bad,1)
    prefixes=(b"",b"\xc2",b"\xe1",b"\xf1",b"\xe0",b"\xed",b"\xf0",b"\xf4",b"\xef",b"\xef\xbb",b"\r")
    matrix=[row(f"prefix_{pi}_{byte}_{suffix}",prefix+bytes([byte])+b"\x80"*suffix) for pi,prefix in enumerate(prefixes) for byte in range(256) for suffix in range(4)]
    rng=random.Random(20261224)
    for i in range(64):
        sample=''.join(rng.choice("x\x00\r\n\ufeffé水😀\u2028") for _ in range(1+i%31));s=sample.encode();r=row("seed_"+str(i),s);normal.append(r);pos=dict(r[3])
        for j in range(16):
            start=rng.randrange(len(s)+1);end=rng.randrange(len(s)+1);pair(r,start,end,pos.get(start,0)>>32)
        j=rng.randrange(len(s));normal.append(row("bit_mutant_"+str(i),s[:j]+bytes([s[j]^(1<<rng.randrange(8))])+s[j+1:]))
    for label,source in ref.program_corpus().items():
        r=row(label,source);normal.append(r);need(r[2],"ordinary raw projection")
        _,mapping=assemble_program_with_map(source)
        for n in mapping["nodes"]:
            fields=pair(r,n["byte_start"],n["byte_end"],n["line"])
            need(fields==tuple(n[k] for k in ("line","column","end_line","end_column")),"actual ordinary map span differs");ordinary+=1
    need(len(normal)==194 and ordinary==1508,"exact #1745 ordinary row scope")
    ranges=[x for r in normal for x in r[4]]
    need((len(ranges),sum(x[3] for x in ranges),sum(x[4]!=0 for x in ranges))==(7220,2394,3106),"exact independent #1745 range count")
    need((len(matrix),sum(x[2] for x in matrix))==(11264,802),"exact matrix")
    bounded=[row(n,s,large=True) for n,s in (("beyond_assembly_line_bytes",b"x"*16385),("beyond_assembly_line_count",b"\n"*16384))]
    big=[row(n,s,large=True) for n,s in (("exact_source_column",b"x"*1048576),("exact_source_lines",b"\n"*1048576),("one_past_source_cap",b"x"*1048577))]
    for r in bounded+big:
        if r[2]:
            p=dict(r[3]);first,last=p[0],p[len(r[1])]
            r[4].append((0,len(r[1]),first>>32,1,first>>32,first&0xffffffff,last>>32,last&0xffffffff))
    controls=[]
    def ctl(f,*args):
        controls.append((f,*args,*([0]*(6-len(args))),0))
    for state in (0,1<<63,MISSING):
        ctl(1,state,65,0);ctl(2,state);ctl(3,state,0)
    for b in (256,1<<32,1<<63,MISSING):ctl(1,1,b,0)
    for off in (1048576,1<<32,1<<63,MISSING):ctl(1,1,65,off)
    fp=(1<<32)+1
    for selector in (0,5,1<<32,1<<63,MISSING):ctl(4,0,0,0,fp,fp,selector)
    for size in (1048577,1<<32,1<<63,MISSING):ctl(4,size,0,0,fp,fp,1)
    for bad in (0,1,1<<32,1<<63,MISSING):ctl(4,0,0,0,bad,fp,1)
    for declared in (0,2,1<<32,1<<63,MISSING):ctl(5,0,0,0,fp,fp,declared)
    reports=[]
    def run(name,rows,ctl=()):
        fixture=out/(name+".fixture")
        with fixture.open("wb") as f:
            f.write(b"HIARAW01"+struct.pack("<QQ",len(rows),len(ctl)))
            for _,src,ok,qs,ranges in rows:
                f.write(struct.pack("<QQQQ",len(src),ok,len(qs),len(ranges)));f.write(src)
                for q in qs:f.write(struct.pack("<QQ",*q))
                for r in ranges:f.write(struct.pack("<8Q",*r))
            for c in ctl:f.write(struct.pack("<8Q",*c))
        pinned=psha(fixture);command=[str(qemu),"-cpu","max",str(exe),str(fixture),str(link["linked_text_file_offset"]),str(link["text_bytes"]),str(link["tree_symbol_offset"]),str(len(rows))]
        start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        try:
            handshake=ready(proc,start+5);released=handshake==b"READY exact guest caps\n";host=check_host(proc.pid) if released else None
            stdout,stderr=proc.communicate(b"Y" if released else b"",timeout=max(.1,20-(time.monotonic()-start)))
        finally:
            if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        (out/(name+".stdout")).write_bytes(handshake+stdout);(out/(name+".stderr")).write_bytes(stderr)
        need(proc.returncode==0 and released and host and not stderr,(name,proc.returncode,stdout,stderr))
        a=sum(r[2] for r in rows);nq=sum(len(r[3]) for r in rows);rr=[x for r in rows for x in r[4]];ra=sum(x[3] for x in rr);ga=sum(x[4]!=0 for x in rr)
        import re
        match=re.fullmatch(rb"PASS streams=(\d+) accepted=(\d+) queries=(\d+) ranges=(\d+) range_accepted=(\d+) geometry_accepted=(\d+) native_calls=(\d+) controls=(\d+) full_loaded_text_equal=1 ABI=1\n",stdout)
        need(match and tuple(map(int,match.groups()))[:6]==(len(rows),a,nq,len(rr),ra,ga) and int(match.group(8))==len(ctl),"actual expected stream/query counts differ")
        need(psha(fixture)==pinned and psha(exe)==link["linked_executable_sha256"] and psha(out/"core.o")==m["object_sha256"],"file changed during observed guest")
        reports.append({"subject":name,"fixture_sha256":pinned,"streams":len(rows),"accepted":a,"refused":len(rows)-a,"coordinate_queries":nq,"range_probes":len(rr),"range_accepted":ra,"geometry_accepted":ga,"actual_native_calls":int(match.group(7)),"full_word_controls":len(ctl),"actual_host_caps":host,"actual_stdout":(handshake+stdout).decode(),"actual_exit":proc.returncode,"wall_seconds":time.monotonic()-start});print(name,len(rows),"PASS",flush=True)
    run("normal",normal,controls);run("representative_matrix",matrix);run("line_bounds",bounded)
    for name,*_ in big:run(name,[x for x in big if x[0]==name])
    need(all(psha(x)==h for x,h in pins.items()) and psha(rawspan/"raw_span.hepta")==SOURCE,"post tool/source identity")
    result={"schema":"hepta.audit.actual-emulated-aarch64-raw-span.v1","source_parent":HEAD,"source_tree":TREE,"raw_span_source_sha256":SOURCE,"core_sha256":CORE,"stock_object":m,"repeat_identical":True,"link":link,"tool_pins":{str(x.relative_to(tool)):h for x,h in pins.items()},"actual_guest_caps_before_calls":True,"actual_full_loaded_RX_before_after":True,"actual_full_word_abi_guards":True,"actual_ordinary_source_map_spans":ordinary,"runs":reports,"total_native_calls":sum(x["actual_native_calls"] for x in reports),"emulated_only":True,"physical_execution":False,"native_A64_object_producer_is_host_Python":True,"production":False,"default_changed":False}
    save(out/"summary.json",result);print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
