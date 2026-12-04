"""Prepare frozen direct Apple objects and exact finite callers.

This program executes the existing bounded process owner for each fresh direct
emission. It prepares both platform objects from identical Core bytes; it never
reports native Apple execution. Its complete source closure is retained.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
import traceback

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.qualify_hia_aarch64_direct_linux import Gate, source_inventory, read_file, host_identity
from tools.hia_apple_aarch64_direct_fixtures import scenarios, driver

ROOT = Path(__file__).resolve().parents[1]
CHILD = r'''
import builtins,json,pathlib,subprocess,sys
from hashlib import sha256
original=builtins.__import__
def admitted(name,*a,**kw):
    if any(x in name for x in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("forbidden direct-object backend: "+name)
    return original(name,*a,**kw)
builtins.__import__=admitted
def rejected(*a,**kw): raise AssertionError("external compiler/assembler during direct emission")
subprocess.Popen=rejected
from hepta.hia_program import verify_program
from hepta.hia_program_apple_aarch64_direct import emit_program_apple_aarch64_direct
source=pathlib.Path(sys.argv[1]);folder=pathlib.Path(sys.argv[2])
raw=source.read_bytes();assert 0<len(raw)<=8*1024*1024
checked=verify_program(raw)
records=[]
for label,target in (("macos","aarch64-apple-darwin"),("ios","aarch64-apple-ios")):
    image=emit_program_apple_aarch64_direct(checked,target=target)
    assert not any("llvm" in n for n in sys.modules)
    (folder/(label+".o")).write_bytes(image.object_bytes)
    (folder/(label+".input-execution.json")).write_bytes(image.input_execution_bytes+b"\n")
    record={"target":target,"profile":image.profile,"core_sha256":image.core_sha256,
            "input_sha256":image.input_sha256,"supplied_core_sha256":sha256(raw).hexdigest(),
            "object_sha256":image.sha256,"object_bytes":len(image.object_bytes),
            "text_sha256":sha256(image.text_bytes).hexdigest(),"text_bytes":len(image.text_bytes),
            "implementation_sha256":image.implementation_sha256,"source_identity_scope":image.source_identity_scope,
            "exports":image.exports,"function_frames":image.function_frames,
            "input_execution_sha256":sha256(image.input_execution_bytes).hexdigest(),
            "external_object_compiler_or_assembler":False,"llvm_imported":False}
    (folder/(label+".object.json")).write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
    records.append(record)
assert records[0]["text_sha256"]==records[1]["text_sha256"]
assert records[0]["core_sha256"]==records[1]["core_sha256"]
print(json.dumps({"platforms":2,"core_sha256":records[0]["core_sha256"],
                  "same_business_text":True,"external_object_compiler_or_assembler":False}))
'''


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    gate=Gate(args.output,prepare_only=True)
    gate.report.update(schema="hepta.hia.direct-apple-aarch64-preparation.v1",
                       native_macos_execution=False,native_ios_execution=False,
                       prepared=False,host=host_identity())
    started=time.monotonic_ns()
    try:
        before=source_inventory()
        gate.report["source_before"]=before
        gate.save()
        cases=scenarios()
        assert len(cases)==36
        root=gate.output/"cases";root.mkdir()
        for index,spec in enumerate(cases):
            folder=root/(str(index).zfill(2)+"-"+spec["name"]);folder.mkdir()
            raw=(json.dumps(spec["document"],sort_keys=True,separators=(",",":"))+"\n").encode()
            (folder/"core.json").write_bytes(raw)
            c,exports=driver(spec)
            (folder/"caller.c").write_text(c)
            record={key:value for key,value in spec.items() if key!="document"}
            record.update(core_file="core.json",core_bytes=len(raw),core_sha256=sha256(raw).hexdigest(),
                          caller_file="caller.c",caller_bytes=len(c.encode()),
                          caller_sha256=sha256(c.encode()).hexdigest(),exports=exports,
                          relative_directory=str(folder.relative_to(gate.output)))
            (folder/"CASE.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n")
            result=gate.run("emit-"+str(index),[sys.executable,"-B","-c",CHILD,
                            str(folder/"core.json"),str(folder)],timeout=30)
            if result.returncode!=0:raise ValueError("direct object preparation failed: "+spec["name"])
            records=[json.loads((folder/(label+".object.json")).read_text()) for label in ("macos","ios")]
            for label,identity in zip(("macos","ios"),records):
                binary,pin=read_file(folder/(label+".o"),64<<20)
                if len(binary)!=identity["object_bytes"] or pin["sha256"]!=identity["object_sha256"]:
                    raise ValueError("prepared object identity changed")
                if identity["exports"]!=exports:
                    raise ValueError("finite caller and direct exports disagree")
            gate.report["results"].append(record)
            gate.save()
        after=source_inventory()
        if before!=after:raise ValueError("source closure changed during preparation")
        retained=gate.output/"source"
        for pin in before:
            raw,current=read_file(ROOT/pin["path"],8<<20)
            current["path"]=pin["path"]
            if current!=pin:raise ValueError("source changed while archiving")
            destination=retained/pin["path"];destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes(raw);destination.chmod(0o755 if pin["physical"]["st_mode"]&0o111 else 0o644)
        final=source_inventory()
        if final!=before:raise ValueError("source closure changed after archiving")
        gate.report.update(source_after=final,sources_unchanged=True,prepared=True,
                           status="prepared-only",passed=False,
                           positive_calls=sum(len(s["rows"]) for s in cases if s["expected_returncode"]==0),
                           expected_traps=sum(s["expected_returncode"]==134 for s in cases),
                           observer_negatives=sum(s["expected_returncode"] not in (0,134) for s in cases))
    except BaseException as error:
        gate.report.update(status="failed",prepared=False,passed=False,
                           error=str(error),traceback=traceback.format_exc())
        gate.save()
        raise
    finally:
        gate.report["elapsed_ns"]=time.monotonic_ns()-started
        gate.save()
    inventory=[]
    for path in sorted(gate.output.rglob("*")):
        if path.is_file():
            raw,pin=read_file(path,128<<20)
            inventory.append({"path":str(path.relative_to(gate.output)),"bytes":len(raw),
                              "sha256":pin["sha256"],"mode":pin["physical"]["st_mode"]&0o777})
    bundle={"schema":"hepta.hia.apple-aarch64-prepared-bundle.v1","files":inventory,
            "report_sha256":sha256((gate.output/"REPORT.json").read_bytes()).hexdigest(),
            "source_files":len(before),"source_bytes":sum(x["bytes"] for x in before),
            "native_apple_execution":False,"prepared":True}
    (gate.output/"BUNDLE.json").write_text(json.dumps(bundle,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"prepared":True,"native_apple_execution":False,"scenarios":36,
                      "positive_calls":gate.report["positive_calls"],"commands":len(gate.report["commands"]),
                      "source_files":len(before),"source_bytes":sum(x["bytes"] for x in before),
                      "all_commands_terminal_echild":all(x["terminal_echild"] for x in gate.report["commands"])}))


if __name__=="__main__":
    main()

