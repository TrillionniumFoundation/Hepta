# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Repeat the COFF checker and producer on Linux AArch64 (QEMU user mode)."""
import json
import os
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify as suite
from verify import digest,need,pin,run

STAGE="eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
DENSE="cf7b014019f1ff9108b55960fe2da0d2c7dc988142150a0d64d0bb9f6d84cada"
IMAGES={
    "a-check":"00313963c4d777773d8f72e875dabcc5f6c9732421274b14f27a92e6716bd3d3",
    "a-win":"500fb883eb04c669f96a4e6a0e5b63ff80df20a5383109a2579ccf665072accf",
}

def dense(raw):
    front,*parts=raw.split(b"\nfn ")
    result=[front]
    pattern=rb"\bv[0-9]+\b"
    for item in parts:
        ids=sorted(set(re.findall(pattern,item)),key=lambda k:int(k[1:]))
        names={k:f"v{i}".encode() for i,k in enumerate(ids)}
        original={v:k for k,v in names.items()}
        new=re.sub(pattern,lambda m:names[m[0]],item)
        if re.sub(pattern,lambda m:original[m[0]],new)!=item:
            raise ValueError("SSA round trip")
        need(len(names)<=2240,"slot limit")
        need(not re.search(rb'"[^"\n]*\bv[0-9]+\b[^"\n]*"',item),"unexpected string")
        result.append(new)
    return b"\nfn ".join(result)


# Keep the two upstream modules named fixtures in separate interpreters.
ORACLE="""
from pathlib import Path
import sys,struct
root=Path(sys.argv[1])
base=root/"experiments"
sys.path[:0]=[str(base/"hia_v9_arm64"),str(base/"hia_a64_cli"),str(root)]
import qualify,cli_seed,cli
image,text=cli.product(sys.stdin.buffer.read())
sys.stdout.buffer.write(struct.pack("<Q",len(image))+image+text)
"""


def main(root,seed,command,stage):
    pin(stage,STAGE)
    base=root/"experiments"
    win=base/"hia_win64_coff"
    reg=base/"hia_register_x64"
    for file,key in (
        (reg/"register_check.py","17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8"),
        (reg/"check.py","1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862"),
        (win/"fixtures.py","738cf8e52e314bed1f1d388007bf3779954cafa55dc5e6c9b023b86839c7d516"),
    ):
        pin(file,key)
    suite.prepare(root,seed,command)
    sys.path[:0]=[str(win),str(reg),str(root)]
    from fixtures import parts
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    original=pin(win/"assemble.hepta",suite.TOOLS["win"][1])
    source=dense(original)
    need(digest(source)==DENSE,"renumbered source")
    for code in (original,source):
        need(render_assembly(assemble_program(code)).encode()==code,"canonical text")
    # This is a separate control. Always build the stated dense-SSA variant
    # of the producer and the original source of the checker.
    run(["qemu-aarch64",stage],original,75)
    sizes={}
    for name,raw in (("a-check",pin(HERE/"check.hepta",suite.SOURCE)),("a-win",source)):
        record=run([sys.executable,"-IB","-c",ORACLE,root],raw)
        n,=struct.unpack_from("<Q",record)
        expected,text=record[8:8+n],record[8+n:]
        image=run(["qemu-aarch64",stage],raw)
        need(expected==image and digest(image)==IMAGES[name],"AArch64 image "+name)
        Path(name).write_bytes(image)
        Path(name).chmod(0o500)
        sizes[name]=dict(image_bytes=len(image),text_bytes=len(text),text_sha256=digest(text))
    checker=["qemu-aarch64","./a-check"]
    fixed={}
    count=0
    ledger=suite.sha256()
    for group,raw in suite.positive(reg):
        name,_,_=parts(raw)
        header=raw.splitlines(keepends=True)[0]
        obj=run(["qemu-aarch64","./a-win"],raw)
        need(obj==run(["./win"],raw),"producer host mismatch "+name)
        checked=run(checker,header+obj)
        need(checked==run([command],header+obj) and checked[64:]==obj,"checker host mismatch "+name)
        if group=="fixed":
            images={t:run(["./"+t],raw) for t in ("a64","sysv")}
            fixed[name]=(header,dict(win=obj,**images))
        ledger.update(struct.pack("<Q",len(checked))+checked)
        count+=1
    need(count==400 and len(fixed)==20,"fixtures")
    negatives=suite.controls(checker,fixed,75)
    return dict(format="hia-win64-checked-register-arm-host.v1",
                emulator=run(["qemu-aarch64","--version"]).decode().splitlines()[0],
                raw_producer_refusal=75,producer_alpha_source=digest(source),
                images=IMAGES,sizes=sizes,stage=STAGE,unchanged_checker_source=suite.SOURCE,
                objects_and_receipts_equal=count,receipt_stream=ledger.hexdigest(),
                rejected=len(negatives["rejected"]),application_objects_executed=False)


if __name__=="__main__":
    if len(sys.argv)!=5 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("python -IB arm_host.py ROOT SEED X86_CHECKER STAGE")
    paths=[Path(p).resolve(strict=True) for p in sys.argv[1:]]
    home=Path.cwd()
    with TemporaryDirectory(dir=home) as tmp:
        try:
            os.chdir(tmp)
            report=main(*paths)
        finally:
            os.chdir(home)
    print(json.dumps(report,sort_keys=True,indent=2))
