"""Use only the bundled, digest-checked examples and a trusted local toolchain."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
X86, ARM, ANDROID, MAC, IOS = TARGETS = (
    "x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
    "arm64-apple-macos13", "arm64-apple-ios16.0")
PROGRAMS = {"scalar":"shift","flow":"flow_exchange","buffer":"fold_bytes","mutable":"copy_slice"}
# Explicitly freestanding. Real SDKs and libc headers are outside this run.
STDINT = """
#ifndef KIT_TEST_INTEGER_TYPES
#define KIT_TEST_INTEGER_TYPES
typedef __UINT8_TYPE__ uint8_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;
#define UINT64_C(x) x##ULL
#define UINTPTR_MAX __UINTPTR_MAX__
#endif
"""


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def replay(args, work):
    kit = args.kit
    cli = kit/"hia-portable"
    env = dict(LC_ALL="C", PATH="/usr/bin:/bin", TMPDIR=str(work),
               LD_LIBRARY_PATH=os.environ.get("LD_LIBRARY_PATH",""))

    def run(*cmd, data=b"", reject=False, cwd=work):
        rc = subprocess.run(cmd, input=data, cwd=cwd, capture_output=True, env=env, timeout=60)
        if reject:
            check(rc.returncode != 0 and not rc.stdout, ("accepted malformed request", cmd))
        else:
            check(rc.returncode == 0, (str(cmd[0]), rc.returncode, rc.stderr[:240]))
        return rc.stdout

    run("sha256sum", "--check", "--quiet", "--strict", "SHA256SUMS", cwd=kit)
    run(cli, "--verify")
    advertised = json.loads(run(cli, "--describe"))
    check(advertised == json.loads((kit/"profiles.json").read_bytes()), "profile data")
    check(tuple(advertised["targets"]) == TARGETS, "target list")
    records = {}
    products = work/"objects"
    run(kit/"examples.sh", products)
    for p, symbol in PROGRAMS.items():
        source = (kit/"examples"/(p+".hepta")).read_bytes()
        run("sha256sum", "--check", "--strict", "--quiet", "SHA256SUMS", cwd=products/p)
        report = json.loads((products/p/"manifest.json").read_bytes())
        check(report["interface"]["name"] == symbol and report["source_sha256"] == sha(source),
              "metadata")
        check(set(report["targets"]) == set(TARGETS), "complete target set")
        run(cli, "build", "--profile", p, "--target", ARM, "--target", IOS,
            "--out", work/p, "-", data=source)
        for t in (ARM, IOS):
            obj = (work/p/t/(symbol+".o")).read_bytes()
            check(sha(obj) == report["files"][t+"/"+symbol+".o"], "stdin disagreement")
        records[p] = report
    source = (kit/"examples/mutable.hepta").read_bytes()
    output = work/"refused"
    def refuse(*flags, raw=source):
        run(cli, "build", *flags, "--out", output, data=raw, reject=True)
        check(not output.exists(), "partial publication")

    pair = ["--profile", "mutable", "--target", IOS]
    refuse("--profile", "mutable")
    refuse("--target", IOS)
    refuse("--profile", "mutable", "--target", "auto")
    refuse(*pair, "--target", IOS)
    refuse(*pair, "--all-targets")
    refuse("--profile", "scalar", "--target", X86)
    refuse("--profile", "buffer", "--target", ARM)
    refuse(*pair, raw=b"")
    refuse(*pair, raw=b"x"*65537)
    refuse(*pair, raw=source.replace(b"output:mutbuf", b"output:readbuf"))
    refuse(*pair, raw=source.replace(b"copy_slice", b"switch"))
    refuse(*pair, raw=source.replace(b"copy_slice", b"x__y"))
    refuse(*pair, raw=source.replace(b"copy_range(output,input", b"copy_range(input,input"))
    output.mkdir()
    (output/"keep").write_bytes(b"same")
    run(cli, "build", *pair, "--out", output, data=source, reject=True)
    check(list(output.iterdir()) == [output/"keep"] and (output/"keep").read_bytes() == b"same",
          "existing output changed")
    damaged = work/"damaged"
    shutil.copytree(kit, damaged)
    altered = damaged/"libexec"/"mutable"
    altered.chmod(0o700)
    with altered.open("ab") as stream:
        stream.write(b"\x00")
    run(damaged/"hia-portable", "--verify", reject=True)
    run(damaged/"hia-portable", "build", *pair, "--out", work/"bad", data=source, reject=True)
    check(not (work/"bad").exists(), "accepted changed image")
    sdk = work/"shim"
    sdk.mkdir()
    (sdk/"stdint.h").write_text(STDINT)
    includes = ["-I"+str(products/p/"include") for p in PROGRAMS]
    links = {}
    for target in TARGETS:
        triple = ("aarch64-linux-android24" if target == ANDROID else target)
        code = [products/p/target/(name+".o") for p,name in PROGRAMS.items()]
        flags = ["--target="+triple,"-O2","-ffreestanding","-nostdinc","-I"+str(sdk),*includes,
                 "-fno-builtin","-fno-ident","-fno-stack-protector","-fno-unwind-tables",
                 "-fno-asynchronous-unwind-tables","-Wall","-Wextra","-Werror"]
        run(args.llvm_bin/"clang",*flags,"-std=c11","-fPIC","-c",kit/"examples"/"caller.c","-o","caller.o")
        run(args.llvm_bin/"clang++",*flags,"-std=c++17","-x","c++","-fsyntax-only",kit/"examples"/"caller.c")
        out = work/"image"
        if target in (IOS, MAC):
            platform, v = ("ios","16.0") if target == IOS else ("macos","13.0")
            run(args.llvm_bin/"ld64.lld","-dylib","-arch","arm64","-platform_version",platform,v,v,
                "-no_adhoc_codesign","-install_name","@rpath/libhia_example.dylib","-o",out,"caller.o",*code)
            data = out.read_bytes()
            check(struct.unpack_from("<IIII", data) == (0xfeedfacf,0x100000c,0,6), "Apple dylib")
            pos, commands = 32, {}
            for _ in range(struct.unpack_from("<I",data,16)[0]):
                ident, length = struct.unpack_from("<II",data,pos)
                commands[ident] = pos
                pos += length
            check(struct.unpack_from("<II",data,commands[50]+8) ==
                  ((2,16<<16) if target == IOS else (1,13<<16)) and 0x1d not in commands,
                  "Apple platform")
        else:
            if target == ANDROID:
                opts = ["-shared","-Bsymbolic-functions","-z","defs","-z","now"]
            else:
                run(args.llvm_bin/"clang","--target="+triple,"-c",kit/"examples"/"start.S","-o","start.o")
                opts = ["-static","-e","_start","start.o"]
            run(args.llvm_bin/"ld.lld","-z","noexecstack","--build-id=none",*opts,
                "-o",out,"caller.o",*code)
            data = out.read_bytes()
            check(struct.unpack_from("<HH",data,16) ==
                  (3 if target==ANDROID else 2, 62 if target==X86 else 183), "ELF kind")
        check(all((s+"\0").encode() in data for s in (*PROGRAMS.values(),"kit_example")), "linked symbols")
        row = dict(sha256=sha(data), bytes=len(data), linked=True, execution=None)
        if target in (X86,ARM):
            cmd = [out] if target==X86 else [args.qemu,out]
            check(not run(*cmd), "unexpected test output")
            row["execution"] = "Linux native" if target==X86 else "QEMU user Linux"
            row["exit"] = 0
        links[target] = row
    return dict(kit_manifest_sha256=sha((kit/"SHA256SUMS").read_bytes()), examples=records,
                links=links, freestanding_integer_shim=True, sdk=False, device=False,
                malformed_builds=13, existing_directory_preserved=True, changed_tool_refused=True,
                qemu=run(args.qemu,"--version").decode().splitlines()[0],
                clang=run(args.llvm_bin/"clang","--version").decode().splitlines()[0])


def main():
    p = argparse.ArgumentParser()
    for name in ("kit","llvm-bin","qemu"):
        p.add_argument("--"+name, required=True, type=Path)
    args = p.parse_args()
    for key, value in vars(args).items():
        setattr(args,key,value.resolve(strict=True))
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(replay(args,Path(tmp)),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
