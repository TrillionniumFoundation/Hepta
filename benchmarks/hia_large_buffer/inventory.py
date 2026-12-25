"""Reassemble the Git inventory including all six complete large inputs."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"
PREVIOUS = "65e6a3cc639f6daca77757ebdef814f273f515dd9fcb0dd18b4d744c51bae7e8"
LARGE = "examples/hia_bootstrap/selfhost_large.hepta"
HERE = Path(__file__).resolve().parent


def digest(data):
    return sha256(data).hexdigest()


def require(ok,key):
    if not ok:
        raise ValueError(key)


def audit(root,flat,elf,syntax,primitive,borrowed,wide,large,evidence):
    os.umask(0o077)

    def git(*args):
        return subprocess.check_output(["git","-C",root,*args])

    def clean():
        require(git("rev-parse","HEAD").decode().strip()==PIN and not git("status","--porcelain"),"checkout")
    clean()
    sys.path.insert(0,str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core_elf import _ELF
    references = {}
    def read(name):
        f = evidence/(name+".json")
        if name=="replay394":
            f=HERE.parent/"hia_replay_v2/evidence/replay394.json"
        raw = f.read_bytes()
        references[f] = digest(raw)
        if name=="replay394":
            require(digest(raw)==PREVIOUS,"previous replay")
        return json.loads(raw)
    prior = read("replay394")
    rows = {r["path"]:r for r in prior["rows"]}
    files = sorted(git("ls-files","*.hepta").decode().splitlines())
    require(len(rows)==394 and len(files)==395 and set(files)==set(rows)|{LARGE},"entire source set")
    main = read("large")
    direct = read("direct")
    stdio = read("entries")
    pin = main["compiler"]
    cold = main["cold"]
    require(pin==prior["compiler"] and main["images"]["G2"]==main["images"]["G3"]==main["images"]["G4"]
            and main["reproduces_executable"] and main["reproduces_flat"]
            and direct["hepta"]==PIN and direct["exe"]==main["executable"]["sha256"]
            and direct["seed"]==pin and direct["cold"]==cold and direct["flat"]==main["images"]["G4"]
            and direct["large"]==references[evidence/"large.json"],"large producer")
    expected = dict(prior["entries"],large=main["executable"]["sha256"])
    prim,adapter,variant = read("primitive"),read("borrowed"),read("wide")
    selectors,lowered,trial = read("selector_bundle"),read("lowering"),read("widecheck")
    for q in (prim,adapter,variant,selectors,lowered,stdio["flat"],stdio["elf"]):
        require(q["cold"]==cold and q.get("compiler",q.get("base_compiler"))==pin,"cold producer set")
    require(selectors["revision"]==lowered["commit"]==PIN
            and lowered["bundle"]==references[evidence/"selector_bundle.json"]
            and lowered["host_object_bridge"] and not lowered["standalone_raw_nominal_entry"]
            and len(lowered["rows"])==len(lowered["selectors"])==5
            and (trial["normal"],trial["trap"])==(455,51),"nominal and execution records")
    require(expected["borrow"]==adapter["executables"]["hia-import-borrowed-elf"]["sha256"]
            and expected["syntax"]==prim["executables"]["hia-assembly-to-json"]["sha256"]
            and expected["import"]==prim["executables"]["hia-import-primitive-elf"]["sha256"]
            and expected["wide"]==variant["executable"]["sha256"]==lowered["importer"]
            and all(stdio[k]["executable"]["sha256"]==expected[k] for k in ("flat","elf")),"entries")
    owners = {r["path"]:r for r in lowered["rows"]}
    checked = {r["path"]:r for r in trial["rows"]}
    producers = {"flat":flat,"elf":elf,"syntax":syntax,"import":primitive,"borrow":borrowed,
                 "wide":wide,"large":large}
    with TemporaryDirectory() as td:
        work = Path(td)
        for name,path in producers.items():
            data = path.read_bytes()
            require(digest(data)==expected[name],"producer "+name)
            captured = work/name
            captured.write_bytes(data)
            captured.chmod(0o500)

        def call(name,data,*args):
            p = subprocess.run([work/name,*args],input=data,cwd=work,capture_output=True,timeout=40,
                               env={"PATH":"","LANG":"C"})
            require(p.returncode==0 and not p.stderr and 0<len(p.stdout)<=1<<20,"direct call "+name)
            return p.stdout

        def one(path):
            source = (root/path).read_bytes()
            sha = digest(source)
            row = dict(path=path,source=sha)
            if path==LARGE:
                output = call("flat",source,"assemble")
                require(sha==main["source"] and digest(output)==main["images"]["G1"],"new source")
                require(digest(call("large",source))==main["images"]["G4"],"new fixed point")
                row["fixed_point"] = main["images"]["G4"]
                route = "new-bootstrap"
            else:
                old = rows[path]
                require(sha==old["source"],"original source "+path)
                route = old["route"]
                if route=="ordinary":
                    output = call(old["initial"],source,old["action"])
                    row.update(profile=old["initial"],action=old["action"])
                elif route=="new-direct":
                    output = call("flat",source,"assemble")
                elif route=="primitive-json":
                    output = call("import",source)
                elif route=="primitive-assembly":
                    wire = call("syntax",source)
                    row["parsed"] = digest(wire)
                    output = call("import",wire)
                elif route=="borrowed":
                    output = call("borrow",source)
                elif route=="wide-raw":
                    output = call("wide",source)
                elif route=="host-partition":
                    route = "large-raw"
                    output = call("large",source)
                    row["previous_partitioned_elf"] = old["artifact"]
                elif route=="host-nominal":
                    ref = owners[path]
                    program = verify_program(source)
                    require(ref["source"]==sha and ref["core"]==program.sha256
                            and ref["elf"]==old["artifact"] and ref["import_exit"]==0,"host bridge")
                    row["core"] = program.sha256
                    output = call("wide",program.canonical_bytes)
                else:
                    raise ValueError(route)
                if route!="large-raw":
                    require((digest(output),len(output))==(old["artifact"],old["bytes"]),"same output "+path)
                if route in ("wide-raw","host-nominal"):
                    require(checked[path]["object"]==digest(output) and checked[path]["source"]==sha
                            and checked[path]["projection"] is None,"native trial")
                if "public" in old:
                    symbols = _ELF(output,1).symbols(".symtab")
                    row["public"] = sorted(s["name"] for s in symbols if s["info"]==18 and s["shndx"])
                    require(row["public"]==old["public"],"interface")
            if path in direct["inputs"]:
                obj = direct["inputs"][path]
                require(obj["source"]==sha,"direct package source")
                packet = output if route=="large-raw" else call("large",source)
                require(digest(packet)==obj["sha256"] and len(packet)==obj["bytes"],"direct package artifact")
                row["direct_package"] = obj["sha256"]
            row.update(route=route,artifact=digest(output),bytes=len(output))
            return row
        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(one,files))
        for name,path in producers.items():
            require(digest(path.read_bytes())==expected[name]==digest((work/name).read_bytes()),"producer drift")
    clean()
    for f,h in references.items():
        require(digest(f.read_bytes())==h,"reference drift")
    counts = dict(Counter(r["route"] for r in result))
    require(counts=={"ordinary":353,"new-direct":3,"primitive-assembly":6,"primitive-json":18,
                     "borrowed":2,"wide-raw":1,"new-bootstrap":1,"large-raw":6,"host-nominal":5}
            and sum("direct_package" in r for r in result)==62,"complete replay")
    return dict(schema="hepta.audit.direct-source-replay.v1",commit=PIN,cold=cold,compiler=pin,entries=expected,
                counts=counts,without_host_semantic_lowering=390,all_same_entry=False,
                all_targets_executed=False,driver=digest(Path(__file__).read_bytes()),
                references={p.name:h for p,h in references.items()},rows=result)


if __name__=="__main__":
    out = Path(sys.argv[-1]).resolve()
    record = audit(*(Path(x).resolve() for x in sys.argv[1:-1]),out.parent)
    with out.open("x") as stream:
        json.dump(record,stream,indent=2,sort_keys=True)
        stream.write("\n")
    print(record["counts"],digest(out.read_bytes()))
