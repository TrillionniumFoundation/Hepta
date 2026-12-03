"""Isolated four-site checked-load authoring, counts and alpha-relation proof only."""
import argparse, ast, copy, hashlib, json, os, signal, stat, sys, time
from pathlib import Path
START=time.monotonic()
DEADLINE=START+120
def check():
    if time.monotonic()>=DEADLINE:raise TimeoutError("source component 120-second budget")
def alarm(sig,frame):raise TimeoutError("source component 120-second budget")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,120)
def pin(data):return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def held(path,maximum=8<<20):
    path=Path(path)
    assert path.is_absolute() and ".." not in path.parts
    fds=[];parents=[]
    try:
        fds.append(os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fds[-1])
            parents.append((fds[-1],part,fd,os.fstat(fd)));fds.append(fd)
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fds[-1]);fds.append(fd)
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid() and before.st_size<=maximum
        chunks=[];count=0
        while True:
            check();block=os.read(fd,min(1<<20,maximum+1-count))
            if not block:break
            chunks.append(block);count+=len(block);assert count<=maximum
        assert count==before.st_size and stamp(os.fstat(fd))==stamp(before)
        assert stamp(os.stat(path.name,dir_fd=fds[-2],follow_symlinks=False))==stamp(before)
        for parent,name,child,old in parents:
            for now in (os.fstat(child),os.stat(name,dir_fd=parent,follow_symlinks=False)):
                assert (now.st_dev,now.st_ino,now.st_mode)==(old.st_dev,old.st_ino,old.st_mode)
        return b"".join(chunks),stamp(before)
    finally:
        for fd in reversed(fds):os.close(fd)
def write(root,name,data):
    if not isinstance(data,bytes):data=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    path=root/name
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(),0o600);stream.write(data);stream.flush();os.fsync(stream.fileno())
    assert held(path,len(data))[0]==data
    return pin(data)
def ast_key(node):return ast.dump(node,annotate_fields=True,include_attributes=False)
def counts(doc):
    fs=doc["functions"]
    return {"functions":len(fs),"blocks":sum(len(f["blocks"]) for f in fs),
      "operations":sum(len(b["ops"]) for f in fs for b in f["blocks"]),
      "max_blocks_per_function":max(len(f["blocks"]) for f in fs),
      "max_block_parameters":max(len(b["params"]) for f in fs for b in f["blocks"])}
def variable_uses(fn):
    counts={}
    def use(name):counts[name]=counts.get(name,0)+1
    for block in fn["blocks"]:
        for op in block["ops"]:
            for name in op["args"]:use(name)
        term=block["term"]
        for name in term.get("args",[]):use(name)
        for name in term.get("values",[]):use(name)
        if "cond" in term:use(term["cond"])
        for side in ("then","else"):
            for name in term.get(side,{}).get("args",[]):use(name)
    return counts
def unique_definitions(fn):
    """Entry parameters alias function parameters; every other SSA definition is unique."""
    definitions={}
    def add(values,origin):
        for value in values:
            name=value["name"]
            assert isinstance(name,str) and name not in definitions,("duplicate SSA definition",name,origin)
            definitions[name]={"type":value["type"],"origin":origin}
    add(fn["params"],"function parameters")
    entries=[b for b in fn["blocks"] if b["id"]==fn["entry"]]
    assert len(entries)==1 and entries[0]["params"]==fn["params"]
    assert len({b["id"] for b in fn["blocks"]})==len(fn["blocks"])
    for block in fn["blocks"]:
        if block["id"]!=fn["entry"]:add(block["params"],"block "+block["id"])
        for index,op in enumerate(block["ops"]):add(op["out"],"op "+block["id"]+":"+str(index))
    return definitions

