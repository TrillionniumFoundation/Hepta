# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise both fixed HIA tools under Linux AArch64 user emulation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DRIVER = "50325262a5df04d0bae04644e68521a49542901ec19bb2720431bb597207c810"
CALLER = "11e6cc69e93c16c846702e64a9ca91a7cd17e8beed238a3b790d77f309354d6a"
PINS = {
    "tools/hia_aarch64_main_fixtures.py": "175da8b9a6e31094eb7b216feaedf34e2d29b43bef6f14a43f877056d615550e",
    "tools/qualify_hia_aarch64_main.py": "4407393a660792d15e6a9d2537b0493add3528d06e57af419d325cfc97b279d9",
    "hepta/clang_capture.py": "9e57d955ec8456ebee4b78148c8542faaf3142f9521b17e171749ca7349733a7",
    "experiments/hia_native_partition/native_partition.py":
        "ead5751901c99695945b993e2842debedc7a44b16449dfb89f10e710b778212c",
    "experiments/hia_v9_arm64/build.py": "96504ff112df3e24567440fbb9a346231f9130ad0b1b7c9eeaeb1827a482198b",
}
OBJECTS = {
    "frontend": "a63a0ff1715af4515774b73d7930288370917cfa0c29c9d57d9016feaed67a86",
    "emitter": "7e0ca4db22cf3e098e32d5e57b7d5f18b045414b36629967bbb20fa78abf2dc1",
}
INPUT_X = "1cf878c547569ca9d22d37646731b890d0ff596c5a93bb3e7c7e4076d01b358a"
INPUT_FRAMES = "39e8c3fe34a48591c70341719dd5fef799c3a6b5650fcde31d0d247216ef51f3"
REFUSED = 0xffffffff
EXTENT = 1 << 32


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path, expected):
    need(path.is_file() and not path.is_symlink(), "missing ordinary input " + path.name)
    data = path.read_bytes()
    need(digest(data) == expected, "unexpected bytes " + path.name)
    return data


def module(path, expected):
    pin(path, expected)
    return runpy.run_path(str(path))


def inventory(root):
    driver = module(HERE / "android_tools.py", DRIVER)
    front = module(HERE / "word_input.py", driver["FRONT"])
    native = module(HERE / "native_a64.py", front["NATIVE"])
    win = module(HERE / "trial_windows.py", native["TRIAL"])
    for name, expected in PINS.items():
        pin(root / name, expected)
    pin(root / "hepta/hia_v9_aarch64.py", driver["V9"])
    pin(root / "hepta/hia_native_aarch64_byte_abi.py", driver["BYTE_ABI"])
    trial, matrix, _, arm, coff = win["setup"](root)
    old_path = sys.path.copy()
    try:
        finite = runpy.run_path(str(root / "tools/hia_aarch64_main_fixtures.py"))
        reader = runpy.run_path(str(root / "tools/qualify_hia_aarch64_main.py"))
        builder = runpy.run_path(str(root / "experiments/hia_v9_arm64/build.py"))
    finally:
        sys.path[:] = old_path
    sources = dict(frontend=pin(HERE / "word_input.hepta", front["SOURCE"]),
                   emitter=driver["combined"](pin(HERE / "native_a64.hepta", native["EMITTER"]),
                                              pin(HERE / "word_quotient.hepta", driver["HELPER"])))
    programs = {name: text.encode("ascii") for name, text, _, _ in win["sources"](trial, matrix)}
    left = json.loads(pin(HERE / "input-X.json", INPUT_X))
    right = json.loads(pin(HERE / "input-FRAMES.json", INPUT_FRAMES))
    seeds = {left.pop("seed_sha256"), right.pop("seed_sha256")}
    need(seeds == set(native["SEEDS"]) and left == right and
         list(programs) == [r["name"] for r in left["rows"]] and len(programs) == 42,
         "inconsistent x86-64 baselines")
    return front, native, arm, coff, finite, reader, builder, sources, programs, left


def locate(*names):
    for name in names:
        found = shutil.which(name)
        if found:
            # Preserve argv[0] to select the LLD ELF driver.
            return Path(found).absolute()
    raise ValueError("missing pre-existing tool " + names[0])


