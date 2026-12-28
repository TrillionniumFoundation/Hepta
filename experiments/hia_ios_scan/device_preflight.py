"""Read CoreDevice's local inventory and check the independently linked iOS probe.

No pairing, DDI mounting, application installation or device process launch.
A successful inventory check never qualifies device execution.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def summarize(document):
    """Project the v5 inventory onto non-identifying facts. Reject ambiguity."""
    info = document["info"]
    if (info["commandType"] != "devicectl.list.devices" or info["outcome"] != "success"
            or info["jsonVersion"] != 5):
        raise ValueError("unexpected devicectl envelope")
    devices = document["result"]["devices"]
    if not isinstance(devices, list):
        raise ValueError("expected device list")
    candidates = []
    for row in devices:
        hw = row["properties"]["hardware"]
        if hw.get("platform") == "iOS" and hw.get("reality") == "physical":
            candidates.append(row)
    facts = {"physical_ios_count": len(candidates)}
    if len(candidates) != 1:
        return facts, ["NO_PHYSICAL_IOS" if not candidates else "AMBIGUOUS_PHYSICAL_IOS"]
    row = candidates[0]
    props = row["properties"]
    conn, hw = props["connection"], props["hardware"]
    state, software = props["state"], props["software"]
    old = row.get("deviceProperties", {})
    version = software["osVersionNumber"]["components"]
    if not version or type(version[0]) is not int:
        raise ValueError("unknown iOS version")
    # Xcode 27.3 exposes DDI availability only in the compatibility data.
    # Absence does not prove that a developer image is mounted.
    ddi = old.get("ddiServicesAvailable")
    if type(ddi) is not bool:
        ddi = None
    tunnel = conn.get("state")
    if tunnel not in ("connected", "disconnected", "connecting"):
        tunnel = "unknown"
    compat = row.get("connectionProperties", {})
    if compat.get("tunnelState", tunnel) != tunnel:
        tunnel = "unknown"
    facts.update(
        supports_arm64=any(cpu.get("type") == 0x0100000c and cpu.get("subtype") == 0
                           for cpu in hw["supportedCPUTypes"]),
        os_meets_minimum=version[0] >= 16,
        paired=conn.get("pairingState") == "paired",
        booted=state.get("bootState") == "booted",
        developer_mode=state.get("developerModeStatus", {}).get("enabled", {}).get("mode") == 1
                       and old.get("developerModeStatus", "enabled") == "enabled",
        tunnel=tunnel,
        ddi_services=ddi,
    )
    gates = [
        (facts["supports_arm64"], "ARM64_UNCONFIRMED"),
        (facts["os_meets_minimum"], "IOS_16_REQUIRED"),
        (facts["paired"], "PAIRING_UNCONFIRMED"),
        (facts["booted"], "BOOT_UNCONFIRMED"),
        (facts["developer_mode"], "DEVELOPER_MODE_UNCONFIRMED"),
        (tunnel == "connected", "TUNNEL_NOT_CONNECTED"),
        (ddi is True, "DDI_UNCONFIRMED" if ddi is None else "DDI_UNAVAILABLE"),
    ]
    return facts, [reason for ok, reason in gates if not ok]


def inventory(work):
    # Use a private file since the vendor tool can mix setup messages with stdout.
    path = work / "inventory.json"
    result = subprocess.run(["/usr/bin/xcrun", "devicectl", "list", "devices", "--timeout", "15",
                             "--json-output", path], capture_output=True, timeout=35)
    warning = b"Install Failed:" in result.stdout + result.stderr
    if result.returncode:
        return {}, ["INVENTORY_COMMAND_FAILED"], warning
    facts, failures = summarize(json.loads(path.read_bytes()))
    return facts, failures, warning


def preflight():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_apple import verify
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder).resolve()
        apple = verify(work)
        ios = apple["ios"]
        probe = work / "linked" / "Probe"
        signature = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", probe],
                                   capture_output=True, timeout=30)
        try:
            facts, failures, warning = inventory(work)
        except (OSError, subprocess.TimeoutExpired, KeyError, IndexError, ValueError, TypeError, AttributeError):
            facts, failures, warning = {}, ["INVENTORY_UNVERIFIED"], None
        if warning:
            failures.append("XCODE_SETUP_WARNING")
        if signature.returncode:
            failures.append("PROBE_SIGNATURE_UNVERIFIED")
        return {
            "schema": "hepta.hia.ios-probe-preflight.v1",
            "scope": "local CoreDevice inventory and linked Mach-O only",
            "target": ios["target"],
            "linked_sha256": ios["probe_sha256"],
            "linked_functions": len(ios["functions"]),
            "probe_signature_verified": signature.returncode == 0,
            "inventory": facts,
            "xcode_setup_warning": warning,
            "blockers": failures,
            "application_install_attempted": False,
            "device_execution": False,
        }


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    report = preflight()
    print(json.dumps(report, indent=2, sort_keys=True))
    sys.exit(2 if report["blockers"] else 0)
