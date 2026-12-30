"""Rebuild the fixed 16-module assembler without executing a prior HIA program."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BUNDLE = "7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca"
IMAGE = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
OTHER = "0b1a86816abec5dacd48218f7af82624768d28f21bd1193127927661ac2e3219"
ALTERED = "3c2a882e4732807457609920e05397dbb56a15b3e028335e8e1ae73836dd7814"
LAYOUT = "6ad339897a7bf3b40ff46182ca8df66aeec894ff244bc82e51d1aa2f763444f5"
ENTRIES = ("entry prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat "
           "render.flat render-flat.flat enum lower pack linker fp64 wide legacy").split()
MODELS = {"gcc": ["gcc", "-O1"], "clang": ["clang", "-O2", "-fsanitize=undefined",
                                        "-fno-sanitize-recover=all"]}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def fixed(data, pin):
    require(digest(data) == pin, ("identity", digest(data), pin))
    return data


def store(path, data):
    with path.open("xb") as handle:
        handle.write(data)


def run(argv, cwd, data=b"", build=False):
    env = {"PATH": "/usr/bin:/bin" if build else "", "LC_ALL": "C", "TMPDIR": str(cwd)}
    p = subprocess.run(argv, input=data, capture_output=True, env=env, cwd=cwd, timeout=180)
    require(p.returncode == 0 and not p.stderr, (str(argv[0]), p.returncode, p.stderr[:600]))
    return p.stdout


def records(raw):
    pos = 0
    result = {}
    def take(label, limit):
        nonlocal pos
        size = int.from_bytes(raw[pos:pos+8], "little")
        pos += 8
        require(0 < size <= limit and pos + size <= len(raw), label)
        result[label] = raw[pos:pos+size]
        pos += size
    for i, name in enumerate(ENTRIES):
        if i:
            take(name + ".normal", 2**20)
            take(name + ".raw", 2**20)
        take(name + ".o", 2**20)
    take("hia-dispatch", 2**23)
    require(pos == len(raw) and len(result) == 50, "record count")
    return result


def variant(build, bundle):
    old = (build / "src/pack.hepta").read_bytes()
    def little(tag):
        return str(int.from_bytes(tag, "little")).encode()
    require(old.count(little(b"HBF1")) == bundle.count(old) == 1, "selector")
    new = old.replace(little(b"HBF1"), little(b"HBF2"))
    return fixed(bundle.replace(old, new), OTHER)


def cold(work, bundle, changed, engines):
    # The C files are generated ONCE from four original role definitions.
    # The changed text is passed only as the next generation's data.
    commands = ["normalize.c", "emit.c", "pack.c", "link_image.c"]
    working = work / "model"
    working.mkdir()
    record = json.loads(run([sys.executable, "-IBS", HERE / "reference.py", work / "rebuild.bundle",
                             working], working))
    require(sorted(name + ".c" for name in record) == sorted(commands), "roles")
    normal = alternative = None
    for name in engines:
        command = working / name
        run([*MODELS[name], "-std=c11", "-Werror", "-I", HERE, *commands, HERE / "driver.c",
             "-o", command], working, build=True)
        first = run([command], working, bundle)
        second = run([command], working, changed)
        if normal is not None:
            require(first == normal and second == alternative, name + " disagreement")
        normal, alternative = first, second
    original = records(normal)
    other = records(alternative)
    img = fixed(original["hia-dispatch"], IMAGE)
    alt = fixed(other["hia-dispatch"], ALTERED)
    differences = sorted(k for k in original if original[k] != other[k])
    require(differences == ["hia-dispatch", "pack.normal", "pack.o", "pack.raw"], differences)
    (work / "objects").mkdir()
    for key, value in original.items():
        if key.endswith((".raw", ".o")):
            store(work / "objects" / key, value)
    require(img != alt, "source sensitivity")
    report = dict(translation=record, stage_sha256=digest(normal), stage_bytes=len(normal),
                  changed_stage_sha256=digest(alternative), changed_fields=differences,
                  variant_executed=False, variant_elf=digest(alt), variant_source=digest(changed),
                  stages={key: dict(bytes=len(v), sha256=digest(v)) for key, v in original.items()})
    return img, alt, report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("hepta", type=Path)
    cli.add_argument("new_directory", type=Path)
    cli.add_argument("--one", choices=sorted(MODELS))
    args = cli.parse_args()
    require(platform.system() == "Linux" and platform.machine() == "x86_64"
            and os.sysconf("SC_PAGE_SIZE") == 4096, "host")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o077)
    root = args.hepta.resolve(strict=True)
    work = args.new_directory.resolve()
    require(not work.exists() and not work.is_relative_to(root), "use a fresh external directory")
    engines = [args.one] if args.one else list(MODELS)
    run(["/bin/bash", HERE / "prepare.sh", root, work], work.parent, build=True)
    bundle = fixed((work / "rebuild.bundle").read_bytes(), BUNDLE)
    changed = variant(work, bundle)
    image, alt, report = cold(work, bundle, changed, engines)

    # Only after independent generation and identity checks, read back the
    # ELF and its actual relocations. This checker does not supply any bytes.
    check = root / "experiments/hia_dispatch_791/check.py"
    fixed(check.read_bytes(), LAYOUT)
    facts = runpy.run_path(str(check))["inspect_image"](work, image)
    require(len(facts["intervals"]) == 17 and facts["relocations"] == 22, "layout")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        isolated = Path(tmp)
        elf = isolated / "hia"
        store(elf, image)
        elf.chmod(0o500)
        require(run([elf], isolated, changed) == alt, "changed source mismatch")
        for generation in range(3):
            generated = run([elf], isolated, bundle)
            require(generated == image, generation)
            elf.unlink()
            store(elf, generated)
            elf.chmod(0o500)
    target = work / "hia-dispatch"
    store(target, image)
    target.chmod(0o500)
    report.update(engines=engines, bundle=BUNDLE, generations=3, intervals=17, relocations=22)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
