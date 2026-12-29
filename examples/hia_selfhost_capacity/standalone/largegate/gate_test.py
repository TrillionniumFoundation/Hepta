# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build the checked HIA qualifier, run both table sizes, and compare to hosted evidence."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack_into
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gate_build import source, need, digest

from gate_report import BUDGET_FIELDS, FIELDS, PUBLIC, STUDY, flags, layout, split

IMAGES = {"gate": "fb8b99cbdc684e70baa2045f69eb68b021a3ac5d9909e2353ab2735f3e809303",
          "retained": "0e13446c7f2e2345ecef8621712db3ef6f5b5d7296d5435900c66fccc0ce8960"}
HEAD = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
SMALL = HEAD+b"""fn ident(x:u64) -> (u64) effects() entry(begin)
block begin(x:u64)
  ret(x)
end
"""
LIMIT = 4294967294
MAX = 4294967295


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def run(image, input_bytes, work):
    p = subprocess.run([image], cwd=work, env={"PATH": ""}, input=input_bytes,
                       capture_output=True, timeout=300)
    need(p.returncode == 0 and not p.stderr, (image.name, p.returncode, len(p.stdout)))
    return p.stdout


def compile_gate(stage, profile, work, reference):
    wide = profile/"full"
    seed = stage/"seed"
    for key, image in (("seed", seed), ("full", wide)):
        need(digest(image.read_bytes()) == reference["tools_sha256"][key], key)
    current = source(stage/"compiler.hepta")
    original = source(stage/"compiler.hepta", retained=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run, seed, current, work)
        second = pool.submit(run, wide, current, work)
        previous = pool.submit(run, wide, original, work)
        gate = first.result()
        need(gate == second.result(), "two independent builds")
        retained = previous.result()
    for name, image in (("gate", gate), ("retained", retained)):
        need(digest(image) == IMAGES[name], (name, digest(image)))
        (work/name).write_bytes(image)
        (work/name).chmod(0o500)
    return current


def values(n):
    return HEAD+b"".join(f"fn f{i}(x:u64) -> (u64) effects() entry(b)\n"
                         "block b(x:u64)\n  ret(x)\nend\n".encode() for i in range(n))


def chain(n):
    text = []
    while n:
        k = min(n, 234)
        text.append(f"fn f{n}() -> () effects() entry(b0)\n")
        text.extend(f"block b{i}()\n  jump b{i+1}()\n" for i in range(k-1))
        text.append(f"block b{k-1}()\n  ret()\nend\n")
        n -= k
    return HEAD+"".join(text).encode()


def ops(n):
    text = []
    while n:
        k = min(n, 512)
        text.append(f"fn f{n}() -> (u64) effects() entry(b)\nblock b()\n")
        text.extend(f'  x{i}:u64 = const() {{"value":{i}}}\n' for i in range(k))
        text.append(f"  ret(x{k-1})\nend\n")
        n -= k
    return HEAD+"".join(text).encode()


def padded(n):
    k, r = divmod(n-len(SMALL), 8192)
    return SMALL+(b" "*8191+b"\n")*k+(b" "*(r-1)+b"\n" if r else b"")


def rows(n):
    return SMALL+b"\n"*(n-len(SMALL.split(b"\n")))


def cases():
    yield "identity", SMALL, 0, 0
    yield "no_trailing_lf", SMALL.rstrip(), 0, 0
    yield "v2", SMALL.replace(b"asm.v1", b"asm.v2").replace(b"begin(x:u64)", b"begin(*)"), 0, 0
    yield "missing_body", HEAD+b"fn ident(x:u64) -> (bool) effects() entry(b)\n", 1, MAX
    yield "type_mismatch", SMALL.replace(b"-> (u64)", b"-> (bool)"), 3, 4294967289
    for n in (1048576, 1048577, 4194304, 4194305):
        yield f"bytes_{n}", padded(n), 5 if n > 4194304 else 0, int(n > 4194304)
    for n in (16384, 16385, 90000, 90001, 98304, 98305):
        yield f"rows_{n}", rows(n), 1 if n > 98304 else 0, LIMIT if n > 98304 else 0
    for n in (16384, 16385):
        yield f"width_{n}", SMALL+b" "*n+b"\n", 1 if n > 16384 else 0, LIMIT if n > 16384 else 0
    for n in (256, 257, 1024, 1025):
        yield f"functions_{n}", values(n), 1 if n > 1024 else 0, LIMIT if n > 1024 else 0
    for n in (4096, 4097, 12288, 12289):
        yield f"blocks_{n}", chain(n), int(n > 12288), LIMIT if n > 12288 else 0
    for n in (16384, 16385, 61440, 61441):
        yield f"ops_{n}", ops(n), int(n > 61440), LIMIT if n > 61440 else 0


def nodes(doc):
    count, todo = 0, [doc]
    while todo:
        item = todo.pop()
        count += 1
        if type(item) is list:
            todo.extend(item)
        elif type(item) is dict:
            todo.extend(item.values())
    return count


