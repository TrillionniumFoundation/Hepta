# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare all fixed old objects, then test the shortest ELF symbol on all targets."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
TARGETS={
    "x86_64-unknown-linux-gnu":b"x86_64g\n",
    "aarch64-unknown-linux-gnu":b"linux64\n",
    "aarch64-linux-android":b"android\n",
    "arm64-apple-macos13":b"macos13\n",
    "arm64-apple-ios16.0":b"ios16.0\n",
}
SEEDS={
    "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc",
    "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e",
}


def need(b,label):
    if not b:
        raise ValueError(label)


def digest(b):
    return sha256(b).hexdigest()


def run(cmd,raw=b"",cwd=None):
    env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(Path.cwd())}
    r=subprocess.run(cmd,input=raw,cwd=cwd,timeout=60,env=env,capture_output=True)
    need(r.returncode==0,(str(cmd[0]),r.returncode,r.stderr[:300]))
    return r.stdout


def prepare(root,kind,seed,pins):
    folder=Path("experiments")/("hia_portable_"+kind)
    current=root/folder
    patch=(HERE/(kind+".patch")).read_bytes()
    ident=digest((current/(kind+".hepta.inc")).read_bytes())
    need(ident in pins["prefix"],"unknown base")
    installed=pins["prefix"].index(ident)
    files={"prefix":kind+".hepta.inc","wrapper":"hia-"+kind,"build.sh":"build.sh",
           "author.py":"author.py","check.py":"check.py"}
    for i,version in enumerate(("original","fixed")):
        path=Path(version)/folder
        path.mkdir(parents=True)
        for file in files.values():
            shutil.copyfile(current/file,path/file)
        if (current/"snippets.py").is_file():
            shutil.copyfile(current/"snippets.py",path/"snippets.py")
        if i!=installed:
            run(["patch","-p1","--batch","--silent","--fuzz=0","--forward" if i else "--reverse"],patch,version)
        for key,file in files.items():
            need(digest((path/file).read_bytes())==pins[key][i],file)
        inc=(path/files["prefix"]).read_bytes()
        need(run([sys.executable,"-IB",path/"author.py",root])==inc,"prefix author")
        offset=(current/"offset.patch").read_bytes()
        need(digest(offset)=="134dbdc1e4c6fdc314abd2e6d94e46fe0f956292a89f9333e552fa2e2c091b2b","offset patch")
        src=(root/"examples/hia_bootstrap/core_admission.hepta").read_bytes()
        need(digest(src)=="24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3","admission")
        Path("core").write_bytes(src)
        run(["patch","--batch","--silent","--fuzz=0","-o","updated","core"],offset)
        full=inc+Path("updated").read_bytes().split(b"\n",1)[1].replace(b"fn f0(",b"fn f76(",1)
        Path("updated").unlink()
        need(digest(full)==pins["source"][i],"assembled source")
        exe=run([seed],full)
        need(digest(exe)==pins["binary"][i],"backend")
        file=Path(version)/kind
        file.write_bytes(exe)
        file.chmod(0o500)


def variants(kind,source,bind):
    core=run(["./front"],source)
    name=json.loads(core)["functions"][0]["name"]
    rows={}
    for target,tag in TARGETS.items():
        before=run(["original/"+kind],tag+core)
        after=run(["fixed/"+kind],tag+core)
        code=bind(after,target,name)
        short=len(name)==1 and after[:4]==b"\x7fELF"
        if short:
            # Restore exactly the first byte of section name .text, no other byte.
            table=struct.unpack_from("<Q",after,40)[0]
            names=struct.unpack_from("<H",after,62)[0]
            begin=struct.unpack_from("<Q",after,table+names*64+24)[0]
            index=struct.unpack_from("<I",after,table+64)[0]
            pos=begin+index
            need(after[pos:pos+6]==b".text\0" and before==after[:pos]+b"\0"+after[pos+1:],
                 "expected one-byte ELF repair")
            # The old object must be rejected by the same independent reader.
            try:
                bind(before,target,name)
            except ValueError:
                pass
            else:
                raise ValueError("legacy object unexpectedly passed")
        else:
            need(before==after,"unexpected change "+name+" "+target)
        rows[target]={"before":digest(before),"after":digest(after),"text":digest(code),
                      "repaired_at":pos if short else None}
    return name,rows


def exercise(root,seed):
    pins=json.loads((HERE/"pins.json").read_bytes())
    need(digest(seed.read_bytes()) in SEEDS,"seed")
    for kind in pins:
        prepare(root,kind,seed,pins[kind])
    sys.path[:0]=[str(root/"experiments/hia_portable_flow"),str(root)]
    from check import bind
    source=(root/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
    need(digest(source)=="645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e","front")
    front=run([seed],source.replace(b" assembly_core_frontend\n",b" selfhost_exec\n",1))
    need(digest(front)=="f9168f18f9f78a233fec648178f4a9d151c4ee6f8a5b52514c19ebab46597078","front image")
    Path("front").write_bytes(front)
    Path("front").chmod(0o500)
    summary={}
    for kind,limit in (("flow",15),("buffer",12),("mutable",11)):
        path=root/"experiments"/("hia_portable_"+kind)
        corpus=runpy.run_path(str(path/("cases.py" if kind=="flow" else "fixtures.py")))["corpus"]
        samples=list(corpus(root) if kind=="buffer" else corpus())
        need(len(samples)==limit,"corpus count")
        ledger=[]
        for i,source in enumerate(samples):
            name,rows=variants(kind,source,bind)
            need(len(name)>=2,"expected multi-character name")
            if not i:
                initial=name
                reference=rows
            ledger.append((name,digest(source),rows))
        renamed={}
        for name in ("F","z","AA","abc","g"*63):
            src=samples[0].replace(("fn "+initial+"(").encode(),("fn "+name+"(").encode())
            src=src.replace(("exports("+initial+")").encode(),("exports("+name+")").encode())
            actual,rows=variants(kind,src,bind)
            need(actual==name and all(row["text"]==reference[t]["text"] for t,row in rows.items()),
                 "changed code after rename")
            if len(name)==1:
                renamed[name]=rows
        summary[kind]={"original_count":len(samples),"unchanged_objects":5*len(samples),
                       "original_ledger_sha256":digest(json.dumps(ledger,sort_keys=True).encode()),
                       "single_letter":renamed,"extra_unchanged_name_lengths":[2,3,63]}
    return {"profiles":summary,"unchanged_original_objects":190,"changed_elf":18,
            "unchanged_renames":57,"runs_sample_code":False}


if __name__=="__main__":
    need(len(sys.argv)==3,"usage: python -IB regression.py HEPTA SEED")
    root,seed=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as tmp:
        try:
            os.chdir(tmp)
            report=exercise(root,seed)
        finally:
            os.chdir(cwd)
    print(json.dumps(report,indent=2,sort_keys=True))
