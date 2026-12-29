"""Differential receipts for the complete HIA v9 header probe, with no fallback inside HIA."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_header as header
import time_source_stats as data
from source_stats import ordered, git_id, fixed, wire, need, digest

SCHEMA = "hepta.hia.header-probe.complete.v1"
SOURCE = "79d4b2afd56eddd278f64eeb02a5af9110699e3a9ec4ccc769bb944ce69a72be"
PROGRAM = "39cfd7a30af636b3ba2fca13db7ca93b0618e3b435df8973f4b1e6f43ca2f57f"
LIMIT = 768*1024
V1, V2 = b"hia-asm.v1", b"hia-asm.v2"


def points():
    for n in range(0x110000):
        if n < 0xd800 or n >= 0xe000:
            yield chr(n)


def punctuation():
    for before in (b"", b" \r\t", b"\n\t\r\n", b"#\n", b"# \xff\n", b"\t# hi\r\n #z\n\n"):
        for mark in (V1, V2, b"hia-asm.", b"hia-asm.v3", b"hia-asm.v", b"h", b"plain", b""):
            for after in (b"", b"\n", b"\r\n", b"\r \tx", b"\xff", b" \xf0\x90\x80", b"\xc2\xa0",
                          b"\t#\xff", b"\t #\n\xff", b"\xe2\x80\x8b", b" \x00", b"\n"+V2, b"\r"+V2):
                yield before+mark+after


def malformed():
    # Both sides of every leading-byte/second-byte boundary, including truncation.
    for lead in range(0xc0, 0x100):
        for second in range(256):
            for suffix in (b"", b"\x80", b"\x80\x80", b"\xbf\xbf"):
                yield V2+b" "+bytes([lead, second])+suffix
    for whole in (b"\xef\xbb\xbf", b"\xe0\xa0\x80", b"\xed\x9f\xbf", b"\xed\xa0\x80",
                  b"\xf0\x90\x80\x80", b"\xf4\x8f\xbf\xbf", b"\xf4\x90\x80\x80"):
        for i in range(1, len(whole)):
            for c in range(256):
                yield b" # comment\n"+V2+b"\t"+whole[:i]+bytes([c])+whole[i+1:]


def boundaries():
    for n in (0, 1, 7, 8, 9, 10, 11, 63, 64, 65, 127, 128, 4095, 4096, 65535, 524288):
        yield b" "*n+V1
        yield b"#"+b"\xff"*n+b"\n"+V2
        yield V1+b" "+b"x"*n+b"\xe2\x80"
        yield V2+b" "+b"x"*n+b"\n\xff"


def suites(tree):
    yield "frontend_examples", header.examples()
    yield "prefixes_and_comments", punctuation()
    yield "all_first_scalars", (V2+c.encode()+b"Z" for c in points())
    yield "all_later_scalars", (V1+b" "+c.encode()+b"Z" for c in points())
    yield "all_two_bytes", (V1+b" "+n.to_bytes(2, "big") for n in range(65536))
    yield "utf8_edges", malformed()
    yield "length_edges", boundaries()
    yield "repository", iter(tree)


def batches(items):
    packet = bytearray()
    originals = []
    for raw in items:
        size = 8+len(raw)
        need(size <= LIMIT, "test record size")
        if len(originals) == 4096 or len(packet)+size > LIMIT:
            yield bytes(packet), originals
            packet, originals = bytearray(), []
        packet.extend(pack("<Q", len(raw)))
        packet.extend(raw)
        originals.append(raw)
    if originals:
        yield bytes(packet), originals


def compare(key, items, oracle, run):
    source_hash, output_hash = sha256(), sha256()
    counts = Counter()
    frames = length = seen = maximum = 0
    for packet, records in batches(items):
        expect = bytes(header.TEMPLATES.index(oracle(raw)) for raw in records)
        if key == "all_first_scalars":
            for raw, answer in zip(records, expect, strict=True):
                need(answer == (2 if raw[10:-1].decode().isspace() else 4), "isspace oracle")
        if key == "all_later_scalars":
            need(expect == b"\x01"*len(records), "subsequent scalar acceptance")
        if run is not None:
            result = run(packet)
            if expect != result:
                index = next((i for i, (a, b) in enumerate(zip(expect, result)) if a != b),
                             min(len(expect), len(result)))
                example = records[index][:120].hex() if index < len(records) else "unexpected output"
                raise ValueError(f"{key} item {seen+index}, input prefix {example}, "
                                 f"expected {expect[index:index+1].hex()}, observed {result[index:index+1].hex()}")
        frames += 1
        length += len(packet)
        seen += len(records)
        maximum = max(maximum, len(packet))
        counts.update(expect)
        source_hash.update(packet)
        output_hash.update(expect)
    return dict(records=seen, frames=frames, largest_frame=maximum, data_bytes=length-8*seen,
                tags=[counts[k] for k in range(1, 5)], packets=source_hash.hexdigest(), output=output_hash.hexdigest())


def refused():
    return [b"", b"\0", b"\0"*7, pack("<Q", 1), pack("<Q", 12)+V1,
            b"\xff"*8, pack("<Q", 0)+b"!", pack("<Q", 0)*4097]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--tree-root", type=Path, required=True)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    opts = cli.parse_args()
    need(git_id((HERE/"source_header.py").read_bytes()) == "a45432b34f520c9bf5fffe8b844d365ff67b1c85" and
         git_id((HERE/"time_source_stats.py").read_bytes()) == "2ff7696edfb08fcb5782ed64584539cc13d761d6", "pins")
    original = header.load_main(opts.source_root.resolve(strict=True))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    raw = fixed(HERE/"probe_header.hepta", SOURCE, 1 << 16)
    core = assemble_program(raw)
    canonical = render_assembly(core).encode()
    need(assemble_program(canonical).canonical_bytes == core.canonical_bytes, "typed round trip")
    entries = data.manifest(opts.tree_root)["hepta"]
    (blobs, _, _), _ = data.corpus(opts.tree_root, entries)
    spaces = [ord(c) for c in points() if c.isspace()]
    need(len(spaces) == 29, "expected Python whitespace set")
    report = dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), tree=data.TREE,
                  manifest=digest(wire(entries)), source=SOURCE, core=core.sha256, canonical=digest(canonical),
                  program=PROGRAM, compiler=ordered.COMPILER, frontend=header.ref.PINS["hia_agent_assembly.py"],
                  unicode=unicodedata.unidata_version, spaces=spaces, tags=header.TEMPLATES[1:], rejected=len(refused()),
                  scope="Exact bytes and fixed framing. HIA performs all classification and UTF-8 validation. "
                        "Python supplies the test oracle. No source under test is compiled or executed.")
    with TemporaryDirectory(prefix="probe-header-") as directory:
        work = Path(directory)
        run = None
        if opts.compiler:
            compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
            executable = ordered.invoke(compiler, raw, work)
            need(digest(executable) == PROGRAM and ordered.invoke(compiler, canonical, work) == executable,
                 "fixed header program")
            for bad in refused():
                ordered.invoke(executable, bad, work, rejected=True)
            def run(packet):
                return ordered.invoke(executable, packet, work)
        report["suites"] = {key: compare(key, items, original, run) for key, items in suites(blobs)}
    report["records"] = sum(row["records"] for row in report["suites"].values())
    report["frames"] = sum(row["frames"] for row in report["suites"].values())
    data.verify((blobs, None, None), entries)
    result = wire(report)+b"\n"
    if opts.replay:
        need(result == opts.replay.read_bytes(), "reconstructed inputs and expectations")
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
