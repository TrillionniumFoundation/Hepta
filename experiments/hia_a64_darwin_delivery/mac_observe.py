"""Run the repository's original macOS ARM64 observer on exact Android-built Mach-O objects."""
from base64 import b64decode
from collections import Counter
import gzip
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
import os
from pathlib import Path
import platform
from struct import pack,unpack_from
import subprocess
import sys
import tempfile

SUPPORT={
    "qualify_hia_macos_arm64_scalar.py":"c5339cabb61cc1363aeba131506489d3f7599ce5f0c5d8364846044aab8d12e4",
    "macos_arm64_scalar_observer.c":"c2af20a05269196cd0a2ec02f384bdf81490c637f3f0ac75416e5bdf9f90c617",
    "macos_arm64_scalar_observer.S":"5f1b9b777c5821d80205b826f1dc84eebd2b55c7a4a4ee82b6ad02525bf4f6f0",
}
PLAN="c73732c6c02ee6e95d5b1b39ad09e45cdd1cd7e666dd6489632b8d5809ae5933"


def need(flag,reason):
    if not flag:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def wire(data):
    return (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()


def relocations(data):
    header=unpack_from("<8I",data)
    need(header[:2]==(0xfeedfacf,0x100000c) and header[3]==1,"arm64 MH_OBJECT")
    p=32
    entries=[]
    symbols=None
    for _ in range(header[4]):
        cmd,size=unpack_from("<II",data,p)
        need(size>=8 and size%8==0 and p+size<=len(data),"bounded load command")
        if cmd==0x19:
            count=unpack_from("<I",data,p+64)[0]
            need(size==72+80*count,"section list")
            for i in range(count):
                row=unpack_from("<16s16sQQIIIIIIII",data,p+72+i*80)
                offset,n=row[6:8]
                need(offset+n*8<=len(data),"relocation table extent")
                for j in range(n):
                    at,info=unpack_from("<II",data,offset+8*j)
                    need(at<row[3],"section relocation position")
                    entries.append((info>>28,bool(info&(1<<27)),info&0xffffff))
        elif cmd==2:
            symbols=unpack_from("<4I",data,p+8)
        p+=size
    need(p==32+header[5] and symbols is not None,"complete object")
    offset,n,strings,size=symbols
    need(offset+16*n<=len(data) and strings+size<=len(data),"symbol bounds")
    targets=Counter()
    for typ,external,index in entries:
        if external:
            need(index<n,"external symbol index")
            pos=unpack_from("<I",data,offset+16*index)[0]
            need(pos<size,"symbol name")
            symbol=data[strings+pos:strings+size].split(b"\0",1)[0]
            if symbol.startswith(b"_hia_portable_"):
                targets[symbol[1:].decode("ascii")]+=1
    return dict(types=dict(Counter(str(t) for t,_,_ in entries)),references=dict(targets),total=len(entries))


def observe(path):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Darwin" and platform.machine()=="arm64","native Apple Silicon")
    os.umask(0o077)
    compressed=path.read_bytes()
    raw=gzip.decompress(compressed)
    packet=json.loads(raw)
    plan=packet["schedule"]
    need(packet["schema"]=="hepta.hia.darwin-transfer.v1" and sha(wire(plan))==PLAN and
         len(plan["entries"])==11,"reviewed Android output inventory")
    pins=dict(SUPPORT)
    pins.update({k+".o":row[5] for row in plan["entries"] for k in [row[0]]})
    need(set(packet["files"])==set(pins),"only the reviewed objects and observers")
    with tempfile.TemporaryDirectory(prefix="hia-macho-") as tmp:
        work=Path(tmp)
        env={"PATH":"/usr/bin:/bin","HOME":tmp,"TMPDIR":tmp,
             "CLANG_MODULE_CACHE_PATH":str(work/"module-cache"),"LANG":"C"}
        for name,digest in pins.items():
            data=b64decode(packet["files"][name],validate=True)
            need(sha(data)==digest,"approved transfer "+name)
            p=work/name
            with p.open("xb") as out:
                out.write(data)
            p.chmod(0o400)
        source=work/"qualify_hia_macos_arm64_scalar.py"
        spec=spec_from_file_location("verified_apple_observer",source)
        owner=module_from_spec(spec)
        spec.loader.exec_module(owner)
        fixtures=owner.fixtures()
        objects=[]
        texts=[]
        for f,record in zip(fixtures,plan["entries"]):
            name,key,n,digest,size,image,*rest=record
            obj=name+".o"
            original=(work/obj).read_bytes()
            body=owner.macho_function(original,name,n)
            need(len(original)==size and sha(body)==digest and f["name"]==name and
                 not relocations(original)["total"],"same scalar body "+name)
            objects.append(obj)
            texts.append(body)
        need(len(texts)==11 and sum(len(f["cases"]) for f in fixtures)==868,"complete corpus")
        fixture=owner._fixture_include(fixtures,texts).encode()
        (work/"fixture.inc").write_bytes(fixture)
        def run(label,args,timeout=30):
            p=subprocess.run(args,cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
            if p.returncode or p.stderr:
                raise ValueError((label,p.returncode,len(p.stderr),sha(p.stderr)))
            return p.stdout
        sdk=run("SDK",["/usr/bin/xcrun","-sdk","macosx","--show-sdk-path"]).decode().strip()
        need(Path(sdk).is_dir(),"existing SDK")
        clang="/usr/bin/clang"
        clang_pin=sha(Path(clang).read_bytes())
        flags=["-arch","arm64","-mmacosx-version-min=13.0","-isysroot",sdk]
        observer={}
        for ext in ("c","S"):
            name="macos_arm64_scalar_observer."+ext
            obj="caller-"+ext+".o"
            extra=["-Wall","-Wextra","-Werror","-O2","-std=c11"] if ext=="c" else []
            need(not run(name,[clang,*flags,*extra,"-c",name,"-o",obj]),"clean compilation")
            payload=(work/obj).read_bytes()
            observer[ext]=dict(sha256=sha(payload),bytes=len(payload),relocations=relocations(payload))
        need(set(observer["c"]["relocations"]["references"])=={f["name"] for f in fixtures},
             "native relocation for every original scalar function")
        need(not run("link",[clang,*flags,"caller-S.o","caller-c.o",*objects,"-o","observer"]),"clean link")
        executable=work/"observer"
        image=executable.read_bytes()
        for f,code in zip(fixtures,texts):
            need(owner.macho_function(image,f["name"],len(code))==code,"linked function bytes")
        trials=[]
        for i in range(2):
            result=run("entry",[executable],20)
            observation=owner.validate_observer(result.decode(),fixtures,texts,True)
            mapping=observation["mac_mapping_observation"]
            rows=[line.split() for line in result.splitlines() if line.startswith(b"case ")]
            answers={}
            start=0
            for f in fixtures:
                n=len(f["cases"])
                values=b"".join(pack("<Q",int(row[2],16)) for row in rows[start:start+n])
                answers[f["name"]]=[len(values),sha(values)]
                start+=n
            need(start==868 and mapping["complete_function_ranges"] and mapping["region_identity_equal_before_after"]
                 and mapping["current_read_execute_nonwritable"] and observation["all_expected_results"]
                 and observation["mac_actual_loaded_bytes_equal_before_after"] and observation["mac_integer_abi_observed"],
                 "true hardware observations")
            trials.append(dict(results=answers,cases=start,programs=11,exit=0,raw=[len(result),sha(result)],
                               mapping_phases=[len(mapping["records"][k]) for k in ("before","after")],
                               checked=observation["mac_observed_registers"],rx=True,stable=True))
        need(path.read_bytes()==compressed and sha(Path(clang).read_bytes())==clang_pin and
             all(sha((work/k).read_bytes())==v for k,v in pins.items()) and executable.read_bytes()==image and
             (work/"fixture.inc").read_bytes()==fixture and all(sha((work/("caller-"+k+".o")).read_bytes())==v["sha256"]
                                                               for k,v in observer.items()),"unchanged inputs")
    need(not work.exists(),"private build cleanup")
    return dict(schema="hepta.hia.darwin-delivery-mac.v1",arch="arm64",system="Darwin",clean=True,
                transfer=[len(raw),sha(raw)],schedule=PLAN,android=packet["android"],support=SUPPORT,
                script=sha(Path(__file__).read_bytes()),compiler=clang_pin,fixture=sha(fixture),
                executable=[len(image),sha(image)],observer=observer,trials=trials)


if __name__=="__main__":
    sys.stdout.buffer.write(wire(observe(Path(sys.argv[1]).resolve())))
