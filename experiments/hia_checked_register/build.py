# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild two pinned HIA tools, cross-check emitted bytes and observe the Core before native use."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "3283b53c172ba555df4c88da03ce45ba69eae7136e3cf24cb3c5e46fd2a9dc8b"
IMAGE = "5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955"
BODY = "8bbb0cc1d16695adb9708be7d23abe3bc29c7c53e262e3388bb428fd5b55ce20"
REG_SOURCE = "3f4a8bbb7cb9a33b822d9cc68e1f11ee0fdc4e42d786db82026fe5b461434d39"
REG_ASM = "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040"
SEED = "5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe"
COMPLETE = "801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e"
LIMITS = "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26"
VM = "aa79a178da8d7211f4c32fdb585ae2915ec65ce107ad9aaaae5b17ba2325f640"
SAMPLE = "e378387af059c30e5c9f15a47333d7584ab04b1b1a59d5c10f74f201a602fa00"
OBJECT = "9026ca9401e045c99ee3cf7766713af5aa41fd0e0f490840ebff1a93f27743dc"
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
    for name in ("root","register","seed","complete"):
        cli.add_argument("--"+name, type=lambda p: Path(p).resolve(strict=True), required=True)
    cli.add_argument("--work",type=Path,required=True)
    cli.add_argument("--reference-object",type=Path)
    args = cli.parse_args()
    root, reg, work = args.root, args.register, args.work.resolve()
    require(not any(p in work.parents for p in (root,reg,HERE)), "separate scratch")
    run = executor(root)
    pinned(args.seed, SEED)
    pinned(args.complete, COMPLETE)
    pinned(root/"tests/test_hia_agent_stdio.py", VM)
    source = pinned(HERE/"check.hepta",SOURCE)
    assembler = pinned(reg/"assemble.hepta",REG_SOURCE)
    sample = pinned(reg/"saturate.reg",SAMPLE)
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
    subject = executable(work/"hia-reg", known, REG_ASM)
    obj = run(subject,sample)
    require(digest(obj)==OBJECT, "original assembly")
    if args.reference_object:
        require(pinned(args.reference_object,OBJECT)==obj,"reference object mismatch")
    (work/"saturate.o").write_bytes(obj)
    wire = sample.split(b"\n",1)[0]+b"\n"+obj
    meta = FRAME.pack(b"HIAOKR01",2,13,600,11,4,193,1)

    from tests.test_hia_agent_stdio import vm_window
    cases = [(wire,664,664,0,meta),(wire,664,664,64,obj[:32]),(wire,664,664,632,obj[-32:]),
             (wire,663,0xfffffffe,0,b"\xa5"*64),(wire[:-1],664,0xffffffff,0,b"\xa5"*64),
             (wire.replace(b" 2 ",b" 1 ",1),664,0xffffffff,0,b"\xa5"*64)]
    for data,capacity,rc,start,window in cases:
        code,out = vm_window(HERE/"check.hepta",data,capacity=capacity,start=start,count=len(window),
                             schema="hepta.hia.program.v9")
        require((code,out)==(rc,window),"Core VM readback")
    checker = executable(work/"hia-reg-check",image,IMAGE)
    receipt = run(checker,wire)
    require(receipt==meta+obj, "checker readback")
    for data,_,status,_,_ in cases:
        if status==0xffffffff:
            run(checker,data,2)
    (work/"saturate.checked").write_bytes(receipt)
    print(json.dumps(dict(compiler_inputs=[SEED,COMPLETE], checker_source=SOURCE, checker_image=IMAGE,
                          checker_bytes=len(image), raw=BODY, register_source=REG_SOURCE,
                          register_assembler=REG_ASM, sample_object=OBJECT, sample_receipt=digest(receipt),
                          sample_object_reproduced=True, wrapper_matches=True, vm_windows=len(cases),
                          sample_elf_bytes=len(obj), sample_text_bytes=11, sample_instructions=4,
                          application_objects_executed=False), sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
