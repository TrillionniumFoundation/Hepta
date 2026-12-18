"""Build both complete frontend images and bounded helper probes from four seeds.

This is an explicit development component build. The parent image must exactly
reproduce the frontend observed in the failed c5cf full-cold run. It transfers
no cold qualification. All actual producer inputs, complete outputs, sealed ELF
bytes, physical source captures and terminal child receipts are preserved.
"""
from __future__ import annotations
import argparse,copy,fcntl,hashlib,json,os,resource,signal,stat,struct,subprocess,sys,time,traceback
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import hia_front_bulk_strings as profile
from tools.hia_front_inline_reads import PARENTS,selected_role
from tools.hia_native_seed_test_support import NativeSeeds,PINS
from tools.generate_hia_worker_config_json import document
from tools.observe_hia_current_front_inline_work import Captures,pin

ROOT=Path(__file__).resolve().parents[1]
PARENT_IMAGE={"bytes":1175318,"sha256":"6f84f559510aeb55096dc2ffb72f36dbfb4ffa68801dff2e399e188aff2f528f"}
WORK,CLEANUP,CALL=240,3,20

def write_new(path,raw,executable=False):
    with path.open("xb") as f:f.write(raw)
    path.chmod(0o500 if executable else 0o400)
    assert path.read_bytes()==raw
    return path

