# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Public group admission and byte-level differential tests of HIA Core recomposition."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
STREAM = struct.Struct("<8sQQ")
GROUP = struct.Struct("<QQQQ")
PART = struct.Struct("<QQQ")
MAGIC = b"HIAJv001"
LIMIT = 8388608
DUAL = dict(source_sha256="b4631a2ac2be4cdc120090b93235ba2375536d3a90dd36cd1109d976f9cf65db",
            core_sha256="4a3f88fe511d5bea07f9571ba22119da1db24f2843b3677f0f3437d5e18c5dad",
            ordered_sha256="d7b0610b3ad1a1cca87a87a3723da903feefd68338e36decd0d8c1cb028d24de")
PINS = dict(partition="b208d663cfb29aa3509e13621b95b76f57663c9445b1f6f3c4345196148ed25f",
            recompose="47d97f0ee08335c8db3e9cf6fa8aa98416983f2eaf51ef2efa32dc6f779d6913",
            full="98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905",
            both="986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f",
            reader="47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425",
            canonical="9e50af221a61f2ba0187e0bdae50b806eaaaf0bf978d6f60e04664e6cd5495ec")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def native(image, data):
    proc = subprocess.run([image], cwd=image.parent, env={"PATH": ""}, input=data,
                          capture_output=True, timeout=360)
    need(proc.returncode == 0 and not proc.stderr, (image.name, proc.returncode))
    return proc.stdout


def read_parts(raw):
    pos = 0
    while pos < len(raw):
        need(pos + PART.size <= len(raw), "source frame header")
        first, end, length = PART.unpack_from(raw, pos)
        pos += PART.size
        need(0 < length <= 1048576 and pos + length <= len(raw), "source frame size")
        yield first, end, raw[pos:pos+length]
        pos += length


def admit(assembly, core, first, end, text):
    checked = assembly.assemble_program(text)
    data = checked.canonical_bytes
    need(core.verify_program(data).canonical_bytes == data, "public Core round trip")
    imports = len(checked.as_dict()["functions"]) - (end - first)
    need(imports >= 0, "insufficient checked rows")
    frame = GROUP.pack(first, end, imports, len(data)) + data
    return frame, dict(first=first, end=end, import_count=imports,
                       group_bytes=len(text), group_sha256=digest(text),
                       core_bytes=len(data), core_sha256=digest(data))


def capsule(groups, functions):
    return STREAM.pack(MAGIC, len(groups), functions) + b"".join(groups)


def layout(metadata, request, output):
    groups = len(metadata)
    subcores = sum(m["core_bytes"] for m in metadata)
    source_bytes = sum(m["group_bytes"] for m in metadata)
    extras = sum(m["import_count"] for m in metadata)
    framing = STREAM.size + groups * GROUP.size
    need(len(request) == framing + subcores <= LIMIT, "input layout")
    need(len(output) <= LIMIT, "output layout")
    # Each document has 14+59 bytes of wrapper. Joining g groups inserts g-1 commas.
    removed = subcores - len(output) - (groups-1)*72
    need(removed >= 0, "import area")
    return dict(group_count=groups, attached_functions=extras, source_payload_bytes=source_bytes,
                source_frame_bytes=groups*PART.size, canonical_group_bytes=subcores,
                canonical_header_bytes=framing, removed_import_bytes_including_commas=removed,
                stream_bytes=len(request), stream_sha256=digest(request),
                input_headroom=LIMIT-len(request), output_headroom=LIMIT-len(output),
                max_group_core_bytes=max(m["core_bytes"] for m in metadata),
                max_group_source_bytes=max(m["group_bytes"] for m in metadata))


