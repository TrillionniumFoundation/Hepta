"""An admitted M3 emits the components used by a fresh native pair replay.

Run isolated, no-site, with a clean trusted checkout and fresh private output.
Only the checked fixtures below can be selected. This does not select an Agent
producer or load a compiler object emitted through the Worker.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import struct
import sys
import time

SCRIPT = Path(__file__).resolve()
PAIR = "experiments/hia_pair_select8"
LIMIT = 1 << 20


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def imports(root):
    require(root.is_absolute() and root.resolve(strict=True) == root, "canonical checkout required")
    sys.path.insert(0, str(root))
    from experiments.hia_compiler_modules_v9_generations import run as gen, build_core_profile as core
    from experiments.hia_compiler_modules_v9_worker import build
    require(root == gen.EXPERIMENT_ROOT == core.ROOT == build.ROOT, "source checkout mismatch")
    sys.path[:0] = [str(root / PAIR), str(root / PAIR / "arm64")]
    import cold_static as static
    import check_linux256 as linux
    require(static.HERE == root / PAIR and linux.HERE == static.HERE / "arm64",
            "pair sources changed")
    return gen, core, build, static, linux


def inventory(s):
    return {
        "frontend": (s.select.FRONT, s.select.FRONT_SOURCE, s.select.FRONT_IMAGE),
        "selector": (PAIR + "/selector/pair_selector.hepta", s.select.SELECTOR_SOURCE, s.select.SELECTOR_IMAGE),
        "x86": (s.n.ENCODER, s.n.PINS[s.n.ENCODER], s.n.ENCODER_SHA),
        "leaf": (PAIR + "/elf_calculate8.hepta", s.e.SOURCE_SHA, s.e.WRITER_SHA),
        "caller": (PAIR + "/entry_calculate8.hepta", s.ENTRY_SOURCE_SHA, s.ENTRY_SHA),
        "arm": (PAIR + "/arm64/pair_select12.hepta",
                "1ece6fbf019d845a5df05b7c66996daba396a4e025def177dff57d3673ea51eb",
                "f431548978ceb7e83943066408110f9f554e4b61c1fd048dd86c8759e3e21b87"),
        "arm-writer": (PAIR + "/arm64/linux256.hepta",
                       "0cdb6c5618f2f200500cf86ad7acde9bb72bb2fd6cc255917dc836c294df2fb3",
                       "8719dbd219db5bcb35f426dec07a570bdc976428684349ea1993b6f02e7b25b0"),
        **s.APPLICATIONS,
    }


def cases(items, sources):
    return [(role + "-" + str(fill), sources[role], LIMIT, LIMIT, "positive")
            for fill in (0, 90) for role in items]


def workload(args, modules):
    gen, core, build, s, _ = modules
    policy = core.policy
    sources, holds = {}, []
    for role, (path, pin, _) in inventory(s).items():
        item = policy.capture_original(args.checkout / path)
        require(digest(item.raw) == pin, "source changed: " + role)
        sources[role] = item.raw
        holds.append(item)
    gen.ordinary_git(args.checkout)
    checkout = gen.git_identity(args.checkout, clean=True, expected_head=args.expected_head)
    selected = policy.generation.ModuleV9GenerationSelection(args.manifest, args.manifest_sha256)
    require(selected.checkout == checkout, "different original generation root")
    product, _, more = policy.selected_m3_products(selected, physical=True)
    baseline = selected.baseline.base_path.parent
    require(digest((baseline / "cold-report.json").read_bytes()) == args.cold_sha256,
            "M0 came from a different cold report")
    reference = policy.capture_original(baseline / "cold-compiler.image.bin")
    require(digest(reference.raw) == s.n.COMPILER_SHA, "unexpected B3 reference")
    return selected, product, reference.raw, sources, [*holds, *more, reference]


def preserve(selected, holds):
    selected.check()
    for item in holds:
        item.recheck()


def compile_child(args, modules):
    gen, core, build, s, _ = modules
    policy = core.policy
    folder = args.output
    require(folder == Path.cwd() and folder.name == "native", "wrong child directory")
    require(digest(SCRIPT.read_bytes()) == args.script_sha256, "replaced driver")
    _, _, transport = build.imports(args.checkout, folder)
    selected, products, reference, sources, holds = workload(args, modules)
    objects = tuple(products[f"module-{i:03d}.o"] for i in range(4))
    image, _, entry = transport.unpack_linked(products["compiled.linked"], objects,
                                              transport.public_entry_symbol("f0"))
    policy.module.check_entry(entry)
    require(image == products["compiled.elf"], "installed M3 mapping differs")
    _, _, Compiler, Image = build.dependencies(folder)
    candidate = Compiler(folder, Image(image, digest(image)), image, entry_offset=entry["callable_offset"])
    classic = Compiler(folder, Image(reference, digest(reference)), reference)
    rows = []
    items = inventory(s)
    for label, source, capacity, space, expected in cases(items, sources):
        role, fill = label.rsplit("-", 1)
        pair = []
        for who, engine in (("candidate", candidate), ("reference", classic)):
            started = time.monotonic_ns()
            row, full, work = engine.invoke(label + "-" + who, source, b"\xa5" * capacity,
                                            bytes([int(fill)]) * space)
            finished = time.monotonic_ns()
            core.installation.observe_native_interval(row, started, finished)
            rows.append(row)
            pair.append((row, full, work))
        (left, output, scratch), (right, other, check) = pair
        gen.compare_pair(left, right, output, other, scratch, check, expected)
        product = output[:left["core_u32"]]
        require(digest(product) == items[role][2], "unexpected image: " + label)
        gen.save(folder / (label + ".image"), product)
    preserve(selected, holds)
    result = {"entry": entry, "compiler_sha256": digest(image), "rows": rows,
              "manifest_sha256": selected.sha256, "script_sha256": args.script_sha256}
    if args.interrupt:
        gen.save(folder / "interrupted.json", gen.wire(result))
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("interruption failed")
    gen.save(folder / "native.json", gen.wire(result))


def compile_owned(args, modules, interrupted, folder, sources, owner_selection):
    from tools.hia_selfhost_process_owner import run_owned
    gen, core, build, s, _ = modules
    policy = core.policy
    folder.mkdir(mode=0o700, parents=True)
    pin = digest(SCRIPT.read_bytes())
    argv = ["-I", "-S", "-B", str(SCRIPT), "--child", "--output", str(folder),
            "--checkout", str(args.checkout), "--expected-head", args.expected_head,
            "--manifest", str(args.manifest), "--manifest-sha256", args.manifest_sha256,
            "--cold", str(args.cold), "--cold-sha256", args.cold_sha256, "--script-sha256", pin]
    if interrupted:
        argv.append("--interrupt")
    owner = run_owned([sys.executable, *argv], cwd=folder, env=gen.CLEAN_ENV,
                      stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                      receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    cap = gen.Captures(owner_selection)
    process = policy.generation.validate_native_owner(
        owner, cap.take(folder / "owner.json"), cap.take(folder / "owner.json.request.json"),
        interrupted=interrupted)
    policy.generation.expect_process(process, argv, folder)
    name = "interrupted.json" if interrupted else "native.json"
    require(not (folder / ("native.json" if interrupted else "interrupted.json")).exists(),
            "wrong completion path")
    raw = cap.take(folder / name)
    native = policy.decode(raw)
    policy.module.check_entry(native["entry"])
    require(native["compiler_sha256"] == policy.module.IMAGE_SHA
            and native["manifest_sha256"] == args.manifest_sha256
            and native["script_sha256"] == pin == digest(SCRIPT.read_bytes()), "candidate changed")
    rows = native["rows"]
    items = inventory(s)
    plan = cases(items, sources)
    products = {label: cap.take(folder / (label + ".image"), maximum=LIMIT) for label, *_ in plan}
    pairs = policy.generation.paired_records(rows, plan, candidate_sha=policy.module.IMAGE_SHA,
                                              slot=True, process_request=process, products=products)
    build.reconcile_calls(folder, rows, owner_selection)
    images, allocations = {}, set()
    for i, (label, *_) in enumerate(plan):
        role, fill = label.rsplit("-", 1)
        candidate = products[label]
        require(digest(candidate) == items[role][2], "caller received wrong image")
        for j in (2 * i, 2 * i + 1):
            for key in ("output", "workspace"):
                identity = rows[j][key + "_identity"]
                allocations.add((identity["dev"], identity["ino"]))
                raw_buffer = cap.take(folder / rows[j][key + "_storage"], maximum=LIMIT + 32)
                require(digest(raw_buffer[16:-16]) == rows[j][key + "_sha256"], "storage changed")
                if key == "output":
                    require(raw_buffer[16:-16] == candidate + b"\xa5" * (LIMIT - len(candidate)),
                            "output or sentinel changed")
                    if j == 2 * i and fill == "0" and not interrupted:
                        # Read the M3 candidate's reconciled backing, never the B3 control.
                        images[role] = raw_buffer[16:16 + len(candidate)]
    require(len(allocations) == len(rows) * 2, "aliased guarded storage")
    cap.recheck()
    require(len(rows) == 4 * len(items) and len(pairs) == 2 * len(items)
            and len(images) == (0 if interrupted else len(items)), "incomplete execution")
    return images, cap, {"interrupted": interrupted, "admitted_products": len(images),
                         "native_sha256": digest(raw), "owner_sha256": owner["receipt_sha256"],
                         "native_calls": len(rows), "guarded_buffers": len(allocations),
                         "observed_echild": True, "pairs_sha256": digest(gen.wire(pairs))}


def run(args, modules):
    gen, core, build, s, linux = modules
    from tempfile import TemporaryDirectory
    gen.require(args.output.is_absolute() and args.output.resolve() == args.output
                and args.checkout not in args.output.parents and not args.output.exists(),
                "fresh canonical output outside original checkout required")
    s.n._standalone()
    manifest, cold_caps, b3, observer, files = s.n._capture(args.cold, args.cold_sha256)
    own_script = core.policy.capture_original(SCRIPT)
    args.output.mkdir(mode=0o700)
    owner_selection, host, transport = build.imports(args.checkout, args.output)
    selected, _, reference, sources, holds = workload(args, modules)
    require(reference == b3, "reference differs from the actual cold image")
    originals = gen.Captures(owner_selection)

    def reconcile():
        counts = core.original_m3(selected, originals, owner_selection, host, transport)
        require(counts == (175, 16), "incomplete original M3 backing inventory")
        originals.recheck()
        preserve(selected, holds)
        own_script.recheck()
        require(s.n.current_sources() == manifest
                and all(s.n._read(x.path, len(x.raw)) == x for x in cold_caps), "changed cold input")

    reconcile()
    failed, first, control = compile_owned(args, modules, True, args.output / "control/native",
                                          sources, owner_selection)
    require(not failed, "interrupted product made available")
    reconcile()
    images, second, result = compile_owned(args, modules, False, args.output / "recovery/native",
                                           sources, owner_selection)
    first.recheck()
    reconcile()
    with TemporaryDirectory(prefix="hia-m3-pair-") as temporary:
        actual = consume(Path(temporary), s, linux, observer, images, files)
    first.recheck()
    second.recheck()
    reconcile()
    s.n._standalone()
    report = {"schema": "hia.experiment.m3.native-pairs.v1", "status": "PASS",
              "commit": args.expected_head, "tree": selected.checkout["tree"],
              "cold_sha256": args.cold_sha256, "support_manifest_sha256": s.n._json_sha(manifest),
              "m0_manifest_sha256": selected.baseline.sha256,
              "m3_manifest_sha256": selected.sha256,
              "generation_result_sha256": selected.generation["result_sha256"],
              "m3_admission_sha256": selected.generation["m3_admission_sha256"],
              "m3_image_sha256": core.policy.module.IMAGE_SHA, "b3_image_sha256": digest(b3),
              "m3_generation_calls": 175, "m3_installation_calls": 16,
              "driver_sha256": digest(own_script.raw), "workspace_fills": [0, 90],
              "interruption": control, "recovery": result,
              "components": {role: {"source": path, "source_sha256": pin, "image_sha256": value,
                                    "image_bytes": len(images[role])}
                             for role, (path, pin, value) in inventory(s).items()},
              "execution": actual, "worker_object_executions": 0,
              "deployment_authority": False, "cold_qualification_inherited": False}
    gen.save(args.output / "report.json", gen.wire(report))
    print(json.dumps(report, sort_keys=True, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("checkout", "cold", "manifest", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    for flag in ("expected-head", "cold-sha256", "manifest-sha256"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--interrupt", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--script-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(sys.flags.isolated and (sys.flags.no_site or not args.child) and sys.dont_write_bytecode
            and not sys.flags.optimize and not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ),
            "use isolated no-site unoptimized Python without ambient selectors")
    if args.child:
        for key, count in [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
                           (resource.RLIMIT_AS, 256 << 20), (resource.RLIMIT_STACK, 8 << 20)]:
            resource.setrlimit(key, (count, count))
        compile_child(args, imports(args.checkout))
    else:
        run(args, imports(args.checkout))


def arm_run(image, request, leaves, linux):
    """Trace the linked AArch64 entry, call, return and Linux exit request."""
    import unicorn
    from unicorn import arm64_const as reg
    require(unicorn.__version__ == "2.1.4" and image == linux.fixture(request, leaves),
            "unreviewed AArch64 input or emulator")
    base = linux.BASE
    start, = struct.unpack_from("<Q", image, 24)
    callee = base + (176 if request[-1] else 240)
    engine = unicorn.Uc(unicorn.UC_ARCH_ARM64, unicorn.UC_MODE_ARM)
    engine.mem_map(base, 4096, unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE)
    engine.mem_write(base, image)
    engine.mem_protect(base, 4096, unicorn.UC_PROT_READ | unicorn.UC_PROT_EXEC)
    trace = []
    engine.hook_add(unicorn.UC_HOOK_CODE, lambda _, pc, n, __: trace.append((pc, n)))
    engine.hook_add(unicorn.UC_HOOK_MEM_READ | unicorn.UC_HOOK_MEM_WRITE,
                    lambda *_: trace.append("unexpected data access"))
    # End before SVC. The bound Linux instruction bytes model an exit request.
    engine.emu_start(start, start + 44, count=14)
    path = [*(start + 4*i for i in range(5)), callee, callee + 4, callee + 8,
            *(start + 4*i for i in range(5, 11))]
    require(trace == [(pc, 4) for pc in path] and engine.reg_read(reg.UC_ARM64_REG_PC) == start + 44
            and engine.reg_read(reg.UC_ARM64_REG_X8) == 93
            and engine.reg_read(reg.UC_ARM64_REG_X30) == start + 20, "unexpected AArch64 trace")
    return engine.reg_read(reg.UC_ARM64_REG_X0)


def package(work, static, observer, images):
    """Pack the M3-built HIA linker with the M3-built HIA packer."""
    n = static.n
    for role, (_, _, sha) in static.APPLICATIONS.items():
        require(digest(images[role]) == sha, "packing input differs")
    linker = images["elf-linker"]
    packet = b"HIAFLT01" + struct.pack("<Q", len(linker)) + linker
    frame = n.frame(images["native-filter"], packet, LIMIT, LIMIT, 0)
    child = n.execute(observer, frame, cwd=work, _sealed_stdin=True)
    raw, at = child.stdout, 24 + len(packet)
    require(child.returncode == 0 and not child.stderr and raw[:8] == b"HIAOBR02"
            and raw[24:at] == packet and len(raw) == at + LIMIT * 2, "packing failed")
    size, = struct.unpack_from("<Q", raw, 8)
    executable = raw[at:at + size]
    n._pin(executable, static.LINKER_SHA, 149965, "M3 HIA linker")
    require(raw[at + size:at + LIMIT] == b"\xa5" * (LIMIT - size), "unexpected packer write")
    n.inspect_executable(executable)
    return executable


def reviewed_inputs(s, linux):
    front = (s.HERE / "native-front.json").read_bytes()
    leaves = linux.load_leaves(front)
    historical = (s.HERE / "cold-static.json").read_bytes()
    arm = (linux.HERE / "linux256.json").read_bytes()
    require(digest(historical) == "84e5486b1a6e7fc9061058fc0f16d1cadd7f0707f7f30d30395245a91abf3c3a"
            and digest(arm) == "ef6e1e1e56826d3579513cc9966ab16a58aef9007dbb6590c4be34a3875eda39",
            "changed historical fixture")
    return (json.loads(front)["rows"], leaves, json.loads(historical)["valid"], json.loads(arm)["cases"])


def arm_packets(s, work, image, leaves):
    """Verify finite malformed packets before using any ARM output."""
    sample = bytes(2) + leaves[0, 0] + bytes(4)
    cases = {sample[:i] for i in range(len(sample))}
    cases.add(sample + b"\0")
    for at, value in ((0, 6), (1, 2), (14, 2), (15, 2), (16, 2), (17, 2)):
        cases.add(sample[:at] + bytes([value]) + sample[at + 1:])
    for descriptor, leaf in leaves.items():
        packet = bytes(descriptor) + leaf + bytes(4)
        for other in leaves.values():
            if other != leaf:
                cases.add(packet[:2] + other + packet[14:])
        for at in range(2, 14):
            cases.add(packet[:at] + bytes([packet[at] ^ 1]) + packet[at + 1:])
    require(len(cases) == 301, "invalid packet inventory changed")
    for request in sorted(cases):
        child = s.n.execute(image, request, cwd=work)
        require(child.returncode == 2 and child.stdout == child.stderr == b"", "ARM packet refusal")
    return len(cases)


def checked_emit(s, image, work, packet, expected):
    child = s.n.execute(image, packet, cwd=work)
    require(child.returncode == 0 and not child.stderr and child.stdout == expected, "encoder mismatch")
    return child.stdout


def consume(work, s, linux, observer, images, files):
    import native_front as front
    import unicorn
    n = s.n
    expected, leaves, historical, a64 = reviewed_inputs(s, linux)
    items = inventory(s)
    require(set(images) == set(items) and all(digest(images[k]) == pin for k, (_, _, pin) in items.items()),
            "wrong M3 program set")
    n._pin(observer, n.OBSERVER_SHA, 1107, "observer")
    for role in ("selector", "x86", "leaf", "caller", "arm", "arm-writer"):
        n.inspect_executable(images[role])
    linker = package(work, s, observer, images)
    malformed_arm = arm_packets(s, work, images["arm-writer"], leaves)
    negative = front.controls(work, images["frontend"], observer, files[n.BASE], images["selector"])
    table = n.literals(files[n.MODEL])
    for flags in s.INVALID:
        s._entry(work, images["caller"], flags)
    callers = {flags: s._entry(work, images["caller"], flags) for flags in s.FLAGS}
    rows, x86, arm = {}, [], []
    for r, d in sorted(table):
        request = bytes((r, d))
        key = request.hex()
        old = historical[key]
        proof = expected[key]
        forms = front.spellings(files[n.BASE], request)
        require(set(forms) == set(proof), "missing assembly spelling")
        for variant, text in forms.items():
            wire = s.select.frontend_json(work, observer, images["frontend"], text)
            core, symbol, descriptor = s.select.select_checked(work, images["selector"], wire, text)
            require(descriptor == request and symbol == "calculate", "wrong descriptor")
            leaf = n._encode(work, images["x86"], descriptor, table)
            arm_leaf = checked_emit(s, images["arm"], work, descriptor, leaves[r, d])
            obj = s.e._emit(work, images["leaf"], leaf, table)
            require(proof[variant] == {"assembly_sha256": digest(text), "wire_sha256": digest(wire),
                    "core_sha256": core.sha256, "x64": leaf.hex(), "arm64": arm_leaf.hex()}
                    and digest(obj) == old["object_sha256"], "native frontend, encoder or object differs")
            if variant == "v2":
                rows[key] = {"assembly_sha256": digest(text), "native_wire_sha256": digest(wire),
                             "core_sha256": core.sha256, "text": leaf.hex()}
                selected = core, descriptor, leaf, arm_leaf, obj
        core, descriptor, leaf, arm_leaf, obj = selected
        if key == "0000":
            bad_links = s._controls(callers[s.FLAGS[0]], obj)
            for invalid in bad_links.values():
                s._link(work, linker, invalid, refuse=True)
        for left, right in s.ORDERS:
            answer = s._answer(core, r, d, left, right)
            require(answer == linux.expected(r, d, left, right), "independent oracle mismatch")
            for wrong in (0, 1):
                flags = bytes([left, right, answer ^ wrong])
                caller = callers[flags]
                for reverse in (False, True):
                    index = len(x86) % 16
                    pair = (obj, caller) if reverse else (caller, obj)
                    raw = s._link(work, linker, s._frame(pair))
                    require(digest(raw) == old["executables"][index], "x86-64 executable changed")
                    _, identity, code = s._execute(work, raw, flags, leaf, reverse, 65 - wrong)
                    packet = descriptor + arm_leaf + flags + bytes([reverse])
                    image = checked_emit(s, images["arm-writer"], work, packet, linux.fixture(packet, leaves))
                    require(a64[key][index] == [packet.hex(), digest(image), code], "ARM inventory changed")
                    value = arm_run(image, packet, leaves, linux)
                    require(value == code, "AArch64 exit request differs from x86-64 exit")
                    x86.append([key, index, identity, code])
                    arm.append([packet.hex(), digest(image), value])
    s.check_frontend_inventory(rows)
    for sequence, at in ((x86, 2), (arm, 1)):
        require(len(sequence) == len({r[at] for r in sequence}) == 192
                and Counter(r[-1] for r in sequence) == {64: 96, 65: 96}, "incomplete outcomes")
    return {"v2": rows, "assembly_count": 36, "frontend_refusals": negative,
            "caller_refusals": len(s.INVALID), "linker_refusals": len(bad_links),
            "arm_writer_refusals": malformed_arm, "packed_linker_sha256": digest(linker),
            "x86_linux_execs": len(x86), "aarch64_emulated_exit_requests": len(arm),
            "matches_per_architecture": 96, "mismatches_per_architecture": 96,
            "aarch64_hardware": False, "aarch64_kernel_exec": False, "unicorn": unicorn.__version__,
            "x86_columns": ["descriptor", "index", "elf_sha256", "exit_status"],
            "arm_columns": ["packet", "elf_sha256", "exit_request"], "x86": x86, "arm": arm}


if __name__ == "__main__":
    main()
