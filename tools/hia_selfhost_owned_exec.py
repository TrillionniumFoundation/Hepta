"""Finite Core and kernel witnesses for owned buffers in syscall-only ET_EXEC.

Fixture construction and independent Core observations happen before B0. Native
observations execute HIA-emitted ELF files, with no allocator shim or foreign
business implementation. Chains remain outside this executable profile.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import signal
import struct

from tools.hia_selfhost_bulk import Body
from tools.hia_selfhost_owned_elf_cases import multiple
from tools.hia_selfhost_cli_child import OWNED_MEMORY_LIMIT

HEADER = ("hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n"
    "fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)\n"
    "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n")
OUTPUT_CAPACITY = 64
ADDRESS_SPACE_LIMIT = OWNED_MEMORY_LIMIT
FAILED_ALLOCATION_SIZE = 128 << 20


def _write_word(body, value, offset, size):
    word = body.value("u64", "int.cast", [value], {"mode": "wrap"})
    for index in range(size):
        shifted = body.value("u64", "int.shr.checked", [word, body.const("u64", index * 8)])
        byte = body.value("u8", "int.cast", [shifted], {"mode": "wrap"})
        body.effect("buffer.store", ["v1", body.const("usize", offset + index), byte])


def _finish(body, size, suffix=""):
    result = body.const("u32", size)
    return HEADER + body.text() + f"  ret({result})\nend\n" + suffix


def allocation_source(size, *, optional, inspect_contents=True):
    body = Body()
    length = body.const("usize", size)
    if optional:
        owner, ok = multiple(body, ["buffer", "bool"], "buffer.try_new", [length])
    else:
        owner = body.value("buffer", "buffer.new", [length])
        ok = body.const("bool", True)
    extent = body.value("usize", "buffer.len", [owner])
    _write_word(body, extent, 0, 8)
    flag = body.value("u8", "select", [ok, body.const("u8", 1), body.const("u8", 0)])
    body.effect("buffer.store", ["v1", body.const("usize", 8), flag])
    if inspect_contents and size:
        first, last = body.const("usize", 0), body.const("usize", size - 1)
        view = body.value("mutbuf", "borrow.mut", [owner])
        for offset, at in ((9, first), (10, last)):
            byte = body.value("u8", "buffer.load", [view, at])
            body.effect("buffer.store", ["v1", body.const("usize", offset), byte])
        body.effect("buffer.store", [view, first, body.const("u8", 57)])
        body.effect("buffer.store", [view, last, body.const("u8", 183)])
        for offset, at in ((11, first), (12, last)):
            byte = body.value("u8", "buffer.load", [view, at])
            body.effect("buffer.store", ["v1", body.const("usize", offset), byte])
        body.effect("loan.end", [view])
    body.effect("owner.drop", [owner])
    return _finish(body, 16)


def _observed_wrapper(source, initial):
    """Preserve existing ordinary fixture bodies, including their call graph."""
    if not source.startswith("hia-asm.v1 hepta.hia.program.v8 selfhost_elf\n"):
        raise ValueError("owned fixture must use its explicit object module")
    renamed = re.sub(r"\bf([0-9]+)\b", lambda m: "f" + str(int(m[1]) + 1),
                     source.split("\n", 1)[1])
    body = Body()
    for offset, byte in enumerate(initial):
        body.effect("buffer.store", ["v1", body.const("usize", offset), body.const("u8", byte)])
    observed = body.value("u32", "call", ["v0", "v1", "v2"], {"function": "f1"})
    _write_word(body, observed, len(initial), 4)
    return _finish(body, len(initial) + 4, renamed)


def nonalias_source():
    body = Body()
    left = body.value("buffer", "buffer.new", [body.const("usize", 4095)])
    right = body.value("buffer", "buffer.new", [body.const("usize", 4097)])
    for owner, byte in ((left, 57), (right, 183)):
        view = body.value("mutbuf", "borrow.mut", [owner])
        body.effect("buffer.fill", [view, body.const("u8", byte)])
        body.effect("loan.end", [view])
    for index, (owner, last) in enumerate(((left, 4094), (right, 4096))):
        view = body.value("readbuf", "borrow.read", [owner])
        for offset in (0, last):
            byte = body.value("u8", "buffer.load", [view, body.const("usize", offset)])
            body.effect("buffer.store", ["v1", body.const("usize", index * 2 + bool(offset)), byte])
        body.effect("loan.end", [view])
        body.effect("owner.drop", [owner])
    return _finish(body, 4)


def release_loop_source():
    # 128 MiB of cumulative allocation under a real 64 MiB address-space limit.
    # Only one 1 MiB owner is live. Omitting or shortening release cannot finish.
    return HEADER + '''  v3:u32 = const() {"value":0}
  jump b1(v1,v3)
block b1(v4:mutbuf,v5:u32)
  v6:u32 = const() {"value":128}
  v7:bool = compare.lt(v5,v6)
  branch v7 b2(v4,v5) b3(v4,v5)
block b2(v8:mutbuf,v9:u32)
  v10:usize = const() {"value":1048576}
  v11:buffer = buffer.new(v10)
  v12:mutbuf = borrow.mut(v11)
  v13:usize = const() {"value":0}
  v14:usize = const() {"value":1048575}
  v15:u8 = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store(v12,v13,v15)
  _ = buffer.store(v12,v14,v15)
  _ = loan.end(v12)
  _ = owner.drop(v11)
  v16:u32 = const() {"value":1}
  v17:u32 = int.add.wrap(v9,v16)
  jump b1(v8,v17)
block b3(v18:mutbuf,v19:u32)
  v20:usize = const() {"value":0}
  v21:u8 = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store(v18,v20,v21)
  v22:u32 = const() {"value":1}
  ret(v22)
end
'''


def cases():
    rows = []

    def add(name, source, expected, **options):
        rows.append({"id": name, "source": source, "input_hex": "",
                     "expected_hex": expected.hex(), "mode": "ordinary", **options})

    for optional in (False, True):
        for size in (0, 1, 8, 4095, 4096, 4097, 65535, 1 << 20):
            expected = bytearray(struct.pack("<Q", size) + b"\x01" + bytes(7))
            if size:
                expected[11:13] = bytes([183 if size == 1 else 57, 183])
            add(("try" if optional else "new") + "-" + str(size),
                allocation_source(size, optional=optional), bytes(expected))
    for size in (1 << 63, (1 << 64) - 1):
        add("try-oversize-" + str(size), allocation_source(size, optional=True, inspect_contents=False), bytes(16))
        add("new-oversize-" + str(size), allocation_source(size, optional=False, inspect_contents=False),
            b"", expected_trap="allocation")
    for optional in (False, True):
        add(("try" if optional else "new") + "-kernel-enomem",
            allocation_source(FAILED_ALLOCATION_SIZE, optional=optional, inspect_contents=False),
            bytes(16) if optional else b"", mode="owned-memory-limit", allocation_fail_at=1,
            core_heap_bytes=256 << 20, **({} if optional else {"expected_trap": "allocation"}))
    add("distinct-owners-and-surviving-neighbor", nonalias_source(), b"\x39\x39\xb7\xb7")
    add("repeated-release-under-address-space-limit", release_loop_source(), b"\x80",
        mode="owned-memory-limit")

    from tools.hia_selfhost_owned_flow_cases import cases as flow_cases
    selected = {"flow-repeated-move-rebind-8", "flow-forward-owner-through-two-calls",
                "flow-tail-self-owner-5", "flow-nested-loan-permuted-edge",
                "flow-owner-from-later-source-block", "flow-owner-and-loan-loop"}
    for row in flow_cases():
        if row["id"] in selected:
            initial = bytes([0xa5]) * 8
            expected = bytes.fromhex(row["expected_output_hex"]) + struct.pack("<I", row["expected_result"])
            add(row["id"], _observed_wrapper(row["source"], initial), expected)

    from tools.hia_selfhost_owner_results import cases as result_cases
    selected_groups = {"owner-return-buffer", "owner-return-u8-buffer", "owner-return-buffer-usize",
                       "owner-backward-transfer", "owner-fallible-empty", "owner-tail-transfer"}
    # One ordinary input per ABI shape; all existing object-mode inputs remain
    # covered by the unchanged complete multi-result qualification family.
    for group in sorted(selected_groups):
        row = [item for item in result_cases() if item["program"] == group][-1]
        initial = bytes.fromhex(row["initial_hex"])
        expected = bytes.fromhex(row["expected_hex"]) + struct.pack("<I", row["expected_result"])
        add(row["id"], _observed_wrapper(row["source"], initial), expected,
            input_hex=row["source_hex"])
    from tools.hia_selfhost_returned_loans import cases as loan_cases
    for row in loan_cases():
        if row["program"] == "loan-caller-owned-parent":
            initial = bytes.fromhex(row["initial_hex"])
            expected = bytes.fromhex(row["expected_hex"]) + struct.pack("<I", row["expected_result"])
            add(row["id"], _observed_wrapper(row["source"], initial), expected,
                input_hex=row["source_hex"])
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("duplicate owned executable fixture")
    return rows


def refusals():
    from tools.hia_selfhost_owned_elf_cases import refusals as owned_refusals
    rows = {name: source.decode().replace("v8 selfhost_elf\n", "v8 selfhost_exec\n", 1)
            for name, source in owned_refusals().items()}
    from tools.hia_selfhost_chain_cases import cases as chain_cases
    chain = next(row for row in chain_cases() if row["id"] == "empty-query-and-pop")
    rows["chain-operations-require-object-mode"] = chain["source"].replace(
        "v8 selfhost_elf\n", "v8 selfhost_exec\n", 1)
    rows["chain-in-dormant-signature-requires-object-mode"] = (HEADER
        + '  v3:u32 = const() {"value":0}\n  ret(v3)\nend\n'
        + 'fn f1(v0:chain) -> (u32) effects(alloc) entry(b0)\nblock b0(v0:chain)\n'
        + '  _ = owner.drop(v0)\n  v1:u32 = const() {"value":0}\n  ret(v1)\nend\n')
    # The larger compiler has an explicit borrowed-u64 flat mode. Neither
    # owned operations nor a dormant owned signature can import an allocator.
    flat_header = HEADER.replace("v8 selfhost_exec", "v8 selfhost_flat_u64", 1).replace(
        "-> (u32)", "-> (u64)", 1)
    rows["flat-u64-allocator-imports-refused"] = (flat_header
        + '  v3:usize = const() {"value":8}\n'
        + '  v4:buffer = buffer.new(v3)\n  _ = owner.drop(v4)\n'
        + '  v5:u64 = const() {"value":0}\n  ret(v5)\nend\n')
    rows["flat-u64-buffer-in-dormant-signature-refused"] = (flat_header
        + '  v3:u64 = const() {"value":0}\n  ret(v3)\nend\n'
        + 'fn f1(v0:buffer) -> (u64) effects(alloc) entry(b0)\nblock b0(v0:buffer)\n'
        + '  _ = owner.drop(v0)\n  v1:u64 = const() {"value":0}\n  ret(v1)\nend\n')
    return rows


def core_reference(case):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View, HIAProgramTrap
    checked = assemble_program(case["source"])
    machine = _Machine(checked, 10_000_000, case.get("core_heap_bytes", 16 << 20),
                       case.get("allocation_fail_at"), 256)
    source = bytes.fromhex(case["input_hex"])
    roots = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(OUTPUT_CAPACITY)), _Owner(-3, bytearray())]
    fn = next(fn for fn in checked.as_dict()["functions"] if fn["name"] == "f0")
    try:
        values = machine.invoke(fn, [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])
    except HIAProgramTrap as error:
        report = machine.report("f0", "trapped", error=error)
        if report["error"]["code"] != case.get("expected_trap"):
            raise AssertionError((case["id"], report))
    else:
        report = machine.report("f0", "returned", values=values)
        expected = bytes.fromhex(case["expected_hex"])
        if ("expected_trap" in case or values != [len(expected)]
                or bytes(roots[1].data) != expected + bytes(OUTPUT_CAPACITY - len(expected))
                or machine.owners or machine.chains or machine.loans_started != machine.loans_ended):
            raise AssertionError((case["id"], report, roots[1].data.hex()))
    if bytes(roots[0].data) != source:
        raise AssertionError("Core input changed")
    report.update(core_sha256=checked.sha256, output_hex=roots[1].data.hex(),
                  allocation_fail_at=case.get("allocation_fail_at"),
                  heap_budget_bytes=case.get("core_heap_bytes", 16 << 20))
    return report


def independent_reference():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import HIAProgramRejected
    observed = [{**case, "reference": core_reference(case)} for case in cases()]
    rejected = []
    for name, source in refusals().items():
        try:
            checked = assemble_program(source)
        except HIAProgramRejected as error:
            status = error.code
            core_hash = None
        else:
            status = "accepted_general_core"
            core_hash = checked.sha256
        rejected.append({"id": name, "source": source, "general_core": status, "core_sha256": core_hash})
    return {"before_B0": True, "cases": observed, "refusals": rejected,
            "kernel_address_space_limit_bytes": ADDRESS_SPACE_LIMIT,
            "failed_kernel_request_bytes": FAILED_ALLOCATION_SIZE,
            "kernel_failure_is_independent_of_core_failure_injection": True,
            "whole_language_or_all_input_proof": False}


def qualify(directory, compiler, checks, reference, label):
    from tools.qualify_hia_selfhost import compile_stage, invoke, INVALID
    from tools.qualify_hia_selfhost_cli import execute, inspect_executable
    directory = Path(directory)
    observations = []
    for case in reference["cases"]:
        name = label + "-owned-exec-" + case["id"]
        source = case["source"].encode()
        executable, build = compile_stage(directory, name + "-build", compiler, source, output_extension=".elf")
        inspected = inspect_executable(executable.read_bytes())
        executable.chmod(0o500)
        receipt, output = execute(directory, name, executable, bytes.fromhex(case["input_hex"]),
                                  mode=case["mode"], qualification_seconds=5, empty_path=True)
        expected_code = -signal.SIGILL if "expected_trap" in case else 0
        expected_status = "QUALIFICATION_FAILED" if expected_code else "OWNED_PROCESS_COMPLETED"
        checks[name] = bool(receipt["status"] == expected_status and receipt["returncode"] == expected_code
            and receipt["cleanup"]["complete"] and not receipt["timed_out"]
            and receipt["stderr_hex"] == "" and output.hex() == case["expected_hex"])
        observations.append({"case": case["id"], "source_sha256": sha256(source).hexdigest(),
            "core_reference": case["reference"], "build": build, "inspection": inspected,
            "native": receipt, "expected_hex": case["expected_hex"], "output_hex": output.hex()})
    for case in reference["refusals"]:
        name = label + "-owned-exec-refuse-" + case["id"]
        receipt, output = invoke(directory, name, compiler, case["source"].encode(), capacity=512)
        checks[name] = bool(receipt.get("status") == "returned" and receipt.get("core_u32") == INVALID
            and receipt.get("source_unchanged") is True and receipt.get("output_unchanged") is True
            and output == bytes([0xa5]) * 512)
        observations.append({"case": case["id"], "general_core": case["general_core"], "refusal": receipt})
    return observations
