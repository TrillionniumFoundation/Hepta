"""Replay the fixed final-ELF proof and independently compile the one-byte semantic control."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toggle_proof as proof
from toggle_proof import need, pin

ASSEMBLER = "8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376"


def replay(elf, source, receipt, assembler, qemu):
    src, image, usb = source.read_bytes(), elf.read_bytes(), receipt.read_bytes()
    result = proof.verify(image, src, usb)
    need(src.count(b"const 32\n") == 1, "source constant")
    changed = src.replace(b"const 32\n", b"const 33\n")
    negative = []

    def refuse(name, data, core=src, observed=usb):
        try:
            proof.verify(data, core, observed)
        except ValueError:
            negative.append(name)
        else:
            raise ValueError("unexpected admission " + name)

    def flip(offset):
        return image[:offset] + bytes([image[offset] ^ 1]) + image[offset + 1:]

    refuse("wrong-source", image, changed)
    refuse("wrong-observation", image, observed=usb + b"\n")
    refuse("short-image", image[:-1])
    refuse("wrong-ISA", flip(18))
    refuse("executable-stack", flip(180))
    refuse("different-caller", flip(0x1b0))
    refuse("different-loop-edge", flip(0x22ec))
    refuse("different-guard", flip(0x21d4))
    refuse("changed-padding", flip(0x3000))
    assembler = assembler.resolve(strict=True)
    qemu = qemu.resolve(strict=True)
    qpin = pin(qemu.read_bytes())
    need(pin(assembler.read_bytes()) == ASSEMBLER, "assembler identity")
    with TemporaryDirectory(prefix="hia-toggle-machine-") as temporary:
        directory = Path(temporary)

        def execute(tool, raw):
            run = subprocess.run([qemu, tool], input=raw, cwd=directory, env={"PATH": ""},
                                 capture_output=True, timeout=60)
            need(not run.returncode and not run.stderr, "process")
            return run.stdout

        need(execute(assembler, src) == image, "original mobile bytes")
        other = execute(assembler, changed)
        need(pin(other) == proof.MUTANT, "pinned modified program")
        offsets = [i for i, (a, b) in enumerate(zip(image, other, strict=True)) if a != b]
        need(offsets == [0x21f8], "exactly one differing byte")
        refuse("mutant-not-accepted-as-original", other)
        for key, product, mask in (("original", image, 32), ("control", other, 33)):
            tool = directory / key
            tool.write_bytes(product)
            tool.chmod(0o500)
            need(execute(tool, b"\x00") == bytes([mask]), "single-byte counterexample")
            values = bytes(range(256))
            need(execute(tool, values) == bytes(x ^ mask for x in values), "all byte values")
    need(qpin == pin(qemu.read_bytes()) and pin(assembler.read_bytes()) == ASSEMBLER, "tools changed")
    result.update(execution="qemu-aarch64 on Linux", qemu_sha256=qpin, assembler_sha256=ASSEMBLER,
                  negative_controls=negative, both_masks_all_256_values=True,
                  control_source_sha256=pin(changed), different_byte_offsets=offsets,
                  counterexample_reproduced=True, replay_sha256=pin(Path(__file__).read_bytes()))
    return result


if __name__ == "__main__":
    need(len(sys.argv) == 6, "supply ELF, toggle.hepta, usb.json, ARM64 assembler and QEMU")
    print(json.dumps(replay(*(Path(arg) for arg in sys.argv[1:])), indent=2, sort_keys=True))
