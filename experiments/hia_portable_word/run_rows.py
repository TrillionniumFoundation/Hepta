# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the fixed scalar-to-rows adaptation, then run both HIA-generated Linux products."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "16112379cccf5f850a3a56e437aff0dedaf4d0c48b8face3f6953234a7774fa5"
TEMPLATE = "e8650c4824ff3fa3c2e095894120524eab9f378e599b66bd7cb3f9d78756c3e1"
PINS = "896c8f31615a50aa1f0de20ef8e3b9a3c0fbc6521e33eb294a2b9adbd79cc2b1"
EXPECTED = "8a1ee86bcbe7b8fd56cf0a26ad2eecf4b9b0b666ecd2e68419190eacffdfdab3"
WITH_CONTROL = "c09f7b36c8a8dafab125a87935423d81b0379f49c8cd0e39fba7a9cb275dc726"
REFUSED = 0xffffffff
WIDTH = {"u8":8, "u32":32, "u64":64, "usize":64}


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(data):
    return sha256(data).hexdigest()


def adapt(program, word, template):
    """Specialize the pinned gray8 batch caller and emit one ordinary HIA f1."""
    checked, fn, block, literals, upper = word["admit"](program)
    params = fn["params"]
    width, = {WIDTH[arg["type"]] for arg in params}
    stride = 8*len(params)
    need(stride in (8, 24, 48) and checked.sha256 == program.sha256, "fixed typed words")
    prefix, old = template.decode("ascii").split("fn f1(")
    need(prefix.count("v5:u64 = const 8\n") == prefix.count("v6:u64 = const 4294967295\n") == 1,
         "fixed stride and width")
    prefix = prefix.replace("v5:u64 = const 8\n", f"v5:u64 = const {stride}\n")
    prefix = prefix.replace("v6:u64 = const 4294967295\n", f"v6:u64 = const {(1<<width)-1}\n")
    lines = ["fn f1(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)", "block b0(*)"]
    names, changes = {}, []

    def add(typ, body):
        value = "v"+str(len(lines))
        lines.append(f"  {value}:{typ} = {body}")
        return value

    def wrap(value, typ):
        return add(typ, 'int.cast('+value+') {"mode":"wrap"}')

    for i, param in enumerate(params):
        pos = "v1"
        if i:
            distance = add("u64", "const "+str(i*8))
            pos = add("u64", f"int.add.wrap(v1,{distance})")
        offset = wrap(pos, "usize")
        value = add("u64", f"buffer.load.u64.le(v0,{offset})")
        names[param["name"]] = value if width == 64 else wrap(value, param["type"])
    for i, ins in enumerate(block["ops"]):
        result, = ins["out"]
        typ, op, args = result["type"], ins["op"], ins["args"]
        values = [names[arg] for arg in args]
        if op == "const":
            v = add(typ, "const "+str(ins["attrs"]["value"]))
        elif op == "int.cast":
            if ins["attrs"]["mode"] == "checked":
                top = (1<<WIDTH[typ])-1
                need(upper[args[0]] <= top, "unproved narrowing")
                changes.append(dict(step=i, rule="bounded_checked_cast", maximum=upper[args[0]], limit=top))
            v = wrap(values[0], typ)
        elif op == "int.div.checked" and typ != "u64":
            need(literals[args[1]] > 0 and upper[result["name"]] < 1<<WIDTH[typ], "quotient range")
            x, y = [wrap(a, "u64") for a in values]
            q = add("u64", f"int.div.checked({x},{y})")
            v = wrap(q, typ)
            changes.append(dict(step=i, rule="unsigned_division", width=WIDTH[typ],
                                divisor=literals[args[1]], maximum=upper[result["name"]]))
        elif op == "bit.not":
            mask = (1<<WIDTH[typ])-1
            key = add(typ, "const "+str(mask))
            v = add(typ, f"bit.xor({values[0]},{key})")
            changes.append(dict(step=i, rule="xor_all_bits", mask_decimal=str(mask)))
        else:
            need(not ins["attrs"], "unexpected attributes")
            v = add(typ, op+"("+",".join(values)+")")
        names[result["name"]] = v
    output = names[block["term"]["values"][0]]
    if fn["returns"] != ["u64"]:
        output = wrap(output, "u64")
    lines += ["  ret("+output+")", "end"]
    raw = (prefix+"\n".join(lines)+"\n").encode("ascii")
    return raw, stride, width, changes


