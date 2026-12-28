"""Reconstruct the Android replay and check the retained Apple observations."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "experiments/hia_a64_cold"))
import audit

FULL = "8234db8db22e3b02bdce54d684b2982ef14190204868c1c822d4525fc53c3525"
APPLE = "df916407d48ee6dc0bf7abe5d3dff62bc36e6397c2ab8ecbd13707e1911d3a97"


def check():
    first, _ = audit.retained()
    delta = json.loads((HERE / "android-delta.json").read_bytes())
    trial = audit.recover(first, delta)
    audit.need(audit.record.delta(trial) == delta, "unexpected delta fields")
    audit.need(audit.pin(audit.canonical(trial)) == FULL, "complete Android receipt")
    audit.verify(trial)
    print("Android receipt matches, 144 processes and 968 calls")

    phone = HERE / "phone.json"
    audit.need(audit.pin(phone.read_bytes()) == "0ecc76d460dcbc4e458e8a217fc6434bbfe81333ec3637816e0ef8327ff7f5cd",
               "phone-side trial receipt")
    subprocess.run([sys.executable, "-IB", ROOT / "experiments/hia_a64_awk/verify_awk.py",
                    "--compare", phone], check=True)
    print("Android phone-side bootstrap receipt matches")

    raw = (HERE / "apple.json").read_bytes()
    audit.need(audit.pin(raw) == APPLE, "Apple receipt")
    report = json.loads(raw)
    link = json.loads((ROOT / "experiments/hia_ios_scan/link.json").read_bytes())
    audit.need(report["ios"] == link and not link["device_execution"] and
               len(link["functions"]) == 18 and report["changed_text_rejections"] == 36,
               "iOS first and last byte checks")
    mac = report["macos"]
    audit.need(mac["executed"] and mac["guard"] == "ASIMD 16384 2 2298 16 14992", "macOS guards")
    print("macOS native guard and iOS link receipts match, no iOS execution")


if __name__ == "__main__":
    check()
