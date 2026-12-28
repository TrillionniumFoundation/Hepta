"""Reject substitutions in device-generated layout, locked owner operations and private records."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_rpc as v
from verify_rpc import need


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+fn.__name__)


def main():
    old,a,b = v.retained()
    d = deepcopy(a)
    count = 0
    zero = "0"*64

    def edit(obj,key,changed):
        nonlocal count
        previous = obj[key]
        need(previous != changed,"changed evidence")
        obj[key] = changed
        try:
            reject(v.verify,d,old)
        finally:
            obj[key] = previous
        count += 1

    for name in ("cases.py","join.py","rpc_stream.py","rpc_plan.py","run_rpc.py"):
        edit(d["sources"],name,zero)
    for flag in ("pin_rechecked","cleanup_confirmed"):
        edit(d["device"],flag,False)
    for row in d["generations"]:
        edit(row,"loaded_before",zero)
        edit(row,"output_sha256",zero)
    for row in d["plan"]["programs"]:
        edit(row,"source_sha256",zero)
        edit(row,"text_sha256",zero)
    edit(d["plan"],"descriptors_sha256",zero)
    edit(d["plan"],"service_sha256",zero)
    edit(d["suite"],"controls",{})
    edit(d["suite"],"stream_bytes",0)
    for row in d["measured"]["build"]:
        edit(row,"output_sha256",zero)
        edit(row,"after",zero)
    for row in d["measured"]["sessions"]:
        edit(row,"payload_sha256",zero)
        edit(row,"input_sha256",zero)
        edit(row,"result_sha256",zero)
        edit(row,"status",999)
        edit(row,"header",v.stream.header(bytes(4096 if row["bytes"]<32768 else 32768)))
        edit(row,"loaded_sha256",zero)
        edit(row,"elapsed_ns",0)
    for snap in d["measured"]["snapshots"]:
        for i in range(8):
            edit(snap,i,zero)
    reject(v.fresh,a,a)
    need(d == a,"mutations rolled back")
    print("PASS",count+1,"negative evidence checks")


if __name__ == "__main__":
    main()