def static_elf(data):
    need(data[:7] == b"\x7fELF\x02\x01\x01" and
         unpack_from("<HHI", data, 16) == (2,183,1), "AArch64 ELF64 executable")
    entry, table = unpack_from("<QQ", data, 24)
    width, count = unpack_from("<HH", data, 54)
    need(width == 56 and count == 3, "program header shape")
    rx, rw, stack = [unpack_from("<II6Q", data, table+i*width) for i in range(count)]
    need(rx[:2] == (1,5) and rw[:2] == (1,6) and stack[:2] == (0x6474e551,6) and
         rx[3] <= entry < rx[3]+rx[5] and rx[3]+rx[6] <= rw[3] and
         all(row[2]+row[5] <= len(data) and row[5] <= row[6] for row in (rx,rw)),
         "expected a static RX/RW image with nonexecutable stack")
    return entry


def link(folder, name, source, invoke, reader, builder):
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_v9_aarch64 as api
    from hepta.object_symbols import inspect_object_symbols
    program = assemble_program(source)
    parameters = dict(target=api.base.TARGET, foreign_buffer_exports=(("f0",32768),))
    image = api.emit_v9_object(program, **parameters)
    receipt = json.loads(image.manifest)
    direct, fixups = reader["elf_text_relocations"](image.object_bytes)
    symbols = inspect_object_symbols(image.object_bytes, "ELF64", 183)
    need(image == api.emit_v9_object(program, **parameters) and
         receipt["core_sha256"] == program.sha256 and receipt["target"] == api.base.TARGET and
         digest(image.object_bytes) == OBJECTS[name] and symbols["defined"] == {"f0"} and
         symbols["undefined"] == {"abort","memset"} and direct == image.text_bytes and
         sorted(fixups, key=lambda r:r["offset"]) == sorted(receipt["calls"], key=lambda r:r["offset"]),
         "HIA tool identity and call sites")
    obj = folder / (name+".o")
    obj.write_bytes(image.object_bytes)
    guest = folder / (name+".elf")
    invoke("lld", "-m", "aarch64linux", "-static", "-z", "noexecstack", "-z",
           "max-page-size=65536", "-T", "link.ld", obj.name, "caller.o", "-o", guest.name)
    raw = guest.read_bytes()
    entry = static_elf(raw)
    need(builder["addresses"](raw)["_start"][0] == entry, "caller entry")

    def extract(blob, label, size, executable=False):
        need(unpack_from("<H", blob, 16)[0] == (2 if executable else 1), "symbol file kind")
        _, start, length = builder["addresses"](blob)[label]
        need(size == length, "symbol length")
        return blob[start:start+size]

    relocated = builder["relocated"](raw, image, receipt, extract)
    need(obj.read_bytes() == image.object_bytes and relocated and len(relocated) == len(direct),
         "post-link text")
    return guest, dict(source_sha256=digest(source), core_sha256=program.sha256,
                       object_sha256=digest(image.object_bytes), text_sha256=digest(direct),
                       public_symbol="f0", borrowed_extent=32768, resolved_imports=receipt["imports"],
                       call26_sites=len(fixups), linked_text_sha256=digest(relocated),
                       static_elf_sha256=digest(raw), static_elf_bytes=len(raw))


def exchange(invoke, path, summary, requests):
    stream = "".join(item.hex()+"\n" for item in requests)
    need(digest(path.read_bytes()) == summary["static_elf_sha256"], "guest before")
    response = invoke("qemu", str(path), input_text=stream)
    need(digest(path.read_bytes()) == summary["static_elf_sha256"], "guest after")
    lines = response.split("\n")
    need(len(lines) == len(requests)+2 and lines[-2:] == ["HIA_AARCH64 resources 0 0 0 0", ""],
         "complete framed output and zero allocations")
    replies = []
    for line in lines[:-2]:
        need(16 <= len(line) <= 16+16384 and len(line)%2 == 0, "reply shape")
        status, body = int(line[:16],16), bytes.fromhex(line[16:])
        need(line == f"{status:016x}" + body.hex() and
             ((0 < len(body) == status <= 8192) or (not body and status in (REFUSED, EXTENT))),
             "reply status and extent")
        replies.append((status,body))
    summary.setdefault("batches", []).append(dict(requests=len(requests),
            request_sha256=digest(stream.encode()), response_sha256=digest(response.encode()),
            successes=sum(bool(raw) for _,raw in replies),
            refused=sum(code == REFUSED for code,_ in replies),
            abi_extent=sum(code == EXTENT for code,_ in replies)))
    return replies