def measurement(doc):
    fs = doc["functions"]
    blocks = [b for f in fs for b in f["blocks"]]
    return dict(functions=len(fs), blocks=len(blocks), operations=sum(len(b["ops"]) for b in blocks),
                max_blocks_per_function=max(len(f["blocks"]) for f in fs), nodes=nodes(doc))


def validate(row, wire, text, expected, code, asm, reference=None):
    need((row["stage"], row["code"]) == (expected, code), ("stage", row, expected, code))
    lines = text.split(b"\n")
    need(row["line_budget_items"] == len(lines) and row["line_bytes_max"] == max(map(len, lines))
         and row["source_bytes"] == len(text), "text accounting")
    need(row["workspace_bytes"] == 16777216, "workspace")
    if expected in (0, 5):
        need((row["public"], row["study"]) == (flags(row, PUBLIC), flags(row, STUDY)), "budgets")
        need(row["assembly"] == (2 if text.startswith(b"hia-asm.v2") else 1)
             and row["schema_byte"] == ord("9"), "language versions")
        for key in ("functions", "blocks", "operations"):
            need(row[key] == row["core_"+key], ("inventory", key))
        need(row["heap_request"] == row["wire_bytes"] + row["cells_bytes"] + row["tree_bytes"], "heap")
    if expected:
        need(not wire, "payload on refusal")
        return
    need(len(wire) == row["wire_bytes"] and row["study"] == 0, "qualified output")
    doc = json.loads(wire)
    need(json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode() == wire, "ordered JSON")
    for key, value in measurement(doc).items():
        need(row[key] == value, (key, value, row[key]))
    if reference:
        need(reference["source"]["sha256"] == digest(text), "reference text")
        need(reference["ordered_reader_json"]["sha256"] == digest(wire), "reference order")
        need(reference["canonical_core"]["sha256"] == digest(canonical(doc)), "reference Core")
        for key in ("line_budget_items", "line_bytes_max", "functions", "blocks", "operations",
                    "nodes", "max_blocks_per_function"):
            if "inventory" in reference:
                need(row[key] == reference["inventory"][key], ("reference", key))
        need(asm._render_assembly_document(doc).encode() == text, "reference source round trip")


def native_job(job, work, asm):
    name, text, expected, code, reference = job
    raw = run(work/"gate", text, work)
    row, wire = split(raw)
    validate(row, wire, text, expected, code, asm, reference)
    result = dict(name=name, input_sha256=digest(text), report=row,
                  canonical_sha256=digest(canonical(json.loads(wire))) if wire else None,
                  ordered_sha256=digest(wire) if wire else None, response_sha256=digest(raw))
    return result


def hosted(checked, records):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    digest_stream = sha256()
    samples = 0
    vm = _Machine(checked, 5000000, 0, None, 256)
    for study, limits in ((False, PUBLIC), (True, STUDY)):
        for bit, (key, limit) in enumerate(zip(BUDGET_FIELDS, limits, strict=True)):
            for delta in (-1, 0, 1):
                state = bytearray(192)
                pack_into("<Q", state, FIELDS.index(key)*8, limit+delta)
                [actual] = vm.invoke(vm.functions["gate_mask"], [_View(_Owner(-1, state), True), study])
                need(actual == ((1 << bit) if delta > 0 else 0), (key, study, delta, actual))
                digest_stream.update(actual.to_bytes(8, "little"))
                samples += 1
    fixtures = [{}, [], 0, False, None, "", [[], {}, [True, False, None]],
                {"[]": [",", "{}", "\""], "嵌套": {"key,": "text"}}]
    for size in range(8):
        escaped = chr(92)*size + chr(34) + "[,,{]}," + chr(92)*size
        fixtures.append({escaped: [escaped, {}, ["", [], escaped]]})
    for doc in fixtures:
        data = bytearray(canonical(doc))
        [actual] = vm.invoke(vm.functions["gate_nodes"], [_View(_Owner(-1, data), False)])
        need(actual == nodes(doc), ("compact preflight", doc))
    probes = []
    for power in range(1, 21):
        for offset in (-1, 0, 1):
            count = (1 << power) + offset
            probes.append((min(8388608, 10*count), count))
            probes.append((4*(1 << power) + offset, 26))
    for n, count in probes:
        actual = vm.invoke(vm.functions["gate_layout"], [n, count])
        need(tuple(actual) == layout(n, count), ("gate layout", n, count, actual))
    traces = []
    for label, text, capacity, fail_at, stage in [
        ("identity", SMALL, 65536, None, 0), ("type_mismatch", SMALL.replace(b"-> (u64)", b"-> (bool)"), 65536, None, 3),
        ("first_allocation", SMALL, 65536, 1, 2), ("second_allocation", SMALL, 65536, 2, 2),
        ("third_allocation", SMALL, 65536, 3, 2), ("report_only", SMALL, 280, None, 6),
    ]:
        machine = _Machine(checked, 8000000, 1 << 24, fail_at, 256)
        data = [bytearray(text), bytearray(capacity), bytearray(16777216)]
        args = [_View(_Owner(-i-1, buf), i > 0) for i, buf in enumerate(data)]
        [used] = machine.invoke(machine.functions["qualify"], args)
        raw = bytes(data[1][:used])
        row, payload = split(raw)
        need(row["stage"] == stage and bool(payload) == (stage == 0), (label, row))
        ledger = machine.resources()
        need(ledger["live_bytes"] == ledger["live_owners"] == ledger["live_local_loans"] == 0, label)
        if label in records:
            need(records[label]["response_sha256"] == digest(raw), ("hosted/native observation", label))
        if stage in (0, 3, 6):
            need(ledger["peak_bytes"] == row["heap_request"], "heap measurement")
        traces.append(dict(name=label, stage=stage, response_sha256=digest(raw), steps=machine.steps, ledger=ledger))
    return dict(mask_comparisons=samples, mask_result_sha256=digest_stream.hexdigest(),
                node_fixtures=len(fixtures), layout_comparisons=len(probes), observations=traces)


