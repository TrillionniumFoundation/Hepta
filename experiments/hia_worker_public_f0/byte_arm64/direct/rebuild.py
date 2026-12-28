# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Rebuild the HIA backend, drive actual bytes, and check complete output domains."""
import argparse
import json
from pathlib import Path
from struct import unpack_from
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE), str(BASE/"byte_graphs"), str(HERE.parent)]
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_selfhost import _read
from tools.hia_selfhost_native_observer import execute
from reference import encode, emit
from test_reference import EXAMPLE, maximum_source, invalid_cases
from link import need, digest
from emulate import observe
import graphs as g

SOURCE = "03f48e8be378345107b75e36e3acd9d63929b777adae6c042d914541c9d8a1f0"
CORE = "178221ee827165b8414e6088101bf246fec42ab0e676a381324449b23d3a41a9"
BACKEND = "7a4070fc95035900ae425b1a45de5335f3f0aa91767eef8cb9ef758339b0faa3"


def examples(family):
    originals = {**g.examples(family), **family.corpus()}
    need(len(originals) == 28, "graph corpus")
    rows = {**originals, "asymmetric":EXAMPLE, "max_rows":maximum_source()}
    for i in range(32):
        choice = (i*37+11) % 256
        value = (i*71+4) % 256
        doc = EXAMPLE.replace(b'"value":0', f'"value":{choice}'.encode())
        doc = doc.replace(b'"value":7', f'"value":{value}'.encode())
        op = ("lt","le","eq","ne","gt","ge")[i%6]
        rows[f"edge_{i:02}"] = doc.replace(b"compare.ne", b"compare."+op.encode())
    return rows


def case(wire, image, outputs):
    need(image == emit(wire), "unequal complete output")
    calls = {192:256}
    for p in range(256,len(image),4):
        v, = unpack_from("<I", image, p)
        if v >> 26 == 37:
            dest = p + 4*(v & 0x3ffffff)
            need(p < dest < len(image) and unpack_from("<I",image,dest)[0] == 0xd10203ff, "call target")
            calls[p] = dest
    for short in (False, True):
        observe(image,outputs,calls,short)
    return len(calls)

def qualify(seed_path, out):
    q, model, native, _ = g.setup(ROOT)
    old, _, _ = native.setup(ROOT)
    need(seed_path == seed_path.resolve(strict=True), "canonical seed path")
    seed = _read(seed_path, 1 << 20)
    old.validate_seed(seed.raw, ROOT)
    emitter = g.checked_file(HERE/"emit.hepta", SOURCE)
    need(assemble_program(emitter).sha256 == CORE, "emitter Core")
    if out:
        out.mkdir(mode=0o700)
    reports = {}
    controls = set()
    with tempfile.TemporaryDirectory() as work:
        executable = native.call(work,seed.raw,old.SEED,emitter)
        need(digest(executable)==BACKEND, "unexpected backend")
        for name,source in sorted(examples(q).items()):
            program = assemble_program(source)
            wire = encode(program)
            outputs, ticks = model.domain(program, model.bounds(program))
            result = execute(executable, wire, cwd=work, timeout=10, _sealed_stdin=False)
            need(result.returncode==0 and not result.stderr, name)
            image = result.stdout
            calls = case(wire,image,outputs)
            if out:
                (out/(name+".elf")).write_bytes(image)
                (out/(name+".wire")).write_bytes(wire)
                (out/(name+".out")).write_bytes(outputs)
            reports[name] = dict(source=digest(source), core=program.sha256, wire=digest(wire),
                                 records=len(wire)//12, image=digest(image), bytes=len(image),
                                 calls=calls, outputs=digest(outputs), ticks=ticks)
            controls.update((wire[:-1],wire+b"\0",wire[:11]+b"\1"+wire[12:]))
        controls.update(row for row in invalid_cases() if type(row) is bytes)
        for wire in sorted(controls):
            try:
                emit(wire)
            except ValueError:
                pass
            else:
                raise ValueError("reference accepted a negative")
            result = execute(executable, wire, cwd=work, timeout=10, _sealed_stdin=False)
            need(result.returncode==2 and not result.stdout and not result.stderr,
                 "invalid record emitted bytes "+digest(wire))
    need(seed == _read(seed_path,1 << 20), "seed changed")
    need(len({r["image"] for r in reports.values()})==len(reports)==62, "image collision")
    return dict(schema="hia.direct-byte.a64.v1", cases=reports, source_sha256=SOURCE, core_sha256=CORE,
                emitter_sha256=BACKEND, seed_sha256=old.SEED, image_bytes=sum(r["bytes"] for r in reports.values()),
                images=len(reports), program_inputs=256*len(reports), rejected=len(controls),
                target_emulated=True, device_execution=False, release_authority=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",required=True,type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    print(json.dumps(qualify(args.seed,args.output),indent=2,sort_keys=True))