def alpha_inverse(old,new,get_name):
    """Reverse only independently checked cast/load pairs; compare every remaining field."""
    unique_definitions(old);unique_definitions(new)
    assert old.keys()==new.keys()
    assert {k:v for k,v in old.items() if k not in ("params","blocks")}=={k:v for k,v in new.items() if k not in ("params","blocks")}
    assert len(old["blocks"])==len(new["blocks"])
    rename={};reverse={};witness=[]
    def bind(new_values,old_values):
        assert len(new_values)==len(old_values)
        for nv,ov in zip(new_values,old_values):
            assert nv.keys()==ov.keys() and {k:v for k,v in nv.items() if k!="name"}=={k:v for k,v in ov.items() if k!="name"}
            assert nv["name"] not in rename and ov["name"] not in reverse
            rename[nv["name"]]=ov["name"];reverse[ov["name"]]=nv["name"]
    bind(new["params"],old["params"])
    old_entry=[b for b in old["blocks"] if b["id"]==old["entry"]]
    new_entry=[b for b in new["blocks"] if b["id"]==new["entry"]]
    assert len(old_entry)==len(new_entry)==1
    # HIA function parameters are exactly the entry block's existing definitions.
    # Only this structural alias may repeat; all other definitions remain unique.
    for ob,nb in zip(old["blocks"],new["blocks"]):
        assert ob.keys()==nb.keys() and ob["id"]==nb["id"]
        if ob["id"]==old["entry"]:
            assert ob["params"]==old["params"] and nb["params"]==new["params"]
            continue
        bind(nb["params"],ob["params"])
    uses=variable_uses(new)
    rebuilt=copy.deepcopy(new)
    def normop(op):
        r=copy.deepcopy(op)
        r["args"]=[rename[x] for x in r["args"]]
        for value in r["out"]:value["name"]=rename[value["name"]]
        return r
    for ob,nb,rb in zip(old["blocks"],new["blocks"],rebuilt["blocks"]):
        index=0;restored=[]
        for op in ob["ops"]:
            assert index<len(nb["ops"])
            candidate=nb["ops"][index]
            if op["op"]=="call" and op["attrs"]=={"function":get_name}:
                assert op.keys()=={"op","args","out","attrs"} and len(op["args"])==2 and len(op["out"])==1 and op["out"][0]["type"]=="u64"
                assert index+1<len(nb["ops"])
                load=nb["ops"][index+1]
                assert candidate.keys()==load.keys()=={"op","args","out","attrs"}
                assert candidate["op"]=="int.cast" and candidate["attrs"]=={"mode":"wrap"}
                assert len(candidate["args"])==len(candidate["out"])==1 and candidate["out"][0]["type"]=="usize"
                assert rename[candidate["args"][0]]==op["args"][1]
                temp=candidate["out"][0]["name"]
                assert temp not in rename and uses.get(temp,0)==1
                assert load["op"]=="buffer.load.u64.le" and load["attrs"]=={} and len(load["args"])==2
                assert rename[load["args"][0]]==op["args"][0] and load["args"][1]==temp
                bind(load["out"],op["out"])
                restored_op={"op":"call","args":[load["args"][0],candidate["args"][0]],"out":load["out"],"attrs":{"function":get_name}}
                assert normop(restored_op)==op
                restored.append(normop(restored_op))
                witness.append({"function":old["name"],"block":ob["id"],"old":op,"new":[candidate,load],"cast_single_use":True})
                index+=2
            else:
                bind(candidate["out"],op["out"])
                assert normop(candidate)==op
                restored.append(normop(candidate));index+=1
        assert index==len(nb["ops"])
        rb["ops"]=restored
    def normparam(value):return {**value,"name":rename[value["name"]]}
    rebuilt["params"]=[normparam(v) for v in rebuilt["params"]]
    for rb in rebuilt["blocks"]:
        rb["params"]=[normparam(v) for v in rb["params"]]
        term=rb["term"]
        for key in ("args","values"):
            if key in term:term[key]=[rename[x] for x in term[key]]
        if "cond" in term:term["cond"]=rename[term["cond"]]
        for side in ("then","else"):
            if side in term:term[side]["args"]=[rename[x] for x in term[side]["args"]]
    assert rebuilt==old
    return witness