def exercise(name, directory, tools, reference, assembly, core, save):
    text = (directory/(name+".hepta")).read_bytes()
    need(digest(text) == reference["source_sha256"], (name, "source"))
    def canonical_reference():
        ordered = native(tools["reader"], text)
        need(digest(ordered) == reference["ordered_sha256"], (name, "reader"))
        expected = native(tools["canonical"], ordered)
        need(digest(expected) == reference["core_sha256"], (name, "canonical reference"))
        return expected

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(canonical_reference)
        captured = native(tools["partition"], text)
        groups, metadata = [], []
        for first, end, src in read_parts(captured):
            frame, row = admit(assembly, core, first, end, src)
            groups.append(frame)
            metadata.append(row)
        need(groups, "empty source partition")
        count = metadata[-1]["end"]
        request = capsule(groups, count)
        need(len(request) <= LIMIT, "stream exceeds executable input")
        actual = native(tools["recompose"], request)
        expected = future.result()
    need(actual == expected, (name, "canonical byte comparison"))
    if name == "both":
        need(actual == (directory/"sorted").read_bytes(), "dual sorted reference")
    if name == "bootstrap":
        need(assembly.assemble_program(text).canonical_bytes == actual, "whole public comparison")
    size = layout(metadata, request, actual)
    record = dict(source_bytes=len(text), source_sha256=digest(text), core_bytes=len(actual),
                  core_sha256=digest(actual), functions=count, imports=size["attached_functions"],
                  frame_bytes=len(captured), frame_sha256=digest(captured), groups=metadata, layout=size)
    need(record["frame_bytes"] == size["source_frame_bytes"] + size["source_payload_bytes"],
         "source framing size")
    if name != "both":
        for key, value in record.items():
            if key != "layout":
                need(value == reference[key], (name, key, "group-check identity"))
    if save is not None:
        for suffix, payload in ((".hiaj", request), (".sorted", actual)):
            with (save/(name+suffix)).open("xb") as target:
                target.write(payload)
    print(name, count, len(groups), len(request), size["input_headroom"], flush=True, file=sys.stderr)
    return record


def limits(asm, core):
    return [asm.MAX_SOURCE_BYTES, asm.MAX_LINES, asm.MAX_FUNCTIONS, asm.MAX_BLOCKS,
            asm.MAX_OPERATIONS, core.MAX_NODES, core.MAX_BYTES]


def test(profile, dual, groups, work, save=None):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "run with clean budgets")
    sys.path.insert(0, str(Path.cwd()))
    from hepta import hia_agent_assembly as asm, hia_program as core

    default = [1048576, 16384, 256, 4096, 16384, 262144, LIMIT]
    need(limits(asm, core) == default, "public profile")
    evidence = (groups/"group-check.json").read_bytes()
    ref = json.loads(evidence)
    need(ref["schema"] == "hepta.hia.group-check.v1" and ref["public_limits"] == default[:6],
         "reference profile")
    tools = {key: profile/key for key in ("full", "reader", "canonical")}
    tools["both"] = dual/"both"
    for name, path in tools.items():
        need(digest(path.read_bytes()) == PINS[name], name)
    builds = {}
    for name, path in (("partition", groups/"groups.hia.inc"), ("recompose", HERE/"group_core.hia.inc")):
        text = path.read_bytes()
        checked = asm.assemble_program(text)
        image = native(tools["full"], text)
        need(digest(image) == PINS[name], (name, "image"))
        need(native(tools["full"], checked.canonical_bytes) == image, (name, "source/Core"))
        need(native(tools["both"], text) == image, (name, "dual build"))
        builds[name] = dict(text=digest(text), core=checked.sha256, image=digest(image))
        tools[name] = work/name
        tools[name].write_bytes(image)
        tools[name].chmod(0o500)
    for key, value in builds["partition"].items():
        need(ref["partition_"+key] == value, ("reference partition", key))
    controls = examples(asm, core, tools["recompose"], checked)
    if save is not None:
        save.mkdir(mode=0o700)
    records = {}
    for name in ("bootstrap", "compiler", "wide", "full", "both"):
        source, reference = (dual, DUAL) if name == "both" else (profile, ref["programs"][name])
        records[name] = exercise(name, source, tools, reference, asm, core, save)
    need(limits(asm, core) == default, "public profile after replay")
    return dict(schema="hepta.hia.group-core.v1", reference_sha256=digest(evidence),
                public_limits=default[:6], io_bytes=LIMIT, tools=PINS, builds=builds,
                programs=records, controls=controls, partition_execution=False,
                import_signatures_checked_by_recomposer=False, source_bodies_checked_by_recomposer=False,
                whole_public_admission_for_large_inputs=False)


