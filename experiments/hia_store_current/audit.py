"""Check private fixture pins, read generation and separate Worker histories."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from fixture import BASE,OLD,PACKAGE,CODEC,IMAGE,MEMBERS,need,pin

BUNDLE="0b1d5736891ba459171521bf58dea3dbb57db877b41e4d445c8edc5d094e305f"
PINS="""
7f1b0b3c74dced5362773ef8b748fda6724b3ed59f398bbe47c4bc37edf91b1e  author.py
69b9dc07ebe506b9eda08f7c810028e22926dd7a732072a21cc886693bc3e060  codec.hepta
e1a07fbc7e4ad5622a177daa99590e70a107d647db581e8ac8d7575d3aa81b6a  codec.sh
e4b74317ee05286460fecb9c088c01bd15ca1519800cc8997ef220c552ad206c  compose.sh
ed578cc7c81b6658b69bb97f412cc146eee04f52a1649cfe1f842976477247a1  controls.json
b7d893c70ed87ed500127d399649b23043176ee8d5bdc17c713984b1a973ab95  controls.py
24629611dab792ad892890cc680a741981fda4a370e3eb796e99f578d8c01d1d  fixture.py
ab5be943ac2225604564697058753f415151f07384fcd8c8eaee696fc8c06165  products.json
75792c44e3011f462c72d73b9d49698f77f359a51e38c6c8fb1deb8b3d8563f1  products.py
00a4372b40437a853e62c49d6ca3147ce1780cc1f1a0202020073a0ede155b89  sqlite.json
1f81465105e2f2c11ee58bfe3095664baa235d715dc4c8205adf8de471bfe3e1  store.json
399e13953e248e8d6bc2d3aac819ba9f9505a1a9f2a5f59423a676293049edab  suite.log
b82c8bbd2a3e39cdd1db70ecfb31c4f4e1f47df1c3adbe57600cc0fa944d1bda  worker.py
9911641b2880e75fe85a70a912eabc0ab8717d0171d3b8aa00f63d36f7d1a3ed  codec.log
"""


def worker(name):
    data=json.loads((ROOT/(name+".json")).read_text())
    native=name=="store"
    need(data["bundle"]==BUNDLE and data["observer"]==pin(ROOT/"worker.py")
         and data["fixture"]==pin(ROOT/"fixture.py") and data["route"]==name,"Worker inputs")
    need(data["identical_replay"] and data["original_input_replaced"] and
         not data["production_activated"] and data["sqlite_used"] is not native,"Worker scope")
    need(data["payload"]==sha256(b"source captured once for a durable Worker request").hexdigest(),"artifact")
    rows=data["invocations"]
    order="bad describe capture replay conflict again"
    if native:
        order+=" interrupted unknown unknown-again changed"
    need([r["case"] for r in rows]==order.split(),"order")
    for i,r in enumerate(rows):
        status={0:2,6:93}.get(i,0)
        need(r["returncode"]==status and bool(r["stderr_bytes"])==(i==0)
             and bool(r["output_bytes"])==(status==0),"terminal state")
        counts=r["counts"]
        if native and not status:
            need(counts["opens"]==1 and counts.get("initialized",0)==int(i==1) and
                 counts["native_transport"]==0 and counts["statements"]>0 and
                 counts["sent"]>=counts["statements"],"Worker Store activity")
        else:
            need(counts=={},"unexpected instrumented completion")
    need(len({rows[i]["output_sha256"] for i in (2,3,5)})==1,"completed replay")
    if native:
        need(len(rows[6]["effect_sha256"])==64,"effect marker")
        tail=rows[7:]
        need([r["error"] for r in tail]==["E_HIA_REQUEST_UNKNOWN"]*2+["E_HIA_REQUEST_CONFLICT"],"journal refusal")
        need(len({r["intent_sha256"] for r in tail})==1 and
             tail[0]["output_sha256"]==tail[1]["output_sha256"],"durable intent")
        for key in ("cost_rows","observed_generation"):
            need([v[key] for v in tail]==list(range(tail[0][key],tail[0][key]+3)),key)
    return [r["output_bytes"] for r in rows[:6]]


def audit():
    for line in PINS.strip().splitlines():
        digest,name=line.split()
        need(pin(ROOT/name)==digest,name)
    products=json.loads((ROOT/"products.json").read_bytes())
    need(products["observer"]==pin(ROOT/"products.py") and products["driver"]==pin(ROOT/"compose.sh")
         and products["products"]["artifact-bundle.json"]==BUNDLE and products["runtime_files"]==325
         and products["selected"]=="hepta.hia.native-helpers.v4" and
         products["wall_elapsed_ns"]==142421869195 and products["host_verification"]
         and products["python_compiler_children"]==0 and not products["request_or_report_fallback"],"products")
    companion=json.loads((ROOT.parent/"hia_direct_artifacts/runtime-40f.json").read_bytes())
    need(companion["products"]==MEMBERS and companion["package"]==PACKAGE and companion["source"]==OLD,"release")
    text=(ROOT/"codec.log").read_text().splitlines()
    need(text[:2]==[CODEC+"  manifest.json",IMAGE+"  agent-store-transport.image.bin"] and
         text[-1]=="PASS native transport and 98 invalid digest inputs","codec")
    cases=(ROOT/"suite.log").read_text().splitlines()
    need(cases[::2]==["test_all_tools_and_full_u8_native_workload",
                     "test_file_capture_enforces_roots_regular_identity_and_expected_hash",
                     "test_published_version_lease_survives_rollback_and_release_is_checked"],"cases")
    for i,line in enumerate(cases[1::2],1):
        counts=json.loads(line)
        need(counts["opens"]==counts["initialized"]==counts["native_transport"]==i
             and counts["observations"]==2 and counts["statements"]==[937,1110,1900][i-1],"lifecycle")
    controls=json.loads((ROOT/"controls.json").read_text())
    need(controls["controls"]=="managed-lease nested write unknown-query ddl sqlite sqlite-wal sqlite-shm sqlite-journal alias replacement".split(),"refusals")
    need(controls["writer_sent_before_second_read"] and controls["same_generation_during_observation"]
         and controls["reader_generation"]+1==controls["writer_generation"]
         and not controls["owned_slot_leases_supported"],"concurrency")
    need(worker("store")==worker("sqlite"),"report lengths")
    print("PASS three Agent cases, eleven refusals, two journal routes and interruption recovery")


if __name__=="__main__":
    audit()
