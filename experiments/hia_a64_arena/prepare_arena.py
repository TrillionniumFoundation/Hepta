"""One explicit support-object compilation, outside the restart path."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent/"hia_a64_native"
sys.path.insert(0, str(NATIVE))
import handoff
from native import need, pin, canonical, cycle, reference
import prepare


def source():
    normal = prepare.source(False)
    prefix = normal[:normal.index(b"int observer_main(void) {")]
    need(prefix.count(b", workspace[MAX+64]") == 1, "retained runtime")
    return prefix.replace(b", workspace[MAX+64]", b"")+(HERE/"arena.c").read_bytes()


def main(root, manifest, output):
    need(not output.exists() and not output.is_relative_to(root), "fresh private directory")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_android_arm64_scalar import pinned_tools
    tools = pinned_tools(json.loads(manifest.read_bytes()))
    seed = handoff.basis()
    clang = tools["clang"]
    need(clang["sha256"] == seed["tools"]["clang"], "reviewed Clang")
    handoff.sources(root)
    raw = source()
    args = [*cycle.link.prior.CFLAGS, "-c", "arena.c", "-o", "arena.o"]
    with tempfile.TemporaryDirectory(dir=output) as temp:
        path = Path(temp)
        (path/"arena.c").write_bytes(raw)
        for dst, src in cycle.link.prior.COPIES.items():
            (path/dst).write_bytes((root/"tools"/src).read_bytes())
        subprocess.run([clang["invocation_path"], *args], cwd=path, timeout=30, check=True)
        obj = (path/"arena.o").read_bytes()
    elf = reference.Relocatable(obj)
    doc = dict(schema="hepta.hia.a64-arena-preparation.v1", scope="freestanding observer",
               clang_sha256=clang["sha256"], command=args, source_sha256=pin(raw), object_sha256=pin(obj),
               object_bytes=len(obj), sections=elf.names, commit=seed["commit"])
    need(elf.names[2:7] == [".text", ".rela.text", ".text.unlikely.", ".bss", ".rodata.str1.1"],
         "bounded runtime shape "+str(elf.names))
    (output/"arena.o").write_bytes(obj)
    (output/"prepared.json").write_bytes(canonical(doc))
    print("verified", len(obj), pin(obj), pin(canonical(doc)))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "manifest", "output"):
        args.add_argument("--"+key, type=Path, required=True)
    main(*(v.resolve() for v in vars(args.parse_args()).values()))
