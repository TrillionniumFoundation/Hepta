# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Execute both retained Linux producers on the 42 fixed words and one counterexample."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from struct import pack
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
BASE = "16112379cccf5f850a3a56e437aff0dedaf4d0c48b8face3f6953234a7774fa5"
DRIVER = "c22457ae823a44fc31ba4032a66723b9b6500ba9cf4762eaf640b785d397073b"
RUNNER = "23fa6b785b311277eaa6692281302da6cfcd437c6ca47042c7a052d380daecdd"
RETAINED = "72f03a19598912dbd4e9fb94ebef993638a8a9f01889d1f1b1d066a45742817e"
NATIVE = {
    "hia_agent_service": "b8ad6c409e5177e437b6faed5516aabacaebfc99ffae3c871e09561ff072c002",
    "hia_agent_runner": "1d2961b04d8d49d3bacd0cc568710bf9004a52fa8e934c8be6af1f6e95e174e1",
    "hia_agent_buffers": "e71239529e0900c2efed0cbeecfacb308690de2b46bdcef4f7b122d3bf5695b3",
    "hia_agent_store": "792042fd46321d1f7444d7406e488ceb66997cfe2464d248086d5a14c4a10c34",
    "hia_program_selfhost": "2c0163f11d67a915500904d44a094aa1a3fe1caa8e8752dffe0d448bf59ff544",
    "native_mapping_identity": "e85114ea20081dc97ccca299e80a954c3c2165de63d22b776948a1c4001ff010",
}


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(data):
    return sha256(data).hexdigest()


def admitted(core, entry, image, windows, retained):
    from hepta.object_symbols import inspect_object_symbols
    target = image.target
    other = windows["emit"](core, target=target)
    need(core.sha256 == image.core_sha256 == other.core_sha256 and image.exports == (entry,) and
         not image.foreign_buffer_exports and image.object_bytes == other.object_bytes and
         image.text_bytes == other.text_bytes, "public Linux producer identity")
    cpu = {"x86_64-unknown-linux-gnu":62, "aarch64-unknown-linux-gnu":183}[target]
    symbols = inspect_object_symbols(image.object_bytes, "ELF64", cpu)
    need(symbols["defined"] == {entry} and symbols["undefined"] <= {"abort"}, "scalar imports")
    record = dict(producer=other.producer, object_sha256=digest(image.object_bytes),
                  text_bytes=len(image.text_bytes), text_sha256=digest(image.text_bytes))
    if retained is not None:
        need(record == retained["targets"][target], (entry, target, "historical Linux object"))
    return dict(**record, imports=sorted(symbols["undefined"]))


def x64(folder, core, entry, items, windows, retained, linker, linker_sha):
    from hepta.hia_agent_runner import run_native_batch
    from hepta.hia_agent_service import _signatures
    from hepta.hia_program_native import compile_program_machine, emit_program_machine

    image = emit_program_machine(core)
    result = admitted(core, entry, image, windows, retained)
    signatures = _signatures(core)
    need(set(signatures) == {entry}, "scalar signatures")
    library = folder/"leaf.so"
    build = compile_program_machine(image, program=core, output=library, kind="shared",
                                    linker=str(linker), timeout_seconds=30)
    data = library.read_bytes()
    need(build["toolchain"]["mode"] == "gnu-ld" and build["toolchain"]["sha256"] == linker_sha and
         build["object_sha256"] == result["object_sha256"] and build["artifact_sha256"] == digest(data)
         and build["core_sha256"] == core.sha256 and build["exports"] == [entry], "x64 link binding")
    calls = [dict(function=entry, arguments=list(args), expected=dict(status="returned", values=[value]))
             for args, value in items]
    outcome = run_native_batch(data, signatures, calls, warmup=0, repetitions=1, timeout_ms=30000,
                               memory_bytes=256*1024*1024, _temporary_root=folder)
    need(outcome["termination_confirmed"] and outcome["started"] and outcome["status"] == "returned"
         and outcome["returncode"] == 0 and outcome["stderr_sha256"] == digest(b"") and
         library.read_bytes() == data, (entry, "agent child", outcome["status"], outcome["returncode"]))
    report = outcome["report"]
    need(report["artifact_sha256"] == digest(data) and report["complete"] and
         report["measured_calls"] == report["completed_cases"] == report["planned_cases"] == len(items),
         "complete agent report")
    values = []
    for observed, (_, value) in zip(report["observations"], items, strict=True):
        need(observed["status"] == "returned" and observed["mismatch"] is False and
             observed["values"] == [value], (entry, "native scalar return"))
        values.append(observed["values"][0])
    result.update(shared_bytes=len(data), shared_sha256=digest(data), completed_calls=len(values),
                  child_termination_confirmed=True)
    return values, result


