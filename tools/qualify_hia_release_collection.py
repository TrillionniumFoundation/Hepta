"""Build and exercise native HIASET01 components with a supplied B3 executable.

All compilation, packing, hashing, install and verification under test execute
native HIA code. Python supplies fixtures, invokes the explicit compiler and
observes exact bytes and receipts. This is a component qualification, not a
substitute for the complete matching-source cold and installed release chain.
"""
from __future__ import annotations
import argparse
import ctypes as C
from hashlib import sha256
import importlib.util
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import time
import traceback
import unittest

from tools import generate_hia_release_collection_release as release

ROOT=Path(__file__).resolve().parents[1]
ENV={"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"}
PARTS={
    "plan":("release_collection_plan.hepta","core"),
    "make":("release_collection_make.hepta","core"),
    "admit":("release_collection_admit.hepta","core"),
    "legacy-installer":("release_install_policy.hepta","core"),
    "install-policy":("release_collection_install_policy.hepta","transport"),
    "install-packer":("release_collection_install_packer.hepta","transport"),
    "directory-policy":("release_collection_directory_policy.hepta","transport"),
    "directory-packer":("release_collection_directory_packer.hepta","transport"),
    "sha":("sha256_stream.hepta","transport"),
    "finalizer-policy":("release_collection_finalize.hepta","transport"),
    "finalizer-packer":("release_finalize_packer.hepta","transport"),
    "subprocess-policy":("subprocess_collection.hepta","transport"),
    "subprocess-packer":("subprocess_packer.hepta","transport"),
}


class Native:
    def __init__(self,raw):
        self.memory=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
        self.memory.write(raw)
        signature=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)
        self.call=signature(C.addressof(C.c_char.from_buffer(self.memory)))

    def invoke(self,raw):
        source=C.create_string_buffer(raw,max(1,len(raw)))
        output=C.create_string_buffer(2<<20)
        workspace=C.create_string_buffer(1<<20)
        code=self.call(source,len(raw),output,len(output),workspace,len(workspace))
        if code>len(output):
            raise ValueError(("native packer refusal",code))
        return output.raw[:code]


def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--source-root",type=Path,default=ROOT)
    parser.add_argument("--source-overlay",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    source_root=args.source_root.resolve(strict=True)
    overlay=None if args.source_overlay is None else args.source_overlay.resolve(strict=True)
    compiler=args.compiler.resolve(strict=True);compiler_raw=compiler.read_bytes()
    output=args.output.absolute();output.mkdir(mode=0o700,parents=False,exist_ok=False)
    directories={name:output/name for name in ("core","transport","adapter-inputs")}
    for directory in directories.values():directory.mkdir()
    captured={}
    def source(name):
        path=source_root/name
        if overlay is not None and (overlay/name).exists():path=overlay/name
        raw=path.read_bytes()
        old=captured.setdefault(name,(path,raw))
        if old!=(path,raw):raise ValueError("source changed during component construction: "+name)
        return raw
    report={"schema":"hepta.hia.release-collection-native-components.v1","passed":False,
            "whole_release_qualified":False,"compiler":pin(compiler_raw),
            "source_root":str(source_root),"source_overlay":None if overlay is None else str(overlay),
            "compilations":{},"products":{}}
    try:
        compiled={}
        for label,(file,destination) in PARTS.items():
            name="examples/hia_bootstrap/"+file;raw=source(name);start=time.monotonic()
            run=subprocess.run([str(compiler),"compile"],input=raw,env=ENV,
                               capture_output=True,timeout=120)
            (directories[destination]/(label+".stderr")).write_bytes(run.stderr)
            if run.returncode or run.stderr or not run.stdout:
                raise ValueError((label,"native compilation",run.returncode,run.stderr[-1000:]))
            compiled[file]=run.stdout
            (directories[destination]/(label+".flat")).write_bytes(run.stdout)
            report["compilations"][name]={"source":pin(raw),"image":pin(run.stdout),
                                          "elapsed_seconds":time.monotonic()-start}
        for name,packer,magic,paths,adapter,calls in release.SPECS:
            components=[compiled[file] for file in paths]
            wire=magic+struct.pack("<"+"Q"*len(components),*map(len,components))+b"".join(components)
            actual=Native(compiled[packer]).invoke(wire)
            adapter_path=directories["adapter-inputs"]/adapter
            adapter_path.parent.mkdir(parents=True,exist_ok=True)
            adapter_path.write_bytes(source(adapter))
            prefix,offsets,expected_pin=release.template(directories["adapter-inputs"],adapter,calls)
            assert expected_pin==sha256(source(adapter)).digest()
            expected=bytearray(prefix+b"".join(components))
            struct.pack_into("<Q",expected,96,len(expected))
            struct.pack_into("<Q",expected,104,len(expected))
            for label,index in calls:
                target=len(prefix)+sum(map(len,components[:index]))
                struct.pack_into("<i",expected,offsets[label],target-offsets[label]-4)
            if actual!=expected:
                raise ValueError("native collection ELF differs from complete captured adapter/images: "+name)
            path=directories["transport"]/name;path.write_bytes(actual);path.chmod(0o500)
            report["products"][name]={**pin(actual),"complete_elf_comparison":True}
        os.environ["HIA_COLLECTION_CORE_ARTIFACTS"]=str(directories["core"])
        os.environ["HIA_COLLECTION_ARTIFACTS"]=str(directories["transport"])
        suite=unittest.TestSuite();modules=[]
        for stem in ("test_hia_release_collection","test_hia_release_collection_transport"):
            logical="tests/"+stem+".py";raw=source(logical);path=captured[logical][0]
            spec=importlib.util.spec_from_file_location(stem,path)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            modules.append(module);suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        with (output/"tests.log").open("w") as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        report["tests"]={"run":result.testsRun,"failures":len(result.failures),
                         "errors":len(result.errors),"skipped":len(result.skipped)}
        report["observations"]=[row for module in modules for row in module.ROWS]
        if not result.wasSuccessful() or result.skipped or result.testsRun!=17:
            raise ValueError("native collection gates failed or did not execute their complete domain")
        if compiler.read_bytes()!=compiler_raw:
            raise ValueError("component compiler changed during qualification")
        if any(path.read_bytes()!=raw for path,raw in captured.values()):
            raise ValueError("component source changed during qualification")
        report["passed"]=True
    except BaseException as exc:
        report["error"]=repr(exc);report["traceback"]=traceback.format_exc()
        raise
    finally:
        report["sources"]={name:{"path":str(path),**pin(raw)} for name,(path,raw) in captured.items()}
        raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
        (output/"qualification.json").write_bytes(raw)
        print("NATIVE_COLLECTION_COMPONENTS",report["passed"],report.get("tests"),
              sha256(raw).hexdigest(),flush=True)


if __name__=="__main__":
    main()
