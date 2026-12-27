"""Fixed four-page HIA shard extraction. No document parsing or row slicing here."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ENTRY = "extract_shard"
PAGE = 1 << 20
BLANK = b"\xa5" * PAGE
RAW = "181ebd24e25b8e59063e00f2077b8424c2cc218963bdc5b8cee4f03e71a4f02d"
LENGTHS = "185f8be16028e66f0fd2e8b4206fe8472a460401a821b49e4c9e0bf96b79c5c0"
SOURCE = "9066af652fc41121c87c18cb796f58fc77c716b8c36b2bc5e02c361500aff242"
CORE = "dca4ec20e460a5aaf1aee9f12b34a8d4a71b1e2125873241b8eda627f027989c"
OBJECT = "ed3cde9ab36ebc1921ce3e12ead9f9c534005af3a72e1af9d3cca2bbbe94616f"

# Oracle only, applied to completed HIA outputs. No field here is passed
# to a controller or used for constructing the host's input pages.
EXPECTED = (
    (0, 90, 1041370, "76035b6e8aa473661c94848f1a6fe91d66bf4900b5a9f9d1fbe8e1d702377fe3"),
    (90, 104, 1046387, "48736ef74b7f575bd210f242cbc2a408ee4a20c15fc8674f2d6b6756431533b9"),
    (194, 98, 1044966, "e1558b23bd53f148b86c78746f4df9d6f40d1d4c2f0a0b9d3a7b574c0ccfb534"),
    (292, 18, 272632, "3f0b132f9c782f0ecbd2cafc8d2a9f31ad296a706a374dde59edd90b8ba90265"),
)


def need(cond, reason):
    if not cond:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def _inputs(raw, lengths, pin):
    need(type(raw) is bytes and len(raw) == 3405736 and digest(raw) == RAW,
         "fixed full_handoff wire")
    need(type(lengths) is bytes and len(lengths) == 2480 and digest(lengths) == LENGTHS,
         "fixed HIA record length table")
    need(pin is None or (type(pin) is str and pin == OBJECT), "explicit shard object pin")
    return (*[raw[i:i+PAGE] for i in range(0, len(raw), PAGE)], lengths)


def _build():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine

    source = (HERE / "shard.hepta").read_bytes()
    need(digest(source) == SOURCE, "HIA shard source")
    program = assemble_program(source)
    need(verify_program(program.canonical_bytes).sha256 == program.sha256 == CORE, "HIA shard Core")
    image = emit_program_machine(program, foreign_buffer_exports=((ENTRY, PAGE),))
    need(image.sha256 == digest(image.object_bytes) == OBJECT
         and image.core_sha256 == image.input_sha256 == CORE
         and image.machine_plan_sha256 is None and image.target == "x86_64-unknown-linux-gnu"
         and image.foreign_buffer_exports == ((ENTRY, PAGE),) and image.exports == (ENTRY,),
         "HIA shard emission")
    return program, image


def _vm(program, args):
    from hepta.hia_program_runtime import _Machine, _Owner, _View

    buffers = args[:5] + args[6:]
    roots = tuple(_Owner(-1-i, bytearray(buf)) for i, buf in enumerate(buffers))
    views = [_View(owner, i == 5) for i, owner in enumerate(roots)]
    vm = _Machine(program, 1_000_000, 16 << 20, None, 256)
    result = vm.invoke(vm.functions[ENTRY], views[:5] + [args[5], views[5]])
    report = vm.report(ENTRY, "returned", result, external_roots=roots)
    need(len(result) == 1 and all(roots[i].data == args[i] for i in range(5))
         and len(roots[5].data) == len(args[6]) and not vm.owners and not vm.chains
         and vm.loans_started == vm.loans_ended == 0
         and all(v.active and v.parent is roots[i] and v.mutable == (i == 5)
                 for i, v in enumerate(views)), "VM loan discipline")
    return (result[0], bytes(roots[5].data)), report["steps"]


def _native(program, args, pin):
    # Like hia_overlap_coverage, check the exact fresh object and export
    # receipt before the official helper launches a sealed child.
    from hepta import hia_program_native as backend
    from hepta.hia_native_byte_runner import invoke_byte_program

    need(pin == OBJECT and program.sha256 == CORE, "native identity")
    original, built = backend.build_program_machine, []

    def build(*a, **kw):
        receipt = original(*a, **kw)
        need(not built and receipt["object_sha256"] == pin and receipt["core_sha256"] == CORE
             and receipt["exports"] == [ENTRY] and receipt["foreign_buffer_exports"] == [[ENTRY, PAGE]]
             and receipt["machine_plan_sha256"] is None, "native build identity")
        built.append(receipt["artifact_sha256"])
        return receipt

    with patch.object(backend, "build_program_machine", build):
        report = invoke_byte_program(program, ENTRY, args, maximum_bytes=PAGE, timeout_ms=30000)
    need(report["status"] == "returned" and report["returncode"] == 0
         and report["termination_confirmed"] and report["runner_source_unchanged"]
         and report["core_sha256"] == CORE and built == [report["artifact_sha256"]]
         and report["abi_status"] == 0 and report["arguments"][:6] == list(args[:6]),
         "native receipt")
    return ((report["core_status"], report["arguments"][6]),
            (built[0], report["runner_sha256"]))


def _observe(program, args, pin, links):
    need(len(args) == 7 and type(args[5]) is int and 0 <= args[5] < 1 << 64
         and all(type(x) is bytes and len(x) <= PAGE for x in args[:5] + args[6:]), "ABI bounds")
    observed, steps = _vm(program, args)
    if pin is not None:
        actual, link = _native(program, args, pin)
        need(actual == observed, "native/VM disagreement")
        links.add(link)
        observed = actual
    return observed, steps


def _positive(program, image, pages, pin):
    shards, trace, links = [], [], set()
    for number in range(4):
        (status, out), steps = _observe(program, (*pages, number, BLANK), pin, links)
        first, count, size = struct.unpack_from("<3Q", out)
        need(0 < status == size <= PAGE - 1024 and out[24+size:] == BLANK[24+size:],
             "HIA shard status, extent or untouched tail")
        payload = out[24:24+size]
        sha = digest(payload)
        need((first, count, size, sha) == EXPECTED[number], "HIA shard identity")
        shards.append((first, count, payload))
        trace.append(dict(ordinal=number, start=first, count=count, bytes=size,
                          sha256=sha, vm_steps=steps))
    report = dict(schema="hia.overlap.shard.v1", raw=RAW, lengths=LENGTHS, source=SOURCE, core=CORE,
                  object=OBJECT, object_bytes=len(image.object_bytes), text_bytes=len(image.text_bytes),
                  shards=trace, vm_calls=4, native_calls=4 if pin else 0, artifact_runner_pairs=sorted(links),
                  host_document_parsing=False, input_target_executed=False, whole_program_issued=False)
    return shards, report


def extract(raw: bytes, lengths: bytes, pin: str | None = None):
    """Return ([(first, count, bytes), ...], report) in materializer order.

    Use an isolated, single-threaded process with a trusted Hepta import root.
    None selects the VM only. An exact object pin also enables native replay.
    """
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "use python3 -I -S -B")
    need(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ), "clear toolchain selectors")
    pages = _inputs(raw, lengths, pin)
    program, image = _build()
    return _positive(program, image, pages, pin)


def _invalid(pages):
    base = (*pages, 0, BLANK)
    for i, name in ((0, "page0"), (1, "page1"), (2, "page2"), (3, "page3"),
                    (4, "lengths"), (6, "output")):
        yield "short_" + name, base[:i] + (base[i][:-1],) + base[i+1:]
    for number in (4, (1 << 64) - 1):
        yield "ordinal_" + str(number), (*pages, number, BLANK)
    # Constant test locations only. Corrupt the last page while asking for
    # shard zero to exercise the requirement to validate through the last row.
    for name, page, pos in (("prefix", 0, 1), ("suffix", 3, -1), ("open", 0, 14),
                            ("separator", 0, 5343), ("last_close", 3, -59)):
        bad = bytearray(base[page])
        bad[pos] ^= 1
        yield name, base[:page] + (bytes(bad),) + base[page+1:]
    for name, row, value in (("zero", 1, 0), ("too_large", 309, 1047553),
                             ("overflow", 309, (1 << 64) - 1), ("shifted", 90, 12431)):
        altered = bytearray(pages[4])
        struct.pack_into("<Q", altered, row*8, value)
        yield name, (*pages[:4], bytes(altered), 0, BLANK)


def _controls(program, pages, pin):
    refusals, links = [], set()
    for name, args in _invalid(pages):
        observed, steps = _observe(program, args, pin, links)
        need(observed == (0xffffffff, args[6]), "non-atomic refusal: " + name)
        refusals.append(dict(case=name, vm_steps=steps))
    return dict(refusals=refusals, vm_calls=len(refusals), native_calls=len(refusals) if pin else 0,
                artifact_runner_pairs=sorted(links))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1])
    parser.add_argument("--overlap", type=Path, default=HERE.parent / "hia_overlap")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--lengths", type=Path, required=True)
    parser.add_argument("--native-object-sha256", "--shard-object")
    parser.add_argument("--save-object", type=Path, help="new file for the controller ELF")
    parser.add_argument("--save-shards", type=Path, help="new directory for four raw payloads")
    args = parser.parse_args()
    sys.pycache_prefix = os.devnull
    review = args.overlap.resolve(strict=True)
    root = args.hepta.resolve(strict=True)
    sys.path.insert(0, str(review))
    import overlap

    need(Path(overlap.__file__).resolve() == review / "overlap.py", "policy module")
    _, policy = overlap.policy(root)
    pin = args.native_object_sha256
    with args.raw.open("rb") as stream:
        raw = stream.read(3405737)
    with args.lengths.open("rb") as stream:
        lengths = stream.read(2481)
    shards, report = extract(raw, lengths, pin)
    program, image = _build()
    report["controls"] = _controls(program, _inputs(raw, lengths, pin), pin)
    report["policy"] = policy
    need(overlap.policy(root)[1] == policy, "policy changed")
    if args.save_object is not None:
        with args.save_object.open("xb") as stream:
            stream.write(image.object_bytes)
    if args.save_shards is not None:
        args.save_shards.mkdir(mode=0o700)
        for i, (_, _, data) in enumerate(shards):
            with (args.save_shards / f"{i}.bin").open("xb") as stream:
                stream.write(data)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
