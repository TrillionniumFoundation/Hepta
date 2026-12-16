"""Finite stdlib custody checks on extracted capture, not an observer/product run."""
from pathlib import Path
import ast,gzip,hashlib,json,os,stat,tempfile,time
R=Path(__file__).resolve().parent
raw=(R/"draft/observe_native_prepare.py").read_bytes()
tree=ast.parse(raw)
names={"pin","blob","canonical","stamp","ordinary","capture"}
defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert {n.name for n in defs}==names
started=time.monotonic_ns();results=[]
def gid(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
with tempfile.TemporaryDirectory(prefix="pipeline-physical-data-") as temp:
    for number,case in enumerate(("unchanged","allowed-rewrite","outside-rewrite",
        "allowed-content-change","outside-replacement","missing-input","wrong-initial-pin")):
        base=Path(temp)/str(number);source=base/"source";out=base/"out"
        source.mkdir(parents=True);out.mkdir()
        originals={"a.txt":b"alpha\n","b.txt":b"beta\n","c.txt":b"gamma\n"}
        for name,data in originals.items():
            (source/name).write_bytes(data);(source/name).chmod(0o644)
        inventory=b"".join(b"100644 blob "+gid(data).encode()+b"\t"+name.encode()+b"\0"
            for name,data in originals.items())
        def git(*args,**kwargs):
            if args[0]=="ls-tree":return inventory
            assert args==("ls-files","--others","-z")
            return b""
        ns=dict(Path=Path,hashlib=hashlib,json=json,gzip=gzip,stat=stat,SOURCE=source,OUT=out,
            TREE="0"*40,SOURCE_COUNT=3,SOURCE_BYTES=sum(map(len,originals.values())),
            source_physical_before={},allowed={"a.txt"},git=git)
        exec(compile(ast.Module(body=defs,type_ignores=[]),str(R/"draft/observe_native_prepare.py"),"exec"),ns)
        if case=="wrong-initial-pin":
            (source/"b.txt").write_bytes(b"wrong\n")
            try:ns["capture"]("SOURCE_BEFORE",True)
            except AssertionError:pass
            else:raise AssertionError("wrong initial source accepted")
            rows=json.loads(gzip.decompress((out/"SOURCE_BEFORE.json.gz").read_bytes()))
            assert len(rows)==3 and "error" in next(r for r in rows if r["path"]=="b.txt")
            assert (out/"SOURCE_BEFORE_PHYSICAL.json.gz").is_file()
            results.append(dict(case=case,passed=True,expected_initial_rejection=True))
            continue
        before,br=ns["capture"]("SOURCE_BEFORE",True);assert not br["errors"]
        if case in ("allowed-rewrite","outside-rewrite"):
            path=source/("a.txt" if case=="allowed-rewrite" else "b.txt");s=path.stat()
            os.utime(path,ns=(s.st_atime_ns,s.st_mtime_ns+1000000000))
        elif case=="allowed-content-change":(source/"a.txt").write_bytes(b"new output\n")
        elif case=="outside-replacement":
            p=source/"replacement";p.write_bytes(originals["b.txt"]);p.chmod(0o644);p.replace(source/"b.txt")
        elif case=="missing-input":(source/"b.txt").unlink()
        after,ar=ns["capture"]("SOURCE_AFTER",False)
        reject=case in ("outside-rewrite","outside-replacement","missing-input")
        assert bool(ar["errors"])==reject,(case,ar)
        assert len(after)==3
        bp=json.loads(gzip.decompress((out/"SOURCE_BEFORE_PHYSICAL.json.gz").read_bytes()))
        ap=json.loads(gzip.decompress((out/"SOURCE_AFTER_PHYSICAL.json.gz").read_bytes()))
        assert bp["c.txt"]==ap["c.txt"]
        if case=="unchanged":assert bp==ap and before==after
        if case in ("allowed-rewrite","outside-rewrite"):assert before==after
        if case=="allowed-content-change":
            assert next(r for r in after if r["path"]=="a.txt")["sha256"]==hashlib.sha256(b"new output\n").hexdigest()
        if case=="missing-input":
            assert "b.txt" not in ap
            assert "error" in next(r for r in after if r["path"]=="b.txt")
            assert any(r["path"] is None for r in ar["errors"])
        results.append(dict(case=case,passed=True,expected_postflight_rejection=reject,
            errors=ar["errors"],physical_changes=ar["physical_source"]["changes"]))
result=dict(schema="hepta.audit.pipeline1918-physical-data-controls.v1",status="PASS",
    observer_git=gid(raw),observer_bytes=len(raw),controls=results,tests=len(results),skips=0,
    elapsed_ns=time.monotonic_ns()-started,extracted_functions=sorted(names),
    git_inventory="three owned ordinary files; fake Git listing only",
    original_owner_executed=False,observer_module_body_executed=False,
    project_imports=False,normal11_executed=False,native_executed=False,qualification_transferred=False)
(R/"PHYSICAL_DATA_CONTROLS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:result[k] for k in ("status","tests","skips","elapsed_ns")},sort_keys=True))
