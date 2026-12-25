"""Evidence-only source and actual wheel migration inventory, no runtime admission."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha1, sha256, file_digest
from pathlib import Path
from zipfile import ZipFile
import ast, json, subprocess, tomllib, gzip

def module(path):
    return path[:-3].replace("/", ".").removesuffix(".__init__")

def sha(raw): return sha256(raw).hexdigest()

def git_blob(raw): return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def main():
    p=ArgumentParser()
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--tree",required=True)
    p.add_argument("--wheel",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rows={}
    raw=subprocess.check_output(["git","-C",str(a.repo),"ls-tree","-rz",a.tree])
    for line in raw.split(b"\0"):
        if not line: continue
        meta,path=line.split(b"\t",1)
        mode,kind,oid=meta.decode().split()
        path=path.decode()
        assert path not in rows and kind=="blob"
        rows[path]=(mode,oid)
    def read_exact(path):
        assert rows[path][0] in ("100644","100755")
        q=a.source/path
        assert not q.is_symlink() and q.is_file()
        raw=q.read_bytes()
        assert git_blob(raw)==rows[path][1],path
        return raw
    py=[x for x in sorted(rows) if x.startswith("hepta/") and x.endswith(".py")]
    hs=[x for x in sorted(rows) if x.endswith(".hepta")]
    mods={module(x):x for x in py}
    ledger={}
    callers=defaultdict(set)
    for path in py:
        raw=read_exact(path); t=ast.parse(raw,filename=path)
        package=module(path).rpartition(".")[0]
        if path.endswith("/__init__.py"): package=module(path)
        imports=set(); literals=set()
        for node in ast.walk(t):
            if isinstance(node,ast.Import): imports.update(x.name for x in node.names)
            elif isinstance(node,ast.ImportFrom):
                target=node.module or ""
                if node.level:
                    levels=package.split(".")
                    target=".".join([*levels[:len(levels)-node.level+1],*([target] if target else [])])
                if target:
                    imports.add(target)
                    imports.update(target+"."+x.name for x in node.names if x.name!="*")
            elif isinstance(node,ast.Constant) and isinstance(node.value,str):
                if len(node.value)<1024 and "\n" not in node.value and (node.value.endswith(".hepta") or node.value.startswith("HEPTA_HIA_")):
                    literals.add(node.value)
        dependencies=set()
        for imported in imports:
            parts=imported.split(".")
            while parts:
                known=mods.get(".".join(parts))
                if known:
                    if known!=path: dependencies.add(known)
                    break
                parts.pop()
        for dep in dependencies: callers[dep].add(path)
        ledger[path]={"sha256":sha(raw),"git_oid":rows[path][1],"bytes":len(raw),"lines":len(raw.splitlines()),
                       "public_top_level":[n.name for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and not n.name.startswith("_")],
                       "static_package_dependencies":sorted(dependencies),"literal_hia_paths_and_selection_names":sorted(literals),
                       "whole_module_hia_rewrite_qualified_by_this_audit":False}
    for path in ledger: ledger[path]["static_package_callers"]=sorted(callers[path])
    hia={}; hsha=defaultdict(list)
    for path in hs:
        raw=read_exact(path); digest=sha(raw)
        kind="hia-assembly" if raw.lstrip().startswith(b"hia-asm.v1") else "other-hepta-source"
        hia[path]={"sha256":digest,"git_oid":rows[path][1],"bytes":len(raw),"format":kind}
        hsha[digest].append(path)
    pyproject=tomllib.loads(read_exact("pyproject.toml").decode())
    with ZipFile(a.wheel) as z:
        assert z.testzip() is None
        names=z.namelist();assert len(names)==len(set(names))
        wheelpy=sorted(n for n in names if n.startswith("hepta/") and n.endswith(".py"))
        wheelhia=sorted(n for n in names if n.endswith(".hepta"))
        assert set(py)<=set(wheelpy)
        for x in py: assert sha(z.read(x))==ledger[x]["sha256"],x
        extra={}
        for x in sorted(set(wheelpy)-set(py)):
            origin=x.removeprefix("hepta/_data/")
            b=read_exact(origin);assert z.read(x)==b,x
            extra[x]={"origin":origin,"sha256":sha(b),"git_oid":rows[origin][1]}
        wheel_hia={x:{"sha256":sha(z.read(x)),"exact_source_paths":hsha.get(sha(z.read(x)),[])} for x in wheelhia}
        entry={x:z.read(x).decode() for x in names if x.endswith("/entry_points.txt")}
    result={"schema":"hepta.hia.static-source-wheel-migration-audit.v1",
            "tree":a.tree,"tree_counts":{"all_leaves_metadata_only":len(rows),"suffixes":dict(sorted(Counter(Path(x).suffix or "extensionless" for x in rows).items())),
                      "exact_package_python_files":len(py),"exact_package_python_lines":sum(v["lines"] for v in ledger.values()),
                      "exact_hepta_source_files":len(hia),"hepta_source_formats":dict(Counter(v["format"] for v in hia.values()))},
            "retained_installed_wheel":{"sha256":file_digest(a.wheel.open("rb"),"sha256").hexdigest(),"members_crc_ok":len(names),
                      "package_python_members":len(wheelpy),"all_exact_package_python_shared":len(py),"copied_tool_python_members":extra,
                      "hepta_members":len(wheelhia),"hepta_members_with_exact_source_bytes":sum(bool(v["exact_source_paths"]) for v in wheel_hia.values()),
                      "declared_console_scripts":pyproject["project"].get("scripts",{}),"actual_entry_points":entry,"hepta_member_source_matches":wheel_hia},
            "package_module_inventory":ledger,"hepta_source_inventory":hia,
            "scope":{"metadata_all_git_leaves":True,"exact_blob_and_sha256_for_selected_source":True,
                     "contents_read_only_for_hepta_package_python_hepta_sources_pyproject_and_three_copied_tools":True,
                     "package_static_ast_parsed":True,"source_directory_has_no_git_checkout_requirement":True,
                     "dynamic_caller_closure":False,"semantic_completeness":False,"native_bootstrap_independent_of_old_stack":False,
                     "current_cold_admission":False,"old_stack_deletion_ready":False}}
    encoded=(json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
    a.output.write_bytes(gzip.compress(encoded,mtime=0))
    print(json.dumps({"tree":a.tree,"tree_counts":result["tree_counts"],"wheel":{k:v for k,v in result["retained_installed_wheel"].items() if k!="hepta_member_source_matches"},"report_sha256":sha(a.output.read_bytes())},sort_keys=True))
if __name__=="__main__": main()
