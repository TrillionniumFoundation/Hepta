"""Verify both cold installs and the per-stage and combined process inventories."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from observe import HIA, HOST, need, pin
from installed import PACKAGE, CONTROL, SERVICE

PINS="""
9e8df001e1797e33e6642a5c545071916d71b73375577b18972cbfa5b7c4a551  bounds.sh
30b03a1243b3aea74107c815f6062704339b1fbb4192df89d78e616df10eb72f  build.sh
ba773bf4f1dce761e7ccaeafeecdba12f5fe778480e48c35379ebed9d9ba28a8  install.sh
59bdd22ed8833bb89b7b440b8ea98267cc59849f9c6f7011dd4a3fdfca6f7c80  adapter_filter.hepta
17b3af329e85e365efcd546cf1431b46f5bf0056f5d6672c2d5041540a6c5727  companion.hepta
fe5210b6db3a3e16687f22bdadfd1795e78ee43955112033eea521dceee121a4  link_filter.hepta
b82620c02d11ad0d4a490f0753dcdf69302abf2fe286d67672e219b65db0a1ac  packer_filter.hepta
c372c15d9dfcbd654762c97c9236ae3a176aa9ceaa7851ad1175e0f82cd1aaaa  generate.py
820682c59225428234bd5eeb70dfac8f45e7c260716c915a139ac3dfb775beca  installed.py
7d585f486d4cf23fbc9170fa06e06bc344a7419d1768cbc62790555d5d15745e  chain.py
c12640d68fd2409fef24072df71565d966f21b9b8066e191b87b32596620645a  observe.py
5b1b18ac6dd18b63981c8b9c5ebca8c40c6537680de06cbb5e7a1461baa82c8d  units.list
c3be9b48c4b0e1bfdfd79e6395a92252d74e0be3fab1daa6dc1fae8c5da1ad6b  inputs.sha256
08c79742ca1cc9c74b3dfec606a9c94d15dba6cffcf73d2bbc2cdd4b441acd8e  chain-40e.json
63429c2c0391ef8e92ef68fae363971613e09270b613069563e705e50a63fd08  chain-40f.json
8e43f1b7ac8626a2c55531a5d4569a34dda4e95cfa0cbf23e40854c25bdc1aff  installed-40e.json
038c74b8fe876c128398af161d3bcc66bf832827fa249849e932ec4fcd99967f  installed-40f.json
1af23ea7e3263a6890d7e33e6675f16e328bd7fa9f049bd8a4288b4cb9b49af5  runtime.json
90b450a03c64c797afc33dbcfe785643ac72e03b47899f0a1baf01bbc8534fd3  trace-40e.json
d1cd736855d605120ee9c77e8257773b5634a712ba3104975e4ab745f0f74ff0  trace-40f.json
1062ad4bea118aed7bdc9bacd2ac269aba168b16f865233f8a2ba05393edea5f  build.log
6822cb7cbedf46f22875f82e9baae5579c953b47320c09123d16fea358da1bd0  cold.log
"""


def read(path):
    return json.loads(path.read_bytes())


def equal_pair(prefix,ignore):
    a,b=(read(HERE/(prefix+"-"+name+".json")) for name in ("40e","40f"))
    for key in ignore:
        need(a.pop(key)!=b.pop(key),prefix+" independent "+key)
    need(a==b,prefix+" disagreement")
    return a


def main():
    for row in PINS.strip().splitlines():
        h,name=row.split()
        need(pin(HERE/name)==h,name)
    for row in (HERE/"inputs.sha256").read_text().splitlines():
        h,name=row.split()
        need(pin(ROOT/name)==h,name)
    base=HERE.parent/"hia_direct_controller"
    store=HERE.parent/"hia_direct_store"
    trace=equal_pair("trace",("trace",))
    need(trace["log"]==pin(HERE/"build.log") and trace["observer"]==pin(HERE/"observe.py")
         and trace["host"]==HOST and trace["native"]==HIA and sum(HIA.values())==38
         and trace["connections"]==trace["execveat"]==0,"companions")
    direct=read(HERE/"runtime.json")
    expected=read(store/"runtime.json")
    need(expected["external_companions"] is True and direct["external_companions"] is False
         and direct==dict(expected,external_companions=False),"standalone calls")
    installed=equal_pair("installed",("cold","reference"))
    need(installed["observer"]==pin(HERE/"installed.py") and installed["runtime"]==pin(store/"runtime.py")
         and installed["package"]==PACKAGE and installed["service"]==SERVICE and installed["controller"]==CONTROL,
         "installed identities")
    for key in ("compiler","files","tests","inventory","artifacts"):
        need(installed[key]==direct[key],key)
    chain=equal_pair("chain",("trace",))
    need(chain["log"]==pin(HERE/"cold.log") and chain["observer"]==pin(HERE/"chain.py")
         and chain["package"]==PACKAGE and chain["connections"]==chain["execveat"]==0,"combined build")
    for name,h in chain["source"].items():
        need(pin(HERE.parent/name)==h,name)
    # The cold log includes all three standalone build logs, in order.
    original=b"".join((folder/file).read_bytes() for folder,file in
                      ((base,"combined.log"),(store,"build.log"),(HERE,"build.log")))
    need((HERE/"cold.log").read_bytes().startswith(original),"build transcript")
    controller=read(base/"trace-40e.json")
    engine=read(store/"trace-40e.json")
    for k,total,extra in (("native",1252,{"hia-select":4,"hia-directory-package-build":2,"hia-release":2}),
                          ("host",3751,{"stat":17,"cmp":12,"timeout":8,"realpath":4,"install":2,
                                        "mkdir":2,"sha256sum":2,"bash":1,"dirname":1,"find":1,"wc":1})):
        expected=Counter(controller[k+"_attempts"])+Counter(extra)
        for part in (engine,trace):
            for name,count in part[k].items():
                expected[Path(name).name]+=count
        need(expected==chain[k] and sum(expected.values())==total,k)
    products=engine["products"].copy()
    products.pop("manifest")
    products.update({k:v for k,v in trace["products"].items() if k.startswith("hia-")})
    need(len(products)==8 and products==chain["products"],"installed product inventory")
    names={"initializer":"hia-agent-store-init","batch":"hia-agent-batch-commit",
           "cost_sequence":"hia-sqlite-agent-cost-sequence","engine":"hia-agent-store"}
    need({names.get(k,k+".bin"):v for k,v in installed["artifacts"].items()}==products,"reference")
    print("Two seed-to-Store installs, 5003 executions each, eight original products, 66 installed calls")


if __name__=="__main__":
    main()
