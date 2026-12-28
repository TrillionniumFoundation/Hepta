"""Rejection tests for recorded physical service trials."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_service as checks
from verify_service import need


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+fn.__name__)


def main():
    held,first,second = checks.retained()
    trace = checks.prior.audit.load(HERE/"trace.json", checks.TRACE)
    doc = deepcopy(first)
    count = 0

    def alter(obj, key, value, fn=checks.verify, args=(doc,held)):
        nonlocal count
        old = obj[key]
        need(old != value, "changed challenge")
        obj[key] = value
        try:
            reject(fn, *args)
        finally:
            obj[key] = old
        count += 1

    device = doc["device"]
    zero = "0"*64
    for name in ("cleanup_confirmed","pin_rechecked"):
        alter(device,name,False)
    for key in ("lower.awk","machine.awk","cold.hepta","seed.sh"):
        alter(device["sources"], key, zero)
    for label in ("controller.py","service_layout.py","service_plan.py","service_reference.py","semantics.py"):
        alter(doc["sources"], label, zero)
    for key,value in (("loaded_before",zero),("loaded_after",zero),("output_sha256",zero),("elapsed_ns",0)):
        alter(doc["generations"][1], key, value)
    for key,value in (("controls",{}),("stream_bytes",0),("elapsed_ns",1),("stream_sha256","0")):
        alter(doc["suite"], key, value)
    plan = doc["plan"]
    for key in ("service_sha256","text_sha256","driver_sha256","uploaded"):
        alter(plan,key,zero)
    for row in plan["programs"]:
        alter(row,"source_sha256",zero)
        alter(row,"address",0)
    for variant in ("alpha","beta"):
        for key,value in (("partial",0),("visible_records",0),("calls",0),("role_totals",[]),("audit_pairs",[])):
            alter(plan["reference"][variant], key, value)
        for line in plan["reference"][variant]["lines"]:
            alter(line,"sha256",zero)
    for row in doc["measured"]:
        alter(row,"before",zero)
        alter(row,"output_sha256",zero)
        alter(row,"elapsed_ns",0)
    alter(doc["measured"][17],"output_unchanged",True)
    for key,value in (("manifest_keys",["adb","device","linker"]), ("transfer_order",["push","push","full"]),
                      ("results_sha256",zero)):
        alter(trace,key,value,checks.traced,(second,trace))
    reject(checks.fresh,first,first)
    need(doc == first, "no mutation persists")
    print("PASS", count+1, "evidence substitutions rejected")


if __name__ == "__main__":
    main()
