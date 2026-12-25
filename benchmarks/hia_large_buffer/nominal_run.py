"""Observe native nominal lowering with the reference owners disabled.

Python transports handles, materializes returned JSON and verifies primitive
Core independently. This is a composition test, not a host-free executable.
"""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

CASES = ("hia_program/generic_owned_enum", "hia_program/stored_loan_record",
         "hia_program/partial_record", "hia_program/cooperative_task",
         "hia_recursive_chain/composite_v2")
IMPORT = "3a19b1674255cac7396424bd7a53c0a9c32c3b7c75aae2f6b9fed34baf781d17"


def digest(b):
    return sha256(b).hexdigest()


def require(flag,label):
    if not flag:
        raise ValueError(label)


def observe(repo,manifest,expected,entry,out):
    raw = manifest.read_bytes()
    require(digest(raw)==expected, "bundle identity")
    meta = json.loads(raw)
    require(subprocess.check_output(["git","-C",repo,"rev-parse","HEAD"]).decode().strip()==meta["revision"]
            and not subprocess.check_output(["git","-C",repo,"status","--porcelain"]), "clean source")
    require(digest(entry.read_bytes())==IMPORT,"importer identity")
    selectors = {}
    for key,v in meta["entries"].items():
        path = manifest.parent/v["relative"]
        require(digest(path.read_bytes())==v["sha256"],"manifest")
        selectors[key]=str(path)
    sys.path.insert(0,str(repo))
    from hepta import hia_program_composite as c
    from hepta.hia_program import verify_program
    from hepta.hia_composite_outer_native import NativeCompositeOuter
    from hepta.hia_composite_functions_native import NativeFunctionSession
    from tests.test_hia_composite_outer_native import SELECTORS,HOST,forbidden
    require(set(selectors)==set(SELECTORS) and all(not os.getenv(k) for k in SELECTORS),"selector set")
    out.mkdir(mode=0o700)
    rows = []
    for part in CASES:
        path = repo/"examples"/(part+".hepta")
        src = path.read_bytes()
        oracle = verify_program(src)
        visits = []
        owner = NativeCompositeOuter.lower
        function = NativeFunctionSession.function

        def outer(self, obj):
            visits.append("outer")
            return owner(self,obj)

        def run(self, fn):
            visits.append(fn["name"])
            return function(self,fn)

        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ,selectors))
            for attr in (*HOST,"_reference_lower","function"):
                stack.enter_context(patch.object(c._Elaborator,attr,new=forbidden))
            stack.enter_context(patch.object(NativeCompositeOuter,"lower",new=outer))
            stack.enter_context(patch.object(NativeFunctionSession,"function",new=run))
            native = verify_program(src)
        require(visits==["outer"]+[f["name"] for f in json.loads(src)["functions"]], "native visitation")
        require(oracle.canonical_bytes==native.canonical_bytes and
                oracle.structured_bytes==native.structured_bytes and src==path.read_bytes(),"core parity")
        wire = native.canonical_bytes
        (out/(path.stem+".core")).write_bytes(wire)
        process = subprocess.run([entry],input=wire,capture_output=True,timeout=25,env={"PATH":"","LANG":"C"})
        require(not process.stderr and (process.returncode==0 and process.stdout.startswith(b"\x7fELF")),"compiler outcome")
        row = {"path":path.relative_to(repo).as_posix(), "source":digest(src), "core":digest(wire),
               "visits":visits, "exports":sorted(native.scalar_entrypoints),
               "max_returns":max(len(f["returns"]) for f in native.as_dict()["functions"]),
               "functions":len(native.as_dict()["functions"]), "import_exit":process.returncode}
        if not process.returncode:
            row["elf"] = digest(process.stdout)
            (out/(path.stem+".o")).write_bytes(process.stdout)
        rows.append(row)
        print(path.stem,len(visits),row["max_returns"],process.returncode,row.get("elf","")[:12],flush=True)
    require(manifest.read_bytes()==raw and digest(entry.read_bytes())==IMPORT, "input changed")
    result = {"commit":meta["revision"],"compiler":meta["compiler"],"cold":meta["cold"],
              "bundle":expected,"driver":digest(Path(__file__).read_bytes()),"selectors":sorted(selectors),
              "disabled_reference_methods":sorted((*HOST,"_reference_lower","function")),
              "host_object_bridge":True, "host_primitive_verification":True,
              "standalone_raw_nominal_entry":False,"importer":IMPORT,"rows":rows}
    report = out/"report.json"
    report.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(digest(report.read_bytes()))


if __name__=="__main__":
    observe(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],
            Path(sys.argv[4]).resolve(),Path(sys.argv[5]).resolve())
