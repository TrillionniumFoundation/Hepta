"""Reject substitutions in physical source, measurements, transfer order and derived programs."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_awk as verify
from run_awk import need


def reject(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+call.__name__)


def main():
    held, first, second = verify.retained()
    trace = verify.audit.load(HERE/"trace.json", verify.TRACE)
    doc = deepcopy(first)
    checks = 0

    def edit(obj, key, changed, test=verify.verify, args=(doc, held, first["plan"])):
        nonlocal checks
        old = obj[key]
        need(old != changed, "changed input")
        obj[key] = changed
        try:
            reject(test, *args)
        finally:
            obj[key] = old
        checks += 1

    dev, suite, rows = doc["device"], doc["suite"], doc["generations"]
    for k in ("lower.awk", "machine.awk", "cold.hepta", "seed.sh"):
        edit(dev["sources"], k, "0"*64)
    for k, value in (("pin_rechecked", False), ("cleanup_confirmed", False), ("awk_version", ""),
                     ("stdout_bytes", 0), ("abi", "x86_64"), ("elapsed_ns", 1)):
        edit(dev, k, value)
    for k, value in (("generation", 2), ("loaded_before", "0"*64), ("loaded_after", "0"*64),
                     ("elapsed_ns", 0), ("output_sha256", "0"*64), ("response_sha256", "00")):
        edit(rows[0], k, value)
    for k, value in (("controls", {}), ("driver_sha256", "0"*64), ("files", 128),
                     ("uploaded", "0"*64), ("upload_bytes", 23776307), ("stream_bytes", 0)):
        edit(suite, k, value)
    edit(doc["measured"]["clocks"][0], 0, -1)
    edit(doc["plan"], "steps_sha256", "0"*64)
    edit(doc["host_process_requests"], "adb", 76)
    edit(trace, "transfer_order", ["push", "push", "seed.sh", "badseed", "badchild", "full"],
         verify.traced, (second, trace))
    edit(trace, "manifest_keys", ["adb", "device", "linker"], verify.traced, (second, trace))
    edit(trace["counts"], "python", 2, verify.traced, (second, trace))
    reject(verify.fresh, first, first)
    reject(verify.boot.cold_stream, verify.boot.HEADER)
    reject(verify.boot.cold_stream, verify.boot.HEADER+bytes(3*872520))
    need(doc == first, "original preserved")
    print("PASS", checks+3, "evidence and stream rejection tests")


if __name__ == "__main__":
    main()
