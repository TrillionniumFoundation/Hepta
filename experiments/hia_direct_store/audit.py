"""Verify the published product inventory, inputs and independent observations."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from observe import HIA, HOST, need, pin

PINS="""
f16d7dca63046f484c1aa7e9b1a62b854ed661a07fea919c3f535ba50189c395  bounds.sh
8da6cc1e65f946350bac84a40c7042eff693d71c2264b70e3c8f94ad29d05635  build.sh
707b5bd2b579eebe84dca6ff43f8bf3f32857f10a5e1993cf7558a38ffbe3953  store_filter.hepta
448d5502591103cb20bc8b8adad4e616bf3ce45d848e3b6e8895fa95da7a812f  store_frame.hepta
eb82f7a38779a7b103025a8f5daa55a371c3c2d5cfae7807217be69e7364130b  generate.py
3936f8482841ec73d3d41906c6d06a7907b0fb81afc3b8af54f965e5832b0e26  observe.py
f3dcd80c5c72dd2a0666c3b03e4b627e094be87fd424082638633cc55aac13e4  runtime.py
61774b676c1749dd0f4b64ea9c45b3eee3dc991504be7173ca0d886e4712d5e0  modules.list
8e9325b6cdf5ece01d9d32966fb9477d1bcd6806ea0c8f5292b576022ed94535  units.list
dbd8954c1226dcce934764323a22051ebc5dbee2fb7d28142908d3a28ffaa44b  inputs.sha256
04a9c6b027fdcdd3080605693d3b201c19463c18d9b358ee8a11e148d8881330  runtime.json
2394e86fdeb1fb5dadb15dd5ac021195f068f26609877db4685b5fc3a9706e85  trace-40e.json
86413c7d4450c0177ef4025698e146197ef04142a0063e49443c0de9c9c89b6f  trace-40f.json
c3e9a3b2fdb5177e901c1040fe7001fe94209a3302330ff7e6e9f0c25927a2c2  build.log
"""


def main():
    for row in PINS.strip().splitlines():
        h,f=row.split()
        need(pin(HERE/f)==h,"evidence "+f)
    records=[json.loads((HERE/("trace-"+t+".json")).read_bytes()) for t in ("40e","40f")]
    need(records[0].pop("trace")!=records[1].pop("trace") and records[0]==records[1],"hosts")
    r=records[0]
    need(r["host"]==HOST and r["native"]==HIA and sum(HIA.values())==110
         and r["connections"]==r["execveat"]==0 and pin(HERE/"observe.py")==r["observer"]
         and r["log"]==pin(HERE/"build.log"),"trace")
    a,b,c,d=r["generations"]
    need(a!=b==c==d,"compiler successors")
    rt=json.loads((HERE/"runtime.json").read_bytes())
    need(rt["observer"]==pin(HERE/"runtime.py") and rt["v95"]==d[1] and rt["external_companions"]
         and rt["tests"]==3 and sum(i[2] for i in rt["inventory"])==33
         and sum(i[2] for i in rt["inventory"] if not i[1])==12,"runtime")
    for path,digest in rt["files"].items():
        need(pin(ROOT/path)==digest,path)
    src=ROOT/"examples/hia_bootstrap/agent_store"
    for line in (HERE/"inputs.sha256").read_text().splitlines():
        h,name=line.split()
        need(pin(src/name)==h,name)
    plan=json.loads((src/"build-plan.json").read_bytes())
    units=(HERE/"units.list").read_text().splitlines()
    need(len(units)==len({line.split()[1] for line in units})==25,"units")
    for line in units:
        tag,key,file,raw,packet,image=line.split()
        x=plan["units"][key]
        need([file,raw,packet,image]==[x[name] for name in
             ("source","raw_sha256","frame_sha256","image_sha256")],key)
    products=r["products"]
    need(len(products)==6 and len(plan["modules"])==4 and
         products["hia-agent-store"]==rt["artifacts"]["engine"] and
         r["sizes"]["hia-agent-store"]==1025895 and r["sizes"]["manifest"]==544,"root")
    for i,g in enumerate(plan["modules"]):
        name="module-"+str(i)
        need(g["role"]==i and g["sha256"]==products[name+".bin"]==rt["artifacts"][name],name)
    print("Two traced v95 builds, 25 units, 4 modules, original Store root, 33 calls")


if __name__=="__main__":
    main()
