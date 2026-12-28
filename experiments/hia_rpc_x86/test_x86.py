"""Challenge the x86 and Android cross-check with changed products, requests and publications."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_x86 as v
from verify_x86 import need


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance")


if __name__ == "__main__":
    old,(first,second,aligned) = v.retained()
    d = deepcopy(first)
    checks = []
    zero = "0"*64
    for key in ("prior","compiler","agent","index","text_sha256","service_sha256"):
        checks.append((d,key,zero))
    checks.append((d,"clean",False))
    for k in d["sources"]:
        checks.append((d["sources"],k,zero))
    for k in d["tools"]:
        checks.append((d["tools"],k,zero))
    for hist in d["generations"].values():
        checks.extend((hist,i,zero) for i in range(len(hist)))
    for p in d["products"]:
        for k in ("source","core","flat_sha256","object_sha256","profile"):
            checks.append((p,k,zero))
        checks.append((p,"number",99))
    for r in d["sessions"]:
        for k in ("loaded_sha256","input_sha256","payload_sha256","result_sha256"):
            checks.append((r,k,zero))
        checks.extend([(r,"status",999),(r,"elapsed_ns",0),(r,"header",v.stream.header(bytes(4096)))])
        checks.extend([(r,"sync_ns",r["elapsed_ns"]),(r,"syncs",998),(r,"exceeds_20s",not r["exceeds_20s"])])
    for snap in d["snapshots"]:
        checks.extend((snap,i,zero) for i in range(len(snap)))
    for obj,k,next_value in checks:
        value = obj[k]
        need(value!=next_value,"effective mutation")
        obj[k] = next_value
        try:
            refuse(v.verify,d,old)
        finally:
            obj[k] = value
    refuse(v.independent,first,d)
    refuse(v.compare_headers,first,old,True)
    refuse(v.compare_headers,aligned,old,False)
    need(first==d,"restore all changes")
    print("PASS",len(checks)+3,"negative x86 evidence checks")