def alpha_reader_controls():
    params=[{"name":"v0","type":"mutbuf"},{"name":"v1","type":"u64"}]
    call={"op":"call","args":["v0","v1"],"out":[{"name":"v2","type":"u64"}],"attrs":{"function":"get"}}
    constant={"op":"const","args":[],"out":[{"name":"v3","type":"u64"}],"attrs":{"value":7}}
    old={"name":"f","params":copy.deepcopy(params),"returns":["u64"],"effects":["read","trap"],"entry":"b0","blocks":[{"id":"b0","params":copy.deepcopy(params),"ops":[call,constant],"term":{"op":"ret","values":["v2"]}}]}
    new=copy.deepcopy(old)
    new["blocks"][0]["ops"]=[
      {"op":"int.cast","args":["v1"],"out":[{"name":"v2","type":"usize"}],"attrs":{"mode":"wrap"}},
      {"op":"buffer.load.u64.le","args":["v0","v2"],"out":[{"name":"v3","type":"u64"}],"attrs":{}},
      {"op":"const","args":[],"out":[{"name":"v4","type":"u64"}],"attrs":{"value":7}}]
    new["blocks"][0]["term"]["values"]=["v3"]
    assert len(alpha_inverse(old,new,"get"))==1
    accepted=[{"case":"entry aliases and distinct unused constant","passed":True}]
    def reject(label,changed):
        try:alpha_inverse(old,changed,"get")
        except AssertionError as error:accepted.append({"case":label,"rejected":True,"reason":str(error)})
        else:raise AssertionError("alpha reader accepted "+label)
    changed=copy.deepcopy(new)
    changed["blocks"][0]["ops"][2]["out"][0]["name"]="v2"
    reject("unused constant redefines the private cast temporary",changed)
    changed=copy.deepcopy(new)
    changed["blocks"][0]["params"][0]["type"]="readbuf"
    reject("entry parameter type differs from the function parameter",changed)
    changed=copy.deepcopy(new)
    changed["blocks"].append({"id":"b1","params":[{"name":"v2","type":"usize"}],"ops":[],"term":{"op":"ret","values":["v3"]}})
    reject("another block redefines the private cast temporary",changed)
    changed=copy.deepcopy(new)
    changed["blocks"][0]["ops"][2]["attrs"]["value"]=8
    reject("unrelated constant bytes changed",changed)
    changed=copy.deepcopy(new)
    changed["blocks"][0]["ops"][1]["args"][1]="v1"
    reject("checked load bypasses its exact cast temporary",changed)
    assert len(accepted)==6
    return accepted

