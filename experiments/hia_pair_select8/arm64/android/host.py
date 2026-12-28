"""Linux cross-link test and separate host PIE and JNI checks. No SDK or hardware required."""
import argparse
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build
import image
import runner
import verify
import verify_runner
from image import require, digest
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_pair8 import build_pair8


def command(args,cwd):
    return subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          timeout=120,text=True)


def java_host(work):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 only")
    java = ["java","-XX:-UsePerfData"]
    build.call([*java,"-m","jdk.compiler/com.sun.tools.javac.Main","-Xlint:-options",
                "-source","8","-target","8","-h",".","-d",".",HERE/"PairSmoke.java"],work)
    build.declarations((work/"org_hepta_pair_PairSmoke.h").read_text())
    objects = []
    for key,item in runner.objects("x86_64").items():
        result = build_pair8(assemble_program(item["source"]))
        require(result.object_bytes == item["original"] and result.text_bytes == item["code"],
                "wrong x86 HIA object")
        obj = f"host-{key}.o"
        (work/obj).write_bytes(item["renamed"])
        objects.append(obj)
    build.call(["gcc","-std=c11","-Wall","-Wextra","-Werror","-O2","-fPIE","-pie",
                HERE/"runner.c",*objects,"-o","hostpie"],work)
    result = command(["./hostpie"],work)
    require(result.returncode == 0 and not result.stderr, "failed host PIE")
    probe = json.loads(result.stdout)
    require(probe == verify_runner.oracle(), "independent checksum mismatch")
    # SysV passes the JNI integers in EDX and ECX after JNIEnv* and jclass.
    lines = [".text"]
    for key in image.KEYS:
        name = image.PREFIX+key
        lines.extend((f".hidden hia_p{key}",f".global {name}",f".type {name},@function",
                      name+":","movl %edx,%edi","movl %ecx,%esi",f"jmp hia_p{key}",f".size {name},.-{name}"))
    source = "\n".join(lines)+"\n"
    good = None
    for negative in (False,True):
        asm = source.replace("jmp hia_p0200","jmp hia_p0201") if negative else source
        (work/"host.s").write_text(asm)
        build.call(["gcc","-shared","-nostdlib","-Wl,-z,noexecstack,-z,defs",
                    "-o",image.LIB,"host.s",*objects],work)
        run = command([*java,"-Xcheck:jni","-Djava.library.path=.","-cp",".","org.hepta.pair.PairSmoke"],work)
        if negative:
            require(run.returncode != 0 and "selector 4 failed" in run.stderr, "wrong host route went unnoticed")
        else:
            expected = "selectors=12 calls=789504 refused=2 checksum="+probe["checksum"].lstrip("0")
            require(run.returncode == 0 and run.stdout.strip() == expected, "host JNI failed: "+run.stderr)
            good = run.stdout.strip()
    return {"runtime":command([*java,"--version"],work).stdout.splitlines()[0],
            "target":"x86_64-linux-gnu","result":good,"wrong_route_refused":True, "host_pie":probe}


def check_fixtures(work,lld,so):
    # No C runtime or main function here. Never execute these layout-only images.
    reports = {}
    for abi in runner.TARGETS:
        names = []
        for key,row in runner.objects(abi).items():
            name = key+".o"
            (work/name).write_bytes(row["renamed"])
            names.append(name)
        build.call([lld.resolve(),"-flavor","gnu","-pie","--dynamic-linker=/system/bin/linker64",
                    "-e","hia_p0000","-z","noexecstack","-z","max-page-size=16384",
                    "-o","inspect",*names],work)
        result = verify_runner.verify((work/"inspect").read_bytes(),abi)
        reports[abi] = {"leaf_proofs":len(result["matched"]),
                        "changed_bit_refusals":result["changed_bit_refusals"]}
    # Test ZIP layout independently of Android SDK packaging or DEX parsing.
    archive = work/"layout.zip"
    for test in ("good","unaligned","changed","wrong-abi"):
        with zipfile.ZipFile(archive,"w") as z:
            name = "lib/"+("x86_64" if test == "wrong-abi" else "arm64-v8a")+"/"+image.LIB
            item = zipfile.ZipInfo(name)
            if test != "unaligned":
                size = 16384-30-len(name)-4
                item.extra = struct.pack("<HH",0xbeef,size)+bytes(size)
            z.writestr(item,so if test != "changed" else so[:-1]+b"!")
            z.writestr("AndroidManifest.xml",b"fixture")
            z.writestr("classes.dex",b"fixture")
        try:
            build.packaged(archive,so)
        except ValueError:
            require(test != "good","rejected correct ZIP alignment")
        else:
            require(test == "good","accepted wrong ZIP layout")
    return {"pie_layout_only":reports,"zip_layout_refusals":3,"fixture_execution":False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--llvm",type=Path,required=True)
    p.add_argument("--lld",type=Path,required=True,help="path to rust-lld")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        arm, host = work/"arm",work/"host"
        arm.mkdir()
        host.mkdir()
        fixtures = image.subjects()
        linked = build.link(arm,fixtures,llvm=args.llvm,lld=args.lld)
        result = verify.prove((arm/image.LIB).read_bytes(),fixtures)
        require(result["elf"] == linked,"ELF drift")
        result.update(link="Linux LLVM integrated assembler and rust-lld",ndk_used=False,apk_built=False,
                      fixtures=check_fixtures(work,args.lld,(arm/image.LIB).read_bytes()),
                      jni_host=java_host(host), llvm_sha256=digest(args.llvm.read_bytes()),
                      lld_sha256=digest(args.lld.read_bytes()),
                      sources_sha256={p.name:digest(p.read_bytes()) for p in sorted(HERE.iterdir())
                                      if p.suffix in {".py",".java",".xml",".c"}})
        print(json.dumps(result,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
