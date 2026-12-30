# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed inventory additions. Do not execute emitted application objects."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def digest(data):
    return sha256(data).hexdigest()


def compile_only(prefix,data):
    p=subprocess.run(prefix,input=data,capture_output=True,timeout=40,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    if p.stderr or p.returncode not in (0,2,3,75) or bool(p.stdout)!=(p.returncode==0):
        raise ValueError((prefix,p.returncode,p.stderr[:100]))
    answer=dict(status=p.returncode)
    if p.stdout:
        fmt="flat"
        o=p.stdout
        if o.startswith(b"\x7fELF"):
            fmt=["ELF",int.from_bytes(o[16:18],"little"),int.from_bytes(o[18:20],"little")]
        elif len(o)>=60 and o[:2]==b"\x64\x86" and o[20:28]==b".text\0\0\0":
            sections=int.from_bytes(o[2:4],"little")
            size=int.from_bytes(o[36:40],"little")
            start=int.from_bytes(o[40:44],"little")
            if not (sections and 20+40*sections<=start and 0<size<=len(o)-start):
                raise ValueError("COFF section")
            fmt=["COFF",sections,0x8664]
        answer.update(bytes=len(o),sha256=digest(o),format=fmt)
    return answer


JOIN = {"hia_arm64_scalar_command","hia_portable_buffer","hia_portable_flow",
        "hia_portable_mutable","hia_v6_native_bridge","hia_wide_scalar","hia_win64_mutable"}


def complete(h,p,data):
    """Repeat the original trusted directory recipes. Reuse their source, not their binaries."""
    from tempfile import TemporaryDirectory
    base=h/"examples/hia_bootstrap"
    folder=p.parent
    if folder.name not in JOIN:
        raise ValueError(folder)

    with TemporaryDirectory() as temp:
        root=Path(temp)
        def run(*cmd,stdin=b""):
            return subprocess.run(cmd,cwd=root,input=stdin,capture_output=True,check=True,
                                  env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},timeout=15).stdout
        def apply(patch):
            if run("patch","-p1","--silent","--batch","--fuzz=0",stdin=patch.read_bytes()):
                raise ValueError(patch)
        if folder.name=="hia_arm64_scalar_command":
            modules=["core_admission","arm64_scalar_packet","arm64_scalar_lowering","arm64_object_container"]
            files=[name+".hepta" for name in modules]
            for f in files:
                (root/f).write_bytes((base/f).read_bytes())
            apply(folder/"scalar.patch")
            result=data+run("awk","-f",folder/"join.awk",*files)
            if digest(result)!="24c48bdc35e8ce45f2cb523876dc2e693ed800171a27ee44a46b2c12c0239523":
                raise ValueError("ARM scalar join")
            return result
        name="core_admission.hepta"
        (root/name).write_bytes((base/name).read_bytes())
        if folder.name.startswith("hia_portable_"):
            apply(folder/"offset.patch")
        _,decl,body=(root/name).read_bytes().split(b"\n",2)
        if not decl.startswith(b"fn f0("):
            raise ValueError("declaration")
        return data+decl.replace(b"fn f0(",b"fn f76(",1)+b"\n"+body


def audit(h,rt,x,a,new):
    sys.path.insert(0,str(h))
    from hepta.hia_agent_assembly import assemble_program
    tools=[x/"hia",x/"hia-cross",a/"hia",a/"hia-cross",new/"hia"]
    expected=["3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f",
              "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60",
              "a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b",
              "7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3",
              "df794b047f0be7d62317cc089fb35f05d631e9025fdf7d3c921764edf1929217"]
    if [digest(p.read_bytes()) for p in tools]!=expected:
        raise ValueError("tools")
    inputs=json.loads((HERE/"manifest.json").read_bytes())
    rows=[]
    for src in inputs:
        repo=h if src["repo"]=="Hepta" else rt
        p=repo/src["path"]
        data=p.read_bytes()
        row=dict(src,bytes=len(data))
        if p.is_symlink() or digest(data)!=row["sha256"]:
            raise ValueError(p)
        try:
            core=assemble_program(data)
        except ValueError as error:
            row["assembly_error"]=str(error).split(":",1)[0][:96]
        else:
            row["core"]=digest(core.canonical_bytes)
        if data.startswith(b"hia-asm.v2"):
            data=b"flow aarch64-unknown-linux-gnu\n"+data
            row["mode"]="flow"
            idx=1
        else:
            idx=0
            row["mode"]="ordinary"
        row["x86"]=compile_only([tools[idx]],data)
        row["arm"]=compile_only(["qemu-aarch64",tools[idx+2]],data)
        if idx and row["arm"]!=row["x86"]:
            raise ValueError("relocatable object mismatch")
        if p.parent.name in JOIN:
            if (row.get("assembly_error"),row["x86"]["status"],row["arm"]["status"])!=("E_HIA_CALL",2,2):
                raise ValueError("expected an incomplete prefix")
            srcdata=complete(h,p,data)
            full=dict(sha256=digest(srcdata),bytes=len(srcdata),
                      core=digest(assemble_program(srcdata).canonical_bytes),
                      x86=compile_only([tools[0]],srcdata),
                      arm=compile_only(["qemu-aarch64",tools[2]],srcdata))
            full["upgraded_arm"]=compile_only(["qemu-aarch64",tools[4]],srcdata)
            if full["upgraded_arm"].get("format")!=["ELF",2,183] or full["x86"].get("format")!=["ELF",2,62]:
                raise ValueError("joined program")
            if p.parent.name=="hia_arm64_scalar_command":
                if full["arm"]["status"]!=2 or full["upgraded_arm"]["sha256"]!=(
                        "fdf92e0e0961376715d143bf7325c0f40f407342f740b6ddb872933780a9903d"):
                    raise ValueError("scalar command")
            elif full["arm"]!=full["upgraded_arm"]:
                raise ValueError("changed output")
            row["joined"]=full
        elif "core" not in row or row["x86"]["status"] or row["arm"]["status"]:
            raise ValueError(p)
        if not idx and row["arm"]!=compile_only(["qemu-aarch64",tools[4]],data):
            raise ValueError("ordinary input mismatch")
        rows.append(row)
    print(json.dumps(rows,indent=2,sort_keys=True))


if __name__=="__main__":
    audit(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