def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--closure",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--self-sha256",required=True);args=ap.parse_args()
    source=args.source.absolute();out=args.output.absolute();out.mkdir(mode=0o700)
    self_raw,self_version=held(Path(__file__).absolute(),1<<20)
    assert pin(self_raw)["sha256"]==args.self_sha256
    closure_raw,closure_version=held(args.closure.absolute(),1<<20)
    assert pin(closure_raw)=={"bytes":9458,"sha256":"60b9b7ff8009be1dc56383df2e53654460a1fe599e53010b495e3c60f51267c9"}
    closure=json.loads(closure_raw)
    report={"schema":"hepta.selfhost.four-get-inline-source-component.v5","status":"HOLD",
      "source_commit":"5cd0aac79eb88481930ff777cbcce5a566b5ab9a","budget_seconds":120,
      "source_only":True,"native_constructed":False,"native_qualified":False,"performance_measured":False,
      "whole_cold_qualified":False,"private_call_frame_equivalence":"PENDING_ACTUAL_IMAGE_AND_BOUNDARY_CONTROLS",
      "prior_v1_v2_source_failures":"Preserved; this is a new isolated candidate and invocation."}
    try:
        report["alpha_reader_controls"]=alpha_reader_controls()
        assert held(source/".git/HEAD")[0].strip()==report["source_commit"].encode()
        assert len(closure)==40 and sum(row["bytes"] for row in closure)==555426
        before={}
        for row in closure:
            raw,version=held(source/row["path"])
            assert pin(raw)=={"bytes":row["bytes"],"sha256":row["sha256"]}
            assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"]
            assert ("100755" if version[2]&0o111 else "100644")==row["mode"]
            before[row["path"]]={"pin":pin(raw),"version":version,"git_blob":row["git_blob"]}
        sys.path.insert(0,str(source))
        import subprocess
        def no_child(*args,**kwargs):raise AssertionError("source-only component attempted an external child")
        subprocess.Popen=no_child
        from tools import generate_hia_selfhost as author
        program=author.source_program()
        assert pin(program.encode())=={"bytes":108880,"sha256":"fac5d637f04841f12e6e52752bb715cf74cf72bcbb6c88562b3960a7631400d3"}
        nodes=ast.parse(program)
        funcs={n.name:n for n in nodes.body}
        assert len(funcs)==len(nodes.body)==127
        get=funcs["get"]
        assert [a.arg for a in get.args.args]==["w","at"] and [a.annotation.id for a in get.args.args]==["mutbuf","u64"] and get.returns.id=="u64"
        assert len(get.body)==1 and isinstance(get.body[0],ast.Return)
        assert ast_key(get.body[0].value)==ast_key(ast.parse("word_load(w, at)",mode="eval").body)
        original_ast=ast_key(nodes)
        wanted={"same_identifier":["456","base"],"lookup_identifier":["472","record + 16"]}
        sites=[];changed=[]
        for function,expressions in wanted.items():
            calls=[n for n in ast.walk(funcs[function]) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="get"]
            assert len(calls)==len(expressions)==2
            assert sorted(ast_key(call.args[1]) for call in calls)==sorted(ast_key(ast.parse(expr,mode="eval").body) for expr in expressions)
            for call in calls:
                assert len(call.args)==2 and not call.keywords and isinstance(call.args[0],ast.Name) and call.args[0].id=="w"
                sites.append({"function":function,"call_before":ast_key(call),"line":call.lineno})
                call.func.id="word_load";changed.append(call)
        assert len(changed)==4
        new_program=ast.unparse(nodes)+"\n"
        for call in changed:call.func.id="get"
        assert ast_key(nodes)==original_ast
        graph={name:{n.func.id for n in ast.walk(fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in funcs} for name,fn in funcs.items()}
        # Only ancestors of the four changed call sites matter here. Other get callers,
        # including untouched emit_bytes tail recursion, do not reach these sites.
        ancestors=set(wanted)
        while True:
            expanded=ancestors|{name for name,calls in graph.items() if calls&ancestors}
            if expanded==ancestors:break
            ancestors=expanded
        active=set();depths={}
        def depth(name):
            assert name not in active,("cycle leading to changed sites",name)
            if name in depths:return depths[name]
            active.add(name)
            answer=1+max([depth(child) for child in graph[name] if child in ancestors] or [0])
            active.remove(name);depths[name]=answer;return answer
        for name in sorted(ancestors):depth(name)
        report["source_ast"]={"baseline":pin(program.encode()),"candidate":pin(new_program.encode()),"changed_sites":sites,"complete_inverse_equal":True,"ancestors":sorted(ancestors),"maximum_ancestral_path_functions":max(depths.values()),"unrelated_recursive_paths_untouched":True}
        old,names=author.document()
        get_ir=next(function for function in old["functions"] if function["name"]==names["get"])
        assert len(get_ir["params"])==2 and [v["type"] for v in get_ir["params"]]==["mutbuf","u64"]
        assert len(get_ir["blocks"])==1 and len(get_ir["blocks"][0]["ops"])==2
        get_block=get_ir["blocks"][0];cast,load=get_block["ops"]
        assert cast["op"]=="int.cast" and cast["args"]==[get_ir["params"][1]["name"]] and cast["attrs"]=={"mode":"wrap"}
        assert len(cast["out"])==1 and cast["out"][0]["type"]=="usize"
        assert load["op"]=="buffer.load.u64.le" and load["args"]==[get_ir["params"][0]["name"],cast["out"][0]["name"]] and load["attrs"]=={}
        assert len(load["out"])==1 and load["out"][0]["type"]=="u64"
        assert get_block["term"]=={"op":"ret","values":[load["out"][0]["name"]]}
        report["exact_original_get_HIA_body"]=get_ir
        baseline=author.render_assembly(old).encode()
        assert pin(baseline)=={"bytes":474960,"sha256":"4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"}
        assert held(source/"examples/hia_bootstrap/selfhost.hepta")[0]==baseline
        original=author.source_program
        try:
            author.source_program=lambda:new_program
            new,new_names=author.document()
        finally:author.source_program=original
        assert names==new_names and old.keys()==new.keys()
        assert {k:v for k,v in old.items() if k!="functions"}=={k:v for k,v in new.items() if k!="functions"}
        old_counts,new_counts=counts(old),counts(new)
        report["counts"]={"baseline":old_counts,"candidate":new_counts}
        assert old_counts["operations"]==8188 and new_counts["operations"]==8192
        assert old_counts["functions"]==new_counts["functions"]==127
        assert old_counts["blocks"]==new_counts["blocks"]==1502
        assert new_counts["max_blocks_per_function"]<=256 and new_counts["max_block_parameters"]<=16
        assert new_counts["operations"]<=8192 and new_counts["blocks"]<=1536 and new_counts["functions"]<=128
        witnesses=[]
        for old_fn,new_fn in zip(old["functions"],new["functions"]):
            if old_fn["name"] in {names[name] for name in wanted}:
                witnesses+=alpha_inverse(old_fn,new_fn,names["get"])
            else:assert old_fn==new_fn
        assert len(witnesses)==4
        candidate=author.render_assembly(new).encode()
        report["outputs"]={"baseline":write(out,"baseline.hepta",baseline),"candidate":write(out,"candidate.hepta",candidate),
          "original_author_program":write(out,"original-author-program.py",program.encode()),
          "candidate_author_program":write(out,"candidate-author-program.py",new_program.encode()),
          "full_alpha_witness":write(out,"full-alpha-witness.json",witnesses)}
        report["unchanged_functions"]=125
        report["complete_HIA_alpha_inverse_equal"]=True
        for name,row in before.items():
            raw,version=held(source/name)
            assert pin(raw)==row["pin"] and version==row["version"]
        loaded={}
        for name,module in list(sys.modules.items()):
            location=getattr(module,"__file__",None)
            if not location:continue
            path=Path(location).absolute()
            try:relative=str(path.relative_to(source))
            except ValueError:continue
            assert relative in before,("unadmitted repository import",relative)
            loaded[name]=relative
        report["actual_repository_imports"]=loaded
        report["all_40_input_files_before_after"]=before
        assert held(Path(__file__).absolute(),1<<20)==(self_raw,self_version)
        assert held(args.closure.absolute(),1<<20)==(closure_raw,closure_version)
        assert held(source/".git/HEAD")[0].strip()==report["source_commit"].encode()
        check()
        report["status"]="SOURCE_COUNT_AND_ALPHA_RELATION_PASS_NOT_NATIVE_QUALIFIED"
        report["elapsed_seconds"]=time.monotonic()-START
        report_pin=write(out,"report.json",report)
        check()
        print("GET_INLINE_FOUR_V5_SOURCE_RESULT "+json.dumps({"status":report["status"],"counts":report["counts"],"outputs":report["outputs"],"report":report_pin,"elapsed_seconds":time.monotonic()-START},sort_keys=True),flush=True)
        check()
    except BaseException as error:
        report.update(status="HOLD",error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-START)
        write(out,"failure.json",report)
        raise
if __name__=="__main__":main()
