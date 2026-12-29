# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run both HIA row adapters from actual parser packets. Check every result before compilation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROWS = "9b60bbf8f6cb5605ed8804868ea7319323d1466050b62080d47d74f75e603b63"
SOURCE = "36058ecdf23431ca5967819314751f84a94f00f19d947fefefb25b82792f032a"
COMPACT = "d11c4caf43b4af3e9b88e5bdc435bfda5e5eea48cf79c9e97a293633e416a7eb"
X64 = "2d2b429ce60bd9ea025ca9225196fe3a32da081bee61d1b38942c5bebd37389b"
ARM = {
    "source_sha256":"4b0916170edf0671db23bc17faf793e96c4744ec6983a6d468f5f6d0edb38b52",
    "text":68488, "text_sha256":"c5d29025bbc208819354932af26de93fb80245e493805e3cb84ff96913ab28b4",
    "executable":131072,
    "executable_sha256":"b317ee4d5acedca67968b7677764809ee0bd3d595f83cc48830ff4d678e50faf",
}
PACKET = "3d33b6e72a98b95f17a79744e86aa671ce1aaaa3fb40054c980c7022c55e82b3"
OBJECT = "f79293ea2237a9b5ff2c05fdadb718d5ebaab79721cd55e3c7b19a8189052fcb"
TRACE = "ce12a531f2a7e6c1e90044c293bc8a7ddf739b9d3ab002ddbf8fc4fca96e87c4"
REFUSED = 0xffffffff


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(data):
    return sha256(data).hexdigest()


def translated(q, guest, native, role, inputs, *, refuse=False):
    """Each product must agree between independently compiled tools."""
    is_parser = role == "frontend"
    outputs = []
    for i in range(0, len(inputs), 24):
        group = inputs[i:i+24]
        answers = q.batch(guest, group, cap=4096 if is_parser else 32768, area=4096)
        if refuse and not is_parser:
            # The existing observer includes the unchanged-output flag in
            # its normalized transcript, even when there is no body.
            raw = pack("<3Q", REFUSED, 1, 0)*len(group)
            need(q.calls[-1]["normalized_results_sha256"] == digest(raw),
                 "adapter modified the output buffer on rejection")
        for request, (status, data) in zip(group, answers, strict=True):
            actual = native.run(role, request)
            need(data == actual and ((status == REFUSED and not data) if refuse else
                 0 < status == len(data)), (role, digest(request), status, len(actual)))
            outputs.append(data)
    return outputs


