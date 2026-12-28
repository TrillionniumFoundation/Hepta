# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Replay the actual direct-compiler corpus under the entry proof and a trapped-syscall emulator."""
import argparse
import json
from pathlib import Path
from struct import pack, unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entryproof as proof
from entryproof import BASE, ENTRY, BODY, digest, need
import rebuild
import unicorn as u
import unicorn.arm64_const as a

ROSTER = "f16d4829b756b2e3bd4df84ae3fe671daf03670d283e46ce2dc753fdea820ea9"
RESULTS = (256, 255, 1, 0, -1, -4, -4095, 257)
EXTRA = (-4096, -(1 << 63), (1 << 63)-1)


def emulate(image, outputs, bound, write_result):
    """No host syscall. Trap both SVCs and observe every call, return and output store."""
    need(u.__version__ == "2.1.4" and len(outputs) == 256, "emulation inputs")
    cpu = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
    cpu.mem_map(BASE, 65536, u.UC_PROT_READ | u.UC_PROT_EXEC)
    cpu.mem_write(BASE, image)
    top = 0x900000
    start = top-256
    cpu.mem_map(top-4096, 4096, u.UC_PROT_READ | u.UC_PROT_WRITE)
    cpu.reg_write(a.UC_ARM64_REG_SP, top)
    events, calls, returns, stores = [], [], bytearray(), bytearray()

    def invocation(machine, address, size, _):
        i = len(stores)
        need(i < 256 and size == 4 and not events and machine.reg_read(a.UC_ARM64_REG_SP) == start
             and machine.reg_read(a.UC_ARM64_REG_X19) == i and machine.reg_read(a.UC_ARM64_REG_X20) == start+i
             and machine.reg_read(a.UC_ARM64_REG_X30) == BASE+196, "call ABI")
        value = machine.reg_read(a.UC_ARM64_REG_X0)
        if address == BASE+BODY:
            need(value == i == len(calls) == len(returns), "call sequence")
            calls.append(value)
        else:
            need(address == BASE+196 and len(calls) == i+1 and len(returns) == i and value == outputs[i],
                 "body return")
            returns.append(value)

    def store(machine, access, address, size, value, _):
        i = len(stores)
        need(not events and access == u.UC_MEM_WRITE and size == 1 and address == start+i
             and i < 256 and len(returns) == i+1 and value == outputs[i]
             and machine.reg_read(a.UC_ARM64_REG_PC) == BASE+196, "output store")
        stores.append(value)

    def below_limit(*_):
        raise ValueError("access below proved stack bound")

    def service(machine, interrupt, _):
        pc = machine.reg_read(a.UC_ARM64_REG_PC) - BASE
        number = machine.reg_read(a.UC_ARM64_REG_X8)
        arg = machine.reg_read(a.UC_ARM64_REG_X0)
        need(interrupt == 2 and machine.reg_read(a.UC_ARM64_REG_SP) == start, "SVC stack")
        if not events:
            need(pc == 232 and number == 64 and arg == 1 and machine.reg_read(a.UC_ARM64_REG_X1) == start
                 and machine.reg_read(a.UC_ARM64_REG_X2) == machine.reg_read(a.UC_ARM64_REG_X19) == 256
                 and machine.reg_read(a.UC_ARM64_REG_X20) == top, "write ABI")
            need(bytes(machine.mem_read(start, 256)) == outputs == bytes(returns) == bytes(stores)
                 and calls == list(range(256)), "write payload")
            machine.reg_write(a.UC_ARM64_REG_X0, write_result & ((1<<64)-1))
        else:
            need(events == [64] and pc == 248 and number == 93 and arg == int(write_result != 256), "exit ABI")
            machine.emu_stop()
        events.append(number)

    cpu.hook_add(u.UC_HOOK_INTR, service)
    for loc in (BASE+BODY, BASE+196):
        cpu.hook_add(u.UC_HOOK_CODE, invocation, begin=loc, end=loc)
    cpu.hook_add(u.UC_HOOK_MEM_WRITE, store, begin=start, end=top-1)
    cpu.hook_add(u.UC_HOOK_MEM_READ | u.UC_HOOK_MEM_WRITE, below_limit, begin=top-4096, end=top-bound-1)
    cpu.emu_start(BASE+ENTRY, BASE+len(image), count=3000000)
    need(events == [64,93], "unfinished emulation")


