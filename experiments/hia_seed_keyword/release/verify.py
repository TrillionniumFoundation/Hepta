"""Check independent admission records for the recovered keyword compiler."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIRECT = HERE.parents[1] / "hia_direct_controller"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check():
    trace = HERE / "census-6155da3.json"
    result = HERE / "install-6155da3.json"
    need(digest(trace) == "696aafcc9ea2665735a41f586fd9b00c7c3435fedca1d4f69db7790ca1423e1c"
         and digest(result) == "86a6d85cee7d1d98127e8ce3d497df92213918a272b03b6fea5470bce4053b6c",
         "changed replay receipts")
    census, install = read(trace), read(result)
    need(census["observer"] == digest(DIRECT / "trace.py")
         and install["observer"] == digest(DIRECT / "receipt.py"), "observer")
    need(census["connections"] == census["executable_descriptors"] == 0 and
         sum(census["native_attempts"].values()) == 1096 and sum(census["host_attempts"].values()) == 3199 and
         census["total_attempts"] == 4295, "process scope")
    for key, name in (("suite", "stdio.json"), ("schema", "schema-40f.json"),
                      ("service", "service.json"), ("log", "combined.log")):
        need(census[key] == digest(DIRECT / name), key)
    need(len(install["roles"]) == 19 and len(install["refused"]) == 36 and
         install["exec_records"] == 87 and install["package"] == census["package"], "inventory")
    for reference in ("install-40e.json", "install-40f.json"):
        old = read(DIRECT / reference)
        for key in ("package", "manifest", "roles", "refused", "tools", "installer"):
            need(install[key] == old[key], reference + " " + key)
    cont = read(HERE / "continuation-38c94fa.json")
    need(cont["status"] == "PASS" and cont["cold_checks"] == 11 and cont["unique_tests"] == 126
         and cont["native_stream_calls"] == 61 and cont["sealed_children"] == 548
         and cont["transport_images"] == 6 and cont["bounded_packer_guard_children"] == 6
         and cont["refusals"] == 71 and cont["command_cases"] == 284
         and not cont["production_activated"], "continuation qualification")
    expected = read(HERE.parents[1] / "hia_native_continuation_build/tests.json")
    for k in ("groups", "schema", "host_verification_copy_and_publication", "direct_wheel_replays"):
        need(cont[k] == expected[k], k)
    print("PASS recovered compiler, v26 controller installation and six continuation transports")


if __name__ == "__main__":
    check()
