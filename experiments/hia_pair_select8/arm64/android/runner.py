"""Build a temporary Android shell PIE, without any APK or installation."""
import argparse
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import image
from image import digest, require

TARGETS = {"arm64-v8a":("aarch64",183,12), "x86_64":("x86_64",62,8)}


def objects(abi):
    result = image.subjects()
    if abi == "x86_64":
        from hepta.hia_machine_elf import write_elf_object
        for key,row in result.items():
            code = bytes.fromhex(row["x64"]["body"])
            obj = write_elf_object(code,[{"name":"calculate","offset":0,"size":8,"global":True}],[])
            require(digest(obj) == row["x64"]["object_sha256"] and digest(code) == row["x64"]["text_sha256"],
                    "wrong x86-64 original")
            row.update(original=obj,renamed=image.rename(obj,key),code=code)
    return result


def check_pie(raw, fixtures, abi):
    _, expected, width = TARGETS[abi]
    ident, kind, arch, _, entry, ph, sh, _, hs, ps, pn, ss, sn, _ = struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and (kind,arch,hs,ps,ss) == (3,expected,64,56,64)
            and entry and 1 <= pn <= 64 and 1 <= sn <= 256,"wrong Android PIE")
    progs = [struct.unpack_from("<IIQQQQQQ",raw,ph+i*ps) for i in range(pn)]
    loads = [p for p in progs if p[0]==1]
    require(all(p[7]>=16384 and p[1]&3 != 3 and p[2]%p[7] == p[3]%p[7] for p in loads),"unsafe load")
    require([raw[p[2]:p[2]+p[5]] for p in progs if p[0]==3] == [b"/system/bin/linker64\0"],
            "expected Android 64-bit linker")
    require([p[1] for p in progs if p[0] == 0x6474e551] == [6],"unexpected stack flags")
    sections = [struct.unpack_from("<IIQQQQIIQQ",raw,sh+i*ss) for i in range(sn)]
    table, = [s for s in sections if s[1]==2]
    names = sections[table[6]]
    string = raw[names[4]:names[4]+names[5]]
    found = {}
    for pos in range(table[4],table[4]+table[5],24):
        label, info, _, idx, address, size = struct.unpack_from("<IBBHQQ",raw,pos)
        name = string[label:].split(b"\0",1)[0]
        if not name.startswith(b"hia_p"):
            continue
        key = name[5:].decode()
        require(key in fixtures and key not in found and info&15 == 2 and size == width and 0<idx<sn,
                "wrong leaf symbol")
        load, = [p for p in loads if p[1]==5 and p[3]<=address<=p[3]+p[5]-size]
        off = load[2]+address-load[3]
        require(off == sections[idx][4]+address-sections[idx][3] and raw[off:off+size] == fixtures[key]["code"],
                "wrong executable bytes")
        found[key] = off
    require(set(found)==set(image.KEYS) and len(set(found.values()))==12,"incomplete linked inventory")
    return {"sha256":digest(raw),"bytes":len(raw),"file_offsets":found,"load_alignment":min(p[7] for p in loads)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ndk",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True,help="new executable path")
    parser.add_argument("--abi",choices=tuple(TARGETS),default="arm64-v8a")
    parser.add_argument("--api",type=int,default=26)
    args = parser.parse_args()
    require(21<=args.api<=36,"expected Android API 21..36")
    out = args.output.absolute()
    require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),"fresh file required")
    host = {"Linux":"linux-x86_64","Darwin":"darwin-x86_64"}[platform.system()]
    tools = args.ndk.resolve() / "toolchains/llvm/prebuilt" / host / "bin"
    fixtures = objects(args.abi)
    triple = TARGETS[args.abi][0]+"-linux-android"+str(args.api)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        names = []
        for key,row in fixtures.items():
            name = key+".o"
            (work/name).write_bytes(row["renamed"])
            names.append(name)
        subprocess.run([tools/"clang","--target="+triple,"-fuse-ld=lld","-std=c11","-O2","-fPIE","-pie",
                        "-Wl,-z,noexecstack,-z,max-page-size=16384",HERE/"runner.c",*names,"-o","probe"],
                       cwd=work,timeout=120,check=True)
        raw = (work/"probe").read_bytes()
        report = check_pie(raw,fixtures,args.abi)
        with out.open("xb") as f:
            f.write(raw)
        out.chmod(0o700)
        require(out.read_bytes()==raw,"copy changed")
    report.update(abi=args.abi,api=args.api,ndk=(args.ndk/"source.properties").read_text().splitlines(),
                  matrix_sha256=image.MATRIX,source_sha256=digest((HERE/"runner.c").read_bytes()),
                  objects={k:digest(v["original"]) for k,v in fixtures.items()},device_execution=False)
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