def scalar(z, fn, initial, start):
    """Independent typed interpretation of the actual re-parsed f1, including all loads."""
    block, = fn["blocks"]
    need(fn["name"] == "f1" and fn["params"] == block["params"] ==
         [{"name":"v0", "type":"readbuf"}, {"name":"v1", "type":"u64"}] and
         fn["returns"] == ["u64"] and block["term"]["op"] == "ret", "row function")
    env, faults, loaded = {"v1":start}, [], 0
    for instruction in block["ops"]:
        op, arguments = instruction["op"], instruction["args"]
        result, = instruction["out"]
        typ = result["type"]
        w = WIDTH.get(typ)
        if op == "buffer.load.u64.le":
            need(arguments[0] == "v0" and loaded < len(initial), "ordered read-only lanes")
            actual = env[arguments[1]]
            faults += [actual != start + 8*loaded, z.ULT(actual, start),
                       z.UGT(actual, start+8*(len(initial)-1))]
            value = initial[loaded]
            loaded += 1
        elif op == "const":
            value = z.BitVecVal(instruction["attrs"]["value"], w)
        else:
            args = [env[key] for key in arguments]
            if op == "int.cast":
                need(instruction["attrs"] == {"mode":"wrap"}, "adapted cast")
                a, = args
                value = z.Extract(w-1, 0, a) if a.size() >= w else z.ZeroExt(w-a.size(), a)
            elif op == "select":
                value = z.If(*args)
            else:
                a, b = args
                if op.startswith("compare."):
                    value = {"compare.eq":a == b, "compare.ne":a != b, "compare.lt":z.ULT(a,b),
                             "compare.le":z.ULE(a,b), "compare.gt":z.UGT(a,b), "compare.ge":z.UGE(a,b)}[op]
                elif op == "int.div.checked":
                    faults.append(b == 0)
                    value = z.UDiv(a,b)
                elif op in ("int.shl.checked", "int.shr.checked"):
                    faults.append(z.UGE(b, a.size()))
                    value = a << b if op == "int.shl.checked" else z.LShR(a,b)
                else:
                    value = {"int.add.wrap":a+b, "int.sub.wrap":a-b, "int.mul.wrap":a*b,
                             "bit.and":a & b, "bit.or":a | b, "bit.xor":a ^ b}[op]
        need(z.is_bool(value) if typ == "bool" else z.is_bv(value) and value.size() == w, "target width")
        env[result["name"]] = value
    need(loaded == len(initial), "all scalar inputs loaded")
    key, = block["term"]["values"]
    return env[key], faults


def check(z, solver, expected):
    query = solver.to_smt2().encode("ascii")
    solver.set(timeout=15000)
    outcome = str(solver.check())
    need(outcome == expected, ("solver", outcome, expected))
    return dict(result=outcome, query_sha256=digest(query))


