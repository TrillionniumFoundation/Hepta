"""Qualify an offline batch shortcut for the real HIA frontend's assembly header probe."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_stats as kit
from source_stats import ordered, prior, ref, U, fixed, observe, digest, wire, need, sealed, git_id, host

SCHEMA = "hepta.hia.header-probe.qualification.v1"
SOURCE = "ebcff5f11315891325e9925e05c992516579ea6b5dbe456b56b252192cf937cd"
EMITTER = "715de60747ec87d11bf0cf81966b0c34043cd6db2c6ad07a8ce48607a63ca401"
PINS = {"source_header.hepta": "606ebc91299b8f520ead18b2f3105effcef1d883",
        "source_header.s": "04f1decc35a5cc9ef6e618b253f74909cdc46d9e",
        "source_header.cc": "8ea406b808cc28916f5f87f648d046fde5e80eaa",
        "source_header.rs": "4fe3d2afd58a27b7ef8df83042c39141cc22a573",
        "source_stats.py": "37df7e1032536c7ae70c72bb47659b5004aa5e4e"}
TEXT = "e0c3df98409b30b198a407efeb2e1a80fd40b2fb9ba95b8f3836598409676850"
NAME = "text_head"
REQUEST = b"\x01text_head"
STYLES = ("direct", "vector")
ABI = C.CFUNCTYPE(U, C.c_char_p, U, C.c_void_p)
TEMPLATES = (None, {"assembly_marked": True, "accepted_header": "hia-asm.v1"},
             {"assembly_marked": True, "accepted_header": "hia-asm.v2"},
             {"assembly_marked": False, "accepted_header": None},
             {"assembly_marked": True, "accepted_header": None})


def source(name):
    data = (HERE/name).read_bytes()
    need(git_id(data) == PINS[name], "experiment input "+name)
    return data


def identity():
    inputs = {k: digest(source(k)) for k in PINS}
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), kit=kit.identity(),
                inputs=inputs, producer=EMITTER, text=TEXT, frontend=ref.PINS["hia_agent_assembly.py"],
                request=REQUEST.hex(), abi="const u8 [n][64], u64 n, u8 [n] -> u64 n or 0",
                scope="Exact bytes inputs. Header indication only. Does not parse, admit or execute source.")


def load_main(root):
    ref.load_main(root)
    from hepta import hia_agent_assembly as frontend
    need(frontend.WIRE_HEADERS == ("hia-asm.v1", "hia-asm.v2") and
         git_id(Path(frontend.__file__).read_bytes()) == ref.PINS["hia_agent_assembly.py"], "frontend")
    return frontend.probe_assembly_header


def find_tag(raw):
    """Mirror the pinned probe on exact bytes, stopping at the first meaningful row."""
    comments = False
    pos = 0
    while pos <= len(raw):
        end = raw.find(b"\n", pos)
        if end == -1:
            end = len(raw)
        row = raw[pos:end].strip(b" \t\r")
        pos = end+1
        if not row:
            continue
        if row[0] == 35:
            comments = True
            continue
        if not row.startswith(b"hia-asm."):
            return 3
        for tag, prefix in ((1, b"hia-asm.v1"), (2, b"hia-asm.v2")):
            if row.startswith(prefix):
                try:
                    tail = row[len(prefix):].decode("utf-8")
                except UnicodeDecodeError:
                    return 4
                if not (comments and tag == 1) and (not tail or tail[0].isspace()):
                    return tag
        return 4
    return 3


def fast_tag(raw):
    head = raw[:11]
    if head == b"hia-asm.v1 " or head == b"hia-asm.v2 ":
        end = raw.find(b"\n", 11)
        if (raw if end == -1 else raw[:end]).isascii():
            return head[9]-48
    elif raw and raw[0] > 35 and not raw.startswith(b"hia-asm."):
        return 3
    return find_tag(raw)


def prefix_tag(record):
    """A nonzero answer depends on the fixed record alone."""
    if record[:8] != b"hia-asm.":
        return 3 if record[0] > 35 else 0
    if record[:11] not in (b"hia-asm.v1 ", b"hia-asm.v2 "):
        return 0
    row, newline, _ = record.partition(b"\n")
    return record[9]-48 if newline and row.isascii() else 0


def packed(raw):
    return raw[:64].ljust(64, b"\n")


def call(fn, records):
    n = len(records)
    need(0 < n <= 4096, "batch extent")
    payload = b"".join(records)
    need(len(payload) == n*64, "packed byte count")
    out = C.create_string_buffer(n)
    need(fn(payload, n, out) == n, "classification")
    return out.raw


def native(fn, items):
    tags = call(fn, [packed(b) for b in items])
    return [t or find_tag(raw) for t, raw in zip(tags, items, strict=True)]


def reference(work):
    obj, binary = work/"header.o", work/"header.bin"
    subprocess.run(["as", "--64", HERE/"source_header.s", "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, binary], check=True)
    code = binary.read_bytes()
    need(digest(code) == TEXT and len(code) == 167, "independent reference")
    return code


def build(opts, work, stack, *, expected=None):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    from hepta.hia_machine_elf import _reference_write_elf_object
    host()
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    data = fixed(HERE/"source_header.hepta", SOURCE, 1 << 17)
    producer = ordered.invoke(compiler, data, work)
    need(digest(producer) == EMITTER, "text emitter")
    linker = ordered.invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta",
                            ordered.LINK_SRC, 1 << 17), work)
    need(digest(linker) == ordered.LINKER, "pinned linker")
    request = REQUEST
    obj = ordered.invoke(producer, request, work)
    image = ordered.invoke(linker, obj, work)
    bound = bind_scalar_leaf_artifact(obj, image, NAME)
    code = bound["text"]
    if expected is None:
        other = reference(work)
        if code != other:
            offset = next((i for i, (x, y) in enumerate(zip(code, other)) if x != y), min(len(code), len(other)))
            raise ValueError(f"header byte {offset} HIA {code[offset:offset+20].hex()} "
                             f"GNU {other[offset:offset+20].hex()} lengths {len(code)}, {len(other)}")
    need(digest(code) == TEXT and bound["entry"] == 0 and bound["text_vaddr"] == 4096,
         "text image")
    symbol = {"name": NAME, "global": True, "offset": 0, "size": len(code)}
    need(obj == _reference_write_elf_object(code, [symbol], []), "complete object")
    product = dict(object=digest(obj), image=digest(image), text=digest(code),
                          text_bytes=len(code), request=request.hex())
    if expected is not None:
        need(product == expected, "qualified product")
    fd, path = stack.enter_context(sealed(image))
    library = C.CDLL(path)
    fn = ABI((NAME, library))
    ptr = C.cast(fn, C.c_void_p).value
    observe(fd, ptr, code)
    if expected is None:
        normal = render_assembly(assemble_program(data)).encode()
        need(ordered.invoke(compiler, normal, work) == producer, "normalized source")
        bad = [b"", request[:-1], request+b"x"]+[bytes([j])+request[1:] for j in range(256) if j != 1]
        bad += [request[:i]+bytes([request[i]^(1 << b)])+request[i+1:]
                for i in range(1, len(request)) for b in range(8)]
        for raw in bad:
            ordered.invoke(producer, raw, work, rejected=True)
        need(len(bad) == 330, "malformed requests")
    return fn, (fd, ptr, code, library), product


def controls(opts, work):
    keys = (*prior.COMPILERS, "ld", "objdump")
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True) for k in keys}
    need(paths["rustc"].name != "rustup", "real rustc executable")
    def run(key, args, directory):
        result = subprocess.run([paths[key], *args], cwd=directory, capture_output=True, timeout=90)
        need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[:1800])
        return result.stdout.decode("ascii", "replace")
    info = {k: dict(version=run(k, ["--version"], work).splitlines()[0], sha256=digest(path.read_bytes()))
            for k, path in paths.items()}
    products, targets, libraries = {}, {}, {}
    for key in prior.COMPILERS:
        folder = work/key
        folder.mkdir()
        rust = key == "rustc"
        ext = ".rs" if rust else ".cc"
        data = source("source_header"+ext)
        (folder/("test"+ext)).write_bytes(data)
        run(key, kit.RUST if rust else kit.CPP, folder)
        run("ld", prior.LD, folder)
        path = folder/"test.so"
        libraries[key] = C.CDLL(str(path))
        symbols = {}
        for style in STYLES:
            targets[key, style] = ABI((style, libraries[key]))
            asm = run("objdump", ["--disassemble="+style, "--no-show-raw-insn", "test.so"], folder)
            need("<"+style+">:" in asm, "symbol")
            if style == "vector":
                need("zmm" in asm, "vector "+key)
            symbols[style] = {op: asm.count(op) for op in ("zmm", "vpmovb2m", "tzcnt", "vmovdqu8")}
        products[key] = dict(source=digest(data), image=digest(path.read_bytes()), symbols=symbols)
    return targets, libraries, dict(tools=info, products=products)


def examples():
    for prefix in (b"", b"\t\r", b"# leading\n", b"\n  #\r\n  "):
        for key in (b"hia-asm.v1", b"hia-asm.v2", b"hia-asm.v3", b"hia-asm.", b"other", b""):
            for tail in (b"", b" ", b"\xc2\xa0x", b" \xff", b"\x85", b"\n\xff", b"\tZ",
                         b" "*96+b"\xff", b" "*96+b"\n"):
                yield prefix+key+tail
    for version in (b"1", b"2"):
        row = b"hia-asm.v"+version+b" "+b"x"*51+b"\n\xff"
        need(len(row) == 64, "test layout")
        for i in range(64):
            for c in range(256):
                yield row[:i]+bytes([c])+row[i+1:]
        for n in range(130):
            yield (row[:62]*3)[:n]
    for lf in range(11, 65):
        for high in range(11, 65):
            row = bytearray(b"hia-asm.v2 "+b"a"*53)
            if high < 64:
                row[high] = 255
            if lf < 64:
                row[lf] = 10
            yield bytes(row)


def qualify(original, functions):
    items = list(examples())
    records = [packed(r) for r in items]
    tags = bytes(prefix_tag(r) for r in records)
    exact = [original(raw) for raw in items]
    for results in ([find_tag(x) for x in items], [fast_tag(x) for x in items],
                    [t or find_tag(b) for t, b in zip(tags, items, strict=True)]):
        need([TEMPLATES[t] for t in results] == exact, "independent Python comparison")
    for name, fn in functions.items():
        need(all(fn(None, n, None) == 0 for n in (0, 4097, 2**64-1)), "invalid or empty extent")
        for i in range(0, len(items), 4096):
            block = items[i:i+4096]
            need(call(fn, records[i:i+4096]) == tags[i:i+4096], "tag mismatch "+name)
            actual = [TEMPLATES[t].copy() for t in native(fn, block)]
            need(actual == exact[i:i+4096] and len(set(map(id, actual))) == len(actual),
                 "complete metadata and fresh results")
    return dict(cases=len(items), fallback=tags.count(0), functions=len(functions),
                short_circuits=3*len(functions), malformed_requests=330,
                tags=digest(tags), expected=digest(wire(exact)))


def validate(report, record, code):
    def sha(value):
        return type(value) is str and re.fullmatch("[0-9a-f]{64}", value)

    need(type(report) is dict and set(report) == set(record) | {"product", "controls", "checks"} and
         all(wire(report[k]) == wire(v) for k, v in record.items()), "source pins and fields")
    product, controls = report["product"], report["controls"]
    need(set(product) == {"request", "object", "image", "text", "text_bytes"} and
         product["request"] == REQUEST.hex() and product["text"] == digest(code) and
         type(product["text_bytes"]) is int and product["text_bytes"] == len(code) and
         sha(product["object"]) and sha(product["image"]), "native product")
    need(set(controls) == {"tools", "products"} and set(controls["products"]) == set(prior.COMPILERS)
         and set(controls["tools"]) == set(prior.COMPILERS) | {"ld", "objdump"}, "control fields")
    for info in controls["tools"].values():
        need(set(info) == {"version", "sha256"} and type(info["version"]) is str and
             info["version"] and sha(info["sha256"]), "control tool")
    for key, entry in controls["products"].items():
        ext = ".rs" if key == "rustc" else ".cc"
        need(set(entry) == {"source", "image", "symbols"} and sha(entry["image"]) and
             entry["source"] == digest(source("source_header"+ext)) and
             set(entry["symbols"]) == set(STYLES), "control identity")
        for style, ops in entry["symbols"].items():
            need(set(ops) == {"zmm", "vpmovb2m", "tzcnt", "vmovdqu8"} and
                 all(type(v) is int and v >= 0 for v in ops.values()) and
                 (style != "vector" or ops["zmm"] > 0), "control symbol")
    items = list(examples())
    tags = bytes(prefix_tag(packed(b)) for b in items)
    expected = [TEMPLATES[find_tag(r)] for r in items]
    checks = dict(cases=len(items), fallback=tags.count(0), functions=7,
                  short_circuits=21, malformed_requests=330, tags=digest(tags), expected=digest(wire(expected)))
    need(wire(report["checks"]) == wire(checks), "qualification fixtures")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    kit.configure(cli)
    opts = cli.parse_args()
    record = identity()
    with TemporaryDirectory(prefix="header-check-") as directory, ExitStack() as stack:
        work = Path(directory)
        code = reference(work)
        if opts.replay:
            raw = opts.replay.read_bytes()
            report = json.loads(raw)
            need(raw == wire(report)+b"\n", "canonical qualification")
            validate(report, record, code)
            sys.stdout.buffer.write(raw)
            return
        need(opts.compiler is not None, "fixed compiler required")
        original = load_main(opts.source_root.resolve(strict=True))
        fn, binding, record["product"] = build(opts, work, stack)
        foreign, libraries, record["controls"] = controls(opts, work)
        functions = {"hia": fn, **{c+"_"+s: f for (c, s), f in foreign.items()}}
        record["checks"] = qualify(original, functions)
        observe(*binding[:3])
        validate(record, identity(), code)
    sys.stdout.buffer.write(wire(record)+b"\n")


if __name__ == "__main__":
    main()
