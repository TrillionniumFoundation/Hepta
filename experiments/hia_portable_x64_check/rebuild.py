"""Produce fresh portable source, G3 objects and zero-import images for verify.py."""
import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_portable_x64_check.verify import corpus, digest, require
from hepta.hia_agent_assembly import render_assembly

G3_ELF = "856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec"


def link_object(obj):
    """For trusted test outputs only. The returned image is never loaded."""
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "source.o").write_bytes(obj)
        subprocess.run(["/usr/bin/ld", "-m", "elf_x86_64", "-shared", "-z", "defs",
                        "-z", "noexecstack", "-z", "relro", "-z", "now", "--build-id=none",
                        "--hash-style=both", "source.o", "-o", "final.so"], check=True,
                       cwd=root, timeout=20, env={"PATH": "", "LC_ALL": "C"})
        return (root / "final.so").read_bytes()


def invoke(tool, arg, raw):
    p = subprocess.run([tool, arg], input=raw, capture_output=True, timeout=45, check=True,
                       env={"PATH": "", "LC_ALL": "C"})
    require(not p.stderr and p.stdout, "unexpected assembler response")
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path, help="trusted G3 elf command")
    parser.add_argument("products", type=Path, help="new output directory")
    parser.add_argument("--portable", type=Path, help="also compare a trusted hia-assemble command")
    args = parser.parse_args()
    elf = args.elf.resolve(strict=True)
    require(digest(elf.read_bytes()) == G3_ELF, "G3 elf changed")
    args.products.mkdir(mode=0o700)
    for row in corpus():
        name = row["name"]
        raw = render_assembly(dict(row["document"], exports=[name])).encode()
        obj = invoke(elf, "assemble", raw)
        if args.portable:
            other = invoke(args.portable.resolve(strict=True), "x86_64-unknown-linux-gnu", raw)
            require(other == obj, "portable object mismatch")
        image = link_object(obj)
        for suffix, data in ((".hepta", raw), (".o", obj), (".so", image)):
            (args.products / (name + suffix)).write_bytes(data)


if __name__ == "__main__":
    main()