def prove(z, arm, original, unit, stride, width, good=None):
    fn, = original.as_dict()["functions"]
    first, second = unit.doc["functions"]
    need(first["name"] == "f0" and len(fn["params"])*8 == stride, "paired functions")
    start = z.BitVec("start", 64)
    args = [z.BitVec("lane"+str(i), width) for i in range(len(fn["params"]))]
    values = [z.ZeroExt(64-width, a) if width != 64 else a for a in args]
    reference, faults = arm["expected"](z, fn, values)
    observed, guards = scalar(z, second, values, start)
    judge = z.Solver()
    judge.add(z.ULE(start, stride*1023), z.Or(observed != reference, *faults, *guards))
    row = dict(**check(z, judge, "unsat"), source_traps=len(faults), target_checks=len(guards))
    if good is not None:
        baseline, = good.as_dict()["functions"]
        correct, faults = arm["expected"](z, baseline, values)
        witness = z.Solver()
        witness.add(start == 0, args[0] == 32640, correct != observed, z.Not(z.Or(*faults, *guards)))
        control = check(z, witness, "sat")
        model = witness.model()
        pair = [model.eval(v).as_long() for v in (correct, observed)]
        need(pair == [1,0], "rounding witness")
        row["control"] = dict(**control, input=32640, baseline=pair[0], changed=pair[1])
    return row


def bounds(z, stride):
    """Arithmetic consequences of the f0 preflight and induction hypotheses."""
    n, cap, cursor, i = z.Ints("n cap cursor i")
    count = n / stride
    gate = z.And(n >= 0, n <= 1<<20, cap >= 0, cap <= 1<<20, n == count*stride,
                 count >= 1, count <= 1024, 8*count <= cap)
    scan = z.And(cursor >= 0, cursor < n, cursor % 8 == 0)
    emit = z.And(i >= 0, i < count)
    solver = z.Solver()
    solver.add(gate, z.Or(8*count >= 1<<32, n > 49152, 8*count > 8192,
                           z.And(scan, cursor + 8 > n),
                           z.And(emit, z.Or((i+1)*stride > n, (i+1)*8 > cap))))
    return dict(stride=stride, **check(z, solver, "unsat"))