def save(path,value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")

def child_limits():
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
    resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

class ActualSeeds(NativeSeeds):
    def __init__(self,source,bootstrap,output,captures):
        self.captures=captures
        for name,digest in PINS.items():
            raw=captures.read(Path(bootstrap)/name)
            assert hashlib.sha256(raw).hexdigest()==digest
        super().__init__(source,bootstrap,output)
        self.save()
    def invoke(self,tool,raw,*args):
        tool=Path(tool)
        image=self.captures.read(tool)
        index=len(self.calls);prefix=self.output/("call-%04d"%index)
        write_new(prefix.with_suffix(".input"),raw)
        row={"call":index,"tool":str(tool),"tool_image":pin(image),"args":list(args),
             "input":pin(raw),"prefix":prefix.name,"call_work_seconds":CALL,"cleanup_seconds":CLEANUP,
             "child_cpu_seconds":10,"child_address_space_bytes":256<<20,"child_stack_bytes":8<<20}
        self.calls.append(row);self.save()
        fd=None;process=None;stdout=stderr=b"";began=time.monotonic_ns()
        try:
            fd=os.memfd_create("hia-front-sealed-seed",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
            view=memoryview(image);at=0
            while at<len(view):
                n=os.write(fd,view[at:]);assert n>0;at+=n
            # Match the existing Linux native-image loader on Python builds
            # that omit these header constants; all seals are still enforced
            # and independently read back by the actual kernel.
            seals=(getattr(fcntl,"F_SEAL_WRITE",8)|getattr(fcntl,"F_SEAL_GROW",4)
                   |getattr(fcntl,"F_SEAL_SHRINK",2)|getattr(fcntl,"F_SEAL_SEAL",1))
            add_seals=getattr(fcntl,"F_ADD_SEALS",1033)
            get_seals=getattr(fcntl,"F_GET_SEALS",1034)
            fcntl.fcntl(fd,add_seals,seals)
            assert fcntl.fcntl(fd,get_seals)==seals
            os.lseek(fd,0,os.SEEK_SET);assert os.read(fd,len(image)+1)==image
            os.lseek(fd,0,os.SEEK_SET)
            before=resource.getrusage(resource.RUSAGE_CHILDREN)
            process=subprocess.Popen([str(tool),*args],executable="/proc/self/fd/"+str(fd),
                pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                env={"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"},
                start_new_session=True,preexec_fn=child_limits)
            row["pid"]=process.pid;row["sealed_image"]=True
            try:
                stdout,stderr=process.communicate(raw,timeout=CALL)
            except BaseException:
                cleanup=time.monotonic_ns()
                if process.poll() is None:os.killpg(process.pid,signal.SIGKILL)
                stdout,stderr=process.communicate(timeout=CLEANUP)
                row["exception_cleanup_ns"]=time.monotonic_ns()-cleanup
                raise
            after=resource.getrusage(resource.RUSAGE_CHILDREN)
            row.update(returncode=process.returncode,user_cpu_seconds=after.ru_utime-before.ru_utime,
                       system_cpu_seconds=after.ru_stime-before.ru_stime)
            assert process.returncode==0 and stdout and not stderr,row
            assert self.captures.read(tool)==image
            os.lseek(fd,0,os.SEEK_SET);assert os.read(fd,len(image)+1)==image
            assert fcntl.fcntl(fd,get_seals)==seals
            return stdout
        finally:
            if process is not None:
                row["returncode"]=process.returncode;row["child_reaped"]=process.returncode is not None
            if fd is not None:os.close(fd)
            write_new(prefix.with_suffix(".stdout"),stdout)
            write_new(prefix.with_suffix(".stderr"),stderr)
            row.update(stdout=pin(stdout),stderr=pin(stderr),elapsed_ns=time.monotonic_ns()-began)
            self.save()

def harness(value,role):
    assert role in ("byte","string")
    if role=="byte":
        body="""def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    value = word_load(s,0)
    selected(o,w,value)
    return 0
def selected(o:mutbuf,w:mutbuf,value:u64) -> u64:
    return 0
"""
        target="f1"
    else:
        body="""def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    start = word_load(s,0)
    size = word_load(s,8)
    selected(o,w,start,size)
    return 0
def selected(o:mutbuf,w:mutbuf,start:u64,size:u64) -> u64:
    return 0
"""
        target="f3"
    probe=json.loads(assemble_program(render_assembly(document(body,"private_front_probe"))).canonical_bytes)
    fn=probe["functions"][0];found=0
    for b in fn["blocks"]:
        for op in b["ops"]:
            if op["op"]=="call":
                assert op["attrs"]=={"function":"f1"};op["attrs"]={"function":target};found+=1
    assert found==1
    result=copy.deepcopy(value)
    assert fn["params"]==result["functions"][0]["params"] and fn["returns"]==result["functions"][0]["returns"]
    result["functions"][0]=fn
    raw=render_assembly(result).encode()
    assert json.loads(assemble_program(raw).canonical_bytes)==result
    return raw

def build(bootstrap,output):
    output=Path(output).absolute();output.mkdir(mode=0o700,exist_ok=False)
    products=output/"products";products.mkdir(mode=0o700)
    captures=Captures();seeds=None;start=time.monotonic_ns()
    report={"schema":"hepta.hia.front-bulk-strings.native-build.v1","passed":False,
        "whole_cold_qualified":False,"performance_claimed":False,"native_calls":0,
        "work_seconds":WORK,"cleanup_seconds":CLEANUP,"products":{}}
    primary=None
    def deadline(signum,frame):raise TimeoutError("original bounded component work/termination")
    old_alarm=signal.signal(signal.SIGALRM,deadline);old_term=signal.signal(signal.SIGTERM,deadline)
    signal.setitimer(signal.ITIMER_REAL,WORK)
    try:
        paths={profile.ADAPTER,profile.PARENT,"tools/hia_front_bulk_strings.py",
            "tools/build_hia_front_bulk_strings_native.py","tools/test_hia_front_bulk_strings.py",
            "tools/hia_front_inline_reads.py","tools/hia_seed_front_hot.py","tools/hia_native_seed_test_support.py",
            "tools/generate_hia_seed_front_bulk.py","tools/generate_hia_worker_config_json.py",
            "tools/generate_hia_json_canonical.py","tools/generate_hia_json_decode.py",
            "tools/generate_hia_json_preflight.py","tools/generate_hia_selfhost.py",
            "tools/observe_hia_current_front_inline_work.py","tools/qualify_hia_front_inline_reads_native.py",
            "examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta",
            "examples/hia_bootstrap/seed_backend_filter_packer.hepta",
            "examples/hia_bootstrap/seed_backend_assembly_packer.hepta"}
        paths.update("examples/hia_bootstrap/"+selected_role(role)+".hepta" for role in PARENTS)
        # Capture every loaded repository module and schema source in the
        # author/compiler boundary, in addition to the explicit native inputs.
        for mod in tuple(sys.modules.values()):
            filename=getattr(mod,"__file__",None)
            if filename:
                path=Path(filename).absolute()
                if path.is_relative_to(ROOT) and path.suffix==".py":
                    paths.add(str(path.relative_to(ROOT)))
        captured={name:captures.read(ROOT/name) for name in sorted(paths)}
        parent=profile.parent_document(ROOT);current=profile.compose(ROOT)
        assert profile.restore(current,ROOT)==parent
        parent_source=captured[profile.PARENT]
        current_source=render_assembly(current).encode()
        assert pin(parent_source)=={"bytes":profile.PARENT_PIN[0],"sha256":profile.PARENT_PIN[1]}
        plan={"schema":"hepta.hia.front-bulk-strings.native-build-plan.v1","parent_head":"c5cf3cb5d372c5f28c0d1b64e6681a5d923d33a1",
              "complete_source_files":{p:pin(v) for p,v in captured.items()},"four_fixed_seed_roots":PINS,
              "parent_source":pin(parent_source),"current_source":pin(current_source),"expected_parent_image":PARENT_IMAGE,
              "work_seconds":WORK,"cleanup_seconds":CLEANUP,"call_seconds":CALL,
              "whole_cold_qualified":False,"entry_scope":"pinned complete assembly adapter with disjoint canonical-output/arena"}
        save(output/"FROZEN-PLAN.json",plan);report["plan"]=pin((output/"FROZEN-PLAN.json").read_bytes())
        seeds=ActualSeeds(ROOT,Path(bootstrap).resolve(),output/"construction",captures)
        seeds.backend("cold-bulk-word")
        def product(name,raw,execute=False):
            path=write_new(products/name,raw,execute);report["products"][name]=pin(raw)
            return path
        packed=seeds.compile(captured["examples/hia_bootstrap/seed_backend_assembly_packer.hepta"])
        product("assembly-packer.flat",packed)
        packer=product("assembly-packer.elf",seeds.invoke(seeds.output/"hia-seed-filter-pack",
            b"HIAFLT01"+struct.pack("<Q",len(packed))+packed),True)
        parts=[]
        for index,role in enumerate(PARENTS):
            source=captured["examples/hia_bootstrap/"+selected_role(role)+".hepta"]
            flat=seeds.compile(source,"cold-bulk-word");product("parent-part-%02d.flat"%index,flat);parts.append(flat)
        def assembly_image(values):
            inner_parts=values[3:9]
            offsets=[48+sum(map(len,inner_parts[:i])) for i in range(6)]
            inner=struct.pack("<6Q",*offsets)+b"".join(inner_parts)
            sections=[*values[:3],inner]
            return seeds.invoke(packer,b"HIASBA01"+struct.pack("<4Q",*map(len,sections))+b"".join(sections))
        baseline=assembly_image(parts);assert pin(baseline)==PARENT_IMAGE,pin(baseline)
        product("parent-assembly.elf",baseline,True)
        product("current-json-canonical.hepta",current_source)
        candidate=seeds.compile(current_source,"cold-bulk-word");product("current-part-02.flat",candidate)
        selected=list(parts);selected[2]=candidate
        product("current-assembly.elf",assembly_image(selected),True)
        for label,document0 in (("parent",parent),("current",current)):
            for role in ("byte","string"):
                raw=harness(document0,role);stem="harness-"+label+"-"+role
                product(stem+".hepta",raw);product(stem+".flat",seeds.compile(raw,"cold-bulk-word"))
        captures.recheck()
        try:os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:report["echild"]=True
        else:raise AssertionError("unreaped native construction child")
        report["native_calls"]=len(seeds.calls)
        assert report["native_calls"]==59,report["native_calls"]
        report.update(passed=True,parent_image_reproduced=True)
        return report
    except BaseException:
        primary=traceback.format_exc();report["error"]=primary
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        try:
            captures.recheck();report["complete_source_and_products_rechecked"]=True
        except BaseException:
            report["recheck_error"]=traceback.format_exc();report["passed"]=False
            if primary is None:raise
        finally:
            signal.signal(signal.SIGALRM,old_alarm);signal.signal(signal.SIGTERM,old_term)
            if seeds is not None:
                seeds.save();report["native_calls"]=len(seeds.calls)
                report["native_entries"]=sum("pid" in row for row in seeds.calls)
            report["elapsed_ns"]=time.monotonic_ns()-start
            save(output/"CONSTRUCTION.json",report);captures.close()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap",type=Path,required=True);parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    affinity=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(affinity)})
    resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30))
    value=build(args.bootstrap,args.output);print(json.dumps(value,sort_keys=True),flush=True)

