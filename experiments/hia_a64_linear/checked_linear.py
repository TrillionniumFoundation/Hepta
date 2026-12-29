"""Emit one of the six approved compiler images with the stricter ARM64 assembler."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_a64_owner")]
from checked_owner import SOURCES, prepare
from qualify_arm import CAP, checked, need, pin

SOURCE = "159cbc4907f801197ba67c5cbb71fc87b40b60e287f7fc4f86b7ea88d36278d0"
PRODUCT = "dc12796728564735e9f3eeabdd01465580f246912270a3c25ce942510b3b5f69"


def emit(profile, raw, assembler, qemu=None):
    expected = prepare(profile, raw)
    data = checked(assembler, PRODUCT)
    if qemu:
        qemu = qemu.resolve(strict=True)
        emulator = pin(qemu.read_bytes())
    else:
        need(platform.system() == "Linux" and platform.machine() == "aarch64", "native ARM64 Linux host")
    with TemporaryDirectory(prefix="hia-linear-") as cwd:
        file = Path(cwd)/"hia-linear"
        with file.open("xb") as stream:
            stream.write(data)
        file.chmod(0o500)
        command = [qemu, file] if qemu else [file]
        p = subprocess.run(command, input=raw, capture_output=True, cwd=cwd, env={"PATH":""}, timeout=60)
        checked(file, PRODUCT)
        if qemu:
            checked(qemu, emulator)
        need(p.returncode == 0 and not p.stderr and p.stdout == expected, "native emission")
        return p.stdout


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=tuple(SOURCES))
    parser.add_argument("assembler", type=Path)
    parser.add_argument("--qemu", type=Path)
    args = parser.parse_args()
    try:
        result = emit(args.profile, sys.stdin.buffer.read(CAP+1), args.assembler, args.qemu)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(result)
