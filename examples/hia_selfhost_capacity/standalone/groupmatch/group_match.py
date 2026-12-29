# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run the source matcher before public group admission and HIA reassembly."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
REQUEST = struct.Struct("<8sQ")
STREAM = struct.Struct("<8sQQ")
FRAME = struct.Struct("<QQQ")
GROUP = struct.Struct("<QQQQ")
LIMIT = 8388608
PINS = dict(full="98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905",
            both="986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f",
            partition="b208d663cfb29aa3509e13621b95b76f57663c9445b1f6f3c4345196148ed25f",
            match="f6855169e09097a8b0b4fdc76728aa8a172882a50c7a62aa6ebb7b4cef691523",
            recompose="47d97f0ee08335c8db3e9cf6fa8aa98416983f2eaf51ef2efa32dc6f779d6913")


def need(ok, name):
    if not ok:
        raise ValueError(name)


def digest(data):
    return sha256(data).hexdigest()


def native(path, data):
    p = subprocess.run([path], input=data, env={"PATH": ""}, cwd=path.parent,
                       capture_output=True, timeout=360)
    need(p.returncode == 0 and not p.stderr, (path.name, p.returncode))
    return p.stdout


def request(source, plan):
    return REQUEST.pack(b"HIAMv001", len(source)) + source + plan


def public_bridge(stream, asm, core):
    """The public bridge preserves every range and count produced by HIA."""
    need(len(stream) >= STREAM.size, "no matched source")
    tag, count, total = STREAM.unpack_from(stream)
    need(tag == b"HIASv001" and 0 < count <= total <= 1024, "source stream header")
    chunks = [STREAM.pack(b"HIAJv001", count, total)]
    pos = STREAM.size
    rows = []
    for _ in range(count):
        need(pos + GROUP.size <= len(stream), "source group header")
        lo, hi, imports, length = GROUP.unpack_from(stream, pos)
        pos += GROUP.size
        end = pos + length
        need(0 < length <= 1048576 and end <= len(stream), "source group size")
        text = stream[pos:end]
        admitted = asm.assemble_program(text).canonical_bytes
        need(core.verify_program(admitted).canonical_bytes == admitted, "public Core replay")
        chunks.extend((GROUP.pack(lo, hi, imports, len(admitted)), admitted))
        rows.append(dict(first=lo, end=hi, import_count=imports,
                         group_bytes=len(text), group_sha256=digest(text),
                         core_bytes=len(admitted), core_sha256=digest(admitted)))
        pos = end
    need(pos == len(stream), "source stream end")
    return b"".join(chunks), rows


def build(compiler, peer, text, image, name, asm):
    verified = asm.assemble_program(text)
    product = native(compiler, text)
    need(digest(product) == PINS[name], (name, "image"))
    need(native(compiler, verified.canonical_bytes) == product, (name, "from canonical"))
    need(native(peer, text) == product, (name, "dual startup"))
    image.write_bytes(product)
    image.chmod(0o500)
    return dict(text=digest(text), core=verified.sha256, image=digest(product))


def frame(lo, hi, body):
    text = HEADER+body
    return FRAME.pack(lo, hi, len(text))+text


