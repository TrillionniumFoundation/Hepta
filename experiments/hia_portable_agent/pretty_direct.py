"""Qualify an HIA emitter and the prior controls with one identical static C adapter."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pretty_controls as base
from pretty_controls import (p, prior, ordered, trial, fixed, wire, oid, need, digest, ENGINES,
                             configure, paths, bind, CPU, ns)

SCHEMA = "hepta.hia.pretty-direct.qualification.v1"
SOURCE = "ac15d6716b9eec309b5f34bfee1e68d7597cee6393c0964e67e055e4c70ad511"
PRODUCER = "074323b6dfa5bfd22b3cb5349f0ad3b150087fdf82b889d10dcb10638ab949df"
TEXT = "d3621690fd98bf07aa77ff2e0e3e644ef2b5932c79b51eac24fa3ad8a4f71983"
OBJECT = "6def75795ab1aee01d593ec74bec1a06fe22dbaac199a1cb88520e9d6521d59d"
PREVIOUS = "65bb4d28500ff13be7ae0eea7e8ebe925200265507dec0843d4929a54604de25"
PACKET = b"\x01render"
REJECT = (b"", b"\x00render", b"\x01rende", b"\x01render2", b"\x01sender")
FLAGS = ("avx512f", "avx512bw", "avx512vl", "bmi1", "bmi2")


def require_cpu():
    host = prior.host()
    need(host["processor"] == 1 and host["affinity"] == [1] and
         "ryzen ai max+ 395" in host["model"].lower(), "qualification or timing host")
    blocks = [dict(line.split(":", 1) for line in lines.splitlines() if ":" in line)
              for lines in Path("/proc/cpuinfo").read_text().split("\n\n")]
    items = [{k.strip(): v.strip() for k, v in doc.items()} for doc in blocks]
    flags = next(doc["flags"].split() for doc in items if doc.get("processor") == "1")
    need(set(FLAGS) <= set(flags), "renderer ISA")


def previous():
    raw = (HERE/"pretty-control-qualified.json").read_bytes()
    proof = json.loads(raw)
    need(digest(raw) == PREVIOUS and wire(proof)+b"\n" == raw and
         all(wire(proof[k]) == wire(v) for k, v in base.identity().items()), "prior controls")
    return proof


def identity():
    need(oid((HERE/"pretty_controls.py").read_bytes()) == "2b54f5c57d43a6e93dfd9cf7806b8d10b5fde406",
         "control source")
    old = previous()
    source = fixed(HERE/"pretty_direct.hepta", SOURCE, 1 << 16)
    reference = (HERE/"pretty_direct.s").read_bytes()
    need(oid(reference) == "4553789679f061055ed3f2c234d1b353b6dda928", "GNU text source")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), engines=list(ENGINES),
                previous=PREVIOUS, flags=old["flags"], files=old["files"], examples=old["examples"],
                layout=old["layout"], tools=old["tools"], isa=list(FLAGS), compiler=ordered.COMPILER,
                source=digest(source), emitter=PRODUCER, packet=PACKET.hex(), object=OBJECT,
                reference=digest(reference), text=TEXT, text_bytes=507, refused=[x.hex() for x in REJECT],
                scope="Fixed structural HIA emission for one trusted display function. Identical "
                      "C adapters, byte pipes, and static linker settings for all four engines.")


def reference_object(host, work):
    from hepta.hia_machine_elf import _reference_write_elf_object
    from hepta.hia_agent_assembly import render_assembly
    checked = host[2](fixed(HERE/"pretty_direct.hepta", SOURCE, 1 << 16))
    normalized = render_assembly(checked).encode()
    need(host[2](normalized).canonical_bytes == checked.canonical_bytes, "normalized emitter")
    ref, binary = work/"independent.o", work/"text.bin"
    subprocess.run(["as", "--64", HERE/"pretty_direct.s", "-o", ref], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", ref, binary], check=True)
    code = binary.read_bytes()
    need(len(code) == 507 and digest(code) == TEXT, "independent assembly")
    symbol = dict(name="render", offset=0, size=len(code), **{"global": True})
    obj = _reference_write_elf_object(code, [symbol], [])
    need(len(obj) == 1168 and digest(obj) == OBJECT, "independent ELF object")
    return obj, normalized, digest(checked.canonical_bytes)


def emit(path, work, qualification=None):
    compiler = fixed(path, ordered.COMPILER, 2 << 20)
    source = fixed(HERE/"pretty_direct.hepta", SOURCE, 1 << 16)
    producer = ordered.invoke(compiler, source, work)
    need(digest(producer) == PRODUCER, "pinned HIA producer")
    obj = ordered.invoke(producer, PACKET, work)
    need(digest(obj) == OBJECT, "pinned render object")
    if qualification is not None:
        reference, normalized = qualification
        need(reference == obj and ordered.invoke(compiler, normalized, work) == producer,
             "exact object and emitter")
        for invalid in REJECT:
            ordered.invoke(producer, invalid, work, rejected=True)
    return obj


def link(obj, bins, work):
    need(digest(obj) == OBJECT, "fixed object before link")
    folder = work/"hia"
    folder.mkdir()
    (folder/"test.o").write_bytes(obj)
    (folder/"main.c").write_bytes(base.source("pretty_main.c"))
    for args in (base.MAIN, base.LINK):
        run = subprocess.run([bins["gcc"], *args], cwd=folder, timeout=90, capture_output=True)
        need(run.returncode == 0, run.stderr.decode("utf-8", "replace")[:2400])
    return (folder/"out").read_bytes()


def compile_image(key, compiler, bins, work):
    if key == "hia":
        return link(emit(compiler, work), bins, work)
    return base.compile_image(key, compiler, bins, work)


def edges(invoke):
    checks = sha256()
    accepted = 0
    for n in range(48):
        for special in ('"', '\\', '\t', '\x00', '雪', ''):
            # Include a long tail to exercise both vector and scalar paths.
            value = ["a"*n+special, "⽂"*17, "\\\\", {"z": [[], {}, " "]}]
            raw = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
            expected = p.reference(value)
            need(invoke(raw) == expected, "event lane")
            checks.update(expected)
            accepted += 1
    refused = [b"]", b"{", b"[0", b"["*65+b"0"+b"]"*65]
    refused += [b'"'+b"a"*n+tail for n in range(33) for tail in (b"", b"\\")]
    for value in refused:
        need(invoke(value) is None, "declared guard")
    return dict(accepted=accepted, output=checks.hexdigest(), refused=len(refused))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    configure(cli)
    opts = cli.parse_args()
    require_cpu()
    host = p.load(opts.source_root.resolve(strict=True))
    record = identity()
    bins, info = paths(opts)
    need(info == record["tools"], "prior build environment")
    controls = previous()["products"]
    with TemporaryDirectory(prefix="pretty-direct-") as directory:
        work = Path(directory)
        reference, normalized, record["core"] = reference_object(host, work)
        # Replay rebuilds from the independent object, never the timing input.
        obj = reference if opts.replay else emit(opts.compiler.resolve(strict=True), work, (reference, normalized))
        record["products"] = {}
        for key in ENGINES:
            image = link(obj, bins, work) if key == "hia" else base.compile_image(key, None, bins, work)
            with ExitStack() as lifetime:
                expected = None if key == "hia" else controls[key]
                invoke, record["products"][key] = bind(image, work, lifetime, expected)
                need(p.synthetic(invoke) == record["layout"], "original layout")
                need(p.qualify(host, work, invoke) == record["examples"], "previous CLI actions")
                observed = edges(invoke)
                need(record.setdefault("events", observed) == observed, "same events")
    raw = wire(record)+b"\n"
    if opts.replay:
        need(opts.replay.read_bytes() == raw, "independent rebuild replay")
    sys.stdout.buffer.write(raw)


if __name__ == "__main__":
    main()