def a64(folder, core, entry, items, windows, retained, tools, old, finite, reader, builder, runner):
    from hepta import hia_program_aarch64_direct as api
    image = api.emit_program_aarch64_direct(core)
    result = admitted(core, entry, image, windows, retained)
    # Check the actual ELF relocations against the producer's structural records.
    emitter = api._Emitter(core.as_dict(), core.scalar_entrypoints, image.foreign_buffer_exports)
    need(emitter.render() == (image.text_bytes, image.object_bytes), "A64 replay")
    text, fixups = reader["elf_text_relocations"](image.object_bytes)
    record = dict(imports=result["imports"], symbols=emitter.symbols, calls=emitter.c.finalize()[1])
    need(text == image.text_bytes and sorted(fixups, key=lambda r:r["offset"]) ==
         sorted(record["calls"], key=lambda r:r["offset"]), "A64 object readback")
    spec = [finite["row"](entry, args, expected) for args, expected in items]
    caller, required = finite["driver"](core.as_dict(), spec, (0, 0, 0, 0))
    need(required == [entry], "finite exports")
    lines = [f"HIA_DIRECT_AARCH64 case {i} {value}" for i, (_, value) in enumerate(items)]
    lines.append("HIA_AARCH64 resources 0 0 0 0")

    class CheckedGate(reader["Gate"]):
        # Preserve the original independent child producer, C caller, link,
        # runtime, trace and budget checks. Add a check before the guest runs.
        def target_command(self, path):
            need(path.parent == self.output/"direct" and (path.parent/"core.o").read_bytes() ==
                 image.object_bytes and (path.parent/"caller.c").read_bytes() == caller.encode("ascii"),
                 "independent child or C caller differs")
            blob = path.read_bytes()
            need(old["static_elf"](blob) == builder["addresses"](blob)["_start"][0], "A64 entry")
            final = runner["anchored"](blob, builder, image, record)
            need(len(final) == len(text), "all A64 bytes accounted for")
            result.update(static_elf_sha256=digest(blob), static_elf_bytes=len(blob),
                          linked_text_sha256=digest(final), call26_sites=len(fixups))
            return super().target_command(path)

    gate = CheckedGate(folder/"observer", str(tools["clang"]), str(tools["lld"]), str(tools["qemu"]))
    gate.compile_execute("direct", core.as_dict(), caller, lines)
    observed, = gate.report["scenarios"]
    need(observed["passed"] and observed["final_elf_stable_before_after"] and
         observed["final_elf_sha256"] == result["static_elf_sha256"] and
         observed["object"]["object_sha256"] == result["object_sha256"] and
         observed["object"]["core_sha256"] == core.sha256 and
         observed["case_count"] == len(items) and observed["observed_lines"] == lines and
         len(gate.report["commands"]) == 4, "finite A64 binding")
    values = [int(line.split()[-1]) for line in observed["observed_lines"][:-1]]
    result.update(caller_sha256=observed["caller_sha256"], completed_calls=len(values))
    return values, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    root = parser.parse_args().hepta.resolve(strict=True)
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated and
         sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 -IB")
    path = HERE/"run_products.py"
    need(path.is_file() and not path.is_symlink() and digest(path.read_bytes()) == BASE, "fixture driver")
    base = runpy.run_path(str(path))
    module, pin = base["module"], base["pinned"]
    retained = json.loads(pin(HERE/"windows.json", RETAINED))["rows"]
    for name, expected in NATIVE.items():
        pin(root/"hepta"/(name+".py"), expected)
    old = module("emulate_tools.py", DRIVER)
    front, native, _, _, finite, reader, builder, _, programs, _ = old["inventory"](root)
    runner = module("bootstrap_runner.py", RUNNER)
    items, windows = base["fixtures"](root, front, native)
    need(len(retained) == 42 and [row["name"] for row in retained] == list(programs) and
         len(items) == 43 and items[-1][0] == "wrong_rounding", "fixed workload")
    locate = old["locate"]
    tools = dict(ld=locate("ld"), clang=locate("clang-21", "clang"), lld=locate("ld.lld-21", "ld.lld"),
                 qemu=locate("qemu-aarch64", "qemu-aarch64-static"))
    hashes = {name:digest(path.read_bytes()) for name, path in tools.items()}
    from hepta.clang_capture import run_bounded
    versions, results = {}, []
    traces = {name:bytearray() for name in ("reference", "native_x64", "qemu_a64")}
    with TemporaryDirectory(prefix="hia-word-linux-") as tmp:
        folder = Path(tmp).resolve()
        for name, exe in tools.items():
            run = run_bounded([str(exe), "--version"], cwd=folder, env={"LC_ALL":"C","LANG":"C"},
                              timeout=10, stdout_limit=65536, stderr_limit=65536)
            need(run.returncode == 0 and run.stdout and not run.stderr, "tool identity "+name)
            versions[name] = run.stdout.splitlines()[0]
        need(versions["ld"].startswith("GNU ld ") and
             versions["qemu"].startswith("qemu-aarch64 version 10.2.1"), "existing link and guest tools")
        for i, (name, core, widths, values) in enumerate(base["cases"](items)):
            fn, = core.as_dict()["functions"]
            entry = fn["name"]
            prior = retained[i] if i < 42 else None
            if prior:
                need(prior["name"] == name and prior["source_sha256"] == digest(programs[name]) and
                     prior["core_sha256"] == core.sha256 and prior["cases"] == len(values), name)
            private = folder/str(i)
            private.mkdir(mode=0o700)
            x, host = x64(private, core, entry, values, windows, prior, tools["ld"], hashes["ld"])
            a, guest = a64(private, core, entry, values, windows, prior, tools, old, finite, reader,
                           builder, runner)
            reference = [value for _, value in values]
            need(x == a == reference, (name, "observational difference"))
            for key, actual in zip(traces, (reference, x, a), strict=True):
                traces[key].extend(b"".join(pack("<Q", value) for value in actual))
            results.append(dict(name=name, symbol=entry, argument_widths=widths, core_sha256=core.sha256,
                                calls=len(values), historical_objects_checked=2 if prior else 0,
                                values_sha256=digest(b"".join(pack("<Q", v) for v in x)),
                                native_x64=host, qemu_a64=guest))
    for name, path in tools.items():
        need(digest(path.read_bytes()) == hashes[name], "tool changed "+name)
    # Independently calculated from the integer formulas, using BigInt.
    expected = "8a1ee86bcbe7b8fd56cf0a26ad2eecf4b9b0b666ecd2e68419190eacffdfdab3"
    all_cases = "c09f7b36c8a8dafab125a87935423d81b0379f49c8cd0e39fba7a9cb275dc726"
    for key, raw in traces.items():
        need(len(raw) == 1932*8 and digest(raw[:-8]) == expected and digest(raw) == all_cases, key)
    return dict(schema="hepta.experiment.linux-word-execution.v1", fixture_sha256=BASE,
                historical_inventory_sha256=RETAINED, historical_objects_matched=84,
                fixture_count=42, fixture_calls_per_target=1931, wrong_rounding_input=32640,
                good_value=1, wrong_value=0, negative_calls_per_target=1, guest_resource_counters=[0]*4,
                return_trace_sha256=expected, with_control_trace_sha256=all_cases,
                host_agent_batches=43, guest_static_images=43, tool_versions=versions, tool_sha256=hashes,
                guest_call26_sites=sum(r["qemu_a64"]["call26_sites"] for r in results),
                native_linux_x64=True, emulated_linux_a64=True, hosted_object_producers=True,
                guest_independent_child_producer=True, guest_c_caller=True, host_c_caller=False,
                existing_worker_used=False, device_accessed=False, production_selection=False,
                universal_correctness_claim=False, rows=results)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
