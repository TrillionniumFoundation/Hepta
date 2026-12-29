# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bootstrap the fixed HIA word-workload tools under Linux AArch64 user emulation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from struct import pack, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FRAMES = "b50e7703cd13271bff82a3fd16dc67ef41d0ee05d5260f824b49ef565310c933"
REFERENCE = "0266a9d1d52b26e8bd54c2aa40578cadbe72f9903a19fc7c783ae956bae4da17"
RUNNER = "23fa6b785b311277eaa6692281302da6cfcd437c6ca47042c7a052d380daecdd"
PINS = "4eebf5acb0292791436bda5a425a27e420452804caea11693330b7412cbdb5d5"
PRIVATE_REFUSALS = "d6f51520d503a047ebd450a9a24d73263633915d3e06036c8b260db8159d3b03"
REFUSED = 0xffffffff
TRIPLE = ("reader", "compiler", "writer")
APPS = ("frontend", "emitter", "quotient")


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def pin(path, expected):
    need(path.is_file() and not path.is_symlink(), path.name)
    raw = path.read_bytes()
    need(digest(raw) == expected, "unexpected bytes "+path.name)
    return raw


def module(name, expected):
    path = HERE / name
    pin(path, expected)
    return runpy.run_path(str(path))


def references(root, front, native, ref, pins):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_machine_aarch64_elf import write_elf_object

    old = root / "experiments/hia_a64_self"
    sources = {}
    for role in TRIPLE:
        key = "original_"+role if role != "writer" else role
        sources[key] = pin(old / (role+".hepta"), pins[key]["source_sha256"])
    for name, role in (("reader", "reader"), ("compiler", "compiler"), ("divide", "quotient")):
        sources[role] = pin(HERE / ("word_"+name+".hepta"), pins[role]["source_sha256"])
    source_ids = {}
    for filename, role, expected in (("word_input.hepta", "frontend", front["SOURCE"]),
                                     ("native_a64.hepta", "emitter", native["EMITTER"])):
        # Use the original v2 emitter with all four checked divisions. No
        # restoring-quotient helper or alternate Android source is used.
        raw = pin(HERE / filename, expected)
        program = assemble_program(raw)
        rendered = render_assembly(program).encode("ascii")
        need(assemble_program(rendered).sha256 == program.sha256, "canonical v1 Core round trip")
        sources[role] = rendered
        source_ids[role] = digest(raw)
    need(set(sources) == set(pins) and sources["emitter"].count(b"int.div.checked(") == 4,
         "fixed source inventory")
    units, records = {}, {}
    for key, source in sources.items():
        unit = ref["admit"](source)
        text = ref["reference"](unit)
        obj = write_elf_object(text, [dict(name="f0", offset=0, size=len(text), **{"global": True})], [])
        observed = dict(source_sha256=digest(source), bytes=len(source),
                        packet=len(unit.packet), packet_sha256=digest(unit.packet),
                        text=len(text), text_sha256=digest(text), object=len(obj), object_sha256=digest(obj))
        need(observed == pins[key], (key, "independent reference or interpreter pin", observed))
        units[key] = unit, text, obj
        records[key] = dict(**observed, core_sha256=unit.core, rows=unit.rows,
                            author_sha256=source_ids.get(key, digest(source)))
    # Count only the full compare/guard/UDIV sequence in executable text.
    sequence = pack("<6I", 0xf100015f, 0x54000081, 0xd2800ac0, 0xd2800bc8, 0xd4000001, 0x9aca0929)
    need(units["quotient"][1].count(sequence) == 1 and units["emitter"][1].count(sequence) == 4,
         "explicit zero guard before each UDIV")
    return units, records


def generations(replay, runner, units):
    def original(role):
        return "original_"+role if role != "writer" else role

    keys = {}
    for role in TRIPLE:
        raw = units[original(role)][0].raw
        hosted = runner["seed"](role, raw)
        need(hosted[0].text_bytes != units[original(role)][1], "seed differs from successor")
        keys[role] = replay.link("g0", role, hosted[0].object_bytes, hosted)
    history = {"g0": keys}
    actual = {}
    builds = []
    for generation in range(1, 5):
        stage = "g"+str(generation)
        built = {}
        for role in TRIPLE + (APPS if generation >= 3 else ()):
            source = original(role) if generation == 1 else role
            unit, expected_text, expected_obj = units[source]
            packet = replay.execute(keys["reader"], unit.raw)
            need(packet == unit.packet, (stage, role, "SSA packet"))
            text = replay.execute(keys["compiler"], packet)
            need(text == expected_text, (stage, role, "AArch64 text"))
            envelope = pack("<8s7Q", b"HIA64SE1", 1, 2, len(text), 0, 0, 0, 0)+b"f0"+text
            response = replay.execute(keys["writer"], envelope)
            obj = response[8:]
            need(len(response) >= 8 and unpack_from("<Q", response)[0] == len(obj) and
                 obj == expected_obj, (stage, role, "complete ELF object"))
            # Only guest outputs reach subsequent guest calls or the linker.
            built[role] = replay.link(stage, role, obj)
            actual[stage, role] = packet, text, obj
            builds.append(dict(stage=stage, source=source, reader=keys["reader"],
                               compiler=keys["compiler"], writer=keys["writer"], output=built[role]))
        history[stage] = keys = built
    for role in TRIPLE+APPS:
        first = "g2" if role in TRIPLE else "g3"
        need(actual[first, role] == actual["g3", role] == actual["g4", role] and
             replay.images[history[first][role]] == replay.images[history["g3"][role]] ==
             replay.images[history["g4"][role]], (role, "fixed point including re-linked images"))
    need(actual["g1", "writer"] == actual["g2", "writer"] and len(builds) == 18, "writer unchanged")
    return history, builds, actual["g4", "quotient"][0]


