"""One clean tree, named producer routes, verified input and artifact joins."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PIN = "8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e"
REPLAY = "7eda0a5f4239c46562b3760eaf88778fb5c7002f46399c2c4b237dc6f32aa508"
RAW = "04f7fc156869b8da3cf0bf694ffbcc3bdf75245133735ea61b39f930a9ca1eaf"
ADDED = ("examples/hia_bootstrap/primitive_import.hepta",
         "examples/hia_bootstrap/borrowed_import.hepta",
         "examples/hia_bootstrap/selfhost_five.hepta")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(b):
    return sha256(b).hexdigest()


def replay(repo, flat, elf, syntax, importer, borrowed, wide, evidence):
    E = evidence
    references = {}
    def read(path, expected=None):
        raw = path.read_bytes()
        h = digest(raw)
        require((expected is None or h==expected) and references.setdefault(path,h)==h,path.name)
        return json.loads(raw)

    def git(*args):
        return subprocess.check_output(["git","-C",repo,*args])

    def clean():
        require(git("rev-parse","HEAD").decode().strip()==PIN and not git("status","--porcelain"),"source")
    clean()
    sys.path.insert(0,str(repo))
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core_elf import _ELF
    old = read(HERE.parent/"hia_context_comparison/evidence/shared-raw.json",RAW)
    previous = read(HERE.parent/"hia_device_exec/evidence/replay.json",REPLAY)
    before = {r["path"]:r for r in old["rows"]}
    prior = {r["path"]:r for r in previous["rows"]}
    files = sorted(git("ls-files","*.hepta").decode().splitlines())
    require(len(before)==391 and set(files)==set(before)|set(ADDED) and len(files)==394
            and set(prior)==set(before)|{ADDED[0]}, "source inventory")
    assembly = read(E/"modules.json")
    native = read(E/"lowering.json")
    metadata = read(E/"selector_bundle.json",native["bundle"])
    run = read(E/"widecheck.json")
    variant, adapter = read(E/"five6manifest.json"),read(E/"borr6manifest.json")
    primitive, identities = read(E/"primitive6manifest.json"),read(E/"entries.json")
    require(assembly["manifest_members"]==2115 and all(r["cold_member"] for r in assembly["rows"]),
            "six cold memberships")
    for k in (assembly,native,metadata,variant,adapter,primitive,identities["flat"],identities["elf"]):
        require(k.get("compiler",k.get("base_compiler"))==assembly["compiler"],"compiler")
        require(k["cold"]==assembly["cold"],"cold mismatch")
    require(assembly["commit"]==native["commit"]==metadata["revision"]==PIN and
            adapter["compiler"]==assembly["compiler"]==native["compiler"]==variant["base_compiler"]
            ==metadata["compiler"],"revision or compiler mismatch")
    for driver,report in (("entries",identities),("compare_five",run),("module_summary",assembly),
                          ("nominal_run",native),("nominal_build",metadata)):
        require(digest((HERE/(driver+".py")).read_bytes())==report["driver"],"driver "+driver)
    index = lambda report: {r["path"]:r for r in report["rows"]}
    linked,lowered,observed = map(index,(assembly,native,run))
    require((len(linked),len(lowered),len(observed))==(6,5,6) and
            (run["normal"],run["trap"])==(455,51),"auxiliary scope")
    expected = {**previous["entries"],"borrow":adapter["executables"]["hia-import-borrowed-elf"]["sha256"],
                "wide":variant["executable"]["sha256"]}
    require(expected["wide"]==native["importer"],"importer")
    for name in ("flat","elf"):
        require(identities[name]["executable"]["sha256"]==expected[name],"stdio")
    for name,key in (("syntax","hia-assembly-to-json"),("import","hia-import-primitive-elf")):
        require(primitive["executables"][key]["sha256"]==expected[name],"primitive")
    tools = dict(flat=flat,elf=elf,syntax=syntax,borrow=borrowed,wide=wide)
    tools["import"] = importer
    with TemporaryDirectory() as wd:
        for name,path in tools.items():
            data = path.read_bytes()
            require(digest(data)==expected[name],"tool "+name)
            out = Path(wd)/name
            out.write_bytes(data)
            out.chmod(0o500)
        def call(name, wire, *args):
            p = subprocess.run([Path(wd)/name,*args],input=wire,cwd=wd,capture_output=True,
                               timeout=40,env={"LANG":"C","PATH":""})
            require((p.returncode==0 and p.stdout and not p.stderr) or
                    (p.returncode in (2,3) and not p.stdout),"filter "+name)
            return p

        def one(name):
            original = (repo/name).read_bytes()
            h = digest(original)
            row = dict(path=name,source=h)
            def end(route,data,object_file=False):
                if object_file:
                    obj = _ELF(data,1)
                    symbols = obj.symbols(".symtab")
                    row["public"] = sorted(s["name"] for s in symbols if s["info"]==18 and s["shndx"])
                row.update(route=route,artifact=digest(data),bytes=len(data))
                return row

            if name in ADDED:
                p = call("flat",original,"assemble")
                output = [prior[ADDED[0]]["artifact"],adapter["images"]["borrowed_import"],variant["images"]["W1"]]
                require(p.returncode==0 and digest(p.stdout)==output[ADDED.index(name)],"new source "+name)
                return end("new-direct",p.stdout)
            ref,prev = before[name],prior[name]
            require(ref["input_sha256"]==h==prev["input"],"source "+name)
            action = ref["action"]
            p = call(ref["profile"],original,action)
            row.update(initial=ref["profile"],action=action,initial_exit=p.returncode)
            require(prev["direct_exit"]==p.returncode,"direct "+name)
            if not p.returncode:
                require(ref["sha256"]==digest(p.stdout)==prev["artifact"],"direct bytes "+name)
                return end("ordinary",p.stdout,ref["profile"]=="elf")
            require(json.loads(p.stderr)==ref["diagnostic"],"diagnostic "+name)
            wire = original
            if action=="assemble":
                parsed = call("syntax",original)
                require(prev["syntax_exit"]==parsed.returncode,"syntax "+name)
                if not parsed.returncode:
                    require(digest(parsed.stdout)==prev["parsed"],"parsed bytes")
                    wire = parsed.stdout
                else:
                    require(name in linked,"failed parse")
                    wire = None
            if wire is not None:
                secondary = call("import",wire)
                require(secondary.returncode==prev["import_exit"],"primitive reader "+name)
                if not secondary.returncode:
                    require(prev["group"]=="native-import" and digest(secondary.stdout)==prev["artifact"],
                            "imported bytes "+name)
                    return end("primitive-assembly" if action=="assemble" else "primitive-json",
                               secondary.stdout,True)
            if name in linked:
                info = linked[name]
                require(info["source"]==h and len(info["objects"])==4 and info["unchanged_bodies"]
                        and info["compiler_calls"]==10,"module identity")
                row.update(route="host-partition",artifact=info["elf"],bytes=info["bytes"],
                           module_report=info["report"],cold_member=info["cold_member"])
                return row
            if prev["remaining"]=="no-public-scalar":
                result = call("borrow",original)
                require(result.returncode==0,"borrowed entry")
                end("borrowed",result.stdout,True)
                require(row["public"]==["f0"],"wrong borrow interface")
                return row
            info = observed[name]
            require(h==info["source"],"execution comparison")
            if name in lowered:
                role = lowered[name]
                program = verify_program(original)
                require(role["source"]==h and program.sha256==role["core"]==info["input"]
                        and role["elf"]==info["object"] and role["import_exit"]==0,
                        "selector or trial "+name)
                route = "host-nominal"
            else:
                require(prev["remaining"]=="legacy-bound" and info["projection"] is None
                        and info["input"]==h==info["core"],"raw queue")
                program = verify_program(original)
                require(h==program.sha256,"already canonical")
                route = "wide-raw"
            final = call("wide",original if route=="wide-raw" else program.canonical_bytes)
            require(final.returncode==0 and digest(final.stdout)==info["object"],"wide output "+name)
            row.update(core=program.sha256,execution=info["vector_trace_sha256"])
            return end(route,final.stdout,True)

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(one,files))
        for key,path in tools.items():
            require(digest(path.read_bytes())==expected[key]==digest((Path(wd)/key).read_bytes()),"tool drift")
    clean()
    for f,h in references.items():
        require(digest(f.read_bytes())==h,"reference changed")
    counts = dict(Counter(row["route"] for row in rows))
    require(counts=={"ordinary":353,"new-direct":3,"primitive-json":18,"primitive-assembly":6,
                     "borrowed":2,"host-partition":6,"host-nominal":5,"wide-raw":1},counts)
    return dict(commit=PIN,cold=native["cold"],compiler=native["compiler"],entries=expected,counts=counts,
                driver=digest(Path(__file__).read_bytes()),references={f.name:h for f,h in references.items()},
                all_same_entry=False,all_sources_without_host_help=False,all_targets_executed=False,rows=rows)


if __name__=="__main__":
    result = replay(*(Path(f).resolve() for f in sys.argv[1:-1]),Path(sys.argv[-1]).resolve().parent)
    with Path(sys.argv[-1]).open("x") as out:
        json.dump(result,out,indent=2,sort_keys=True)
        out.write("\n")
    print(result["counts"])
