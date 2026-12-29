"""Verify recorded named-assembler sessions and the canonical input bytes offline."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import usb_named as driver


def need(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, digest):
    data = path.read_bytes()
    need(sha256(data).hexdigest() == digest, "receipt " + path.name)
    return json.loads(data)


def verify():
    control = checked(HERE/"replay-qemu.json", "991dc60ed0cac622908e5cc42ea68c5d499df92139169acbaecca8744cfee7fb")
    physical = checked(HERE/"replay-usb.json", "f07901b8024961fb057ac2bc04322eef6adf929b142df063d1fef1c56e7ab316")
    for key in ("schema", "driver_sha256", "previous_usb_sha256", "named_qemu_sha256", "bulk_qemu_sha256",
                "move_proof_sha256", "toggle_proof_sha256", "generations_sha256", "calls"):
        need(control[key] == physical[key], "different " + key)
    need(driver.pin((HERE/"usb_named.py").read_bytes()) == physical["driver_sha256"], "driver")
    need(not control["device_execution"] and physical["device_execution"] and physical["original_binding"],
         "execution identity")
    need(physical["session_directories_removed"] and not physical["app_installed"], "physical cleanup")
    need(physical["generations_sha256"] == [driver.NAMED]*3, "self builds")
    need(len(physical["calls"]) == 24 and physical["status"] == "PASS", "all calls")
    sessions = physical["sessions"]
    need(len(sessions) == 7 and [s["sha256_checks"] for s in sessions] == [2,2,2,2,8,20,12], "pin coverage")
    need(all(s["cleanup_confirmed"] and s["pin_rechecked"] and s["usb"] and s["api"] == 36 and
             s["abi"] == "arm64-v8a" for s in sessions), "binding and cleanup")
    for row, (request, result, status) in zip(physical["calls"][-6:], driver.moves(), strict=True):
        need((row["input_sha256"], row["output_sha256"], row["status"]) ==
             (driver.pin(request), driver.pin(result), status), "move output")


if __name__ == "__main__":
    verify()
    print("PASS 24 calls, 7 verified USB cleanups")
