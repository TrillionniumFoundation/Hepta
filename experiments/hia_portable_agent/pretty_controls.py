"""Qualify CLI formatters under a common sealed-image and stdin/stdout boundary."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_pretty_cli as trial
from pretty_cli import prior, ordered, fixed, sealed, ns, CPU, oid, need, digest, wire

p = trial.p
SCHEMA = "hepta.hia.pretty-control.qualification.v1"
ENGINES = ("hia", "gxx", "clangxx", "rustc")
PINS = {"pretty_main.c": "faf5fbea98c707556868c629af7d7ec0bc6250f0",
        "pretty_core.cc": "eec640581d579e4ca5a811dd44b47a20d5c7155d",
        "pretty_core.rs": "ad6eeb402ab9798274be5f53c6fe02e90c006efd",
        "time_pretty_cli.py": "f64f8ccb284fe9d613a8c3c3cb6dd811a0844dc9"}
COMMON = ["-O3", "-march=native", "-fno-ident", "-ffunction-sections", "-fdata-sections", "-c"]
MAIN = ["-std=c17", *COMMON, "main.c", "-o", "main.o"]
CPP = ["-std=c++17", "-fno-exceptions", "-fno-rtti", *COMMON, "test.cc", "-o", "test.o"]
RUST = ["--edition=2021", "--crate-type=lib", "--emit=obj", "-Copt-level=3", "-Ctarget-cpu=native",
        "-Cpanic=abort", "-Ccodegen-units=1", "test.rs", "-o", "test.o"]
LINK = ["-static", "-s", "-Wl,--build-id=none,--gc-sections,-z,noexecstack", "main.o", "test.o", "-o", "out"]


def source(name):
    raw = (HERE/name).read_bytes()
    need(oid(raw) == PINS[name], "file "+name)
    return raw


def identity():
    source("time_pretty_cli.py")
    trial.identity(721301)
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), engines=list(ENGINES),
                files={k: digest(source(k)) for k in PINS}, previous=trial.QUALIFIED,
                flags=dict(main=MAIN, cpp=CPP, rust=RUST, link=LINK),
                scope="Static Linux x86-64 processes with identical byte pipes. Three controls share a "
                      "C stdio adapter. HIA includes its compiler-provided executable adapter.")


def paths(opts):
    keys = ("gcc", *prior.COMPILERS)
    bins = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True) for k in keys}
    need(bins["rustc"].name != "rustup", "use direct rustc")
    info = {k: dict(sha256=digest(path.read_bytes()),
            version=subprocess.check_output([path, "--version"], text=True).splitlines()[0])
            for k, path in bins.items()}
    return bins, info


def compile_image(key, compiler, bins, work):
    if key == "hia":
        raw = fixed(HERE/"pretty_core.hepta", p.SOURCE, 1 << 16)
        image = ordered.invoke(fixed(compiler, ordered.COMPILER, 2 << 20), raw, work)
        need(digest(image) == p.PROGRAM, "HIA image")
        return image
    folder = work/key
    folder.mkdir()
    ext = ".rs" if key == "rustc" else ".cc"
    (folder/("test"+ext)).write_bytes(source("pretty_core"+ext))
    (folder/"main.c").write_bytes(source("pretty_main.c"))
    for tool, args in (("gcc", MAIN), (key, RUST if key == "rustc" else CPP), ("gcc", LINK)):
        run = subprocess.run([bins[tool], *args], cwd=folder, timeout=90, capture_output=True)
        need(run.returncode == 0, run.stderr.decode("utf-8", "replace")[:2400])
    return (folder/"out").read_bytes()


def inspect(image):
    need(image[:6] == b"\x7fELF\x02\x01" and 64 <= len(image) < 4 << 20, "64-bit ELF")
    off = unpack_from("<Q", image, 32)[0]
    stride, count = unpack_from("<HH", image, 54)
    need(stride == 56 and 0 < count < 64 and off+stride*count <= len(image), "program headers")
    headers = [unpack_from("<II", image, off+stride*i) for i in range(count)]
    need(all(kind not in (2, 3) for kind, _ in headers), "expected static executable")
    need(any(kind == 1 and flags & 1 for kind, flags in headers), "executable segment")
    return dict(bytes=len(image), sha256=digest(image), headers=count)


def bind(image, work, stack, product=None):
    info = inspect(image)
    if product is not None:
        need(info == product, "qualified static executable")
    fd, name = stack.enter_context(sealed(image))

    def invoke(payload):
        result = subprocess.run([name], input=payload, capture_output=True, pass_fds=(fd,),
                                cwd=work, env={"PATH": ""}, timeout=30)
        need(not result.stderr, "unexpected stderr")
        if result.returncode == 2 and not result.stdout:
            return None
        need(result.returncode == 0 and result.stdout.endswith(b"\n"), "renderer failure")
        return result.stdout
    return invoke, info


def configure(cli):
    cli.add_argument("--source-root", type=Path, required=True)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    for key, value in zip(("gcc", *prior.COMPILERS), ("gcc", "g++", "clang++", "rustc"), strict=True):
        cli.add_argument("--"+key, default=value)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    configure(cli)
    opts = cli.parse_args()
    host = p.load(opts.source_root.resolve(strict=True))
    prior_proof = trial.qualification()
    report = identity()
    report["examples"] = prior_proof["examples"]
    report["layout"] = prior_proof["layout"]
    bins, report["tools"] = paths(opts)
    with TemporaryDirectory(prefix="pretty-controls-") as directory:
        work = Path(directory)
        if opts.replay:
            raw = opts.replay.read_bytes()
            record = json.loads(raw)
            need(wire(record)+b"\n" == raw and set(record) == set(report) | {"products"} and
                 all(wire(record[k]) == wire(v) for k, v in report.items()), "identity and inventory")
            need(p.synthetic(None) == report["layout"] and p.qualify(host, work, None) == report["examples"],
                 "fixture replay")
            products = record["products"]
            need(set(products) == set(ENGINES) and products["hia"]["sha256"] == p.PROGRAM, "all controls")
            for k in prior.COMPILERS:
                need(inspect(compile_image(k, None, bins, work)) == products[k], "rebuilt "+k)
            sys.stdout.buffer.write(raw)
            return
        report["products"] = {}
        for k in ENGINES:
            image = compile_image(k, opts.compiler.resolve(strict=True), bins, work)
            with ExitStack() as stack:
                invoke, report["products"][k] = bind(image, work, stack)
                need(p.synthetic(invoke) == report["layout"], "layout "+k)
                need(p.qualify(host, work, invoke) == report["examples"], "CLI "+k)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