def controls(program, image):
    """Mutate actual words before any original-prefix or body validator check."""
    rejected = {}

    def refuse(name, altered, reason):
        try:
            proof.check_caller(altered)
        except ValueError as exc:
            need(str(exc).startswith(reason), f"unexpected rejection of {name}: {exc}")
            rejected[name] = str(exc)
            return
        raise ValueError("accepted " + name)

    for label, offset, why in (("arch", 18, "ELF identity"), ("entry", 24, "entry location"),
                               ("tables", 32, "ELF tables"), ("executable_writable", 68, "RX load"),
                               ("file_extent", 96, "segment size"), ("memory_extent", 104, "segment size"),
                               ("executable_stack", 124, "GNU stack")):
        sample = bytearray(image)
        sample[offset] ^= 2 if offset == 68 else 1
        refuse(label, bytes(sample), why)
    names = ("allocation", "initial_input", "initial_cursor", "argument_register", "call_offset",
             "store_increment", "counter_step", "counter_bound", "loop_target", "descriptor", "write_address",
             "write_length", "write_number", "write_trap", "return_check", "exit_condition", "exit_number",
             "exit_trap", "abort_status", "abort_target")
    bits = (10, 5, 10, 16, 0, 12, 10, 10, 5, 5, 10, 5, 5, 5, 10, 12, 5, 5, 5, 0)
    for index, (label, bit) in enumerate(zip(names, bits, strict=True)):
        offset = ENTRY + index*4
        word, = unpack_from("<I", image, offset)
        altered = image[:offset] + pack("<I", word ^ (1 << bit)) + image[offset+4:]
        refuse(label, altered, "instruction form" if index == 3 else "caller counterexample")
    # The real add_97 graph starts with a MOVZ of 97. Change the actual
    # defining instruction but leave the caller and header entirely intact.
    altered = image[:BODY+12] + pack("<I", 0x52800c40) + image[BODY+16:]
    proof.check_caller(altered)
    try:
        proof.verify_program(program, altered)
    except ValueError as exc:
        need(str(exc).startswith("A64 counterexample"), "body refusal missing")
        rejected["body_only"] = str(exc)
    else:
        raise ValueError("accepted changed body")
    return rejected


def replay(directory):
    need(directory.is_absolute() and directory == directory.resolve(strict=True), "canonical directory")
    q, model, _, _ = rebuild.g.setup(rebuild.ROOT)
    cases = rebuild.examples(q)
    roster = json.loads(rebuild.g.checked_file(rebuild.HERE/"rebuild.json", ROSTER))
    need(cases.keys() == roster["cases"].keys() and len(cases) == 62, "corpus")
    names = {key+suffix for key in cases for suffix in (".elf", ".wire", ".out")}
    need({p.name for p in directory.iterdir()} == names, "inventory")
    trials = 0
    controls_result = {}
    reports = {}
    common = None
    for name, source in sorted(cases.items()):
        approved = roster["cases"][name]
        need(digest(source) == approved["source"], "source")
        program = rebuild.assemble_program(source)
        image = rebuild._read(directory/(name+".elf"), 8320).raw
        wire = rebuild._read(directory/(name+".wire"), 1728).raw
        outputs = rebuild._read(directory/(name+".out"), 256).raw
        verified = proof.verify_program(program, image)
        need(verified["core_sha256"] == approved["core"] and verified["elf_sha256"] == approved["image"]
             and verified["wire_sha256"] == digest(wire) == approved["wire"], "proof subject")
        need(wire == rebuild.encode(program) and len(image) == approved["bytes"], "artifact bytes")
        limits = model.bounds(program)
        expected, ticks = model.domain(program, limits)
        need(outputs == expected and digest(outputs) == approved["outputs"] and ticks == approved["ticks"], "oracle")
        bound = verified["total_stack_bound_bytes"]
        need(bound == 256 + 128*limits["max_call_depth"], "stack bound")
        if common is None:
            common = verified["caller"]
        need(verified["caller"] == common, "different caller")
        for result in RESULTS + (EXTRA if name == "identity" else ()):
            emulate(image, outputs, bound, result)
            trials += 1
        if name == "add_97":
            controls_result = controls(program, image)
        reports[name] = dict(elf_sha256=digest(image), body_words=verified["body_words"],
                             body_obligations=verified["body_obligations"], total_stack_bound_bytes=bound)
    need(len(controls_result) == 28 and trials == 499, "missing controls")
    return dict(schema="hia.direct.a64-entry-replay.v1", roster_sha256=ROSTER,
                verifier_sha256=digest(Path(proof.__file__).read_bytes()),
                driver_sha256=digest(Path(__file__).read_bytes()), body_verifier_sha256=proof.BODY_VALIDATOR,
                caller=common, caller_words=20, header_bytes=ENTRY, emulator=u.__version__,
                z3=proof.z.get_version_string(), images=len(reports), emulated_runs=trials,
                write_results_per_image=list(RESULTS), extra_identity_returns=list(EXTRA),
                observed_body_calls=256*trials, observed_stores=256*trials, distinct_input_pairs=256*len(reports),
                maximum_total_stack_bytes=max(row["total_stack_bound_bytes"] for row in reports.values()),
                body_obligations=sum(row["body_obligations"] for row in reports.values()),
                cases=reports, negative_controls=controls_result, caller_checked_under_model=True,
                kernel_verified=False, hardware_verified=False, native_execution=False,
                loader_verified=False, source_normalizer_proved=False, release_authority=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.images.resolve(strict=True)), sort_keys=True, indent=2))
