"""Build local Linux x86-64 and QEMU AArch64 controls from the same offline kit packet."""
import argparse
import json
from pathlib import Path
import sys
import shutil
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE, collect, flags, inputs, need, runner, setup, sha


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    opts = p.parse_args()
    files, code = inputs(opts.packet)
    opts.out.mkdir(mode=0o700)
    report = {}
    with tempfile.TemporaryDirectory(prefix="hia-controls-") as tmp:
        work = setup(tmp,files)
        (work/"console.c").write_bytes((HERE/"console.c").read_bytes())
        run = runner(work)
        for target in ("linux-x64","qemu-arm64"):
            arm = target=="qemu-arm64"
            options = ["--target=aarch64-linux-gnu","-ffreestanding","-DHIA_FREESTANDING",
                       "-fno-stack-protector","-fno-builtin","-fuse-ld=lld","-nostdlib","-static",
                       "-Wl,-e,_start"] if arm else []
            run("clang",*options,*flags(target),"console.c","probe.c","linux.o" if arm else "host.o",
                "-o",target)
            image = (work/target).read_bytes()
            if arm:
                need(image.count(code)==1,"ARM machine code absent or duplicated")
            launch = ["qemu-aarch64",work/target] if arm else [work/target]
            raw = run(*launch,*collect.CODES)
            collect.check_batch(raw,target)
            for bad in ("","0123456789abcdeG","0123456789abcdeff"):
                need(run(*launch,bad,expected=3)==b"","negative returned a receipt")
            row = raw.splitlines()[0]+b"\n"
            (opts.out/(target+".json")).write_bytes(row)
            report[target]=dict(image=sha(image),receipts=sha(raw),checks=len(collect.CODES)*9,
                                rejected=3,arm64_text=collect.ARM64 if arm else None)
        jdk = Path(shutil.which("javac")).resolve().parent.parent
        for name in ("AppKernel.java","Desktop.java","bridge.c"):
            (work/name).write_bytes((HERE/name).read_bytes())
        run("clang",*flags("linux-jni"),"-shared","-fPIC","-I",jdk/"include","-I",jdk/"include/linux",
            "-Wl,-z,defs","probe.c","bridge.c","host.o","-o","libhia_example.so")
        run(jdk/"bin/javac","-J-XX:-UsePerfData","-J-Duser.home="+str(work),"--release","8",
            "-d",".","AppKernel.java","Desktop.java")
        raw = run(jdk/"bin/java","-XX:-UsePerfData","-Duser.home="+str(work),
                  "-Djava.io.tmpdir="+str(work),"-Djava.library.path="+str(work),"-cp",".",
                  "io.hepta.portable.Desktop",*collect.CODES)
        collect.check_batch(raw,"linux-jni")
        (opts.out/"linux-jni.json").write_bytes(raw.splitlines()[0]+b"\n")
        report["linux-jni"]=dict(image=sha((work/"libhia_example.so").read_bytes()),receipts=sha(raw),
                                 checks=9*len(collect.CODES),rejected=7,arm64_text=None)
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
