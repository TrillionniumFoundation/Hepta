"""Build the explicit large-module assembly entry from an admitted B3 image."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0,str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_primitive_import import digest
from tools.hia_selfhost_names import profile_source
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import execute, inspect_executable


MODULE = "examples/hia_bootstrap/selfhost_large.hepta"
ENTRY = "hia-large-assemble"
PROFILE = "hepta.hia.large-buffer-assembly.v1"
LIMITS = dict(functions=192,blocks=2432,blocks_per_function=256,operations=10240,
              parameters=16,results=1,relocations=16000,values_per_function=2048,
              private_stack_bytes=4194304,workspace_bytes=1048576,
              input_bytes=1048576,output_bytes=1048576)


def run_image(work, label, exe, raw):
    receipt, output = execute(work,label,exe,raw,empty_path=True)
    if (receipt["status"]!="OWNED_PROCESS_COMPLETED" or not receipt["cleanup"]["complete"]
            or receipt["returncode"]!=0 or receipt["stderr_hex"] or receipt["runtime_path"]!=""
            or not 0<len(output)<=LIMITS["output_bytes"]):
        # Keep enough evidence to distinguish an owner deadline from a
        # compiler refusal after the temporary execution directory is gone.
        details = dict(status=receipt["status"], returncode=receipt["returncode"],
                       cleanup=receipt["cleanup"]["complete"], output_bytes=len(output),
                       stderr_bytes=len(receipt["stderr_hex"]) // 2,
                       empty_path=receipt["runtime_path"] == "")
        raise ValueError("direct execution failed " + label + " " +
                         json.dumps(details, sort_keys=True))
    return output


def bootstrap(work, compiler, source):
    original = compiler.read_bytes()
    prior = compiler
    generations = {}
    for n in range(1,5):
        label = "G"+str(n)
        prior,_ = compile_stage(work,label,prior,source,workspace_fill=0 if n==1 else 49*n)
        generations[label] = prior.read_bytes()
    final = generations["G4"]
    if not generations["G2"]==generations["G3"]==final:
        raise ValueError("generation drift")
    exe_source = profile_source(source,"selfhost_exec")
    exe,_ = compile_stage(work,"standalone",prior,exe_source)
    binary = exe.read_bytes()
    inspect_executable(binary)
    exe.chmod(0o500)
    if (run_image(work,"flat-replay",exe,source)!=final or
            run_image(work,"cli-replay",exe,exe_source)!=binary):
        raise ValueError("executable did not reproduce both forms")
    if (compiler.read_bytes()!=original or exe.read_bytes()!=binary or
            any((work/(name+".image.bin")).read_bytes()!=value for name,value in generations.items())):
        raise ValueError("compiler identity changed")
    return binary,final,{k:digest(v) for k,v in generations.items()}


def build(output, compiler, cold_report):
    original,cold = compiler.read_bytes(),cold_report.read_bytes()
    inventory = admit_cold_build(original,cold)
    source = (ROOT/MODULE).read_bytes()
    if inventory.get(MODULE)!=digest(source):
        raise ValueError("missing qualified large source")
    output = output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise ValueError("external build directory required")
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        binary,flat,images = bootstrap(Path(tmp),compiler,source)
    if (compiler.read_bytes()!=original or cold_report.read_bytes()!=cold or
            (ROOT/MODULE).read_bytes()!=source or current_sources()!=inventory):
        raise ValueError("source or admission changed")
    result = dict(schema=PROFILE,target="linux-x86_64",source=digest(source),limits=LIMITS,
                  compiler=digest(original),cold=digest(cold),images=images,
                  executable=inspect_executable(binary),fixed_point=["G2","G3","G4"],
                  reproduces_flat=True,reproduces_executable=True,
                  default_compiler_changed=False,runtime_python_required=False,
                  multiple_public_entries=False,private_stack_metered=True,
                  whole_compiler_correctness_proved=False,production_activated=False)
    for key,raw in (("compiler.bin",flat),(ENTRY,binary)):
        location = output/key
        with location.open("xb") as stream:
            stream.write(raw)
        if location.read_bytes()!=raw:
            raise ValueError("artifact readback")
    (output/ENTRY).chmod(0o500)
    manifest = output/"manifest.json"
    manifest.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    return manifest


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler","cold-report","output"):
        parser.add_argument("--"+name,required=True,type=Path)
    args = parser.parse_args()
    print(build(args.output,args.compiler,args.cold_report))
