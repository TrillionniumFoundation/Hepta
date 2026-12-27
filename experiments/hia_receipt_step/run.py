"""Fixed phase-6 control. No arbitrary document, plan, object or target invocation."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / "hia_context_evidence"
STATIC = EVIDENCE / "native-resume-image"
STATIC_PIN = "0d9340677de5cf003c2a1d5127a1b51e6bbdfb88d4505474930035536cddd708"
STATE = 262400
MAX_REPLY = 40976
ENTRY = "issue"
EXPORTS = ((ENTRY, STATE),)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def read_static():
    inventory = (STATIC / "SHA256SUMS").read_bytes()
    need(sha(inventory) == STATIC_PIN, "prior inventory")
    for line in inventory.decode().splitlines():
        digest, name = line.split("  ")
        path = STATIC / name
        need(path.parent == STATIC and path.resolve() == path and sha(path.read_bytes()) == digest,
             "prior evidence changed")


def build():
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    raw = (HERE / "issue.hepta").read_bytes()
    core = assemble_program(raw)
    need(verify_program(core.canonical_bytes).sha256 == core.sha256, "canonical receipt program")
    obj = emit_program_machine(core, foreign_buffer_exports=EXPORTS)
    need(obj.core_sha256 == obj.input_sha256 == core.sha256 and
         obj.machine_plan_sha256 is None and obj.target == "x86_64-unknown-linux-gnu" and
         obj.foreign_buffer_exports == EXPORTS and obj.exports == (ENTRY,) and
         sha(obj.object_bytes) == obj.sha256, "direct object")
    return core, obj, dict(source=sha(raw), core=core.sha256, object=obj.sha256,
                           object_bytes=len(obj.object_bytes), text_bytes=len(obj.text_bytes))


def vm(core, inputs, fail):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    roots = tuple(_Owner(-1-i, bytearray(data)) for i, data in enumerate(inputs))
    views = [_View(root, i == 2) for i, root in enumerate(roots)]
    machine = _Machine(core, 10_000_000, 16 << 20, fail, 256)
    values = machine.invoke(machine.functions[ENTRY], views)
    report = machine.report(ENTRY, "returned", values, external_roots=roots)
    need(all(v.active and v.parent is roots[i] and v.mutable == (i == 2)
             for i, v in enumerate(views)) and not machine.live_bytes and not machine.chains and
         not machine.owners and machine.loans_started == machine.loans_ended and
         all(roots[i].data == inputs[i] for i in (0, 1)), "VM resource or input change")
    status, = values
    return status, bytes(roots[2].data), report["steps"]


def native(core, obj, inputs, expected):
    # Check the newly linked program's build receipt before the existing
    # public helper starts its isolated child. No supplied binary is loaded.
    from hepta import hia_program_native as backend
    from hepta.hia_native_byte_runner import invoke_byte_program
    original = backend.build_program_machine
    builds = []

    def build_exact(*args, **kw):
        receipt = original(*args, **kw)
        need(not builds and receipt["object_sha256"] == obj.sha256 and
             receipt["core_sha256"] == core.sha256 and receipt["exports"] == [ENTRY] and
             receipt["machine_plan_sha256"] is None, "unexpected native build")
        builds.append(receipt["artifact_sha256"])
        return receipt

    with patch.object(backend, "build_program_machine", build_exact):
        result = invoke_byte_program(core, ENTRY, inputs, maximum_bytes=STATE,
                                     timeout_ms=5000, memory_bytes=256 << 20)
    need(result["status"] == "returned" and result["returncode"] == 0 and
         result["termination_confirmed"] and result["runner_source_unchanged"] and
         result["core_sha256"] == core.sha256 and builds == [result["artifact_sha256"]] and
         result["abi_status"] == 0 and result["arguments"][:2] == list(inputs[:2]),
         "native observation")
    actual = (result["core_status"], result["arguments"][2])
    need(actual == expected, "VM/native disagreement")
    return actual, dict(image=builds[0], runner=result["runner_sha256"])


def experiment(core, obj, state, observations, service, use_native):
    rows = []

    def call(label, checkpoint, ticket, extent, error=None, fail=None):
        initial = b"\xa5" * extent
        inputs = (checkpoint, ticket, initial)
        status, output, steps = vm(core, inputs, fail)
        if error is None:
            need(status == service["reply_size"] and sha(output[:status]) == service["reply"]
                 and output[status:] == initial[status:], "VM publication")
        else:
            need(status == error and output == initial, "VM refusal " + label)
        row = dict(case=label, status=status, steps=steps, output=sha(output), native=None)
        if use_native and fail is None:
            (status, output), row["native"] = native(core, obj, inputs, (status, output))
        rows.append(row)
        return output[:status] if error is None else None

    def flip(data, at):
        return data[:at] + bytes([data[at] ^ 1]) + data[at+1:]

    result = call("receipt", state, observations, MAX_REPLY)
    call("short_state", state[:-1], observations, MAX_REPLY, 1)
    call("short_observations", state, observations[:-1], MAX_REPLY, 1)
    call("stale_state_id", state, flip(observations, 0), MAX_REPLY, 2)
    swapped = observations[:32] + observations[64:] + observations[32:64]
    call("swapped_pages", state, swapped, MAX_REPLY, 2)
    call("changed_right_page", state, flip(observations, 95), MAX_REPLY, 2)
    call("allocation", state, observations, MAX_REPLY, 3, fail=1)
    # Private fault injection after custody checks to isolate HIA invariants.
    # No altered checkpoint is ever resumed or exposed to the admission service.
    for label, position, code in (
            ("wrong_phase", 16, 2), ("wrong_cut", 131328, 2),
            ("wrong_edge_start", 408, 4), ("wrong_callee_signature", 65800, 4),
            ("bad_inverse", 132352, 4), ("wrong_import_count", 131352, 6)):
        call(label, flip(state, position), observations, MAX_REPLY, code)
    call("short_dest", state, observations, service["reply_size"]-1, 7)
    return result, rows


def approve(pages, owner):
    from hepta.hia_program import verify_program
    from hepta.hia_core_admission_native import SELECTOR
    calls = []
    if owner is None:
        approved = [verify_program(page) for page in pages]
    else:
        entry = owner.admission._entry
        path = dict(owner.identity)["manifest_path"]

        def observe(source, size, *rest):
            owner.check()
            raw = ctypes.string_at(source, size)
            need(len(calls) < 2 and raw == pages[len(calls)], "native admission input")
            status = entry(source, size, *rest)
            owner.check()
            need(not status and ctypes.string_at(source, size) == raw, "native admission result")
            calls.append(dict(size=size, sha256=sha(raw), status=status))
            return status

        with (patch.dict(os.environ, {SELECTOR: path}),
              patch.object(owner.admission, "_entry", observe),
              patch("hepta.hia_program._primitive_structure", side_effect=AssertionError),
              patch("hepta.hia_program._verify_function", side_effect=AssertionError)):
            approved = [verify_program(page) for page in pages]
        need(len(calls) == 2, "missing native admission")
    need(len(approved) == 2 and all(v.structured_bytes is None and v.canonical_bytes == page
         and v.sha256 == sha(page) for page, v in zip(pages, approved, strict=True)),
         "approved canonical material")
    return approved, calls


def run(e, ctrl, core, obj, args, owner):
    import bridge
    import relay
    import oracle
    ledger = json.loads((STATIC / (args.kind + ".json")).read_bytes())
    service, = [x for x in ledger["services"] if x["code"] == 3]
    row, = [x for x in ledger["ledger"] if x[0] == service["ordinal"]]
    original_answer = relay.answer
    reference = bridge.receipt if args.compare_reference else None
    observed = []

    def answer(code, state, a, b, raw):
        if code != 3:
            return original_answer(code, state, a, b, raw)
        pages = (a, b)
        need(not observed and row[1] == 3 and sha(raw) == ledger["source"] and
             sha(state) == row[7] and relay.q(state, 8) == service["ordinal"] and
             [len(page) for page in pages] == service["sizes"] and
             [sha(page) for page in pages] == service["payloads"], "fixed ordered request")
        approved, calls = approve(pages, owner)
        ids = tuple(bytes.fromhex(v.sha256) for v in approved)
        ticket = sha256(state).digest() + b"".join(ids)
        result, tests = experiment(core, obj, state, ticket, service,
                                   args.native_object_sha256 is not None)
        if reference is not None:
            need(result == reference(json.loads(raw), approved), "differential oracle")
        observed.append(dict(phase=6, step=row[0], state=row[7], pages=service["payloads"],
                             native_admissions=calls, bytes=len(result), receipt=sha(result), tests=tests))
        return relay.q(state, 8), relay.q(state, 24), 3, result, *ids

    with (patch.object(relay, "answer", answer),
          patch.object(bridge, "receipt", side_effect=AssertionError("host receipt fallback"))):
        summary = oracle.run(e, ctrl, args.kind, "vm")
    expected = json.loads((STATIC / ("oracle-" + args.kind + ".json")).read_bytes())
    need(len(observed) == 1 and summary == expected, "complete old VM transcript")
    return dict(summary=summary, observation=observed[0])


def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "use -I -S -B")
    read_static()
    sys.path.insert(0, str(STATIC))
    import pin, oracle
    need(Path(oracle.__file__).resolve() == STATIC / "oracle.py", "resume oracle origin")
    parser = pin.parser()
    parser.set_defaults(evidence_root=EVIDENCE)
    parser.add_argument("kind", choices=("general", "control"))
    parser.add_argument("--object-only", action="store_true")
    parser.add_argument("--compare-reference", action="store_true")
    parser.add_argument("--native-object-sha256")
    parser.add_argument("--core-manifest")
    parser.add_argument("--core-manifest-sha256")
    args = parser.parse_args()
    need(args.evidence_root.resolve() == EVIDENCE and
         (args.core_manifest is None) == (args.core_manifest_sha256 is None) and
         not (args.object_only and (args.compare_reference or args.core_manifest is not None or
                                    args.native_object_sha256 is not None)), "separate modes")
    e, _, ctrl, _ = pin.setup(args)
    core, obj, identity = build()
    if args.object_only:
        pin.verify()
        sys.stdout.buffer.write(obj.object_bytes)
        return
    if args.native_object_sha256 is not None:
        need(args.native_object_sha256 == obj.sha256, "reviewed receipt object required")
    owner = None
    if args.core_manifest is not None:
        from hepta.hia_core_admission_native import CoreAdmissionSelection
        owner = CoreAdmissionSelection(args.core_manifest, args.core_manifest_sha256)
    result = run(e, ctrl, core, obj, args, owner)
    if owner is not None:
        owner.check()
    read_static()
    pin.verify()
    print(json.dumps(dict(schema="hia.receipt-step.v1", kind=args.kind, compiler=pin.COMPILER["head"],
          receipt_program=identity, receipt_native=args.native_object_sha256 is not None,
          admission_manifest=args.core_manifest_sha256, controller_native=False,
          host_reference_compared=args.compare_reference, host_digest_service=True,
          input_program_executed=False, whole_program_authority=False, **result),
          indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