def replay(batch, front, native, arm, coff, programs, baseline):
    from hepta.hia_agent_assembly import assemble_program

    # The 42 original sources are a locked population. Four renamed exports
    # independently exercise the inline/string COFF boundary and the upper limit.
    renamed = ("G", "Grey_007", "Grey_0007", "G"+"r"*94+"8")
    variants = {symbol: programs["gray8"].replace(b"gray8", symbol.encode()) for symbol in renamed}
    items = list(programs.items()) + list(variants.items())
    requests = [front["request"](source, mode) for _,source in items for mode in range(7)]
    raw = batch("frontend", requests)
    need(all(packet for _,packet in raw), "expected parser successes")
    # The bytes supplied to the second guest come solely from the first one.
    # The reference serializer is only called after both batches have finished.
    packets = [packet for _,packet in raw]
    results = [value for _,value in batch("emitter", packets)]
    need(all(results), "expected emitter successes")
    source_trace, text_trace, package_trace = sha256(), sha256(), sha256()
    inputs, records = {}, []
    for i,(name,source) in enumerate(items):
        core = assemble_program(source)
        symbol = core.as_dict()["functions"][0]["name"]
        reference = native["serialize"](core)
        start = i*7
        products = results[start:start+7]
        hashes = [digest(x) for x in products]
        for mode in range(7):
            expected = native["package"](reference, mode, symbol) if mode else reference
            data = packets[start+mode]
            need(data == expected, (name, mode, "Core and exported identifier"))
            if i < 42:
                source_trace.update((digest(requests[start+mode])+digest(data)+"\n").encode())
                trace = package_trace if mode else text_trace
                trace.update((digest(data)+hashes[mode]+"\n").encode())
        for target, mode in native["MODES"].items():
            if mode == 5:
                code = coff["read_object"](products[5], 0xaa64, symbol)
                need(coff["read_library"](products[6], symbol) == products[5], (name,"library"))
            else:
                code = arm["extract"](products[mode], target, symbol)
            need(code == products[0], (name,target,"text"))
        row = dict(name=name, source_sha256=digest(source), core_sha256=core.sha256,
                   packet_sha256=digest(reference), result_sha256=hashes)
        if i < 42:
            need(row == baseline["rows"][i], (name,"x86-64 replay identity"))
            inputs[name] = packets[start]
        else:
            need(symbol == name and reference == inputs["gray8"] and products[0] == results[0] and
                 all(products[k] != results[k] for k in range(1,7)), "identifier retention")
        records.append(dict(**row, export=symbol))
    need(source_trace.hexdigest() == front["TRACE"] and text_trace.hexdigest() == native["TRACE"]
         and package_trace.hexdigest() == native["OBJECT_TRACE"], "trace disagreement")
    controls = list(front["negatives"](programs))
    answers = batch("frontend", [data for _,data,_ in controls])
    downstream, refusals = [], []
    for (label, data, stage), (status, payload) in zip(controls, answers, strict=True):
        if stage == "backend":
            need(payload and status == len(payload), (label,"unexpected early refusal"))
            downstream.append(payload)
        else:
            expected = EXTENT if label == "oversize" else REFUSED
            need(not payload and status == expected, (label,"wrong parser status",status))
        refusals.append(dict(label=label, stage=stage, input_sha256=digest(data)))
    need(refusals == [{k:r[k] for k in ("label","stage","input_sha256")} for r in baseline["denied"]],
         "negative fixture identity")
    invalid = list(native["negatives"](inputs))
    need(len(controls) == 73 and len(downstream) == 6 and len(invalid) == 265, "control inventory")
    answers = batch("emitter", downstream+[data for _,data in invalid])
    need(all(status == REFUSED and not output for status,output in answers), "backend refusal")
    # Confirm that a declined request did not affect the next call in a live guest.
    for stage, bad, sample, expected in (
            ("frontend", b"broken\n", requests[0], packets[0]),
            ("emitter", b"HIAWRD01", packets[0], results[0])):
        need(batch(stage, [sample,bad,sample]) ==
             [(len(expected),expected), (REFUSED,b""), (len(expected),expected)], "recovery")
    return dict(verified_sources=42, baseline_results=294, baseline_objects=210,
                baseline_libraries=42, frontend_trace_sha256=source_trace.hexdigest(),
                raw_trace_sha256=text_trace.hexdigest(), packaging_trace_sha256=package_trace.hexdigest(),
                renamed_exports=list(renamed), renamed_results=28, source_controls=73,
                frontend_refusals=66, wrapper_extent_refusals=1, emitter_semantic_refusals=6,
                emitter_packet_refusals=265, recovery_sequences=2, records=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    root = parser.parse_args().hepta.resolve(strict=True)
    need(sys.platform == "linux" and sys.flags.isolated and sys.flags.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux -IB")
    front, native, arm, coff, finite, reader, builder, sources, programs, baseline = inventory(root)
    from hepta.clang_capture import run_bounded
    tools = {"clang":locate("clang-21","clang"), "lld":locate("ld.lld-21","ld.lld"),
             "qemu":locate("qemu-aarch64","qemu-aarch64-static")}
    tool_ids = {name:digest(path.read_bytes()) for name,path in tools.items()}
    with TemporaryDirectory(prefix="hia-word-a64-") as temp:
        folder = Path(temp).resolve()
        env = {"LANG":"C", "LC_ALL":"C", "TMPDIR":str(folder), "HOME":str(folder)}

        def invoke(key, *args, input_text=None):
            result = run_bounded([str(tools[key]), *args], cwd=folder, env=env,
                                 input_text=input_text, stdin_limit=2**21, timeout=60,
                                 stdout_limit=2**21, stderr_limit=2**17)
            need(result.returncode == 0 and not result.stderr,
                 (key, "status", result.returncode, result.stderr[:160]))
            return result.stdout

        versions = {name:invoke(name, "--version").splitlines()[0] for name in tools}
        need(versions["qemu"].startswith("qemu-aarch64 version 10.2.1"), "QEMU 10.2.1 required")
        caller = ((finite["runtime_prefix"]("single")+finite["ADAPTER"]).encode("ascii")+
                  pin(HERE / "word_runner.c", CALLER))
        (folder / "caller.c").write_bytes(caller)
        (folder / "link.ld").write_text(finite["LINKER_SCRIPT"], encoding="ascii")
        invoke("clang", *builder["CFLAGS"], "-c", "caller.c", "-o", "caller.o")
        caller_object = digest((folder / "caller.o").read_bytes())
        images = {name:link(folder,name,source,invoke,reader,builder) for name,source in sources.items()}

        def batch(stage, requests):
            path, report = images[stage]
            return exchange(invoke,path,report,requests)

        details = replay(batch,front,native,arm,coff,programs,baseline)
        need(digest((folder / "caller.o").read_bytes()) == caller_object and
             (folder / "caller.c").read_bytes() == caller and
             all(digest(path.read_bytes()) == tool_ids[name] for name,path in tools.items()),
             "test tools changed")
    return dict(schema="hepta.experiment.native-word-a64-qemu.v1", versions=versions,
                tools_sha256=tool_ids, build_driver_sha256=DRIVER, caller_sha256=digest(caller),
                caller_object_sha256=caller_object, x64_references=[INPUT_X,INPUT_FRAMES],
                applications={name:summary for name,(_,summary) in images.items()},
                hosted_hia_object_build=True, c_transport_only=True, emulated_linux_user=True,
                guest_leaf_execution=False, android_loader_tested=False, device_accessed=False,
                installed_release_qualified=False, deployment_authorized=False, **details)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
