"""Checked, opt-in ARM64 ELF emission for the unified experimental ARM64 profile."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_assembler")]
from unit_source import bind
import unit_reference as ref
import signed_reference as signed
from export_source import scalar
PRODUCT = "94ca8294f24db8388752ce6726b11efc219a510de6c9694ecf0cb3de5b38b4a8"
from qualify_arm import CAP, asm, checked, need, pin


def prepare(raw, *, kind):
    need(0 < len(raw) <= CAP, "source size")
    program = asm.assemble_program(raw)
    need(len(raw) <= CAP and len(asm.render_assembly(program).encode()) <= CAP - 32, "expanded source size")
    if kind=="exec":
        doc = program.as_dict()
        need(doc["module"] == "selfhost_exec" and not doc.get("exports"), "explicit selfhost_exec required")
        try:
            return bind.oracle(raw)
        except ValueError:
            return ref.executable_oracle(raw)
    if kind=="signed":
        return signed.oracle(raw)
    if kind=="scalar":
        return scalar(program)
    need(kind=="local","explicit supported kind")
    return ref.oracle(raw)


def emit(raw, assembler, qemu=None, *, kind):
    expected = prepare(raw,kind=kind)
    binary = checked(assembler, PRODUCT)
    if qemu:
        qemu = qemu.resolve(strict=True)
        emulator = pin(qemu.read_bytes())
    else:
        need(platform.system() == "Linux" and platform.machine() == "aarch64", "native ARM64 Linux host")
    with TemporaryDirectory(prefix="hia-unit-checked-") as cwd:
        tool = Path(cwd) / "hia-unit"
        with tool.open("xb") as stream:
            stream.write(binary)
        tool.chmod(0o500)
        command = [qemu, tool] if qemu else [tool]
        p = subprocess.run(command, input=raw, capture_output=True, cwd=cwd, env={"PATH": ""}, timeout=60)
        checked(tool, PRODUCT)
        if qemu:
            checked(qemu, emulator)
        need(not p.stderr and p.returncode == 0, "native refusal")
        need(p.stdout == expected, "different ELF bytes")
        return p.stdout


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembler", type=Path)
    parser.add_argument("--qemu", type=Path)
    parser.add_argument("--kind",required=True,choices=("exec","local","signed","scalar"))
    args = parser.parse_args()
    try:
        data = emit(sys.stdin.buffer.read(CAP+1), args.assembler, args.qemu, kind=args.kind)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(data)
