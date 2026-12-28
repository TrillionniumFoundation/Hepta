"""Verify the same 18 HIA functions on arm64 macOS and in a linked iOS image.

Run on an Apple Silicon Mac with Xcode.  This invokes the macOS executable
only.  No iOS signing, provisioning, installation or device connection.
"""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SCAN = HERE.parent / "hia_scan_mobile"
sys.path[:0] = [str(HERE), str(SCAN)]
from inspect_image import inspect, pin, require
from suite import MACOS, produce


def check_locations(image, result):
    """Reject a changed byte at the start and end of every linked function."""
    failures = 0
    for key, record in result["functions"].items():
        offset = record["offset"]
        for pos in (offset, offset + record["bytes"] - 1):
            changed = bytearray(image)
            changed[pos] ^= 1
            try:
                inspect(bytes(changed))
            except ValueError as exc:
                if str(exc) != "different linked text " + key:
                    raise
                failures += 1
            else:
                raise ValueError("modified code accepted: " + key)
    require(failures == 36, "two checks for each of 18 functions")
    return failures


def verify(work):
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "native arm64 Mac required")
    mac = work / "mac"
    mac.mkdir()
    emitted = produce(PROJECT, mac, MACOS)
    prior = json.loads((SCAN / "build.json").read_bytes())["mac"]
    for field in ("objects", "receipts", "header"):
        require(emitted[field] == prior[field], "Mac " + field)
    subprocess.run(["clang", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-I.", "-I", SCAN, SCAN / "mac.c", "varied.o", "neon128.o", "-o", "probe"],
                   cwd=mac, check=True, timeout=60)
    obs = subprocess.run(["./probe"], cwd=mac, check=True, capture_output=True, timeout=60)
    require(not obs.stdout and obs.stderr == b"ASIMD 16384 2 2298 16 14992\n", "Mac guard checks")

    objects, linked = work / "objects", work / "linked"
    subprocess.run([sys.executable, "-IB", HERE / "emit.py", PROJECT, objects],
                   check=True, stdout=subprocess.DEVNULL, timeout=90)
    require((objects / "objects.json").read_bytes() == (HERE / "objects.json").read_bytes(),
            "different iOS object receipts")
    subprocess.run(["bash", HERE / "build.sh", objects, linked],
                   check=True, stdout=subprocess.DEVNULL, timeout=120)
    image = (linked / "Probe").read_bytes()
    result = inspect(image)
    for obj in emitted["receipts"].values():
        for fn in obj["functions"]:
            actual = result["functions"]["_" + fn["name"]]
            require((fn["bytes"], fn["sha256"]) == (actual["bytes"], actual["sha256"]),
                    "cross-platform function identity")
    return {
        "macos": {"version": platform.mac_ver()[0], "probe_sha256": pin((mac / "probe").read_bytes()),
                  "guard": obs.stderr.decode().strip(), "executed": True},
        "ios": result,
        "changed_text_rejections": check_locations(image, result),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with TemporaryDirectory() as folder:
        report = verify(Path(folder).resolve())
    print(json.dumps(report, indent=2, sort_keys=True))
