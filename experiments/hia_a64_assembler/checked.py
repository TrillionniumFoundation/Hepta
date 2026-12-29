"""Emit an ARM64 ELF after host Core admission and independent byte comparison."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qualify_arm import ASM, CAP, CROSS, asm, checked, need, oracle, pin


def admit(raw):
    need(0 < len(raw) <= CAP, "source size")
    doc = asm.assemble_program(raw)
    need(doc.as_dict()["module"] == "selfhost_exec", "explicit selfhost_exec module required")
    need(len(asm.render_assembly(doc).encode()) <= CAP - 32, "expanded assembly size")
    return oracle(raw)


def emit(raw, executable, qemu=None):
    expected = admit(raw)
    image = executable.resolve(strict=True).read_bytes()
    digest = pin(image)
    need(digest in (ASM, CROSS), "unknown assembler")
    if qemu is None:
        arch = "aarch64" if digest == ASM else "x86_64"
        need(platform.system() == "Linux" and platform.machine() == arch, "wrong native host")
    else:
        need(digest == ASM, "QEMU expects the ARM64 assembler")
        qemu = qemu.resolve(strict=True)
        qpin = pin(qemu.read_bytes())
    with TemporaryDirectory(prefix="hia-checked-arm-") as private:
        exe = Path(private) / "hia-as"
        with exe.open("xb") as stream:
            stream.write(image)
        exe.chmod(0o500)
        command = [qemu, exe] if qemu else [exe]
        p = subprocess.run(command, input=raw, cwd=private, env={"PATH": ""},
                           capture_output=True, timeout=60)
        checked(exe, digest)
        if qemu:
            checked(qemu, qpin)
        need(p.returncode == 0 and not p.stderr, "assembler refused the source")
        need(p.stdout == expected, "ELF disagreement")
        return p.stdout


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembler", type=Path)
    parser.add_argument("--qemu", type=Path)
    args = parser.parse_args()
    try:
        product = emit(sys.stdin.buffer.read(CAP + 1), args.assembler, args.qemu)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(product)
