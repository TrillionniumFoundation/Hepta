# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Upgrade from an authenticated 419 reference and verify the 457 command."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k


def upgrade(root,host,dual,region,source,old,out):
    sys.path[:0]=[str(host),str(dual)]
    from host_model import model
    from model_entry import layout
    from check_dual import command
    k.pinned(old/"compiler.elf",k.OLD_CLI)
    old_image=k.pinned(old/"hia",k.OLD_HIA)
    prior=k.pinned(source/"self.bundle",k.OLD_SELF)
    targets=k.pinned(source/"cross.bundle",k.TARGETS)
    cross=k.pinned(old/"hia-cross",k.CROSS)
    base=source/"src/compiler.hepta"
    k.pinned(base,k.OLD_SOURCE)
    patch=k.pinned(region/"extend.patch",k.PATCH)
    current=subprocess.check_output(["patch","--batch","--silent","--fuzz=0","-o","-",base],
                                    input=patch,timeout=30)
    frame=k.replace(prior,current,k.SELF)

    # Independent path through checked Core and Clang/LLD for first boot.
    product=model(root)
    modules=[current]+[(source/"src"/(name+".hepta")).read_bytes() for name in ("join","plan")]
    bodies=[]
    for raw in modules:
        elf,text=product(raw)
        k.check(command(old/"hia",raw)==elf,"standalone seed component")
        bodies.append(text)
    prefix,pad,entry=layout([len(t) for t in bodies])
    expected=(prefix+b"".join(bodies)).ljust(pad,b"\0")
    k.check(k.digest(expected)==k.HIA and entry==512,"new executable identity")
    out.mkdir(mode=0o700)
    standalone=out/"standalone"
    standalone.write_bytes(k.pinned(old/"compiler.elf",k.OLD_CLI))
    standalone.chmod(0o500)
    k.check(command(standalone,current)==product(current)[0],"expanded stage")
    standalone.unlink()
    (out/"compiler.hepta").write_bytes(current)
    (out/"self.bundle").write_bytes(frame)
    previous=old/"hia"
    for generation in range(4):
        image=command(previous,frame)
        k.check(image==expected,("self",generation))
        current_tool=out/("hia" if generation==3 else "generation")
        current_tool.unlink(missing_ok=True)
        current_tool.write_bytes(image)
        current_tool.chmod(0o500)
        previous=current_tool
        k.check(command(current_tool,prior)==old_image,"predecessor recovery")
        k.check(command(current_tool,targets)==cross,"cross")
        k.check(k.digest(command(current_tool,current))==k.CLI,"standalone")
    (out/"generation").unlink()
    print(json.dumps(dict(self_bundle=k.SELF,self_sha256=k.HIA,entry_bytes=entry,
                          self_bytes=len(expected),prior=k.OLD_HIA,cross=k.CROSS,
                          compiler=k.CLI,body_bytes=list(map(len,bodies)),
                          generations_after_first=3),indent=2,sort_keys=True))


def corpus(root,host,dual,region,tool,extra):
    sys.path.insert(0,str(dual))
    from check_dual import command
    k.pinned(tool,k.HIA)
    folders={"tree":root,"dual/src":extra/"src","dual/targets":extra/"targets"}
    baseline={}
    for name,key in (("corpus.jsonl","a3665b51d634c56474ff28809d5af3b1e5759a01aae2a4a17b72cc3c4a833c29"),
                     ("dual.jsonl","78423b462ee7bf7bdd7654e85a715a914783488a66dcc386c3df4171a81a4e41")):
        for line in k.pinned(host/name,key).splitlines():
            row=json.loads(line)
            baseline[row["group"],row["path"]]=row
    counts=Counter()
    ledger=sha256()
    for r in k.cases(region):
        group,name=r["group"],r["path"]
        prior=baseline.pop((group,name))
        k.check(prior["source"]==r["source"] and prior["new"]==r["old"],name)
        source=k.pinned(folders[group]/name,r["source"])
        status={0:0,75:2}[r["new"]]
        raw=command(tool,source,status)
        if status:
            k.check(not raw and prior["new"]==75,name)
        else:
            k.check(k.digest(raw)==r["image"] and len(raw)==r["image_bytes"] and
                    k.digest(raw[8192:8192+r["text_bytes"]])==r["text"],name)
            if not r["old"]:
                k.check(prior["image"]==r["image"] and prior["text"]==r["text"],name)
        counts[group+("/refused" if status else "/new" if r["old"] else "/unchanged")]+=1
        ledger.update(sha256(source).digest()+bytes([status])+sha256(raw).digest())
    k.check(not baseline,"incomplete")
    print(json.dumps(dict(counts=counts,ledger=ledger.hexdigest(),executes_applications=False),
                     indent=2,sort_keys=True))


if __name__=="__main__":
    mode=sys.argv[1]
    {"upgrade":upgrade,"corpus":corpus}[mode](*(Path(s).resolve() for s in sys.argv[2:]))
