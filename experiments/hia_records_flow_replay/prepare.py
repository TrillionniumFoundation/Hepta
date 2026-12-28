"""Prepare a private variant of the pinned workspace study for a different native toolchain."""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "hia_records_flow"
PINS = {
    "build.py": "0130cdae27fcfa9281d060e74dc025b638ecde9e58b453d478ca4f1c2963f284",
    "flow.py": "d8da4d522c8fa682d1dec363db98e84a2c0da7c808ca5b771ba42285f6dde5c1",
    "analyze_flow.py": "3e83a0c1028e09e7e08f2cec2fdfdb8ee5eebcb5c91ddee98cfa389274c408a6",
}

# The original trial pins host-specific ELF images. Retain all HIA pins,
# require reproducible controls and bind the new native images in build.json.
OLD = '''    need(versions == study["versions"] and all(m["binary_info"](work/k) == study["binaries"][k]
         for k in ("planner","reader","rust","cpp")), "native baselines")'''
NEW = '''    need(all(m["binary_info"](work/k) == study["binaries"][k]
             for k in ("planner", "reader")), "HIA baselines")'''
MARK = '    images = {k.name:m["binary_info"](k) for k in sorted(work.iterdir())}'
DOUBLE = '''    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=work.parent) as tmp:
        for tool, cc, ext in (("rust", "rustc", "rs"), ("cpp", "g++", "cpp")):
            need(subprocess.check_output([cc, "--version"], text=True).splitlines()[0] == versions[tool],
                 "changed tool version")
            for name, source in ((tool, compare/("records."+ext)),
                                 ("plan_"+tool, exp/("hia_partition_compare/partition."+ext))):
                out = Path(tmp)/name
                subprocess.run([cc, *m["FLAGS"][tool], source, "-o", out],
                               cwd=tmp, timeout=120, check=True)
                need(m["binary_info"](out) == images[name] and out.read_bytes() == (work/name).read_bytes(),
                     "nonreproducible native command " + name)
'''


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(dest):
    dest.mkdir(mode=0o700)
    for name, pin in PINS.items():
        raw = (ORIGINAL/name).read_bytes()
        if digest(raw) != pin:
            raise ValueError("unexpected original " + name)
        if name == "build.py":
            source = raw.decode()
            if source.count(OLD) != 1 or source.count(MARK) != 1:
                raise ValueError("unexpected study layout")
            raw = source.replace(OLD, NEW).replace(MARK, MARK + "\n" + DOUBLE).encode()
        (dest/name).write_bytes(raw)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
