"""Bootstrap and pack the opt-in five-result HIA compiler from a cold report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0,str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_primitive_import import BOOT, digest
from tools.generate_hia_core_json_cli import MAGIC, LIMIT, TASK_MAGIC
from tools.generate_hia_native_filter import MAGIC as FILTER_MAGIC
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable


IMPORT = "hia-five-import-elf"
MODULES = ("selfhost_five","primitive_import","core_json_cli_packer")


def capture():
    return {m:(BOOT/(m+".hepta")).read_bytes() for m in MODULES}


def bootstrap(work, compiler, sources):
    return bootstrap_pair(work, compiler, sources, MODULES[1], IMPORT)


def bootstrap_pair(work, compiler, sources, frontend, executable):
    """Pair an explicit frontend with the byte-stable W4 backend."""
    prior = compiler
    original = compiler.read_bytes()
    generations = []
    for number in range(1,5):
        prior,_ = compile_stage(work, "W"+str(number), prior, sources["selfhost_five"])
        generations.append(prior.read_bytes())
    # The ordinary producer emits the new compiler using its own old stack
    # layout. W2 is the first compiler produced with the new stack layout.
    if not generations[1]==generations[2]==generations[3]:
        raise ValueError("missing W2/W3/W4 fixed point")
    payloads = {}
    task = frontend == "task_import"
    packer_name = "task_cli_packer" if task else "core_json_cli_packer"
    modules = (frontend, packer_name) + (("native_filter_packer",) if task else ())
    for key in modules:
        path,_ = compile_stage(work,key,prior,sources[key])
        payloads[key] = path.read_bytes()
    front = payloads[frontend]
    final = generations[-1]
    frame = struct.pack("<4Q", TASK_MAGIC if task else MAGIC, len(front), len(final), 1) + front + final
    packer = work / (packer_name + ".image.bin")
    if packer.read_bytes() != payloads[packer_name]:
        raise ValueError("packer changed")
    if task:
        # Each image and every normal compile_stage input still fits one MiB.
        # The larger *construction* frame is consumed only by a separate HIA
        # executable using the existing native filter's eight-MiB transport.
        boot = task_packer(work, payloads)
        if (len(frame) > 2 * LIMIT or max(len(front), len(final)) > LIMIT
                or boot.read_bytes() != payloads["task-packer-exec"]):
            raise ValueError("task pair or bootstrap identity")
        result = subprocess.run([boot.resolve()], input=frame, cwd=work,
                                capture_output=True, timeout=20, env={"LANG":"C", "PATH":""})
        if result.returncode != 0 or result.stderr or not 0 < len(result.stdout) <= 2 * LIMIT:
            raise ValueError("HIA task packer rejected payload")
        data = result.stdout
    else:
        if len(frame)>LIMIT:
            raise ValueError("exceeds original packer limit")
        path,_ = compile_stage(work,executable,packer,frame)
        data = path.read_bytes()
    inspect_executable(data)
    payloads.update({"W"+str(i+1):b for i,b in enumerate(generations)})
    if (compiler.read_bytes()!=original or not data.endswith(front+final)
            or any((work/(n+".image.bin")).read_bytes()!=b for n,b in payloads.items())):
        raise ValueError("input identity changed")
    return data, final, {k:digest(b) for k,b in payloads.items()}


def task_packer(work, payloads):
    source = payloads["task_cli_packer"]
    packet = struct.pack("<2Q", FILTER_MAGIC, len(source)) + source
    packer = work / "native_filter_packer.image.bin"
    if len(packet) > LIMIT or packer.read_bytes() != payloads["native_filter_packer"]:
        raise ValueError("task bootstrap input")
    boot, _ = compile_stage(work, "task-packer-exec", packer, packet)
    data = boot.read_bytes()
    inspect_executable(data)
    if not data.endswith(source):
        raise ValueError("task packer bytes changed")
    payloads["task-packer-exec"] = data
    boot.chmod(0o500)
    return boot


def build(output, compiler, cold_report):
    original, cold = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(original,cold)
    sources = capture()
    for key,data in sources.items():
        if admitted.get("examples/hia_bootstrap/"+key+".hepta")!=digest(data):
            raise ValueError("unqualified source "+key)
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        data,final,images = bootstrap(Path(tmp),compiler,sources)
    if (compiler.read_bytes()!=original or cold_report.read_bytes()!=cold
            or current_sources()!=admitted or sources!=capture()):
        raise ValueError("source changed during build")
    report = {
        "schema":"hepta.hia.five-result-bootstrap.v2", "target":"linux-x86_64",
        "base_compiler":digest(original), "cold":digest(cold),
        "sources":{k:digest(v) for k,v in sources.items()}, "images":images,
        "executable":inspect_executable(data), "profile":"explicit-scalar-elf",
        "max_private_results":5, "max_internal_block_parameters":32,
        "max_signature_parameters":16, "fixed_point":["W2","W3","W4"],
        "whole_compiler_correctness_proved":False, "default_compiler_changed":False,
        "runtime_python_required":False, "production_activated":False,
    }
    for name,raw in (("compiler.bin",final),(IMPORT,data)):
        path = output/name
        path.write_bytes(raw)
        if path.read_bytes()!=raw:
            raise ValueError("artifact readback")
    (output/IMPORT).chmod(0o500)
    path = output/"manifest.json"
    path.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    return path


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("compiler","cold-report","output"):
        cli.add_argument("--"+key,type=Path,required=True)
    args = cli.parse_args()
    print(build(args.output,args.compiler,args.cold_report))
