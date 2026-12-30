# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild two pinned HIA tools, cross-check emitted bytes and observe the Core before native use."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "3e78b8d896dd1bb39648f7eaee41fc5ae3b1272d90038eddfba86da003e62324"
IMAGE = "662850c71fe81983ea50286b0c3238ba8181bc71dcc933db9c0f2dbc5a412e9f"
BODY = "e5410ab04ffd18fd916696f321751d895f87f9da8dc3026e3f7dd57b745e1f17"
REG_SOURCE = "c955ccd2669fb1ed7d662fe8029d1c6416be3ff0b1584f5c7a6b5ca0f8c36908"
REG_ASM = "f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764"
SEED = "5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe"
COMPLETE = "801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e"
LIMITS = "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26"
VM = "aa79a178da8d7211f4c32fdb585ae2915ec65ce107ad9aaaae5b17ba2325f640"
SAMPLE = "e378387af059c30e5c9f15a47333d7584ab04b1b1a59d5c10f74f201a602fa00"
OBJECT = "b48d5376e1bafeffee22ccedd949329796385797e35bba7968272387ab567cbf"
STAGE = "eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
AARCH64 = "00bf529088320f20e7c64e2b94a54918e23df138c83e5e26662a367b574a959b"
X64_SOURCE = "3283b53c172ba555df4c88da03ce45ba69eae7136e3cf24cb3c5e46fd2a9dc8b"
X64_ON_ARM = "87fb8e05821cfa74b348460aee0930c9cc0c708569caf49c6468891e6888ffee"
FRAME = struct.Struct("<8s7Q")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, pin):
    require(path.is_file() and not path.is_symlink(), path.name)
    raw = path.read_bytes()
    require(digest(raw)==pin, "different "+path.name)
    return raw


def executor(root):
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    require(not any(key.startswith("HEPTA_HIA_") for key in os.environ), "clear host selectors")
    directory = root/"experiments/hia_x64_allocator"
    pinned(directory/"limits.py", LIMITS)
    sys.path.insert(0,str(directory))
    from limits import limited

    def run(tool, payload, status=0):
        result = limited(tool, payload, build=True, mib=128)
        require(result.returncode==status and not result.stderr and bool(result.stdout)==(status==0),
                (tool.name,digest(payload),result.returncode,status))
        return result.stdout
    return run


def executable(path, data, pin):
    require(digest(data)==pin, path.name)
    with path.open("xb") as stream:
        stream.write(data)
    path.chmod(0o500)
    return path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root","register","x64","seed","complete"):
        cli.add_argument("--"+name, type=lambda p: Path(p).resolve(strict=True), required=True)
    cli.add_argument("--work",type=Path,required=True)
    cli.add_argument("--arm-stage",type=Path)
    cli.add_argument("--x64-proof",type=Path,default=HERE.parent/"hia_checked_register")
    args = cli.parse_args()
    root, reg, work = args.root, args.register, args.work.resolve()
    require(not any(p in work.parents for p in (root,reg,HERE)), "separate scratch")
    run = executor(root)
    pinned(args.seed, SEED)
    pinned(args.complete, COMPLETE)
    pinned(root/"tests/test_hia_agent_stdio.py", VM)
    source = pinned(HERE/"check.hepta",SOURCE)
    assembler = pinned(reg/"assemble.hepta",REG_SOURCE)
    sample = pinned(args.x64/"saturate.reg",SAMPLE)
    sys.path.insert(0,str(HERE))
    from generate import generate
    require(generate(root)==source, "source regeneration")

    def assemble(data, pin):
        image = run(args.seed,data)
        require(digest(image)==pin and run(args.complete,data)==image, "native build mismatch")
        return image
    known = assemble(assembler,REG_ASM)
    image = assemble(source,IMAGE)
    body = assemble(source.replace(b" selfhost_exec\n",b" pipeline_native\n",1),BODY)
    expected = bytearray(known[:542]+body)
    struct.pack_into("<QQ",expected,96,len(expected),len(expected))
    require(expected==image,"unexpected executable wrapper")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    subject = executable(work/"hia-reg-arm64", known, REG_ASM)
    obj = run(subject,sample)
    require(digest(obj)==OBJECT, "original assembly")
    (work/"saturate.o").write_bytes(obj)
    wire = sample.split(b"\n",1)[0]+b"\n"+obj
    meta = FRAME.pack(b"HIAOKR01",2,13,640,20,5,515,1)

    from tests.test_hia_agent_stdio import vm_window
    cases = [(wire,704,704,0,meta),(wire,704,704,64,obj[:32]),(wire,704,704,672,obj[-32:]),
             (wire,703,0xfffffffe,0,b"\xa5"*64),(wire[:-1],704,0xffffffff,0,b"\xa5"*64),
             (wire.replace(b" 2 ",b" 1 ",1),704,0xffffffff,0,b"\xa5"*64)]
    for data,capacity,rc,start,window in cases:
        code,out = vm_window(HERE/"check.hepta",data,capacity=capacity,start=start,count=len(window),
                             schema="hepta.hia.program.v9")
        require((code,out)==(rc,window),"Core VM readback")
    checker = executable(work/"hia-reg-arm64-check",image,IMAGE)
    receipt = run(checker,wire)
    require(receipt==meta+obj, "checker readback")
    for data,_,status,_,_ in cases:
        if status==0xffffffff:
            run(checker,data,2)
    (work/"saturate.checked").write_bytes(receipt)
    arm = None
    if args.arm_stage:
        # Independently reconstruct the entire ARM image before launching the verifier.
        stage = args.arm_stage.resolve(strict=True)
        pinned(stage, STAGE)
        sys.path[:0] = [str(root/"experiments/hia_v9_arm64"), str(root/"experiments/hia_a64_cli")]
        import qualify
        import cli_seed
        import cli as reference
        expected, text = reference.product(source)
        p = subprocess.run(["qemu-aarch64", stage], input=source, capture_output=True, timeout=15)
        require(p.returncode == 0 and not p.stderr and p.stdout == expected, "AArch64 build")
        acheck = executable(work/"arm-host-check", p.stdout, AARCH64)
        p = subprocess.run(["qemu-aarch64", acheck], input=wire, capture_output=True, timeout=10)
        require(p.returncode == 0 and not p.stderr and p.stdout == receipt, "AArch64 readback")
        arm = dict(stage=STAGE, checker=AARCH64, text=digest(text), bytes=len(expected))
        other = pinned(args.x64_proof/"check.hepta", X64_SOURCE)
        expected, text = reference.product(other)
        p = subprocess.run(["qemu-aarch64",stage], input=other, capture_output=True, timeout=15)
        require(p.returncode == 0 and not p.stderr and p.stdout == expected, "x64 check on ARM")
        executable(work/"arm-host-check-x64",p.stdout,X64_ON_ARM)
        arm["x64_checker"] = X64_ON_ARM
        arm["x64_text"] = digest(text)
    print(json.dumps(dict(arm_host=arm, compiler_inputs=[SEED,COMPLETE], checker_source=SOURCE, checker_image=IMAGE,
                          checker_bytes=len(image), raw=BODY, register_source=REG_SOURCE,
                          register_assembler=REG_ASM, sample_object=OBJECT, sample_receipt=digest(receipt),
                          sample_object_reproduced=True, wrapper_matches=True, vm_windows=len(cases),
                          sample_elf_bytes=len(obj), sample_text_bytes=20, sample_instructions=5,
                          application_objects_executed=False), sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
