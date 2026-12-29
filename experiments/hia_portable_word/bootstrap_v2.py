# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the same word tools from original v2 on emulated Linux AArch64."""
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
BASE = "0f20a093e64d27670b19fa3100cbf5401d743a482f1d30336fac38524c8287b0"
PINS = "e671a53dc7d3a13e3615d56b51b6601a6e92635996f8c7201c7b2102912f5271"
HELPERS = ("normalizer", "indenter", "cross_compiler")
WORDS = ("frontend", "emitter")


def digest(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def extend(root, base, ref, pins, units, records):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    original = root / "examples/hia_bootstrap"
    paths = dict(normalizer=original/"assembly_v2_frontend.hepta", indenter=HERE/"word_indent.hepta",
                 cross_compiler=original/"selfhost.hepta")
    for role in HELPERS:
        locked = pins["aarch64"][role]
        source = base["pin"](paths[role], locked["source_sha256"])
        unit = ref["admit"](source)
        text = ref["reference"](unit)
        obj = write_elf_object(text, [{"name": "f0", "global": True, "offset": 0, "size": len(text)}], [])
        actual = dict(bytes=len(source), source_sha256=digest(source), packet=len(unit.packet),
                      packet_sha256=digest(unit.packet), text=len(text), text_sha256=digest(text),
                      object=len(obj), object_sha256=digest(obj))
        need(actual == locked, (role, "verified independent reference", actual))
        units[role] = unit, text, obj
        records[role] = dict(**actual, core_sha256=unit.core, rows=unit.rows, author_sha256=digest(source))


def binary(replay, runner, stage, role, obj):
    """Reuse the existing single-message startup, under a distinct source identity."""
    from hepta.object_symbols import inspect_object_symbols
    key = stage+"-"+role
    direct, fixups = replay.read(obj)
    symbols = inspect_object_symbols(obj, "ELF64", 183)
    need(stage in ("g2", "g3", "g4") and role in HELPERS and key not in replay.images and
         symbols["defined"] == {"f0"} and not symbols["undefined"] and not fixups, "private helper ELF")
    replay.save(key+".o", obj)
    guest = replay.folder / (key+".elf")
    replay.tool("lld", "-m", "aarch64linux", "-static", "-z", "noexecstack", "-z",
                "max-page-size=65536", "-T", "binary.ld", key+".o", "binary.o", "-o", guest.name)
    raw = guest.read_bytes()
    entry = replay.old["static_elf"](raw)
    table = replay.builder["addresses"](raw)
    anchors = runner["check_single"](raw, table, entry, replay.callers["binary"], {"f0"})
    _, offset, size = table["f0"]
    need(raw[offset:offset+size] == direct, (key, "link changed HIA text"))
    replay.images[key] = dict(object_sha256=digest(obj), text_sha256=digest(direct), text_bytes=len(direct),
                              call26_sites=0, linked_text_sha256=digest(direct), caller="binary",
                              public=["f0"], static_elf_sha256=digest(raw), static_elf_bytes=len(raw),
                              **anchors)
    return key


def executable(replay, previous, authored, role, unit, pins, accepted):
    """Fork only actual HIA-produced compact v1 to both downstream guests."""
    from hepta.hia_agent_assembly import assemble_program
    compact = replay.execute(previous["normalizer"], authored)
    locked = pins["executables"][role]
    need(len(compact) == locked["compact_size"] and digest(compact) == locked["source_sha256"] and
         assemble_program(compact).sha256 == unit.core, (role, "guest compact Core"))
    x64 = replay.execute(previous["cross_compiler"], compact)
    need(x64[:7] == b"\x7fELF\x02\x01\x01" and unpack_from("<HHI", x64, 16) == (2, 62, 1) and
         len(x64) == locked["size"] and digest(x64) == locked["sha256"] == accepted,
         (role, "cross-produced x86-64 executable identity"))
    numbered = replay.execute(previous["indenter"], compact)
    # The independent host rendering is exclusively a comparator. Never
    # substitute it for the guest reply when passing bytes to the reader.
    need(numbered == unit.raw and assemble_program(numbered).sha256 == unit.core,
         (role, "canonical guest v1"))
    return compact, x64, numbered


def generations(replay, base, runner, units, pins, authors, accepted):
    triple = base["TRIPLE"]
    history = {"g0": {}}
    for role in triple:
        key = "original_"+role if role != "writer" else role
        hosted = runner["seed"](role, units[key][0].raw)
        need(hosted[0].text_bytes != units[key][1], "seed differs from successor")
        history["g0"][role] = replay.link("g0", role, hosted[0].object_bytes, hosted)
    built, conversions, records = {}, {}, []
    for i in range(1, 5):
        stage = "g"+str(i)
        prior = history["g"+str(i-1)]
        now = history[stage] = {}
        names = triple + (HELPERS if i >= 2 else ()) + (base["APPS"] if i >= 3 else ())
        for role in names:
            source = "original_"+role if i == 1 and role != "writer" else role
            unit, expected_text, expected_obj = units[source]
            if role in WORDS:
                converted = executable(replay, prior, authors[role], role, unit, pins, accepted[role])
                conversions[stage, role] = converted
                data = converted[2]
            else:
                data = unit.raw
            packet = replay.execute(prior["reader"], data)
            need(packet == unit.packet, (stage, role, "private SSA"))
            text = replay.execute(prior["compiler"], packet)
            need(text == expected_text, (stage, role, "AArch64 text"))
            envelope = pack("<8s7Q", b"HIA64SE1", 1, 2, len(text), 0, 0, 0, 0)+b"f0"+text
            reply = replay.execute(prior["writer"], envelope)
            obj = reply[8:]
            need(len(reply) >= 8 and unpack_from("<Q", reply)[0] == len(obj) and
                 obj == expected_obj, (stage, role, "ELF64 object"))
            if role in HELPERS:
                now[role] = binary(replay, runner, stage, role, obj)
            else:
                now[role] = replay.link(stage, role, obj)
            built[stage, role] = packet, text, obj
            records.append(dict(stage=stage, source=source, input_sha256=digest(data), output=now[role],
                                from_guest_v2_conversion=role in WORDS,
                                producer_stage="g"+str(i-1)))
    for role in triple+HELPERS+base["APPS"]:
        start = "g3" if role in base["APPS"] else "g2"
        need(built[start, role] == built["g3", role] == built["g4", role] and
             replay.images[history[start][role]] == replay.images[history["g3"][role]] ==
             replay.images[history["g4"][role]], (role, "generation drift"))
    need(len(records) == 27 and built["g1", "writer"] == built["g2", "writer"] and
         all(conversions["g3", role] == conversions["g4", role] for role in WORDS),
         "generation and conversion counts")
    return history, records, built["g4", "quotient"][0], conversions


def checks(replay, history, units, pins, authors, accepted, conversions):
    current = history["g4"]
    original = authors["frontend"]
    for malformed in (b"", b"foo\n", original.replace(b"hia-asm.v2", b"hia-asm.v3"),
                      original.replace(b"const 80", b"const -080")):
        need(malformed != original, "normalizer control drift")
        replay.execute(current["normalizer"], malformed, 61)
    compact, _, numbered = conversions["g4", "frontend"]
    for malformed in (b"", b"v", b"xx\n", compact[:-1], compact+b"\n", numbered, b"h"*262144+b"\n"):
        replay.execute(current["indenter"], malformed, 61)
    for role in WORDS:
        # The old incompatibility remains observable. The strict numbered
        # reader alone cannot consume the compact HIA normalization.
        replay.execute(current["reader"], conversions["g4", role][0], 61)
        actual = executable(replay, current, authors[role], role, units[role][0], pins, accepted[role])
        need(actual == conversions["g4", role], "post-refusal guest conversion")
    raw_x64 = {}
    for role in ("normalizer", "cross_compiler"):
        data = replay.execute(current["cross_compiler"], units[role][0].raw)
        observed = dict(size=len(data), sha256=digest(data))
        need(observed == pins["raw_x64"][role] and not data.startswith(b"\x7fELF"),
             (role, "raw x86-64 payload"))
        raw_x64[role] = observed
    # The x86-64 compiler has its own bounded language. In this fixture it
    # declines both ARM compiler sources, even the original 31-tag version.
    for role in ("original_compiler", "compiler"):
        replay.execute(current["cross_compiler"], units[role][0].raw, 61)
    return dict(normalizer_refusals=4, indenter_refusals=7, compact_reader_refusals=2,
                fresh_conversion_pairs=2, raw_x64=raw_x64, cross_compiler_refusals=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    root = parser.parse_args().hepta.resolve(strict=True)
    path = HERE / "bootstrap_word.py"
    need(sys.platform == "linux" and sys.flags.isolated and sys.flags.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ) and
         not path.is_symlink() and digest(path.read_bytes()) == BASE, "clean Linux -IB")
    base = runpy.run_path(str(path))
    frames = base["module"]("emulate_frames.py", base["FRAMES"])
    old = base["module"]("emulate_tools.py", frames["DRIVER"])
    front, native, arm, coff, finite, reader, builder, _, programs, baseline = old["inventory"](root)
    runner = base["module"]("bootstrap_runner.py", base["RUNNER"])
    ref = base["module"]("bootstrap_reference.py", base["REFERENCE"])
    pin = base["pin"]
    previous = json.loads(pin(HERE/"bootstrap_pins.json", base["PINS"]))
    pins = json.loads(pin(HERE/"bootstrap_v2_pins.json", PINS))
    units, records = base["references"](root, front, native, ref, previous)
    extend(root, base, ref, pins, units, records)
    authors = dict(frontend=pin(HERE/"word_input.hepta", front["SOURCE"]),
                   emitter=pin(HERE/"native_a64.hepta", native["EMITTER"]))
    accepted = dict(frontend=front["EXECUTABLE"], emitter=native["EXECUTABLE"])
    codec = pin(HERE/"word_frames.hepta", frames["FRAME"])
    with TemporaryDirectory(prefix="hia-word-v2-") as tmp:
        replay = runner["Replay"](Path(tmp).resolve(), old, frames, finite, reader, builder, codec)
        history, builds, packet, conversions = generations(replay, base, runner, units, pins,
                                                           authors, accepted)
        controls = base["controls"](replay, history, units, packet)
        controls.update(checks(replay, history, units, pins, authors, accepted, conversions))
        divide = base["divide"](replay, frames, history["g4"]["quotient"])
        runs = {stage: base["application"](replay, frames, history[stage], front, native, arm, coff,
                                           programs, baseline) for stage in ("g3", "g4")}
        need(runs["g3"] == runs["g4"], "application generation drift")
        audit = replay.finish()
    return dict(schema="hepta.experiment.word-a64-bootstrap-v2.v1", base_sha256=BASE, pins_sha256=PINS,
                sources=records, generations=history, builds=builds, fixed_tools=["g2", "g3", "g4"],
                fixed_applications=["g3", "g4"], helper_roles=list(HELPERS), controls=controls,
                cross_executables=pins["executables"], applications=runs, division=divide,
                host_core_verification=True, host_rendering_for_comparison=True,
                tool_v2_conversion_in_hia_guest=True, host_seed_objects=True, host_codec_object=True,
                host_startup_encoder=True, host_static_link=True, c_compiler_invoked=False,
                c_runtime_linked=False, emulated_linux_user=True, x64_results_executed=False,
                guest_leaf_execution=False, device_accessed=False, production_selection=False,
                general_backend_proved=False, **audit)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