def compile_and_run(folder, q, compiler, cold, normalizer, indenter, cross, role,
                    program, row, lock, baselines, path_writer):
    source, stride, width, wire, expected = program
    compact = q.returned(normalizer, source)
    need(digest(compact) == lock["compact_sha256"], "normalized v1")
    raw = q.returned(indenter, compact)
    need(digest(raw) == lock["canonical_sha256"] and raw == baselines[role][4], "canonical v1")
    binary = q.returned(cross, compact)
    need(len(binary) == lock["x64_bytes"] and digest(binary) == lock["x64_sha256"] and
         binary[:7] == b"\x7fELF\x02\x01\x01" and unpack_from("<HH", binary, 16) == (2, 62),
         "native image from cross compiler")
    x = path_writer(folder, role+"-x64", binary)
    guest = cold["build"](q, compiler, "fresh", role, raw)
    invalid = [b"", wire[:-1], wire+b"!", wire[:stride]*1025]
    if width < 64:
        # The invalid lane occurs after an entire valid prefix.
        invalid.append(wire+pack("<Q", 1 << width)+wire[8:stride])
    need(len(invalid) == lock["refusals"], "control inventory")
    full = wire[:stride]*1024
    full_result = expected[:8]*1024
    tests = [wire, *invalid, full, wire]
    results = [expected, *([None]*len(invalid)), full_result, expected]
    host = []
    for index, (request, want) in enumerate(zip(tests, results, strict=True)):
        need(len(request) <= 65536 and x.read_bytes() == binary, "native admission")
        child = subprocess.run([str(x)], cwd=folder, env={"LANG":"C","LC_ALL":"C"}, input=request,
                               capture_output=True, timeout=20)
        status = 2 if want is None else 0
        need(child.returncode == status and not child.stderr and child.stdout == (want or b"") and
             x.read_bytes() == binary, (role, index, "native", child.returncode, len(child.stdout)))
        host.append(child.stdout)
    # The existing HIA observer exposes the entire output and 8-byte work
    # interval even for refusals. Check the unused suffix and both fills.
    cap, tail = 8192, b"\x5a"*8
    arm = q.batch(guest, tests, cap=cap, area=8, fill=0x5a, full=True)
    for index, ((status, data), want) in enumerate(zip(arm, results, strict=True)):
        prefix = want or b""
        need(status == (REFUSED if want is None else len(want)) and
             data == prefix+b"\xa5"*(cap-len(prefix))+tail, (role, index, "A64", status))
    small = len(expected)-1
    need(q.batch(guest, [wire], cap=small, area=8, fill=0x5a, full=True) ==
         [(REFUSED, b"\xa5"*small+tail)], "A64 short capacity")
    row.update(native_calls=len(tests), emulated_calls=len(tests)+1, short_output_control=True,
               refusal_output_unchanged_a64=True, refusal_empty_stdout_x64=True,
               maximum_rows=1024, same_process_recovery_a64=True, fresh_process_recovery_x64=True)
    return host[0], arm[0][1][:len(expected)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prove-only", action="store_true")
    mode.add_argument("--text-only", type=Path, help="existing cold_word.sh output directory")
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not any(key.startswith("HEPTA_") for key in os.environ), "clean Python -IB")
    if not args.prove_only:
        need(sys.platform == "linux" and os.uname().machine == "x86_64", "Linux x86-64 host")
    import z3 as z
    need(z.get_version_string() == "4.15.4", "pinned Z3 version")
    root = args.hepta.resolve(strict=True)
    path = HERE/"run_products.py"
    need(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == BASE, "observer")
    earlier = runpy.run_path(str(path))
    module, pin = earlier["module"], earlier["pinned"]
    template = pin(HERE/"word_rows.hepta", TEMPLATE)
    locks = json.loads(pin(HERE/"rows_expected.json", PINS))
    cold = module("bootstrap_cold.py", earlier["COLD"])
    base = module("bootstrap_word.py", cold["BASE"])
    pins = json.loads(pin(HERE/"bootstrap_cold_pins.json", cold["PINS"]))
    sys.path.insert(0, str(root))
    ref = module("bootstrap_reference.py", base["REFERENCE"])
    sources, _, workload = cold["inputs"](root, base, pins)
    front, native, arm, _, originals, _ = workload
    items, windows = earlier["fixtures"](root, front, native)
    word = windows["word"]
    from hepta.hia_agent_assembly import assemble_program, render_assembly

    report, units, requests = [], {}, {}
    trace = bytearray()
    rules = dict(unsigned_division=0, bounded_checked_cast=0, xor_all_bits=0)
    good = None
    for i, ((name, core, widths, values), lock) in enumerate(zip(earlier["cases"](items), locks,
                                                                strict=True)):
        original = items[i][1].encode("ascii")
        if i == 0:
            good = core
        need(i == lock["index"] and name == lock["name"] and len(values) == lock["cases"] and
             digest(original) == lock["source_sha256"] and
             (original == originals[name] if i < 42 else name == "wrong_rounding"), "row source")
        source, stride, width, changes = adapt(core, word, template)
        need(digest(source) == lock["batch_source_sha256"] and (i or source == template) and
             stride == 8*len(widths) and set(widths) == {width}, (name, "adapted source", digest(source)))
        checked = assemble_program(source)
        raw = render_assembly(checked).encode("ascii")
        need(digest(raw) == lock["canonical_sha256"], (name, "canonical", digest(raw)))
        unit = ref["admit"](raw)
        need(unit.core == checked.sha256 and digest(unit.packet) == lock["packet_sha256"],
             "verified v2 and numbered v1 Core")
        role = "row"+str(i)
        units[role] = unit
        proof = prove(z, arm, core, unit, stride, width, good if i == 42 else None)
        for change in changes:
            rules[change["rule"]] += 1
        wire = b"".join(pack("<Q", value) for vals, _ in values for value in vals)
        expected = b"".join(pack("<Q", value) for _, value in values)
        need(len(wire) == stride*len(values) and digest(wire) == lock["request_sha256"] and
             digest(expected) == lock["returned_sha256"], "fixed request and return")
        trace.extend(expected)
        requests[role] = source, stride, width, wire, expected
        report.append(dict(name=name, index=i, original_core_sha256=core.sha256,
                           adapted_core_sha256=checked.sha256, stride=stride, lane_bits=width,
                           changes=changes, proof=proof, cases=len(values)))
    need(len(report) == 43 and rules == dict(unsigned_division=5, bounded_checked_cast=3,
                                            xor_all_bits=1), ("adapter inventory", rules))
    need(len(trace) == 1932*8 and digest(trace[:-8]) == EXPECTED and digest(trace) == WITH_CONTROL,
         "independent arithmetic")
    result = dict(schema="hepta.experiment.dual-hia-rows.v1", source_template_sha256=TEMPLATE,
                  pins_sha256=PINS, programs=42, fixture_rows=1931, control_programs=1,
                  control_rows=1, adaptation_rules=rules, z3=z.get_version_string(),
                  scalar_proofs=43, arithmetic_bounds=[bounds(z, k) for k in (8,24,48)],
                  distinguishing_controls=1, reference_sha256=EXPECTED,
                  with_control_sha256=WITH_CONTROL, host_source_adaptation=True,
                  whole_program_proof=False, machine_refinement_proof=False, rows=report,
                  device_accessed=False, production_selection=False, executed=False)
    if args.prove_only:
        return result

    files = earlier["products"](args.text_only.resolve(strict=True))
    qemu = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
    need(qemu, "existing QEMU required")
    _, layout, encoding = cold["comparison_modules"](root, base, ref, pins["files"])
    refs = {role:cold["cold_reference"](ref["admit"](sources[role]), layout, encoding,
                                        pins["roles"][role])
            for role in ("cold", "normalizer", "indenter", "cross_compiler")}
    for role, lock in zip(units, locks, strict=True):
        details = {k:lock[k] for k in ("text", "text_sha256", "executable", "executable_sha256")}
        details["source_sha256"] = lock["canonical_sha256"]
        values = cold["cold_reference"](units[role], layout, encoding, details)
        need(digest(values[3]) == lock["object_sha256"], "object pin")
        refs[role] = (*values, units[role].raw)
    host, emulated = bytearray(), bytearray()
    with TemporaryDirectory(prefix="hia-rows-") as tmp:
        folder = Path(tmp).resolve()
        q = cold["Qemu"](folder, Path(qemu).absolute(), refs)
        c3 = q.add("retained", "cold", files["images/c3"])
        normalizer = q.add("retained", "normalizer", files["images/normalizer"])
        indenter = q.add("retained", "indenter", files["images/indenter"])
        cross = cold["build"](q, c3, "fresh", "cross_compiler", sources["cross_compiler"])
        for role, row, lock in zip(requests, report, locks, strict=True):
            x, a = compile_and_run(folder, q, c3, cold, normalizer, indenter, cross, role,
                                   requests[role], row, lock, refs, earlier["executable"])
            host.extend(x)
            emulated.extend(a)
        audit = q.finish()
    need(host == emulated == trace and sum(lock["refusals"] for lock in locks) == 201,
         "three observations")
    result.update(executed=True, native_x64_sha256=digest(host), emulated_linux_a64_sha256=digest(emulated),
                  original_manifest_sha256=earlier["MANIFEST"], native_x64_elfs=43, emulated_a64_elfs=43,
                  native_x64_processes=sum(r["native_calls"] for r in report),
                  guest_arithmetic_calls=sum(r["emulated_calls"] for r in report),
                  malformed_per_target=201, short_capacity_a64=43,
                  external_linker=False, external_c_compiler=False, host_comparison_encoders=True,
                  host_machine_bytes_used_for_execution=False, guest_observation=audit)
    return result


if __name__ == "__main__":
    print(json.dumps(main(), separators=(",", ":"), sort_keys=True))
