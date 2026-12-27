"""Materialize the two pinned HIA audit pages from unfiltered record shards."""
from __future__ import annotations

import argparse
import base64
from hashlib import sha1
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HIA_BLOB = "cb65e8b1312a691df07b5b00cac2f0fa39ab6e90"
OVERLAP_BLOB = "d7115d65836c6ec5dc1bb5d24a5eead98d89871c"
CORE = "9226d6e5f08b72130ed7e7829ba4c2f823b8f606ce72c57892ddfc8050593eb7"
OBJECT = "b58afd44444364e2e85c933736475704c813f4722b97e41ae7c2bd4fcb7bb4ec"
MASKS = "741728cea7d0b03999f45bd58a09392bfbd9543ff4593f9b3d25d8aec9893e5a"
LEDGER = "4cf1c8353ce87225ca79c3ace1364c378cce671c2617e6de0f7b8146b17010f9"
ENTRY = "materialize"
N = 310
EXTENT = 1 << 20
LIMIT = EXTENT - 1024
MANIFEST = ((ENTRY, EXTENT),)
SENTINEL = (1 << 32) - 1
BLANK = b"\xa5" * EXTENT
HEADER = b'{"functions":['
TAIL = b'],"module":"full_handoff","schema":"hepta.hia.program.v9"}'
# Fixed independent test vectors. Offsets count records, not bytes.
SLICES = ((0, 90, 1041370), (90, 104, 1046387), (194, 98, 1044966), (292, 18, 272632))
PRODUCED = ((1041473, 680765, 0, 573), (257109, 607153, 1045064, 273157))


def need(test, message):
    if not test:
        raise ValueError(message)


def pinned(path, blob):
    need(path.resolve(strict=True) == path and path.is_file(), "expected local file")
    raw = path.read_bytes()
    need(sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == blob, path.name + " identity")
    return raw


def pack(*words):
    return struct.pack("<%dQ" % len(words), *words)


def checked_masks(actual, expected):
    need(type(actual) is bytes and len(actual) == 16 * N and actual == expected,
         "mask extent, order or membership")
    return actual


def prepare(o, raw, doc, path):
    index, covers = o.topology(doc)
    fs = doc["functions"]
    records = tuple(map(o.wire, fs))
    need(HEADER + b",".join(records) + TAIL == raw and len(records) == N,
         "canonical record boundaries")
    witnesses = tuple(o.wire(o.stub(fs[index[name]])) for name in reversed(o.STAGES))
    need(tuple(map(len, witnesses)) == (514, 448), "witness schema")
    pair = b"".join(witnesses)
    expected = pack(*(int(fn["name"] in cover) for cover in covers for fn in fs))
    need(o.digest(expected) == MASKS, "canonical topology mask")
    actual = expected
    if path is not None:
        need(path.is_file(), "mask file")
        with path.open("rb") as stream:
            actual = stream.read(16 * N + 1)
    masks = checked_masks(actual, expected)

    # A non-root overlap can lose one bit without violating the HIA structural
    # checks. Exact membership belongs to the trusted graph-identity check.
    overlap = next(i for i, fn in enumerate(fs) if i and all(fn["name"] in c for c in covers))
    wrong = masks[:8*overlap] + pack(0) + masks[8*(overlap+1):]
    for bad in (wrong, masks[8:], masks + b"\0", masks[8*N:] + masks[:8*N]):
        try:
            checked_masks(bad, expected)
        except ValueError:
            continue
        raise ValueError("host accepted wrong masks")

    lengths = pack(*map(len, records))
    shards = []
    start = size = 0
    for i, record in enumerate(records):
        need(0 < len(record) <= LIMIT, "record size")
        if size + len(record) > LIMIT:
            shards.append((start, i-start, b"".join(records[start:i])))
            start, size = i, 0
        size += len(record)
    shards.append((start, N-start, b"".join(records[start:])))
    need(tuple((s, k, len(data)) for s, k, data in shards) == SLICES, "shard inventory")
    return lengths, masks, pair, shards


def vm(program, args):
    # The public scalar VM has no external byte parameters. This local adapter
    # follows the native-module-facts external-roots convention.
    from hepta.hia_program_runtime import _Machine, _Owner, _View

    machine = _Machine(program, 1_000_000, 16 << 20, None, 256)
    roots = tuple(_Owner(-1-i, bytearray(buf)) for i, buf in enumerate(args))
    views = [_View(root, i == 4) for i, root in enumerate(roots)]
    values = machine.invoke(machine.functions[ENTRY], views)
    report = machine.report(ENTRY, "returned", values, external_roots=roots)
    need(len(values) == 1 and all(r.data == buf for r, buf in zip(roots[:4], args[:4]))
         and len(roots[4].data) == len(args[4]) and not machine.owners and not machine.chains
         and machine.loans_started == machine.loans_ended == 0
         and all(v.active and v.parent is roots[i] and v.mutable == (i == 4)
                 for i, v in enumerate(views)), "VM loan discipline")
    return values[0], bytes(roots[4].data), report["steps"]


