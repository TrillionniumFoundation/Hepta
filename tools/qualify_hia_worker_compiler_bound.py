"""Qualify immutable native Emit projection using pinned actual prerequisites."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,""):sys.path.insert(0,str(ROOT))
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def qualify(output,executables,prerequisite):
    from tools import generate_hia_worker_compiler_bound as bound
    from tools import generate_hia_worker_compiler_bound_release as release
    from tools import generate_hia_worker_compiler_product as product
    from tools import generate_hia_worker_compiler_product_bind as admission
    from tools import generate_hia_worker_compiler_selection as selection
    from tools.build_hia_source_build import _check_pack_output
    from tools.qualify_hia_selfhost import compile_stage,invoke
    if not __debug__:raise ValueError("native assertions must remain enabled")
    prerequisite=Path(prerequisite).resolve(strict=True)
    output=Path(output).absolute();executables=Path(executables).absolute()
    if output.exists() or executables.exists() or output.is_relative_to(ROOT) or executables.is_relative_to(ROOT):
        raise ValueError("choose new evidence and executable directories outside checkout")
    prior_raw=(prerequisite/"report.json").read_bytes();prior=json.loads(prior_raw)
    if not prior.get("passed") or not prior.get("selected_compiler_execution_qualified"):
        raise ValueError("an actual completed selected-compiler prerequisite is required")
    for name,expected in prior["inputs"].items():
        if pin((ROOT/name).read_bytes())!=expected:raise ValueError("prerequisite source differs: "+name)
    images={}
    for name in ("product-bind","sha"):
        raw=(prerequisite/(name+".flat")).read_bytes()
        if pin(raw)!=prior["stages"][name]:raise ValueError("prerequisite image differs: "+name)
        images[name]=pin(raw)
    compiler=Path(prior["compiler"]["path"])
    if pin(compiler.read_bytes())!={key:prior["compiler"][key] for key in ("bytes","sha256")}:
        raise ValueError("actual native B3 differs")
    output.mkdir(mode=0o700);executables.mkdir(mode=0o700)
    sources=(*selection.SOURCE_FILES,bound.SOURCE,bound.PACKER_SOURCE,bound.ADAPTER,
       product.SOURCE,admission.SOURCE,"examples/hia_bootstrap/sha256_stream.hepta",
       "examples/hia_bootstrap/native_controller_filter_packer.hepta",
       "tools/generate_hia_worker_compiler_bound.py","tests/test_hia_worker_compiler_bound.py",
       "tools/qualify_hia_worker_compiler_bound.py","tools/generate_hia_worker_compiler_bound_release.py",release.RECIPE)
    before={name:pin((ROOT/name).read_bytes()) for name in sources}
    report={"schema":"hepta.hia.native-worker-bound-compiler.v1","passed":False,
      "scope":"IMMUTABLE_SELECTED_COMPILER_EMIT_ENTRY","inputs":before,
      "prerequisite_report":{"path":str(prerequisite/"report.json"),**pin(prior_raw)},
      "prerequisite_actual_bytes_rechecked":True,"fresh_bootstrap_performed":False,
      "compiler":prior["compiler"],"installed_selection_binding_qualified":False,
      "whole_native_worker_qualified":False,"whole_native_delivery_qualified":False,"shared_delivery_qualified":False}
    started=time.monotonic_ns()
    def save():(output/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    save()
    try:
        for name,source in (("bound",bound.SOURCE),("bound-packer",bound.PACKER_SOURCE),
             ("wide-packer","examples/hia_bootstrap/native_controller_filter_packer.hepta")):
            a,_=compile_stage(output,name,compiler,(ROOT/source).read_bytes(),output_extension=".flat")
            b,_=compile_stage(output,name+"-repeat",compiler,(ROOT/source).read_bytes(),output_extension=".flat")
            if a.read_bytes()!=b.read_bytes():raise AssertionError("native repeated compilation differs: "+name)
            images[name]=pin(a.read_bytes())
        raw=(output/"bound-packer.flat").read_bytes()
        frame=struct.pack("<8sQ",b"HIAFLT01",len(raw))+raw
        receipt,packed=invoke(output,"bound-wide-filter",output/"wide-packer.flat",frame)
        native=_check_pack_output(receipt,packed,artifact=(output/"wide-packer.flat").read_bytes(),source=frame)
        from tools.generate_hia_native_filter import template
        prefix,calls=template(wire_bytes=67108864,output_bytes=67108864,workspace_bytes=16777216)
        expected=bytearray(prefix+raw)
        struct.pack_into("<2Q",expected,96,len(expected),len(expected))
        struct.pack_into("<i",expected,calls[0],len(prefix)-calls[0]-4)
        if native!=expected:raise AssertionError("native wide packer differs from all captured bytes")
        packer=executables/"hia-bound-compiler-pack";packer.write_bytes(native);packer.chmod(0o500)
        parts={"prerequisite_directory":str(prerequisite),"packer_path":str(packer),
          "packer_sha256":sha256(native).hexdigest(),"images":images,
          "source_sha256":{name:row["sha256"] for name,row in before.items()}}
        (output/"parts.json").write_text(json.dumps(parts,sort_keys=True,indent=2)+"\n")
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",HIA_TEST_WORKER_COMPILER_BOUND=str(output))
        result=subprocess.run([sys.executable,"-B","tools/run_hia_unittest_gate.py","tests.test_hia_worker_compiler_bound"],
           cwd=ROOT,env=env,capture_output=True,timeout=180)
        (output/"tests.stdout").write_bytes(result.stdout);(output/"tests.stderr").write_bytes(result.stderr)
        report.update(images=images,native_packer=pin(native),tests={"returncode":result.returncode,
          "wall_limit_seconds":180,"stdout":pin(result.stdout),"stderr":pin(result.stderr)})
        if result.returncode:raise AssertionError(result.stderr.decode(errors="replace")[-12000:])
        if before!={name:pin((ROOT/name).read_bytes()) for name in sources}:
            raise AssertionError("native bound source changed during qualification")
        report.update(passed=True,immutable_selection_qualified=True,worker_core_projection_qualified=True,
          actual_native_compilation_qualified=True,complete_packed_elf_comparison=True,source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"]=time.monotonic_ns()-started;save()
    return report
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--executables",required=True,type=Path)
    parser.add_argument("--prerequisite",required=True,type=Path)
    args=parser.parse_args();result=qualify(args.output,args.executables,args.prerequisite)
    print(json.dumps({key:result[key] for key in ("passed","scope","actual_native_compilation_qualified",
       "installed_selection_binding_qualified","whole_native_worker_qualified")},sort_keys=True))
