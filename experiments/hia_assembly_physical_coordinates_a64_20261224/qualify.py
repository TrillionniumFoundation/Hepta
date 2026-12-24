"""Exact #1721 physical coordinate source: independent stock A64 emulated parity."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,json,os,struct,sys,subprocess,select,resource,time,random,shutil
HERE=Path(__file__).resolve().parent
SOURCE="ccf68b253e9d5343de45f64afaac752b32aeb17e4ec82e0a35516bd190271c9f"
CORE="e45b831f24f3c36cac4a94fd2fb161f16ce4945f4c976190092a7b7365ba3220"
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
    p.add_argument("--coordinate-source",required=True,type=Path)
    p.add_argument("--tool-root",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();root=a.source_root.resolve();coord=a.coordinate_source.resolve();tool=a.tool_root.resolve();out=a.output.resolve()
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],timeout=20).decode().strip()
    need(git("rev-parse","HEAD")==HEAD and git("rev-parse","HEAD^{tree}")==TREE,"exact base required")
    need(psha(coord/"coordinates.hepta")==SOURCE,"exact coordinate source required")
    need(psha(coord/"author.py")=="ed06de36354e7829c38939e29ed202db6c7332a76262a51b2e30c738670d7493" and psha(coord/"qualify.py")=="f319ced0669b505cc3af18e023ae9a86b8b51166e54bd433008611e784fb6b13","exact corpus source required")
    need(psha(root/"tools/qualify_hia_aarch64_main.py")=="4407393a660792d15e6a9d2537b0493add3528d06e57af419d325cfc97b279d9","exact stock object entry required")
    need(not out.exists() and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),"fresh output/capacity")
    for file,h in (("hepta/hia_agent_assembly.py","a999df4459c54b26f1d38a94bb4ff69c8754b3f196f1bd112cd4a462bddfea8a"),("tools/hia_source_locations.py","58847a084ef70b034833561c87cfe1c31c32624b31fd42dee22d262d7835c126")):
        need(psha(root/file)==h,"reference changed")
    # The pinned author's corpus is optional input data, not the expected result.
    sys.path[:0]=[str(root),str(coord)]
    from hepta.hia_agent_assembly import assemble_program,_source,HIAAssemblyRejected,assemble_program_with_map
    from tools.hia_source_locations import _lines
    from tools.qualify_hia_aarch64_main import EMIT_CHILD
    from author import EXPORTS
    import importlib.util
    spec=importlib.util.spec_from_file_location("coordinate_x64_reference",coord/"qualify.py")
    ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    checked=assemble_program((coord/"coordinates.hepta").read_bytes())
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
    z=subprocess.run([sys.executable,"-B",str(HERE/"verify_link.py"),str(out/"core.o"),str(exe),str(out/"link.json"),m["object_sha256"],"coordinate_start"],capture_output=True,check=True,timeout=15)
    link=json.loads((out/"link.json").read_bytes());need(link["linked_executable_sha256"]==psha(exe) and link["all_exact_function_spans"]==10,"six stock local bodies and four exported stubs")
    # Independent reference: strict original physical preflight and Python
    # decoded scalar widths. Original map/diagnostic comparisons for admitted programs.
    boundaries=0
    def row(name,src,large=False,program=False):
        nonlocal boundaries
        try:_source(src);ok=True
        except HIAAssemblyRejected:ok=False
        qs=[]
        if ok:
            if large:
                for off in (0,len(src)//2,len(src)):
                    prefix=src[:off].decode("utf8");last=prefix.rsplit("\n",1)[-1];qs.append((off,prefix.count("\n")+1,len(last.encode("utf8"))+1,len(last)+1))
            else:
                pos={0:(1,1,1)};off=0;line=bcol=scol=1
                for c in src.decode("utf8"):
                    width=len(c.encode("utf8"));off+=width
                    if c=="\n":line+=1;bcol=scol=1
                    else:bcol+=width;scol+=1
                    pos[off]=(line,bcol,scol)
                qs=[(i,*pos.get(i,(0,0,0))) for i in range(len(src)+1)]
                if program:
                    _,mapping=assemble_program_with_map(src);lines=list(_lines(src))
                    for node in mapping["nodes"]:
                        for key in ("byte_start","byte_end"):
                            off=node[key];l,b,s=pos[off];end=key=="byte_end"
                            need(l==node["end_line" if end else "line"] and s==node["end_column" if end else "column"],"ordinary map differs")
                            span=lines[l-1].span(s-1,s-1);need(span["column"]==b and span["start_byte"]==off,"diagnostic span differs");boundaries+=1
        return (name,src,ok,qs)
    normal=[row(n,s,program=True) for n,s in ref.program_corpus().items()]
    prefixes=(b"",b"\xc2",b"\xe1",b"\xf1",b"\xe0",b"\xed",b"\xf0",b"\xf4",b"\xef",b"\xef\xbb",b"\r")
    matrix=[row(f"transition_{pi}_{byte}_{suffix}",prefix+bytes([byte])+b"\x80"*suffix) for pi,prefix in enumerate(prefixes) for byte in range(256) for suffix in range(4)]
    corpus={"empty":b"","DEL":b"\x7f","line_boundaries":b"a\t\r\nb\n\n","unicode_lengths":"é水😀𐀀\r\nα\u2028β".encode(),"unicode_edges":"\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff".encode(),"BOM":b"x\xef\xbb\xbf","bare_CR":b"x\r","CRCRLF":b"x\r\r\n","CR_space":b"x\r \n","surrogate":b"\xed\xa0\x80","beyond_scalar":b"\xf4\x90\x80\x80","overlong2":b"\xc0\x80","overlong3":b"\xe0\x80\x80","overlong4":b"\xf0\x80\x80\x80","isolated":b"\x80","truncated":b"\xf0\x90\x80"}
    corpus.update({"C0_"+str(i):bytes([i]) for i in range(32) if i not in (9,10,13)})
    normal += [row(n,s) for n,s in corpus.items()]
    rng=random.Random(20261224)
    for i in range(96):
        src=''.join(rng.choice("a\tαé水😀𐀀\u2028\u0080") for _ in range(1+i%31)).encode();normal.append(row("seed_"+str(i),src))
        j=rng.randrange(len(src));normal.append(row("mutant_"+str(i),src[:j]+bytes([src[j]^(1<<rng.randrange(8))])+src[j+1:]))
    bounded=[row(n,s,large=True) for n,s in (("exact_line",b"x"*16384),("over_line",b"x"*16385),("CR_exact_line",b"x"*16383+b"\r\n"),("CR_over_line",b"x"*16384+b"\r\n"),("exact_lines",b"\n"*16383),("over_lines",b"\n"*16384))]
    unit=b"x"*1023+b"\n";big=[row("exact_source",unit*1024,large=True),row("over_source",unit*1024+b"x",large=True)]
    controls=[]
    for st in (0,1<<63,(1<<64)-1):controls.extend([(1,st,65,0,0),(2,st,1,0,0),(3,st,0,0,0)])
    controls.extend((2,1,s,0,0) for s in (0,4,1<<32,1<<63,(1<<64)-1))
    controls.extend((1,1,b,0,0) for b in (256,1<<32,1<<63,(1<<64)-1))
    controls.extend((1,1,65,i,0) for i in (1048576,1<<32,1<<63,(1<<64)-1))
    reports=[]
    def run(name,rows,ctl=()):
        fixture=out/(name+".fixture")
        with fixture.open("wb") as f:
            f.write(b"HIACOOR1"+struct.pack("<QQ",len(rows),len(ctl)))
            for _,src,ok,qs in rows:
                f.write(struct.pack("<QQQ",len(src),ok,len(qs)));f.write(src)
                for q in qs:f.write(struct.pack("<QQQQ",*q))
            for c in ctl:f.write(struct.pack("<QQQQQ",*c))
        pinned=psha(fixture);command=[str(qemu),"-cpu","max",str(exe),str(fixture),str(link["linked_text_file_offset"]),str(link["text_bytes"]),str(link["tree_symbol_offset"]),str(len(rows))]
        start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        try:
            handshake=ready(proc,start+5);released=handshake==b"READY exact guest caps\n";host=check_host(proc.pid) if released else None
            stdout,stderr=proc.communicate(b"Y" if released else b"",timeout=max(.1,20-(time.monotonic()-start)))
        finally:
            if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        (out/(name+".stdout")).write_bytes(handshake+stdout);(out/(name+".stderr")).write_bytes(stderr)
        need(proc.returncode==0 and released and host and not stderr,(name,proc.returncode,stdout,stderr))
        a=sum(r[2] for r in rows);nq=sum(len(r[3]) for r in rows)
        import re
        match=re.fullmatch(rb"PASS streams=(\d+) accepted=(\d+) queries=(\d+) native_calls=(\d+) controls=(\d+) full_loaded_text_equal=1 ABI=1\n",stdout)
        need(match and tuple(map(int,match.groups()))[:3]==(len(rows),a,nq) and int(match.group(5))==len(ctl),"actual expected stream/query counts differ")
        need(psha(fixture)==pinned and psha(exe)==link["linked_executable_sha256"] and psha(out/"core.o")==m["object_sha256"],"file changed during observed guest")
        reports.append({"subject":name,"fixture_sha256":pinned,"streams":len(rows),"accepted":a,"refused":len(rows)-a,"coordinate_queries":nq,"actual_native_calls":int(match.group(4)),"full_word_controls":len(ctl),"actual_host_caps":host,"actual_stdout":(handshake+stdout).decode(),"actual_exit":proc.returncode,"wall_seconds":time.monotonic()-start});print(name,len(rows),"PASS",flush=True)
    run("normal",normal,controls);run("representative_matrix",matrix);run("line_bounds",bounded)
    for name,*_ in big:run(name,[x for x in big if x[0]==name])
    need(all(psha(x)==h for x,h in pins.items()) and psha(coord/"coordinates.hepta")==SOURCE,"post tool/source identity")
    result={"schema":"hepta.audit.actual-emulated-aarch64-coordinate.v1","source_parent":HEAD,"source_tree":TREE,"coordinate_source_sha256":SOURCE,"core_sha256":CORE,"stock_object":m,"repeat_identical":True,"link":link,"tool_pins":{str(x.relative_to(tool)):h for x,h in pins.items()},"actual_guest_caps_before_calls":True,"actual_full_loaded_RX_before_after":True,"actual_full_word_abi_guards":True,"ordinary_source_map_boundary_matches":boundaries,"runs":reports,"total_native_calls":sum(x["actual_native_calls"] for x in reports),"emulated_only":True,"physical_execution":False,"native_A64_object_producer_is_host_Python":True,"production":False,"default_changed":False}
    save(out/"summary.json",result);print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
