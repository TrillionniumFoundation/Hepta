"""Rebuild the single sum AAR from the pinned HIA ARM64 tools and a Java 8 class."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from qualify_jni import (checked, pin, sdk, REPORT, NDK, LEAF, JAVA, SEEDS, TOOLS, PINS,
                         reader, build_tools, invoke, need, src)

SUM = "9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d"
AAR = "0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8"


def build(seed,qemu,java,folder):
    checked(qemu,TOOLS["qemu"])
    checked(java,JAVA)
    prior = json.loads(checked(LEAF/"observation.json",REPORT))["rows"][0]
    ndk = json.loads(checked(HERE/"ndk.json",NDK))
    checked(HERE/"android_reference.py",ndk["script"])
    for name,digest in PINS.items():
        checked(HERE/name,digest)
    source = checked(src.ROOT/"experiments/hia_assembler_android/sum.hepta",SUM)
    need(src.asm.assemble_program(source).sha256==prior["core"] and prior["plan"]=="a+b","sum Core")
    compiler = checked(seed,SEEDS["status"])
    linker,producer = build_tools(compiler,qemu,folder)
    obj = invoke(producer,qemu,b"a+b:combine",folder)
    need(pin(obj)==prior["fold"]["object_sha256"],"same folded object")
    image = invoke(linker,qemu,obj,folder)
    result = reader.verify(source,obj,image,"fold")
    need(result["queries"]==prior["fold"]["queries"] and result["library"]==ndk["rows"][1]["library"],
         "all function obligations and NDK identity")
    def run(*args):
        p = subprocess.run(args,cwd=folder,env={"PATH":"","HOME":str(folder),"TMPDIR":str(folder)},
                           stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
        need(not p.returncode and not p.stdout and not p.stderr,"Java compilation")
    bytecode,metadata = sdk.classes(folder,2,run,[java,"-m","jdk.compiler/com.sun.tools.javac.Main",
                                                 "-source","8","-target","8","-Xlint:-options"])
    need(metadata=={k:v for k,v in ndk["types"]["2"].items() if k!="dex"},"Java descriptor and ABI")
    archive = sdk.package(image,bytecode)
    need(pin(archive)==AAR==ndk["rows"][1]["aar"],"exact NDK AAR")
    with ZipFile(BytesIO(archive)) as f:
        need(f.read(sdk.LIBRARY)==image,"packaged JNI library")
    return archive


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("seed","qemu","java","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-jni-example-") as tmp:
        data = build(args.seed,args.qemu.resolve(strict=True),args.java.resolve(strict=True),Path(tmp))
    with args.out.open("xb") as f:
        f.write(data)
    print(pin(data),len(data))