def controls(replay, history, units, packet):
    old, current = history["g1"], history["g4"]
    probe = units["quotient"][0].raw
    for role in ("emitter", "quotient"):
        replay.execute(old["reader"], units[role][0].raw, 61)
    replay.execute(old["compiler"], packet, 61)
    for op in (b"int.div.wrap", b"int.udiv.checked", b"int.div.checked2"):
        replay.execute(current["reader"], probe.replace(b"int.div.checked", op), 61)
    row = pack("<7Q", 32, 7, 0, 64, 2, 5, 6)
    need(packet.count(row) == 1, "quotient row")
    for index, value in ((0, 33), (2, 1), (3, 32), (4, 1), (4, 3)):
        changed = [32, 7, 0, 64, 2, 5, 6]
        changed[index] = value
        replay.execute(current["compiler"], packet.replace(row, pack("<7Q", *changed)), 61)
    replay.execute(current["writer"], b"", 62)
    short = pack("<8s7Q", b"HIA64SE1", 1, 2, 44, 0, 0, 0, 0)+b"f0"+b"Q"*43
    replay.execute(current["writer"], short, 62)
    return dict(old_grammar_refusals=3, misspelled_operations=3, malformed_division_packets=5,
                invalid_writer_requests=2)


def framed(replay, frames, key, items, expected=None):
    data = b"".join(item.hex().encode("ascii")+b"\n" for item in items)
    response = replay.execute(key, data)
    if expected is not None:
        need(digest(response) == expected, (key, len(items), digest(response)))
    return frames["rows"](response.decode("ascii"), len(items))