def controls(asm, core, matcher, joiner, checked):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    caller = b"""fn first(p:u32) -> (u32) effects(trap) entry(entry)
block entry(p:u32)
  answer:u32 = call(p) {"function":"second"}
  ret(answer)
end
"""
    decl = b"""fn second(x:u32) -> (u32) effects(trap) entry(start)
block start(x:u32)
"""
    real = decl+b"  ret(x)\nend\n"
    stub = decl+b"  trap user\nend\n"
    src = HEADER+caller+real
    a, b = frame(0, 1, caller+stub), frame(1, 2, real)
    changed_a = frame(0, 1, caller+stub.replace(b"x:u32", b"y:u32"))
    changed_b = frame(1, 2, stub)
    no_trap = src.replace(b"effects(trap)", b"effects()")
    copy_a = frame(0, 1, caller+real)
    copies = copy_a+b
    complete = a+b
    correct = request(src, complete)
    checked_texts = (changed_a[FRAME.size:], changed_b[FRAME.size:])
    # Both previously demonstrated counterexamples still pass individual group admission.
    for text in checked_texts:
        asm.assemble_program(text)
    def invoke(data, capacity=4096, workspace=32768):
        vm = _Machine(checked, 2000000, 0, None, 128)
        arrays = [bytearray(data), bytearray(capacity), bytearray(workspace)]
        args = [_View(_Owner(-i-1, buf), i > 0) for i, buf in enumerate(arrays)]
        [used] = vm.invoke(vm.functions["match_groups"], args)
        need(used <= capacity and vm.resources()["allocations"] == 0, "VM buffer contract")
        return bytes(arrays[1][:used])

    good = dict(single=(src, frame(0, 2, caller+real)), declaration=(src, complete),
                full_import=(src, copies),
                no_trap_full_import=(no_trap, frame(0, 1, (caller+real).replace(b"effects(trap)", b"effects()"))
                                     +frame(1, 2, real.replace(b"effects(trap)", b"effects()"))))
    results = {}
    for label, (text, plan) in good.items():
        data = request(text, plan)
        filtered = native(matcher, data)
        need(filtered and invoke(data, len(filtered)) == filtered, (label, "source agreement"))
        linked, rows = public_bridge(filtered, asm, core)
        output = native(joiner, linked)
        need(output == asm.assemble_program(text).canonical_bytes, (label, "whole Core"))
        results[label] = dict(source_sha256=digest(text), frame_sha256=digest(plan),
                              matched_sha256=digest(filtered), stream_sha256=digest(linked),
                              core_sha256=digest(output), imports=sum(r["import_count"] for r in rows))
    candidate = native(matcher, correct)
    need(not invoke(correct, len(candidate)-1) and not invoke(correct, workspace=32767), "small buffers")

    bad = dict(formal_name=request(src, changed_a+b), declaration_only=request(src, a+changed_b),
               wrong_entry=request(src, frame(0, 1, caller+stub.replace(b"start", b"other"))+b),
               wrong_import_body=request(src, frame(0, 1, caller+decl+b'  y:u32 = const() {"value":1}\n  ret(y)\nend\n')+b),
               wrong_import_effect=request(src, frame(0, 1, caller+stub.replace(b"effects(trap)", b"effects(read,trap)"))+b),
               trap_without_effect=request(no_trap, frame(0, 1, (caller+stub).replace(b"effects(trap)", b"effects()"))
                                           +frame(1, 2, real.replace(b"effects(trap)", b"effects()"))),
               foreign=request(src, frame(0, 1, caller+stub.replace(b"second", b"third"))+b),
               extra_local=request(src, frame(0, 1, caller+caller)+b),
               repeated_import=request(src, frame(0, 1, caller+stub+stub)+b),
               duplicate_name=request(src+real, complete+frame(2, 3, real)),
               gap=request(src, b), duplicate=request(src, a+a+b), tail=request(src, a),
               truncated=correct[:-1], missing_plan=request(src, b""),
               wrong_header=request(src.replace(b"v9", b"v8"), complete),
               wrong_group_header=request(src, complete.replace(b"v9", b"v8", 1)),
               wrong_format=b"HIAMv000"+correct[8:])
    for label, data in bad.items():
        need(not native(matcher, data) and not invoke(data), (label, "expected source refusal"))
    # The source pass matches provided declarations. Public checking resolves absent callees.
    missing = native(matcher, request(src, frame(0, 1, caller)+b))
    need(missing, "missing callee belongs to public admission")
    try:
        public_bridge(missing, asm, core)
    except asm.HIAAssemblyRejected as exc:
        missing_code = exc.code
    else:
        raise ValueError("unresolved callee admitted")
    return dict(positive=results, rejected={k:digest(v) for k,v in sorted(bad.items())},
                previously_public_counterexamples=["formal_name", "declaration_only"],
                missing_callee_public_refusal=missing_code, vm_native_agree=True,
                vm_short_output_refused=True, vm_short_workspace_refused=True,
                vm_dynamic_allocations=0)


def large_controls(source, plan, matcher, asm):
    """Change two individually admissible pieces of the real first compiler group."""
    lo, hi, n = FRAME.unpack_from(plan)
    text = plan[FRAME.size:FRAME.size+n]
    tail = plan[FRAME.size+n:]
    hit = re.search(rb'^fn (\w+)\((\w+):[^\n]+\nblock [^\n]+\n  trap user\nend\n', text, re.M)
    need(hit is not None, "real declaration sample")
    pattern = rb'\b'+re.escape(hit[2])+rb'(?=:)'
    changed, count = re.subn(pattern, b"group_test_arg", hit[0])
    need(count == 2, "matched formal and block parameter")
    versions = dict(formal_name=text[:hit.start()]+changed+text[hit.end():],
                    local_body=text.replace(b'{"value":10}', b'{"value":11}', 1))
    records = {}
    for key, value in versions.items():
        need(value != text, key)
        receipt = asm.assemble_program(value)
        variant = FRAME.pack(lo, hi, len(value))+value+tail
        need(not native(matcher, request(source, variant)), ("large differential", key))
        records[key] = dict(group_sha256=digest(value), public_core_sha256=receipt.sha256,
                            frame_sha256=digest(variant), source_refused=True)
    return records


