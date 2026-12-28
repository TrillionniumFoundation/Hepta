"""Recover previously untimed literal HIA sources from fixed Git trees without evaluating their hosts."""
import ast
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TUNED = HERE.parent/"hia_read_leaf_tuned"
sys.path[:0] = [str(HERE), str(TUNED)]
import match
from common import trial,T,run,require

WORKER = "68c5c5c8998819dc137aab372afb994fb2ed68df"
ORIGINAL = {"Hepta":run.REV, "hepta-runtime":T.RUNTIME}
# Only new standalone compiler and authoring programs enter the supplemental cohort.
ADDONS = ("experiments/hia_worker_public_f0/","experiments/hia_store8_authoring/native/")
HOST = (".md",".json",".py",".rs")
RUST = re.compile(rb'\br(\#*)"(.*?)"\1',re.DOTALL)
FENCE = re.compile(rb"^\x60\x60\x60[^\n]*\n(.*?)^\x60\x60\x60[ \t]*\r?$",re.M|re.S)


def listing(root,rev):
    files = {}
    for row in run.command("git","ls-tree","--full-tree","-rz",rev,cwd=root).split(b"\0"):
        if row:
            attrs,name = row.split(b"\t",1)
            mode,kind,sha = attrs.split()
            if mode.startswith(b"100") and kind==b"blob":
                files[name.decode()] = sha.decode()
    return files


