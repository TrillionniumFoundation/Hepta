"""Checked, opt-in ARM64 executable emission for the six compiler workspace profiles."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from owner_reference import SOURCES, executable_oracle
from qualify_arm import CAP, checked, need, pin

SOURCE = "f95d3d39c37d4943359ebe3884f400e91484fbb8134fe11c2c2f28ddf6b05992"
PRODUCT = "6e3100ec106b012747387f9a51a876a145701fdf43a1f81d7f0788f04b1757d7"
ARM = {
    "large":    "63cbf98cc051f2dae8645151a0d95edff9b307001cb0cdecba2d3e35efede3a1",
    "fused":    "fa83b9167b124f50e9e6254e751327a58ee64e01e48fe44bcd50d4f3a7a7c474",
    "wide":     "688f484ef1e3de1102d7bcbe363e0b3b6f7148491b74a5f6a5c0d57925609807",
    "legacy":   "b322639cdc4d6436bc1508e9057acf75dd5f21ce604c8e13f406030f68e9a82d",
    "tuples":   "70c2c39eebff38e8b6d818bc4de11664fff95b67a5ec6b42c26943406fd60775",
    "borrowed": "1a4320c6ef930e8f4077ec47e94a904fc8cfb21eb2350f207aed1e22f16788ba",
}


def prepare(profile, raw):
    need(profile in SOURCES and 0 < len(raw) <= CAP and pin(raw) == SOURCES[profile],
         "reviewed compiler source required")
    image = executable_oracle(raw)
    need(pin(image) == ARM[profile], "independent image identity")
    return image


def emit(profile, raw, assembler, qemu=None):
    image = prepare(profile, raw)
    binary = checked(assembler, PRODUCT)
    if qemu:
        qemu = qemu.resolve(strict=True)
        emulator = pin(qemu.read_bytes())
    else:
        need(platform.system() == "Linux" and platform.machine() == "aarch64", "native ARM64 Linux host")
    with TemporaryDirectory(prefix="hia-owner-checked-") as cwd:
        tool = Path(cwd) / "hia-owner"
        with tool.open("xb") as stream:
            stream.write(binary)
        tool.chmod(0o500)
        command = [qemu, tool] if qemu else [tool]
        p = subprocess.run(command, input=raw, capture_output=True, cwd=cwd, env={"PATH": ""}, timeout=60)
        checked(tool, PRODUCT)
        if qemu:
            checked(qemu, emulator)
        need(not p.stderr and p.returncode == 0, "native refusal")
        need(p.stdout == image, "different ARM64 ELF bytes")
        return p.stdout


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=tuple(SOURCES))
    parser.add_argument("assembler", type=Path)
    parser.add_argument("--qemu", type=Path)
    args = parser.parse_args()
    try:
        data = emit(args.profile, sys.stdin.buffer.read(CAP+1), args.assembler, args.qemu)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(data)