def divide(replay, frames, key):
    values = sorted({0, 1, 2, 3, 7, 10, 255, 256, 257, 65280, 16646400, (1 << 64)-1} |
                    {(1 << n)+b for n in (15, 16, 31, 32, 53, 62, 63) for b in (-1, 0, 1)})
    pairs = [(a, b) for a in values for b in values if b]
    inputs = [pack("<QQ", a, b) for a, b in pairs]
    replies = framed(replay, frames, key, inputs)
    need(replies == [(8, pack("<Q", a//b)) for a, b in pairs], "unsigned division semantics")
    for a in (0, 1, 1 << 63, (1 << 64)-1):
        # The guest must refuse the complete operation before a response.
        # AArch64 UDIV itself returns zero for a zero divisor.
        replay.execute(key, pack("<QQ", a, 0).hex().encode("ascii")+b"\n", 86)
    need(framed(replay, frames, key, inputs[-2:]) == replies[-2:], "fresh process after trap")
    return dict(quotient_cases=len(inputs), division_by_zero_traps=4, guest_trap_exit=86,
                probe_trace_sha256=digest(b"".join(src+reply[1] for src, reply in zip(inputs, replies,
                                                                                   strict=True))))


def application(replay, frames, guest, front, native, arm, coff, programs, baseline):
    """Replay the no-C workload at the raw private three-buffer boundary."""
    from hepta.hia_agent_assembly import assemble_program

    checks = list(frames["PAYLOADS"])
    # There is no hosted loan wrapper on f0. Even the oversized request
    # reaches HIA and must receive its own u32 refusal with an empty body.
    checks[2] = PRIVATE_REFUSALS

    def call(role, items):
        return framed(replay, frames, guest[role], items, checks.pop(0))

    names = ("G", "Grey_007", "Grey_0007", "G"+"r"*94+"8")
    items = list(programs.items()) + [(s, programs["gray8"].replace(b"gray8", s.encode())) for s in names]
    requests = [front["request"](source, mode) for _, source in items for mode in range(7)]
    packets = [data for _, data in call("frontend", requests)]
    need(all(packets), "unexpected parser refusal")
    outputs = [data for _, data in call("emitter", packets)]
    need(all(outputs), "unexpected emitter refusal")
    sources, texts, packages = sha256(), sha256(), sha256()
    inputs = {}
    for i, (name, source) in enumerate(items):
        core = assemble_program(source)
        symbol = core.as_dict()["functions"][0]["name"]
        expected = native["serialize"](core)
        offset = i*7
        products = outputs[offset:offset+7]
        for mode, result in enumerate(products):
            packet = packets[offset+mode]
            need(packet == (native["package"](expected, mode, symbol) if mode else expected),
                 (name, mode, "Core input"))
            if i < 42:
                sources.update((digest(requests[offset+mode])+digest(packet)+"\n").encode())
                trace = packages if mode else texts
                trace.update((digest(packet)+digest(result)+"\n").encode())
        for target, mode in native["MODES"].items():
            if mode == 5:
                extracted = coff["read_object"](products[5], 0xaa64, symbol)
                need(coff["read_library"](products[6], symbol) == products[5], "library member")
            else:
                extracted = arm["extract"](products[mode], target, symbol)
            need(extracted == products[0], (name, target, "shared text"))
        if i < 42:
            row = dict(name=name, source_sha256=digest(source), core_sha256=core.sha256,
                       packet_sha256=digest(expected), result_sha256=[digest(x) for x in products])
            need(row == baseline["rows"][i], (name, "x86-64 reference"))
            inputs[name] = packets[offset]
        else:
            need(symbol == name and expected == inputs["gray8"] and products[0] == outputs[0] and
                 all(products[k] != outputs[k] for k in range(1, 7)), "export name")
    need(sources.hexdigest() == front["TRACE"] and texts.hexdigest() == native["TRACE"] and
         packages.hexdigest() == native["OBJECT_TRACE"], "reference identities")

    cases = list(front["negatives"](programs))
    parsed = call("frontend", [data for _, data, _ in cases])
    downstream = []
    for (label, data, stage), result, prior in zip(cases, parsed, baseline["denied"], strict=True):
        need((label, digest(data), stage) == (prior["label"], prior["input_sha256"], prior["stage"]),
             "negative input identity")
        if stage == "backend":
            need(result[1], (label, "early refusal"))
            downstream.append(result[1])
        else:
            need(result == (REFUSED, b""), (label, "private parser status"))
    invalid = [data for _, data in native["negatives"](inputs)]
    need(len(cases) == 73 and len(downstream) == 6 and len(invalid) == 265, "controls")
    need(call("emitter", downstream+invalid) == [(REFUSED, b"")]*271, "backend refusal")
    for role, sample, bad, result in (("frontend", requests[0], b"broken\n", packets[0]),
                                       ("emitter", packets[0], b"HIAWRD01", outputs[0])):
        need(call(role, [sample, bad, sample]) ==
             [(len(result), result), (REFUSED, b""), (len(result), result)], role+" recovery")
    need(not checks, "all six batches")
    return dict(verified_sources=42, baseline_results=294, baseline_objects=210, baseline_libraries=42,
                frontend_trace_sha256=sources.hexdigest(), raw_trace_sha256=texts.hexdigest(),
                packaging_trace_sha256=packages.hexdigest(), renamed_exports=list(names),
                renamed_results=28, frontend_refusals=67, wrapper_extent_refusals=0,
                emitter_semantic_refusals=6, emitter_packet_refusals=265, recovery_sequences=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    root = parser.parse_args().hepta.resolve(strict=True)
    need(sys.platform == "linux" and sys.flags.isolated and sys.flags.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux -IB")
    frames = module("emulate_frames.py", FRAMES)
    old = module("emulate_tools.py", frames["DRIVER"])
    front, native, arm, coff, finite, reader, builder, _, programs, baseline = old["inventory"](root)
    ref = module("bootstrap_reference.py", REFERENCE)
    runner = module("bootstrap_runner.py", RUNNER)
    pins = json.loads(pin(HERE / "bootstrap_pins.json", PINS))
    units, records = references(root, front, native, ref, pins)
    codec = pin(HERE / "word_frames.hepta", frames["FRAME"])
    with TemporaryDirectory(prefix="hia-word-bootstrap-") as tmp:
        replay = runner["Replay"](Path(tmp).resolve(), old, frames, finite, reader, builder, codec)
        history, builds, packet = generations(replay, runner, units)
        refused = controls(replay, history, units, packet)
        division = divide(replay, frames, history["g4"]["quotient"])
        runs = [application(replay, frames, history[stage], front, native, arm, coff, programs, baseline)
                for stage in ("g3", "g4")]
        need(runs[0] == runs[1], "generation-dependent application result")
        audit = replay.finish()
    return dict(schema="hepta.experiment.word-a64-bootstrap.v1", sources=records, builds=builds,
                generations=history, fixed_triple=["g2", "g3", "g4"], fixed_applications=["g3", "g4"],
                pins_sha256=PINS, reference_sha256=REFERENCE, runner_sha256=RUNNER, frames_sha256=FRAMES,
                codec_source_sha256=frames["FRAME"], x64_references=[old["INPUT_X"], old["INPUT_FRAMES"]],
                controls=refused, division=division, applications=dict(g3=runs[0], g4=runs[1]),
                host_core_verification=True, host_v2_to_v1=True, host_seed_objects=True,
                host_codec_object=True, host_startup_encoder=True, host_static_link=True,
                c_compiler_invoked=False, c_runtime_linked=False, emulated_linux_user=True,
                guest_leaf_execution=False, device_accessed=False, production_selection=False,
                general_backend_proved=False, **audit)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
