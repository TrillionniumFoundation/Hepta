"""Negative controls for the evidence, dependency order, input slices and generated driver."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_resident as v
from flow import pin, recipe, need


def rejected(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError("unexpected acceptance by "+call.__name__)


def main():
    retained, first, second = v.retained()
    doc = deepcopy(first)
    trace = v.audit.load(HERE/"trace.json", v.TRACE)
    checks = 0

    def edit(obj, key, value, call, *args):
        nonlocal checks
        old = obj[key]
        need(old != value, "distinct negative")
        obj[key] = value
        try:
            rejected(call, *args)
        finally:
            obj[key] = old
        checks += 1

    device = doc["device"]
    for key, value in (("pin_rechecked", False), ("cleanup_confirmed", False), ("api", 32),
                       ("controls", {"badseed":91}), ("upload_bytes", 23776308), ("files", 129),
                       ("stream_bytes", 0), ("seed_sha256", "0"*64), ("uploaded", "0"*64)):
        edit(device, key, value, v.verify, doc, retained)
    for key in ("steps_sha256", "rows_sha256", "generated", "dynamic_requests", "response_bytes_reused"):
        edit(doc["plan"], key, None, v.verify, doc, retained)
    edit(doc["measured"]["clocks"][0], 0, 0, v.verify, doc, retained)
    edit(doc["measured"]["streams"], 0, "aa", v.verify, doc, retained)
    edit(doc["measured"]["streams"], doc["measured"]["clocks"].index([]), "0"*64, v.verify, doc, retained)
    edit(doc["host_process_requests"], "adb", 50, v.verify, doc, retained)
    edit(trace, "transfer_order", ["push", "badseed", "push", "badchild", "full"], v.traced, second, trace)
    edit(trace["counts"], "adb", 50, v.traced, second, trace)
    edit(trace, "manifest_keys", ["adb", "device", "clang"], v.traced, second, trace)
    rejected(v.fresh, first, first)
    need(doc == first, "unchanged first receipt")

    digest = pin(b"any")
    one = dict(program="cold", program_sha256=digest, text_bytes=8, response_bytes=65576,
               output="generation1", output_sha256=digest, output_bytes=65536,
               calls=["test"], static_sha256=digest, static_bytes=20, wire_sha256=digest, segments=[], status=0)
    two = dict(one, program="generation1", output=None, output_sha256="", output_bytes=0, response_bytes=40,
               segments=[(-1, 0, 20), (0, 32, 8)])
    steps = [one, two]
    recipe(steps)
    for field, value in (("program", "future"), ("program_sha256", "0"*64), ("wire_sha256", "0"*63+"X"),
                         ("segments", [(1, 0, 4)]), ("segments", [(0, 65570, 8)]),
                         ("segments", [(-1, 0, 21)]), ("segments", [(0, -1, 8)])):
        edit(two, field, value, recipe, steps)
    for field, value in (("output", "cold"), ("output_bytes", 16), ("response_bytes", 65577),
                         ("status", 86), ("calls", ["a", "b"])):
        edit(one, field, value, recipe, steps)
    print("PASS", checks+1, "evidence and script rejection controls")


if __name__ == "__main__":
    main()
