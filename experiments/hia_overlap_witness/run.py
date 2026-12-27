"""Generate and consume two HIA witnesses before constructing any Python oracle."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ENTRY = "witness_pair"
SOURCE = "869198b83b25e39e798a1ab73c6688f46d806f68a8f865978b0a953d31c50d2a"
CORE = "cd5f4bd83ad291fab3f7175d7092b316debcb82dc3529d2d2b63ba2e4f9b9fdd"
OBJECT = "6d2e608435b84ea5f20541f2b3742e75824219f6a395a7920d5ff5923098c91e"
TABLE = "185f8be16028e66f0fd2e8b4206fe8472a460401a821b49e4c9e0bf96b79c5c0"
EXTENT = 1 << 20
BLANK = b"\xa5" * 1024


def need(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def module_file(path, expected):
    need(path.resolve(strict=True) == path and path.is_file(), "local module")
    data = path.read_bytes()
    need(sha1(b"blob %d\0" % len(data) + data).hexdigest() == expected, path.name + " identity")


def controllers(core, r):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine

    def build(source, name, expected_core, expected_object):
        program = assemble_program(source)
        need(core.verify_program(program.canonical_bytes).sha256 == program.sha256 == expected_core,
             name + " Core")
        image = emit_program_machine(program, foreign_buffer_exports=((name, EXTENT),))
        need(image.sha256 == sha(image.object_bytes) == expected_object
             and image.core_sha256 == image.input_sha256 == expected_core
             and image.machine_plan_sha256 is None and image.target == "x86_64-unknown-linux-gnu"
             and image.foreign_buffer_exports == ((name, EXTENT),) and image.exports == (name,),
             name + " direct object")
        return program, image

    source = (HERE / "witness.hepta").read_bytes()
    need(sha(source) == SOURCE, "witness source")
    witness = build(source, ENTRY, CORE, OBJECT)
    writer = build(r.pinned(r.HERE / "materialize.hepta", r.HIA_BLOB), r.ENTRY, r.CORE, r.OBJECT)
    return witness, writer


def frame(o, r, raw, doc, masks_file):
    # No declarations, field offsets, selected records, stubs or JSON templates
    # as inputs. Lengths and unfiltered shards are shared with the byte writer.
    index, covers = o.topology(doc)
    need([index[k] for k in o.STAGES] == [1, 150], "stage inventory")
    records = tuple(map(o.wire, doc["functions"]))
    lengths = r.pack(*map(len, records))
    need(len(records) == 310 and sha(lengths) == TABLE
         and r.HEADER + b",".join(records) + r.TAIL == raw, "pinned record table")
    shards = []
    cursor = 0
    for start, count, expected in r.SLICES:
        data = b"".join(records[start:start+count])
        need(cursor == start and len(data) == expected <= r.LIMIT, "source slices")
        shards.append((start, count, data))
        cursor += count
    need(cursor == len(records), "complete source coverage")
    masks = r.pack(*(int(name in cover) for cover in covers for name in index))
    need(sha(masks) == r.MASKS, "mask identity")
    if masks_file is not None:
        need(masks_file.is_file(), "mask file")
        with masks_file.open("rb") as stream:
            masks = r.checked_masks(stream.read(len(masks) + 1), masks)
    return lengths, masks, shards


def vm(program, inputs):
    from hepta.hia_program_runtime import _Machine, _Owner, _View

    roots = tuple(_Owner(-1-i, bytearray(data)) for i, data in enumerate(inputs))
    views = [_View(root, i == 3) for i, root in enumerate(roots)]
    machine = _Machine(program, 1_000_000, 16 << 20, None, 256)
    values = machine.invoke(machine.functions[ENTRY], views)
    report = machine.report(ENTRY, "returned", values, external_roots=roots)
    need(all(v.active and v.parent is roots[i] and v.mutable == (i == 3)
             for i, v in enumerate(views)) and not machine.owners and not machine.chains
         and machine.loans_started == machine.loans_ended == 0 and len(values) == 1
         and all(roots[i].data == inputs[i] for i in range(3))
         and len(roots[3].data) == len(inputs[3]), "VM loans")
    return (values[0], bytes(roots[3].data)), report["steps"]


def native(program, inputs, pin):
    # Match the coverage experiment's pre-launch receipt check. No caller
    # binary, target function or path can be passed to the sealed child.
    from hepta import hia_program_native as backend
    from hepta.hia_native_byte_runner import invoke_byte_program

    need(pin == OBJECT and program.sha256 == CORE, "witness object pin")
    original, builds = backend.build_program_machine, []

    def checked_build(*args, **kwargs):
        rec = original(*args, **kwargs)
        need(not builds and rec["object_sha256"] == pin and rec["core_sha256"] == CORE
             and rec["exports"] == [ENTRY] and rec["foreign_buffer_exports"] == [[ENTRY, EXTENT]]
             and rec["machine_plan_sha256"] is None, "witness linked object")
        builds.append(rec["artifact_sha256"])
        return rec

    with patch.object(backend, "build_program_machine", checked_build):
        result = invoke_byte_program(program, ENTRY, inputs, maximum_bytes=EXTENT, timeout_ms=30000)
    need(result["status"] == "returned" and result["returncode"] == 0
         and result["termination_confirmed"] and result["runner_source_unchanged"]
         and result["core_sha256"] == CORE and builds == [result["artifact_sha256"]]
         and result["abi_status"] == 0 and result["arguments"][:3] == list(inputs[:3]),
         "witness runner receipt")
    return (result["core_status"], result["arguments"][3]), (builds[0], result["runner_sha256"])


def controls(inputs):
    lengths = inputs[0]
    for i, what in enumerate(("lengths", "first", "second", "out")):
        yield "short_" + what, inputs[:i] + (inputs[i][:-1],) + inputs[i+1:]

    sizes = list(struct.unpack("<310Q", lengths))
    for name, edits in (
        ("empty_stage", {150: 0}),
        ("overflow", {309: (1 << 64) - 1}),
        ("last_shard", {309: sizes[309] - 1}),
        ("shifted_row", {90: sizes[90] + 1, 151: sizes[151] - 1}),
        ("wrong_size", {1: sizes[1] - 1, 2: sizes[2] + 1}),
    ):
        altered = bytearray(lengths)
        for i, k in edits.items():
            struct.pack_into("<Q", altered, 8*i, k)
        yield name, (bytes(altered),) + inputs[1:]

    # Alter only the inputs of the same checked controller. Both declarations
    # are preflighted before writing A, even on a late B failure.
    p = sizes[0]
    a = sum(sizes[90:150])
    for name, slot, offset in (
        ("entry_id", 2, a + 19),
        ("trap_effect", 2, a + 2830 + 36),
        ("stage_name", 2, a + 2830 + 68),
        ("entry_params", 2, a + 557 + 26),
        ("decl_params", 1, p + 5438 + 33),
        ("return_type", 1, p + 5577 + 14),
        ("late_prepare_params", 1, p + 5575),
    ):
        bad = bytearray(inputs[slot])
        bad[offset] ^= 1
        yield name, inputs[:slot] + (bytes(bad),) + inputs[slot+1:]


def extract(program, lengths, shards, pin):
    tests, links = [], set()
    inputs = (lengths, shards[0][2], shards[1][2], BLANK)

    def observe(tag, args, expected):
        need(len(args) == 4 and all(type(x) is bytes and len(x) <= EXTENT for x in args),
             "witness ABI range")
        observed, steps = vm(program, args)
        if pin is not None:
            actual, link = native(program, args, pin)
            need(actual == observed, "native witness differential")
            links.add(link)
            observed = actual
        status, data = observed
        need(status == expected and (data == args[3] if status == 0xffffffff else
                                    data[status:] == args[3][status:]), "witness control " + tag)
        tests.append(dict(case=tag, status=status, vm_steps=steps))
        return data[:status]

    for tag, bad in controls(inputs):
        observe(tag, bad, 0xffffffff)
    pair = observe("fixed", inputs, 962)
    return pair, dict(tests=tests, vm_calls=len(tests), native_calls=len(tests) if pin else 0,
                      artifact_runner_pairs=sorted(links))


def forbidden(*args, **kwargs):
    raise AssertionError("witness oracle reached before both pages were produced")


def admission(folder, manifest, root, fixtures, pages, policy):
    if manifest is None:
        return None
    module_file(folder / "native.py", "055df0045d6d1abcf1c0cd1783ead02b5388a02e")
    module_file(folder / "test_overlap.py", "8b92a80cfe6dd171369feaff96af2886ecc42d14")
    import native as checker

    need(Path(checker.__file__).resolve() == folder / "native.py", "Core checker")
    argv = ["native.py", "--hepta", str(root), "--fixtures", str(fixtures),
            "--manifest", str(manifest)]
    with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()) as output:
        checker.main(observed_pages=pages)
    report = json.loads(output.getvalue())
    need(report["policy"] == policy and report["records"]["whole"]["direct"] == "E_HIA_LIMIT",
         "M3 policy")
    for i, page in enumerate(pages):
        item = report["records"]["accepted-" + str(i)]
        need(item["selected"] == "PASS" and item["observed"] == [[len(page), sha(page), 0]],
             "M3 actual page")
    return report


def run(args):
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "use python3 -I -S -B")
    sys.pycache_prefix = os.devnull
    root = args.hepta.resolve(strict=True)
    fixtures = args.fixtures.resolve(strict=True)
    overlap = args.overlap.resolve(strict=True)
    writer = args.materialize.resolve(strict=True)
    module_file(overlap / "overlap.py", "d7115d65836c6ec5dc1bb5d24a5eead98d89871c")
    module_file(writer / "replay.py", "658b2a36d6d078edeeb9b2fb9efedc20aaa9feb0")
    sys.path[:0] = [str(overlap), str(writer)]
    import overlap as o
    import replay as r

    need(Path(o.__file__).resolve() == overlap / "overlap.py"
         and Path(r.__file__).resolve() == writer / "replay.py", "review helpers")
    need(args.native_object_sha256 in (None, OBJECT) and args.writer_object in (None, r.OBJECT),
         "object pin")
    core, policy = o.policy(root)
    (program, obj), (writer_program, writer_obj) = controllers(core, r)
    with (patch.object(o, "stub", forbidden), patch.object(o, "project", forbidden),
          patch.object(r, "prepare", forbidden)):
        raw, old, compose, _ = o.fixtures(fixtures)
        doc = compose.snapshot(raw)
        whole = [o.rejection(core, x, "E_HIA_LIMIT") for x in (raw, doc)]
        lengths, masks, shards = frame(o, r, raw, doc, args.masks)
        pair, witness = extract(program, lengths, shards, args.native_object_sha256)
        invoke = linkage = None
        with tempfile.TemporaryDirectory(prefix="overlap-witness-") as directory:
            if args.writer_object is not None:
                invoke, linkage = r.link(o, writer_program, writer_obj, root, args.writer_object,
                                         Path(directory).resolve() / "writer.so")
            pages, trace, negatives = r.execute(o, writer_program, (lengths, masks, pair, shards), invoke)

    # Both HIA outputs are immutable and complete before any oracle is called.
    references = tuple(o.wire(o.stub(doc["functions"][i])) for i in (150, 1))
    need((pair[:514], pair[514:]) == references and
         sha(pair) == "b6841a6e464fdcc3940675b17589057ec0376b2ada54157ff9926c6aaf6f7ea7",
         "trap witness reference")
    need(pages == o.project(doc) and pages[0] == old[0], "HIA page identity")
    o.verify_pair(root, pages, policy, True)
    stats, ledger = o.bind(raw, pages, core, compose)
    need(sha(o.wire(ledger)) == r.LEDGER, "binding ledger")
    selected = admission(overlap, args.manifest, root, fixtures, pages, policy)
    o.check_files(fixtures, o.FIXTURES)
    need(o.policy(root)[1] == policy, "changed policy")
    if args.save_object:
        with args.save_object.open("xb") as stream:
            stream.write(obj.object_bytes)
    calls = len(trace) + len(negatives)
    witness.update(source=SOURCE, core=CORE, object=OBJECT, object_bytes=len(obj.object_bytes),
                   text_bytes=len(obj.text_bytes), pair_sha256=sha(pair),
                   records=[dict(row=i, stage=doc["functions"][i]["name"],
                                 bytes=len(b), sha256=sha(b)) for i, b in zip((150, 1), references)])
    report = dict(schema="hia.overlap.witness.v1", source=sha(raw), policy=policy,
                  lengths_sha256=sha(lengths), masks_sha256=sha(masks),
                  mask_source="file" if args.masks else "reference_topology",
                  witness=witness, oracle_only_after_both_pages=True, pages=stats,
                  writer=dict(object=writer_obj.sha256, vm_calls=calls, trace=trace,
                              native_calls=calls if invoke else 0, link=linkage, refusals=negatives),
                  official_pages_wire_and_dict=True, whole_wire_and_dict=whole,
                  ledger_sha256=r.LEDGER, real_bodies=len(ledger["bodies"]),
                  real_calls=len(ledger["calls"]), admission=selected, host_framing=True,
                  whole_program_issued=False, application_executed=False)
    return report, pair, pages


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hepta", type=Path, default=HERE.parents[1])
    parser.add_argument("--fixtures", type=Path,
                        default=HERE.parent / "hia_context_evidence/native-module-composition")
    parser.add_argument("--overlap", type=Path, default=HERE.parent / "hia_overlap")
    parser.add_argument("--materialize", type=Path, default=HERE.parent / "hia_overlap_materialize")
    parser.add_argument("--masks", type=Path)
    parser.add_argument("--native-object-sha256", "--witness-object", help="pinned witness object")
    parser.add_argument("--writer-object", help="pinned materializer object")
    parser.add_argument("--manifest", type=Path, help="absolute path for the fixed M3 check")
    parser.add_argument("--save-object", type=Path, help="new path for witness ELF only")
    out = parser.add_mutually_exclusive_group()
    out.add_argument("--pair", action="store_true", help="write the checked witness pair")
    out.add_argument("--page", type=int, choices=(1, 2), help="write the selected checked page")
    args = parser.parse_args()
    report, pair, pages = run(args)
    if args.pair:
        sys.stdout.buffer.write(pair)
    elif args.page:
        sys.stdout.buffer.write(pages[args.page-1])
    else:
        print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