def blobs(root,entries):
    with subprocess.Popen(["git","cat-file","--batch"],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for name,oid in entries:
            proc.stdin.write(oid.encode()+b"\n")
            proc.stdin.flush()
            got,typ,n = proc.stdout.readline().split()
            require(got.decode()==oid and typ==b"blob","wrong Git object")
            data = proc.stdout.read(int(n))
            require(len(data)==int(n) and proc.stdout.read(1)==b"\n","incomplete Git object")
            yield name,oid,data
        proc.stdin.close()
        require(proc.wait()==0,"git cat-file failure")


def strings(node):
    if type(node) is str:
        yield node.encode(errors="surrogatepass")
    elif type(node) is list:
        for value in node:
            yield from strings(value)
    elif type(node) is dict:
        for value in node.values():
            yield from strings(value)


class Literals(ast.NodeVisitor):
    def __init__(self):
        self.values = []

    def visit_JoinedStr(self,node):
        # No interpolation, neither static prefixes nor evaluated expressions.
        pass

    def visit_Constant(self,node):
        if type(node.value) in (bytes,str):
            self.values.append(node.value.encode(errors="surrogatepass") if type(node.value) is str else node.value)


def extract(path,data):
    if path.endswith(".py"):
        visitor = Literals()
        visitor.visit(ast.parse(data,filename=path))
        yield from visitor.values
    elif path.endswith(".json"):
        yield from strings(json.loads(data))
    elif path.endswith(".md"):
        yield from (m[1] for m in FENCE.finditer(data))
    elif path.endswith(".rs"):
        yield from (m[2] for m in RUST.finditer(data))
    else:
        yield data


def looks_like_program(data):
    return data.lstrip(b" \t\r\n").startswith(b"hia-asm.v")


def inputs(hepta,runtime):
    import generated
    for repo,root in (("Hepta",hepta),("hepta-runtime",runtime)):
        rev = ORIGINAL[repo]
        tracked = listing(root,rev)
        paths = run.command("git","grep","-z","-l","-I","-F","hia-asm.v",rev,"--",
                            *("*"+s for s in HOST),cwd=root)
        selected = {p.split(b":",1)[1].decode() for p in paths.split(b"\0") if p}
        selected.update(p for p in tracked if p.endswith((".hia",".hia.txt")))
        for path,oid,raw in blobs(root,[(p,tracked[p]) for p in sorted(selected)]):
            hosted = path.endswith(HOST)
            for index,value in enumerate(extract(path,raw)):
                if hosted and not looks_like_program(value):
                    continue
                yield {"group":"original","repo":repo,"revision":rev,"path":path,"git_blob":oid,
                       "origin":path.rsplit(".",1)[1] if hosted else "file","literal":index},value
    before = listing(hepta,run.REV)
    after = listing(hepta,WORKER)
    work = sorted((p,oid) for p,oid in after.items()
                  if p.startswith(ADDONS) and p.endswith(".hepta") and p not in before)
    for path,oid,raw in blobs(hepta,work):
        yield {"group":"additions","repo":"Hepta","revision":WORKER,"path":path,"git_blob":oid,
               "origin":"file","literal":0},raw


    yield from generated.render(runtime)
    yield from generated.builders(hepta)


def body(raw):
    lines = tuple(line for line in raw.splitlines() if line.strip())
    return lines[1:] if lines and lines[0].lstrip().startswith(b"hia-asm.") else lines


def normalized(lines):
    return tuple(re.sub(rb"\d+",b"#",b"".join(line.split())) for line in lines)


def windows(lines):
    n = min(len(lines),8)
    return {lines[i:i+n] for i in range(len(lines)-n+1)}


KEEP = set(b"block fn exports entry branch jump ret trap effects read write call const select bool true false u8 u16 u32 u64 i8 i16 i32 i64 f32 usize readbuf mutbuf unit value mode wrap".split())


def abstract(lines):
    # Also reject whole programs differing only in user names and numbers.
    names = {}
    def word(m):
        text = m[0]
        if text in KEEP or b"." in text:
            return text
        return names.setdefault(text, b"$"+str(len(names)).encode())
    data = b"\n".join(lines)
    data = re.sub(rb"[A-Za-z_][A-Za-z_0-9.]*|[0-9]+",lambda m:b"#" if m[0].isdigit() else word(m),data)
    return run.digest(b"".join(data.split()))


def eligible(hepta,runtime):
    from hepta.hia_agent_assembly import assemble_program,HIAAssemblyRejected
    rows = []
    ready = []
    all_bytes = {}
    previous_json = []
    for row,data in inputs(hepta,runtime):
        rows.append(row)
        if data is None:
            require(row["decision"]=="unrenderable_core","unexpected empty item")
            continue
        row.update(bytes=len(data),sha256=run.digest(data))
        if row["repo"]=="Hepta" and row["origin"]=="json":
            previous_json.append(data)
            row["decision"]="previous_json_container"
            continue
        if not looks_like_program(data):
            row["decision"]="missing_assembly_header"
            continue
        if len(data)>run.LIMIT:
            row["decision"]="over_extent"
            continue
        n,pos = T.oracle(data)
        row["tokens"]=n
        all_bytes[row["sha256"]] = (data,n)
        if pos is not None:
            row.update(decision="lexical_failure",invalid_offset=pos)
            continue
        try:
            checked = assemble_program(data)
        except HIAAssemblyRejected as e:
            row.update(decision="not_admitted_by_pinned_core",reason=e.code)
            continue
        lines = body(data)
        normalized_lines = normalized(lines)
        row.update(core_sha256=checked.sha256,abstract_sha256=abstract(lines),
                   body_sha256=run.digest(b"\n".join(normalized_lines)),lines=len(lines))
        ready.append((row,data,normalized_lines))
    return rows,ready,list(all_bytes.values()),previous_json


def existing(hepta,runtime):
    for repo,root,label in (("Hepta",hepta,"historical"),("hepta-runtime",runtime,"runtime")):
        manifest = (trial.PRIOR/"results"/(label+".jsonl")).read_bytes()
        files = listing(root,ORIGINAL[repo])
        known = {r["path"]:r["sha256"] for r in map(json.loads,manifest.splitlines())}
        require(set(known)=={n for n in files if n.endswith(".hepta")},"prior snapshot drift")
        for name,_,data in blobs(root,[(n,files[n]) for n in sorted(known)]):
            require(run.digest(data)==known[name],"prior contents drift")
            yield data


def select(hepta,runtime):
    rows,ready,checks,previous_json = eligible(hepta,runtime)
    target = defaultdict(set)
    wanted = set()
    for _,_,lines in ready:
        require(bool(lines),"empty program body")
        for w in windows(lines):
            target[w[0]].add(len(w))
            wanted.add(w)
    sizes = {len(lines) for _,_,lines in ready}
    def hits(lines):
        return {lines[i:i+n] for i,line in enumerate(lines) for n in target.get(line,()) if i+n<=len(lines)} & wanted
    known = {run.digest(s) for s in T.controls()}
    known.update(run.digest(s) for s in trial.lane.cases())
    whole,abstracted,seen = set(),set(),set()
    earlier = list(map(json.loads,(trial.V.OLD/"results/fresh.jsonl").read_bytes().splitlines()))
    known.update(r["sha256"] for r in earlier)
    def prior_sources():
        yield from existing(hepta,runtime)
        for i,r in enumerate(x for x in earlier if x["workload"]=="generated"):
            raw = trial.T.old.fresh.assembly(i,run.REV)
            require(run.digest(raw)==r["sha256"],"generated controls drift")
            yield raw
        # Treat even escaped HIA text from previously tokenized JSON containers
        # as earlier material. Include it in whole and contiguous-window filters.
        yield from previous_json
    previous = 0
    for raw in prior_sources():
        previous += 1
        known.add(run.digest(raw))
        lines = body(raw)
        if len(lines) in sizes:
            abstracted.add(abstract(lines))
        norm = normalized(lines)
        whole.add(run.digest(b"\n".join(norm)))
        seen.update(hits(norm))
    require(previous==1198+160+sum(r["decision"]=="previous_json_container" for r in rows if "decision" in r),
            "did not exclude all earlier files")
    fresh = {"original":[],"additions":[],"rendered":[],"builders":[]}
    digests,cores,shapes,kept,full = set(),set(),set(),set(),set()
    def priority(entry):
        row,data,lines = entry
        return (tuple(fresh).index(row["group"]),row["origin"]!="file",-len(lines),row["repo"],row["path"],row["literal"])
    for row,data,lines in sorted(ready,key=priority):
        w = windows(lines)
        row["distinct_windows"] = len(w)
        row["earlier_windows"] = len(w&seen)
        if row["sha256"] in known:
            result = "earlier_bytes"
        elif row["body_sha256"] in whole or row["abstract_sha256"] in abstracted:
            result = "earlier_structure"
        elif w&seen:
            result = "earlier_window"
        elif row["sha256"] in digests or row["core_sha256"] in cores:
            result = "duplicate"
        elif row["abstract_sha256"] in shapes:
            result = "duplicate_structure"
        elif w&kept or full&hits(lines):
            result = "duplicate_window"
        else:
            digests.add(row["sha256"])
            cores.add(row["core_sha256"])
            shapes.add(row["abstract_sha256"])
            kept.update(hits(lines))
            full.update(w)
            fresh[row["group"]].append((data,row["tokens"]))
            result = "timed"
        row["decision"] = result
    return rows,fresh,checks