def controls(front, writer, originals, packets, q, parser, adapter, native):
    blocked, delayed = [], []
    for label, src, phase in front["negatives"](originals):
        if phase == "frontend":
            blocked.append(src)
        else:
            # Recover raw packets so a requested container cannot explain
            # rejection of the six semantically invalid source examples.
            need(phase == "backend" and src[:2] in (b"1\n", b"6\n"), label)
            delayed.append(src[2:])
    translated(q, parser, native, "frontend", blocked, refuse=True)
    invalid = translated(q, parser, native, "frontend", delayed)
    negatives = [item for _, item in writer["negatives"](packets)]
    extra = [writer["package"](packets["gray8"], 1, "gray8"),
             writer["change"](packets["u8.shl.0"], 4+6*2+1, 32)]
    need((len(blocked),len(invalid),len(negatives)) == (67,6,265), "control population")
    translated(q, adapter, native, "emitter", invalid+negatives+extra, refuse=True)
    sample = packets["gray8"]
    for cap, area in ((32767,4096),(32768,4095)):
        need(q.batch(adapter, [sample], cap=cap, area=area) == [(REFUSED,b"")] and
             q.calls[-1]["normalized_results_sha256"] == digest(pack("<3Q", REFUSED, 1, 0)),
             "short adapter loan")
    return dict(parser_refusals=67, adapter_semantic_refusals=6, packet_refusals=265,
                valid_container_refused=True, mixed_input_width_refused=True,
                a64_short_loans=2, a64_refusal_output_unchanged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--text-only", type=Path, required=True, help="completed cold_word.sh directory")
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated and
         sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 -IB")
    import z3 as z
    need(z.get_version_string() == "4.15.4", "pinned Z3 version")
    root = args.hepta.resolve(strict=True)
    path = HERE/"run_rows.py"
    need(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == ROWS, "row driver")
    row = runpy.run_path(str(path))
    path = HERE/"run_products.py"
    need(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == row["BASE"], "observer")
    tools = runpy.run_path(str(path))
    pin, module = tools["pinned"], tools["module"]
    files = tools["products"](args.text_only.resolve(strict=True))
    template = pin(HERE/"word_rows.hepta", row["TEMPLATE"])
    locks = json.loads(pin(HERE/"rows_expected.json", row["PINS"]))
    cold = module("bootstrap_cold.py", tools["COLD"])
    base = module("bootstrap_word.py", cold["BASE"])
    pins = json.loads(pin(HERE/"bootstrap_cold_pins.json", cold["PINS"]))
    sys.path.insert(0, str(root))
    ref = module("bootstrap_reference.py", base["REFERENCE"])
    _, layout, encoding = cold["comparison_modules"](root, base, ref, pins["files"])
    sources, authors, workload = cold["inputs"](root, base, pins)
    front, writer, arm, _, originals, _ = workload
    cases, windows = tools["fixtures"](root, front, writer)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    source = pin(HERE/"word_adapter.hepta", SOURCE)
    shared = source[source.index(b"fn f1("):source.index(b"# prelude -")]
    old = authors["emitter"]
    need(shared == old[old.index(b"fn f1("):old.index(b"# lower -")], "shared HIA verification source")
    checked = assemble_program(source)
    raw = render_assembly(checked).encode("ascii")
    unit = ref["admit"](raw)
    need(checked.sha256 == unit.core and digest(raw) == ARM["source_sha256"] and
         digest(unit.packet) == PACKET, "adapter source identity")
    refs = {role:cold["cold_reference"](ref["admit"](sources[role]), layout, encoding, pins["roles"][role])
            for role in ("cold", "normalizer", "indenter", "frontend", "cross_compiler")}
    refs["adapter"] = cold["cold_reference"](unit, layout, encoding, ARM)
    need(digest(refs["adapter"][3]) == OBJECT, "adapter object")
    command = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
    need(command, "existing QEMU AArch64 user mode")
    trace, records, tasks = sha256(), [], {}
    returned, xresults, aresults = bytearray(), bytearray(), bytearray()
    with TemporaryDirectory(prefix="hia-word-adapter-") as tmp:
        folder = Path(tmp).resolve()
        q = cold["Qemu"](folder, Path(command).absolute(), refs)
        compiler = q.add("retained", "cold", files["images/c3"])
        normalizer = q.add("retained", "normalizer", files["images/normalizer"])
        indenter = q.add("retained", "indenter", files["images/indenter"])
        parser_guest = q.add("retained", "frontend", files["images/frontend"])
        cross = cold["build"](q, compiler, "new", "cross_compiler", sources["cross_compiler"])
        compact = q.returned(normalizer, source)
        need(digest(compact) == COMPACT, "compact v1")
        numbered = q.returned(indenter, compact)
        need(numbered == raw, "normalized v1")
        adapter = cold["build"](q, compiler, "new", "adapter", numbered)
        images = dict(frontend=q.returned(cross, files["outputs/frontend.compact"]),
                      emitter=q.returned(cross, compact))
        # The original two-tool process observer calls its second slot
        # "emitter". Here that slot emits HIA source, never arithmetic text.
        native = tools["Native"](folder, images, dict(frontend=front["EXECUTABLE"], emitter=X64))
        corpus = [text.encode("ascii") for name,text,p,c in cases]
        packets = translated(q, parser_guest, native, "frontend", corpus)
        products = translated(q, adapter, native, "emitter", packets)
        by_name = {item[0]:pkt for item,pkt in zip(cases, packets, strict=True)}
        negative = controls(front, writer, originals, by_name, q, parser_guest, adapter, native)
        need(q.batch(adapter, [packets[0],b"?",packets[0]], cap=32768, area=4096) ==
             [(len(template),template),(REFUSED,b""),(len(template),template)] and
             native.run("emitter", packets[0]) == template, "adapter recovery")

        # Only HIA responses supply the next input. Python reconstructs
        # the previous adapter result separately for exact comparison.
        good = None
        work = zip(tools["cases"](cases), corpus, packets, products, locks, strict=True)
        for i, ((name, core, widths, values), original, packet, product, lock) in enumerate(work):
            if i == 0:
                good = core
            need(name == lock["name"] and i == lock["index"] and
                 digest(original) == lock["source_sha256"] and packet == writer["serialize"](core) and
                 digest(product) == lock["batch_source_sha256"], "original and adapted identities")
            trace.update((digest(original)+digest(packet)+digest(product)+"\n").encode("ascii"))
            expected, stride, width, changes = row["adapt"](core, windows["word"], template)
            need(product == expected and set(widths) == {width} and len(values) == lock["cases"],
                 (name, "hosted comparison"))
            actual = assemble_program(product)
            unit = ref["admit"](render_assembly(actual).encode("ascii"))
            need(unit.core == actual.sha256 and digest(unit.raw) == lock["canonical_sha256"] and
                 digest(unit.packet) == lock["packet_sha256"], "actual product Core and SSA")
            proof = row["prove"](z, arm, core, unit, stride, width, good if i == 42 else None)
            details = {k:lock[k] for k in ("text", "text_sha256", "executable", "executable_sha256")}
            details["source_sha256"] = lock["canonical_sha256"]
            refs[name] = (*cold["cold_reference"](unit, layout, encoding, details), unit.raw)
            need(digest(refs[name][3]) == lock["object_sha256"], "row object")
            wire = b"".join(pack("<Q", v) for args, _ in values for v in args)
            answers = b"".join(pack("<Q", v) for _, v in values)
            need(digest(wire) == lock["request_sha256"] and digest(answers) == lock["returned_sha256"],
                 "fixed workload")
            returned.extend(answers)
            tasks[name] = product, stride, width, wire, answers
            records.append(dict(name=name, cases=len(values), core_sha256=core.sha256,
                                ir_sha256=digest(packet), source_sha256=digest(product),
                                adapted_core_sha256=unit.core, changes=changes, proof=proof))
        need(trace.hexdigest() == TRACE and len(tasks) == 43 and len(returned) == 1932*8 and
             digest(returned[:-8]) == row["EXPECTED"] and digest(returned) == row["WITH_CONTROL"],
             "independent predictions")
        bounds = [row["bounds"](z, stride) for stride in (8, 24, 48)]
        for name, record, lock in zip(tasks, records, locks, strict=True):
            x, a = row["compile_and_run"](folder, q, compiler, cold, normalizer, indenter, cross,
                                          name, tasks[name], record, lock, refs, tools["executable"])
            xresults.extend(x)
            aresults.extend(a)
        audit = q.finish()
    need(xresults == aresults == returned, "both arithmetic results")
    return dict(schema="hepta.experiment.hia-word-row-adapter.v1", driver_sha256=ROWS,
                adapter_source_sha256=SOURCE, adapter_packet_sha256=PACKET,
                adapter_object_sha256=OBJECT, adapter_x64_sha256=X64, adapter_a64=ARM,
                verification_functions_sha256=digest(shared), adapter_trace_sha256=TRACE,
                adapter_outputs_per_target=43, adapter_controls=negative,
                native_tool_processes=len(native.calls), z3=z.get_version_string(), scalar_proofs=43,
                distinguishing_controls=1, arithmetic_bounds=bounds, response_sha256=digest(returned),
                native_arithmetic_processes=sum(r["native_calls"] for r in records),
                guest_arithmetic_calls=sum(r["emulated_calls"] for r in records),
                native_x64=True, linux_a64_user_emulation=True, hia_source_adapter=True,
                host_adapter_for_comparison_only=True, host_core_verification=True,
                external_linker=False, c_compiler=False, machine_refinement_proof=False,
                device_accessed=False, production_selection=False, rows=records, observer=audit)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