def examples(asm, core, image, checked):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    caller = b"""fn first(p:u32) -> (u32) effects(trap) entry(entry)
block entry(p:u32)
  answer:u32 = call(p) {"function":"second"}
  ret(answer)
end
"""
    declaration = b"""fn second(x:u32) -> (u32) effects(trap) entry(start)
block start(x:u32)
"""
    real = declaration + b"  ret(x)\nend\n"
    stub = declaration + b"  trap user\nend\n"
    def group(lo, hi, body):
        return admit(asm, core, lo, hi, HEADER+body)[0]

    a = group(0, 1, caller+stub)
    b = group(1, 2, real)
    good = capsule([a, b], 2)
    expected = asm.assemble_program(HEADER+caller+real).canonical_bytes
    need(native(image, good) == expected, "split program")
    combined = capsule([group(0, 2, caller+real)], 2)
    need(native(image, combined) == expected, "single group")
    duplicate = capsule([group(0, 1, caller+real), b], 2)
    need(native(image, duplicate) == expected, "ignore appended complete copy")

    # These are deliberately outside this pass. All affected groups still pass public admission.
    renamed = group(0, 1, caller+stub.replace(b"x:u32", b"y:u32"))
    with_renamed = native(image, capsule([renamed, b], 2))
    need(with_renamed == expected, "appended formal changed output")
    substitute = group(1, 2, stub)
    replaced = native(image, capsule([a, substitute], 2))
    need(replaced != expected and replaced == asm.assemble_program(HEADER+caller+stub).canonical_bytes,
         "locally selected body must change output")

    def change(raw, offset, value):
        revised = bytearray(raw)
        struct.pack_into("<Q", revised, offset, value)
        return bytes(revised)
    bad = dict(empty=b"", short_header=good[:12], unknown_format=change(good, 0, 0),
               no_groups=change(good, 8, 0), excess_groups=change(good, 8, 3),
               wrong_total=change(good, 16, 3), reversed=capsule([b, a], 2),
               duplicate_frame=capsule([a, a], 2), missing_last=capsule([a], 2),
               gap=change(good, 24+len(a), 2), no_local_rows=change(good, 32, 0),
               missing_import=change(good, 40, 0), short_group=change(good, 48, 73),
               source_instead_of_core=capsule([GROUP.pack(0, 2, 0, len(HEADER+caller+real)) +
                                               HEADER+caller+real], 2),
               short_tail=good[:-1], extra_tail=good+b"\n",
               wrong_module=good.replace(b"selfhost_exec", b"selfhost_data", 1),
               wrong_schema=good.replace(b"program.v9", b"program.v8", 1))
    for name, request in bad.items():
        need(not native(image, request), (name, "expected zero output"))

    def invoke(request, capacity):
        vm = _Machine(checked, 1000000, 0, None, 128)
        arrays = [bytearray(request), bytearray(capacity), bytearray(0)]
        values = [_View(_Owner(-i-1, buf), i > 0) for i, buf in enumerate(arrays)]
        [used] = vm.invoke(vm.functions["recompose"], values)
        need(vm.resources()["allocations"] == 0 and used <= capacity, "VM outputs")
        return bytes(arrays[1][:used])
    need(invoke(good, len(expected)) == expected, "exact destination")
    need(not invoke(good, len(expected)-1) and not invoke(good, 74), "short destination")
    for name, request in bad.items():
        need(not invoke(request, len(good)), (name, "expected VM refusal"))
    scan = _Machine(checked, 1000000, 0, None, 128)
    for i in range(8):
        obj = {"nested": [{"q": chr(92)*i + '"{},]'}, {}], "y": "}{"}
        data = json.dumps(obj, separators=(",", ":")).encode()
        stream = _View(_Owner(-1, bytearray(data+b",{}")), False)
        [end] = scan.invoke(scan.functions["object"], [stream, 0, len(data)+3])
        need(end == len(data), "quoted braces")
    return dict(positive=["single_group", "split", "appended_complete_copy"],
                framing_refusals=sorted(bad), vm_framing_agrees=True,
                vm_exact_output=True, vm_short_outputs=2, vm_object_fixtures=8,
                vm_dynamic_allocations=0, expected_sha256=digest(expected),
                changed_import_formal_same_output=digest(with_renamed),
                substituted_local_body_different_output=digest(replaced))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--dual", type=Path, required=True)
    parser.add_argument("--groups", type=Path, required=True, help="groups.hia.inc and group-check.json")
    parser.add_argument("--scratch", type=Path, help="executable temporary directory parent")
    parser.add_argument("--save", type=Path, help="new directory for framed inputs and whole Core bytes")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia_join_", dir=args.scratch) as directory:
        report = test(args.profile.resolve(), args.dual.resolve(), args.groups.resolve(),
                      Path(directory).resolve(), args.save)
    print(json.dumps(report, sort_keys=True, indent=2))