def exercise(name, base, tools, prior, asm, core, save):
    source = (base/(name+".hepta")).read_bytes()
    need(digest(source) == prior["source_sha256"], (name, "source"))
    parts = native(tools["partition"], source)
    need(digest(parts) == prior["frame_sha256"], (name, "partition"))
    data = request(source, parts)
    need(len(data) <= LIMIT, (name, "input capacity"))
    matched = native(tools["match"], data)
    need(matched, (name, "no matched groups"))
    linked, rows = public_bridge(matched, asm, core)
    need(rows == prior["groups"], (name, "public group identities"))
    need(len(matched) == STREAM.size + len(parts) + 8*len(rows), "source framing")
    need(len(linked) <= LIMIT and digest(linked) == prior["layout"]["stream_sha256"], (name, "recompose input"))
    output = native(tools["recompose"], linked)
    need(len(output) == prior["core_bytes"] and digest(output) == prior["core_sha256"], (name, "Core"))
    target = base/("sorted" if name == "both" else name+".sorted")
    if name in ("both", "wide", "compiler"):
        need(output == target.read_bytes(), (name, "stored reference"))
    if save is not None:
        for ext, payload in (("hiam", data), ("hias", matched), ("hiaj", linked), ("sorted", output)):
            with (save/(name+"."+ext)).open("xb") as stream:
                stream.write(payload)
    print(name, len(rows), len(data), len(matched), len(linked), len(output), flush=True, file=sys.stderr)
    record = dict(source_bytes=len(source), source_sha256=digest(source),
                  frame_bytes=len(parts), frame_sha256=digest(parts),
                  request_bytes=len(data), request_sha256=digest(data),
                  matched_bytes=len(matched), matched_sha256=digest(matched),
                  stream_bytes=len(linked), stream_sha256=digest(linked),
                  core_bytes=len(output), core_sha256=digest(output), groups=rows,
                  functions=rows[-1]["end"], imports=sum(r["import_count"] for r in rows),
                  headroom=dict(request=LIMIT-len(data), matched=LIMIT-len(matched),
                                stream=LIMIT-len(linked), core=LIMIT-len(output)))
    if name == "compiler":
        record["controls"] = large_controls(source, parts, tools["match"], asm)
    return record


def limits(asm, core):
    return [asm.MAX_SOURCE_BYTES, asm.MAX_LINES, asm.MAX_FUNCTIONS, asm.MAX_BLOCKS,
            asm.MAX_OPERATIONS, core.MAX_NODES]


def run(profile, dual, groups, join, work, save):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean budget environment")
    sys.path.insert(0, str(Path.cwd()))
    from hepta import hia_agent_assembly as asm, hia_program as core
    defaults = [1048576, 16384, 256, 4096, 16384, 262144]
    need(limits(asm, core) == defaults and core.MAX_BYTES == LIMIT, "public budgets")
    reference = (join/"group-core.json").read_bytes()
    prior = json.loads(reference)
    need(prior["schema"] == "hepta.hia.group-core.v1" and prior["public_limits"] == defaults,
         "group-core reference")
    compiler, peer = profile/"full", dual/"both"
    for path in (compiler, peer):
        need(digest(path.read_bytes()) == PINS[path.name], path.name)
    sources = dict(partition=groups/"groups.hia.inc", match=HERE/"group_match.hia.inc",
                   recompose=join/"group_core.hia.inc")
    tools, builds = {}, {}
    for name, path in sources.items():
        tools[name] = work/name
        builds[name] = build(compiler, peer, path.read_bytes(), tools[name], name, asm)
        if name != "match":
            need(builds[name] == prior["builds"][name], ("HIA tool", name))
    checked = asm.assemble_program(sources["match"].read_bytes())
    tests = controls(asm, core, tools["match"], tools["recompose"], checked)
    if save is not None:
        save.mkdir(mode=0o700)
    records = {}
    for name in ("bootstrap", "compiler", "wide", "full", "both"):
        base = dual if name == "both" else profile
        records[name] = exercise(name, base, tools, prior["programs"][name], asm, core, save)
    need(limits(asm, core) == defaults, "public budgets changed")
    return dict(schema="hepta.hia.group-match.v1", public_limits=defaults,
                reference_sha256=digest(reference), tools=PINS, builds=builds,
                partition_execution=False, whole_public_admission_for_large_inputs=False,
                workspace_bytes=32768, io_bytes=LIMIT, programs=records, controls=tests)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True, help="explicit large profile")
    parser.add_argument("--dual", type=Path, required=True, help="dual-startup build")
    parser.add_argument("--groups", type=Path, required=True, help="groups.hia.inc directory")
    parser.add_argument("--join", type=Path, required=True, help="group_core.hia.inc and group-core.json")
    parser.add_argument("--scratch", type=Path, help="executable temporary directory parent")
    parser.add_argument("--save", type=Path, help="new directory for stage inputs and outputs")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia_match_", dir=args.scratch) as directory:
        result = run(args.profile.resolve(), args.dual.resolve(), args.groups.resolve(), args.join.resolve(),
                     Path(directory).resolve(), args.save)
    print(json.dumps(result, indent=2, sort_keys=True))