def link(o, program, image, root, pin, library):
    from hepta import hia_native_byte_runner as runner
    from hepta.clang_capture import run_bounded
    from hepta.hia_program_native import compile_program_machine

    # No caller-supplied path, image or executable. Require a reviewed object
    # BEFORE linking. compile_program_machine re-emits from verified Core.
    need(pin == image.sha256 == o.digest(image.object_bytes), "native object pin")
    receipt = compile_program_machine(image, program=program, output=library, linker="ld",
                                      timeout_seconds=60)
    shared = o.digest(library.read_bytes())
    need(receipt["object_sha256"] == pin and receipt["core_sha256"] == program.sha256
         and receipt["artifact_sha256"] == shared and receipt["foreign_buffer_exports"]
         == [[ENTRY, EXTENT]], "linked identity")
    fn = program.as_dict()["functions"][0]
    identity = runner._runner_identity()

    def invoke(args):
        # Use the official sealed child directly. Its high-level helper would
        # silently rebuild and link another object for every request.
        need(runner._runner_identity() == identity, "runner changed")
        request = dict(schema="hepta.hia.byte-call.v1", artifact=str(library),
                       artifact_sha256=shared, core_sha256=program.sha256, runner_sha256=identity,
                       function=ENTRY, arguments=runner._arguments(fn, args, EXTENT),
                       maximum_bytes=EXTENT)
        process = run_bounded(
            [sys.executable, "-B", "-E", "-s", "-S", "-m", "hepta.hia_native_byte_runner",
             str(os.getpid()), str(256 << 20), "30"], cwd=root,
            input_text=o.wire(request).decode("ascii"), timeout=30,
            stdin_limit=runner.MAX_WIRE, stdout_limit=runner.MAX_WIRE, stderr_limit=65536)
        need(process.returncode == 0, "byte runner unsuccessful: " + str(process.returncode))
        reply = json.loads(process.stdout)
        need(reply["schema"] == "hepta.hia.byte-observation.v1" and reply["complete"] is True
             and all(reply[key] == request[key] for key in (
                 "artifact_sha256", "core_sha256", "runner_sha256", "function"))
             and runner._runner_identity() == identity and reply["abi_status"] == 0
             and type(reply["core_status"]) is int, "byte runner receipt")
        observed = tuple(base64.b64decode(b, validate=True) for b in reply["arguments"])
        need(len(observed) == 5 and observed[:4] == args[:4]
             and len(observed[4]) == len(args[4]), "native loans")
        return reply["core_status"], observed[4]

    return invoke, dict(artifact_sha256=shared, runner_sha256=identity)


def controls(lengths, masks, pair, first):
    start, count, data = first
    meta = pack(0, start, count) + lengths
    standard = (meta, data, masks, pair, BLANK)
    for i, name in enumerate(("metadata", "records", "masks", "witnesses", "output")):
        yield "short_" + name, standard[:i] + (standard[i][:-1],) + standard[i+1:]
    for name, fields in (("page", (2, 0, count)), ("empty", (0, 0, 0)),
                         ("end", (0, 309, 2)), ("wrap", (0, 1, (1 << 64) - 1))):
        yield name, (pack(*fields) + lengths,) + standard[1:]
    last = count - 1
    for name, value in (("empty_record", 0), ("huge_record", (1 << 64) - 1)):
        bad = bytearray(meta)
        struct.pack_into("<Q", bad, 24 + 8*last, value)
        yield name, (bytes(bad),) + standard[1:]
    for name, changes in (("no_root", ((N, 0),)), ("non_bit", ((N+last, 2),)),
                          ("uncovered_last", ((last, 0), (N+last, 0)))):
        bad = bytearray(masks)
        for word, value in changes:
            struct.pack_into("<Q", bad, 8*word, value)
        yield name, (meta, data, bytes(bad), pair, BLANK)
    yield "large_payload", (meta, bytes(LIMIT+1), masks, pair, BLANK)


def execute(o, program, frame, native):
    lengths, masks, pair, shards = frame
    trace, rejected = [], []

    def run(args):
        need(len(args) == 5 and all(type(v) is bytes and len(v) <= EXTENT for v in args),
             "loan bounds")
        count, buffer, steps = vm(program, args)
        if native:
            observed = native(args)
            need(observed == (count, buffer), "native and VM disagree")
            return observed[0], observed[1], steps
        return count, buffer, steps

    for name, args in controls(lengths, masks, pair, shards[0]):
        status, observed, _ = run(args)
        need(status == SENTINEL and observed == args[4], "negative control: " + name)
        rejected.append(name)

    pages = []
    for page in range(2):
        parts = []
        for idx, (start, k, data) in enumerate(shards):
            meta = pack(page, start, k) + lengths
            size, buf, steps = run((meta, data, masks, pair, BLANK))
            need(size == PRODUCED[page][idx] and buf[size:] == BLANK[size:], "fragment extent")
            trace.append(dict(page=page, start=start, count=k, input_bytes=len(data),
                              output_bytes=size, output_sha256=o.digest(buf[:size]), vm_steps=steps))
            parts.append(buf[:size])
        # No punctuation, filtering, header or trailer in host assembly.
        pages.append(b"".join(parts))
    return tuple(pages), trace, rejected


