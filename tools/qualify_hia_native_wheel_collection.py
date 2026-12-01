"""Qualify the explicit collection wheel component with one pinned native B3.

This is a component and interface gate. It never substitutes a historical cold
report for the final source and does not claim whole native delivery.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import re
import subprocess
import sys
import time

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import build_hia_native_command_wheel as wheel
from tools import generate_hia_native_wheel_collection as archive_author
from tools import generate_hia_native_wheel_collection_packer as packer_author
from tools.replay_hia_selfhost_cold import cold_compiler_observer

ROOT=Path(__file__).resolve().parents[1]


def qualify(source,compiler,compiler_sha,output):
    source,compiler,output=Path(source).resolve(),Path(compiler),Path(output)
    if source!=ROOT or not re.fullmatch("[0-9a-f]{64}",compiler_sha):
        raise ValueError("component source or explicitly declared compiler SHA differs")
    if wheel.pin(compiler)["sha256"]!=compiler_sha:
        raise ValueError("component compiler identity differs")
    output.mkdir(mode=0o700,exist_ok=False)
    source_paths=[wheel.POLICY,wheel.PACKER,wheel.CARRIER,
                  "tools/generate_hia_native_wheel_collection.py",
                  "tools/generate_hia_native_wheel_collection_packer.py",
                  "tools/build_hia_native_command_wheel.py",
                  "tools/qualify_native_wheel_dispatch.py",
                  "tests/test_hia_native_wheel_collection.py",
                  "tests/test_hia_native_command_wheel.py"]
    before={name:wheel.pin(source/name) for name in source_paths}
    compiler_before=wheel.pin(compiler)
    for relative,author,label in ((wheel.POLICY,archive_author,"native_wheel_collection"),
                                   (wheel.PACKER,packer_author,"native_wheel_collection_packer")):
        generated=render_assembly(document(author.source_program(),label)).encode()
        if (source/relative).read_bytes()!=generated:
            raise ValueError("native generated source differs from its current author: "+relative)
    # Reconstruct the admitted mechanical observer through its existing HIA
    # reference controls. The final build instead passes its actual cold bytes.
    observer=cold_compiler_observer(b"{}")
    artifacts=output/"native"
    binary,construction=wheel._construct_writer(
        source,compiler,artifacts,{name:entry["sha256"] for name,entry in before.items()},
        flat_observer=observer)
    policy=(artifacts/"native_wheel_collection.image.bin").read_bytes()
    if binary.read_bytes()!=packer_author.reference(policy):
        raise ValueError("HIA-produced native ELF differs from the independent mechanical oracle")
    env=dict(os.environ,HIA_NATIVE_WHEEL_SET_ARTIFACTS=str(artifacts),PYTHONDONTWRITEBYTECODE="1")
    started=time.monotonic()
    result=subprocess.run([sys.executable,"-B","-m","unittest","-v",
                           "tests.test_hia_native_wheel_collection",
                           "tests.test_hia_native_command_wheel"],
                          cwd=source,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    (output/"controls.stdout").write_bytes(result.stdout)
    (output/"controls.stderr").write_bytes(result.stderr)
    counts=re.findall(rb"Ran ([0-9]+) tests? in ",result.stderr)
    if result.returncode or len(counts)!=1 or b"skipped=" in result.stderr:
        raise ValueError("native collection component controls did not finish without skipped tests")
    if wheel.pin(compiler)!=compiler_before or any(wheel.pin(source/name)!=pin for name,pin in before.items()):
        raise ValueError("native collection component inputs changed")
    report={"schema":"hepta.hia.native-wheel-set-qualification.v1","passed":True,
            "compiler":{"path":str(compiler),**compiler_before},
            "source_pins":before,"native_construction":construction,
            "controls":{"tests":int(counts[0]),"returncode":result.returncode,
                        "elapsed_seconds":time.monotonic()-started,
                        "stdout":wheel.pin(output/"controls.stdout"),
                        "stderr":wheel.pin(output/"controls.stderr")},
            "native_elf_matches_independent_oracle":True,
            "source_and_compiler_unchanged":True,
            "whole_native_delivery_qualified":False,
            "python_import_api_replaced":False}
    wheel._save(output/"qualification.json",report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--compiler-sha",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=qualify(args.source,args.compiler,args.compiler_sha,args.output)
    print(json.dumps({"passed":True,"controls":report["controls"],
                      "binary":report["native_construction"]["native_packer_output"]}),flush=True)


if __name__=="__main__":
    main()
