"""Build and recheck the linked AArch64 Android runner. No runtime or device operations."""
import argparse
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from images import load,body,digest,require,header,symbols,CORE,SOURCE

RELEASE="28.2.13676358"
PIN="00fe8d23e58ea1b27078698de769bdb538b913b598cb3b2e6c57e55a7a8cdde9"
NAMES={"cpp_neon","cpp_scalar","hia_neon","hia_scalar","rust_swar","rust_scalar"}


def check_pie(raw,fixtures):
    sections,entry,ph,ps,pn=header(raw,3)
    require(entry and ps==56 and 1<=pn<=64,"invalid executable")
    program=[struct.unpack_from("<IIQQQQQQ",raw,ph+i*ps) for i in range(pn)]
    loads=[p for p in program if p[0]==1]
    require(loads and all(p[7]>=16384 and p[1]&3!=3 and p[2]%p[7]==p[3]%p[7]
            and p[2]+p[5]<=len(raw) for p in loads),"load permissions or alignment")
    require([raw[p[2]:p[2]+p[5]] for p in program if p[0]==3]==[b"/system/bin/linker64\0"],"Android linker")
    require([p[1] for p in program if p[0]==0x6474e551]==[6],"stack permissions")
    found={}
    for key,info,idx,address,n in symbols(raw,sections):
        if key not in NAMES:
            continue
        require(key not in found and info&15==2 and n>0 and 0<idx<len(sections),"bad entry")
        mapping,=[p for p in loads if p[1]==5 and p[3]<=address<=p[3]+p[5]-n]
        off=mapping[2]+address-mapping[3]
        require(off==sections[idx][4]+address-sections[idx][3],"wrong section map")
        code=raw[off:off+n]
        if key in fixtures:
            require(code==body(fixtures[key],key),"linked instructions changed: "+key)
        found[key]={"offset":off,"bytes":n,"sha256":digest(code)}
    require(set(found)==NAMES and len({v["offset"] for v in found.values()})==6,"missing or aliased controls")
    return {"sha256":digest(raw),"bytes":len(raw),"linked":found,"minimum_load_alignment":min(p[7] for p in loads)}


def fixtures():
    require(digest((HERE/"objects.json").read_bytes())==PIN,"unexpected object bundle")
    return load()


def default_ndk():
    if os.getenv("ANDROID_NDK_HOME"):
        return Path(os.environ["ANDROID_NDK_HOME"])
    root=Path.home()/("Library/Android/sdk" if platform.system()=="Darwin" else "Android/Sdk")
    return Path(os.getenv("ANDROID_SDK_ROOT",root))/"ndk"/RELEASE


def build(ndk,out,api):
    require(26<=api<=35 and out.parent.is_dir() and not out.exists() and not out.is_symlink(),"output path or API")
    host={"Linux":"linux-x86_64","Darwin":"darwin-x86_64"}[platform.system()]
    tools=ndk.resolve()/"toolchains/llvm/prebuilt"/host/"bin"
    objects=fixtures()
    common=["--target=aarch64-linux-android"+str(api),"-O3","-march=armv8-a","-fPIE","-fno-lto"]
    commands=[
      ["clang++",*common,"-std=c++17","-fno-exceptions","-fno-rtti","-c","controls.cc","-o","cpp.o"],
      ["clang",*common,"-std=c11","-c","runner.c","-o","main.o"],
      ["clang",*common,"-fuse-ld=lld","-pie","-Wl,-z,noexecstack,-z,max-page-size=16384,--icf=none",
       "main.o","cpp.o",*(k+".o" for k in sorted(objects)),"-o","probe"]]
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        tmp=Path(work)
        for key,value in objects.items():
            (tmp/(key+".o")).write_bytes(value)
        for src in ("controls.cc","runner.c"):
            (tmp/src).write_bytes((HERE/src).read_bytes())
        for exe,*args in commands:
            subprocess.run([tools/exe,*args],cwd=tmp,check=True,timeout=120)
        raw=(tmp/"probe").read_bytes()
        report=check_pie(raw,objects)
        for key in objects:
            offset=report["linked"][key]["offset"]
            bad=bytearray(raw)
            bad[offset]^=1
            try:
                check_pie(bytes(bad),objects)
            except ValueError:
                continue
            raise ValueError("changed code admitted")
        with out.open("xb") as f:
            f.write(raw)
        out.chmod(0o700)
    require(out.read_bytes()==raw,"output changed")
    report.update(api=api,ndk=(ndk/"source.properties").read_text().splitlines(),commands=commands,
                  core_sha256=CORE,source_sha256=SOURCE,bundle_sha256=PIN,negative_mutations=4,
                  abi="arm64-v8a",device_execution=False,
                  sources={n:digest((HERE/n).read_bytes()) for n in ("runner.c","controls.cc","rust_scalar.rs","rust_swar.rs")},
                  compiler=subprocess.check_output([tools/"clang","--version"],text=True).splitlines()[0])
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--ndk",type=Path,default=default_ndk())
    p.add_argument("--api",type=int,default=26)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(build(args.ndk,args.output.absolute(),args.api),sort_keys=True,indent=2))
