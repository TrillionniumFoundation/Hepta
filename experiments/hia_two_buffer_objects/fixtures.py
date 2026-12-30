# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run two trusted pairs of fixed fixtures and deterministic arithmetic controls."""
from pathlib import Path
from struct import pack
import subprocess
import sys
import json
from tempfile import TemporaryDirectory
from types import ModuleType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from tw_reference import check,reference,digest

RUNTIME={
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/fixed_fixtures.py": "afbf06a03941291c8438f055c849395e543dab804311c245d75c10be4f9c4dd0",
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/independent_reference.py": "2104737633a5f62ba1e1d47fa0c44faa9740161e3124b7a0ce619b6b234a2378",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/source/preparation/fixed_fixtures.py": "5df42be2de502d7b323a64ea195f3b46c22c598a7f398c9901d861a6949319b6",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/source/preparation/independent_reference.py": "b9bfdd338da6937ff10c351c946976b716ce3d939519ff96ed557ddc375bd166",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/hia/joint_safe_filter.hia": "04ebf06296c30eb70daf68cf7472e898a63142db0ae4a70c6d829e1a71f37132",
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/scalar_interval.hia": "3a82c8a7361e58b6e8d6386e015c2a9081be5b2bfde02c99ba2a02abadb3754f"
}
EXAMPLES=[
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/scalar_interval.hia",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/hia/joint_safe_filter.hia"
]
PREP=[
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/source/preparation/"
]
ORIGINAL=["b481e989056e1b460a6c7a6f8096681be8215e9104aad43292e52bf13513578a",
          "9dd5aa7c82f69e1ea6285d0196042c778f3946f518f729bc4c6d9d1e971d45de"]


XCOMPILER="4614d0a58c7e470f97ab36e102f1d52e4feb5c5a872004924b603b8dc2db6cbc"


def object_from(tool,src,model,pin=None):
    expected,program=model(src)
    image=subprocess.check_output(["qemu-aarch64",tool],input=src,timeout=30)
    twin=tool.with_name("objects-x64")
    check(digest(twin.read_bytes())==XCOMPILER,"host assembler")
    side=subprocess.check_output([twin],input=src,timeout=30)
    check(expected==image==side,"independent ELF")
    if pin:
        check(digest(image)==pin,"pinned object")
    return image,program


def link(folder,image):
    obj=folder/"kernel.o"
    exe=folder/"run"
    obj.write_bytes(image)
    subprocess.run(["ld.lld","-m","aarch64elf","-static","-e","_start",
                    "-o",exe,folder/"call.o",obj],check=True,timeout=10)
    return exe

def test(exe,program,data,n,expect):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,HIAProgramTrap
    vm=_Machine(program,60000000,1048576,None,128)
    dst=bytearray(b"\xa5"*n)
    src=bytearray(data)
    args=[_View(_Owner(-1,src),False),_View(_Owner(-2,dst),True)]
    name=program.as_dict()["functions"][0]["name"]
    trapped=None
    try:
        value,=vm.invoke(vm.functions[name],args)
        check(expect==(value,bytes(dst)) and bytes(src)==data,"VM output")
    except HIAProgramTrap as trap:
        trapped=trap.code
        check(expect is None and trapped=="overflow","VM trap "+str(trapped))
    p=subprocess.run(["qemu-aarch64",exe],input=pack("<II",len(data),n)+data,
                     env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},timeout=30,capture_output=True)
    check(not p.stderr,("execution",p.stderr[:96]))
    if expect is None:
        check((p.returncode,p.stdout)==(86,b"") and trapped is not None,"checked arithmetic")
    else:
        status,body=expect
        check(p.returncode==0 and p.stdout==pack("<I",status)+body+data,
              ("mismatch",status,p.returncode,p.stdout[:60].hex()))
    return digest(p.stdout)


def fixtures(root,tool,folder,model):
    def raw(key):
        data=(root/key).read_bytes()
        check(digest(data)==RUNTIME[key],key)
        return data
    result={}
    for i,item in enumerate(EXAMPLES):
        image,program=object_from(tool,raw(item),model,ORIGINAL[i])
        exe=link(folder,image)
        prefix=PREP[i]
        ref=ModuleType("independent_reference")
        exec(raw(prefix+"independent_reference.py"),vars(ref))
        sys.modules["independent_reference"]=ref
        samples={}
        exec(raw(prefix+"fixed_fixtures.py"),samples)
        batch=samples["cases" if not i else "fixed_cases"]()
        rows=[]
        for case in batch:
            data=case["wire" if i else "input"]
            n=case["output_bytes"]
            status,body=ref.expected(data,n)
            if body is None:
                body=b"\xa5"*n
            check(len(body)==n and case.get("declared_status",status)==status,case["name"])
            observation=test(exe,program,data,n,(status,body))
            rows.append(dict(name=case["name"],input=digest(data),length=len(data),capacity=n,
                             status=status,receipt=observation))
        result[item]=dict(source=RUNTIME[item],object=digest(image),size=len(image),cases=rows)
        print(item,len(rows),sum(r["status"]==0 for r in rows),file=sys.stderr,flush=True)
    return result


def main(h,region,runtime,tool):
    model=reference(h,region,tool)
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        subprocess.run(["clang-21","--target=aarch64-linux-gnu","-O2","-ffreestanding","-fno-stack-protector",
                        "-c",HERE/"call.c","-o",folder/"call.o"],check=True,timeout=15)
        results=fixtures(runtime,tool,folder,model)
        print(json.dumps(results,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
