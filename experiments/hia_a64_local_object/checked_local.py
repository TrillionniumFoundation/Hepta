"""Checked, opt-in ARM64 ELF emission for the experimental local object profile."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_assembler")]
from local_source import bind
from local_reference import oracle
PRODUCT = "936ef82ee8342bc61423260997473683f7f662eec03c7b866779d42da761a5aa"
from qualify_arm import CAP, asm, checked, need, pin


def prepare(raw, *, executable=False):
    need(0 < len(raw) <= CAP, "source size")
    program = asm.assemble_program(raw)
    need(len(raw) <= CAP and len(asm.render_assembly(program).encode()) <= CAP - 32, "expanded source size")
    if executable:
        doc = program.as_dict()
        need(doc["module"] == "selfhost_exec" and not doc.get("exports"), "explicit selfhost_exec required")
        return bind.oracle(raw)
    return oracle(raw)


def emit(raw, assembler, qemu=None, *, executable=False):
    expected = prepare(raw,executable=executable)
    binary = checked(assembler, PRODUCT)
    if qemu:
        qemu = qemu.resolve(strict=True)
        emulator = pin(qemu.read_bytes())
    else:
        need(platform.system() == "Linux" and platform.machine() == "aarch64", "native ARM64 Linux host")
    with TemporaryDirectory(prefix="hia-local-checked-") as cwd:
        tool = Path(cwd) / "hia-local"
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
    parser.add_argument("--executable", action="store_true", help="require explicit selfhost_exec instead of an object")
    args = parser.parse_args()
    try:
        data = emit(sys.stdin.buffer.read(CAP+1), args.assembler, args.qemu, executable=args.executable)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(data)