def admission(module, text):
    try:
        return dict(status="ok", canonical_sha256=module.assemble_program(text).sha256)
    except module.HIAAssemblyRejected as exc:
        return dict(status="refused", code=exc.code)


def reference_controls(asm, study, observations):
    for name, text, expected, _ in cases():
        observed = observations[name]
        public = admission(asm, text)
        research = admission(study, text)
        passes = expected == 0
        need((research["status"] == "ok") == passes, (name, research))
        need((public["status"] == "ok") == (passes and observed["report"]["public"] == 0), (name, public))
        if passes:
            need(research["canonical_sha256"] == observed["canonical_sha256"], ("canonical", name))
            if public["status"] == "ok":
                need(public == research, ("public", name))
        observed["public_host"] = public
        observed["study_host"] = research


def test(stage, profile, ref_path, work):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path[:0] = [str(Path.cwd()), str(ref_path.resolve().parent)]
    import full_self_check
    from hepta import hia_agent_assembly as asm
    from hepta import hia_program as core

    evidence = ref_path.read_bytes()
    ref = json.loads(evidence)
    need(ref["schema"] == "hepta.full_self_check.v1" and ref["published_limits_unchanged"], "prior evidence")
    research, research_core = full_self_check.study()
    baseline = full_self_check.limits(asm, core)
    need(baseline == ref["public_limits"], "published limits")
    need(full_self_check.limits(research, research_core) == ref["research"]["compiler"]["study_limits"],
         "study limits")
    text = compile_gate(stage, profile, work, ref)
    checked = asm.assemble_program(text)
    tree = json.loads(checked.canonical_bytes)
    expected = {**ref["research"], "bootstrap": ref["public_bootstrap"]}
    jobs = [(key, (profile/(key+".hepta")).read_bytes(), 0, 0, value) for key, value in expected.items()]
    jobs += [("qualifier", text, 0, 0, None)]
    jobs += [(*item, None) for item in cases()]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda job: native_job(job, work, asm), jobs))
    records = {r["name"]: r for r in results}
    need(len(records) == len(results), "duplicate cases")
    need(records["qualifier"]["canonical_sha256"] == checked.sha256, "self-reading")
    for key in ("compiler", "wide", "full"):
        need(records[key]["report"]["public"] == 63 and records[key]["report"]["study"] == 0,
             ("expected six exceeded budgets", key))
    original = []
    for n in (90000, 90001, 98304, 98305):
        raw = run(work/"retained", rows(n), work)
        row, wire = split(raw)
        need(row["stage"] == (0 if n == 90000 else 1), ("retained reader", n))
        if row["stage"] == 1:
            need(row["code"] == LIMIT and not wire, n)
        else:
            need(records["rows_90000"]["response_sha256"] == digest(raw), "old reader control")
        original.append(dict(lines=n, stage=row["stage"], code=row["code"], response_sha256=digest(raw)))
    reference_controls(asm, research, records)
    vm = hosted(checked, records)
    need(full_self_check.limits(asm, core) == baseline, "public limit change")
    return dict(schema="hepta.qualifier.differential.v1", reference_sha256=digest(evidence),
                gate=dict(source_sha256=digest(text), bytes=len(text), lines=len(text.splitlines()),
                          canonical_core_sha256=checked.sha256, functions=len(tree["functions"]),
                          native_sha256=IMAGES["gate"], seed_and_full_images_equal=True),
                host=vm, budgets=dict(fields=BUDGET_FIELDS, public=PUBLIC, study=STUDY),
                native_cases=len(results), native=results, retained_line_controls=original,
                retained_image_sha256=IMAGES["retained"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True, help="completed standalone source build")
    parser.add_argument("--profile", type=Path, required=True, help="completed explicit full profile build")
    parser.add_argument("--reference", type=Path, required=True, help="full-self-check.json next to full_self_check.py")
    parser.add_argument("--scratch", type=Path, help="executable temporary directory parent")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia_gate_", dir=args.scratch) as directory:
        report = test(args.stage.resolve(), args.profile.resolve(), args.reference, Path(directory).resolve())
    print(json.dumps(report, sort_keys=True, indent=2))