def run(args):
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "use python3 -I -S -B")
    sys.pycache_prefix = os.devnull
    overlap = args.overlap.resolve(strict=True)
    pinned(overlap / "overlap.py", OVERLAP_BLOB)
    sys.path.insert(0, str(overlap))
    import overlap as o

    need(Path(o.__file__).resolve() == overlap / "overlap.py", "overlap import")
    root = args.hepta.resolve(strict=True)
    folder = args.fixtures.resolve(strict=True)
    core, policy = o.policy(root)
    raw, old, compose, _ = o.fixtures(folder)
    doc = compose.snapshot(raw)
    whole = [o.rejection(core, x, "E_HIA_LIMIT") for x in (raw, doc)]
    frame = prepare(o, raw, doc, args.masks)

    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_native_byte_abi import PROFILE
    from hepta.hia_program_native import emit_program_machine

    source = pinned(HERE / "materialize.hepta", HIA_BLOB)
    program = assemble_program(source)
    functions = program.as_dict()["functions"]
    need(program.sha256 == CORE and len(functions) == 1 and functions[0]["name"] == ENTRY and
         [p["type"] for p in functions[0]["params"]] == ["readbuf"] * 4 + ["mutbuf"]
         and functions[0]["returns"] == ["u32"] and
         core.verify_program(program.canonical_bytes).sha256 == program.sha256, "controller Core")
    image = emit_program_machine(program, foreign_buffer_exports=MANIFEST)
    need(image.target == "x86_64-unknown-linux-gnu" and image.profile == PROFILE
         and image.core_sha256 == program.sha256 and image.foreign_buffer_exports == MANIFEST
         and image.sha256 == o.digest(image.object_bytes), "controller emission")
    if args.native_object_sha256 is not None:
        need(args.native_object_sha256 == image.sha256 == OBJECT, "native object pin")
    native = linkage = None
    with tempfile.TemporaryDirectory(prefix="overlap-writer-") as directory:
        if args.native_object_sha256 is not None:
            native, linkage = link(o, program, image, root, args.native_object_sha256,
                                   Path(directory).resolve() / "writer.so")
        pages, trace, negatives = execute(o, program, frame, native)
    need(pages == o.project(doc) and pages[0] == old[0], "canonical page identity")
    o.verify_pair(root, pages, policy, True)
    stats, ledger = o.bind(raw, pages, core, compose)
    need(o.digest(o.wire(ledger)) == LEDGER, "canonical binding ledger")
    o.check_files(folder, o.FIXTURES)
    need(o.policy(root)[1] == policy and pinned(HERE / "materialize.hepta", HIA_BLOB) == source,
         "changed replay inputs")
    pinned(overlap / "overlap.py", OVERLAP_BLOB)
    summary = dict(
        schema="hia.overlap.materialize.v1", source_sha256=o.digest(source),
        core_sha256=program.sha256, object_sha256=image.sha256, object_bytes=len(image.object_bytes),
        text_bytes=len(image.text_bytes), profile=image.profile, policy_file_map_sha256=policy,
        original_sha256=o.digest(raw), whole_wire_and_dict=whole, record_count=N,
        mask_source="file" if args.masks is not None else "reference_topology",
        mask_sha256=o.digest(frame[1]), witness_pair_sha256=o.digest(frame[2]),
        loan_limit=EXTENT, bytes_per_shard_limit=LIMIT, trace=trace, refused_frames=negatives,
        host_mask_negatives=4, pages=stats, official_pages_wire_and_dict=True,
        ledger_sha256=o.digest(o.wire(ledger)), real_bodies=len(ledger["bodies"]),
        real_calls=len(ledger["calls"]), vm_calls=len(trace) + len(negatives),
        native_calls=len(trace) + len(negatives) if native else 0, native_link=linkage,
        whole_verified_program_issued=False, audit_pages_executed=False, execution_authority=False)
    if args.save_object:
        with args.save_object.open("xb") as stream:
            stream.write(image.object_bytes)
    return summary, pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1])
    parser.add_argument("--fixtures", type=Path,
                        default=HERE.parent / "hia_context_evidence/native-module-composition")
    parser.add_argument("--overlap", type=Path, default=HERE.parent / "hia_overlap")
    parser.add_argument("--masks", type=Path, help="4960 bytes, A then B, LE u64 flags")
    parser.add_argument("--native-object-sha256", help="run only this re-emitted controller object")
    parser.add_argument("--save-object", type=Path, help="save controller ELF at a fresh path")
    parser.add_argument("--page", type=int, choices=(1, 2), help="write one checked audit page")
    args = parser.parse_args()
    summary, pages = run(args)
    if args.page is not None:
        sys.stdout.buffer.write(pages[args.page-1])
    else:
        print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
