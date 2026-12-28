"""Materialize one HIA source-to-static-ELF tool on the bound Android device."""
import argparse
import json
from pathlib import Path
from struct import pack
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compose
from base import cycle, evidence, machine_code, pin, need, canonical, programs
from qualify_static import bootstrap, frozen, device_tools, process_audit, PREPARED
import reference
from device import Case, session
from packet import admit
import wide
import encoding
from hepta.hia_machine_aarch64_elf import write_elf_object


def envelope(start, runtime, source, mode=0):
    return pack("<8s4Q", compose.PREFIX, mode, len(start), len(runtime), len(source))+start+runtime+source


def object_bytes(code):
    return write_elf_object(code, [{"name":"f0","global":True,"offset":0,"size":len(code)}], [])


def image(tmp, key, output, code, row):
    need(pin(output) == row["executable_sha256"] and pin(code) == row["text_sha256"] and
         output[row["text_offset"]:row["rx_bytes"]] == code, "executable identity")
    exe = tmp/key
    with exe.open("xb") as f:
        f.write(output)
    return exe, code, dict(row, key=key)


def link(tmp, batch, raw, linker, objects):
    start, runtime = raw["start.o"], raw["runtime.o"]
    requests, refs = [], {}
    for key, obj in objects.items():
        ref, code, row = reference.expected(start, runtime, obj)
        refs[key] = code, row
        requests.append(Case(key, reference.request(start, runtime, obj), ref))
    outputs = batch(linker, requests)
    return {k:image(tmp, k, outputs[k], *refs[k]) for k in refs}


def install(tmp, batch, raw, seed, raw_source):
    unit = admit(raw_source)
    text = machine_code(unit)
    roles = ("reader", "compiler", "writer", "linker")
    initial = bootstrap(tmp, raw, seed)
    engines = link(tmp, batch, raw, initial, {k:raw[k+".o"] for k in roles})
    task = "native0"
    packet = batch(engines["reader"], [Case(task, unit.raw, unit.packet)])[task]
    code = batch(engines["compiler"], [Case(task, packet, text)])[task]
    objects = cycle.objects.package(batch, engines["writer"], {task:code})
    need(objects[task] == object_bytes(text), "initial object")
    result = link(tmp, batch, raw, engines["linker"], objects)[task]
    need(result[1] == text, "actual ARM64 text")
    return result


def stages(start, runtime, source, *, edited=False):
    unit = wide.admit(source)
    text = encoding.reference(unit, edited=edited)
    obj = object_bytes(text)
    exe, code, row = reference.expected(start, runtime, obj)
    need(code == text, "retained text")
    return (exe, unit.packet, code, obj), row


def check(tmp, batch, raw, prior, key, source, *, edited=False):
    start, runtime = raw["start.o"], raw["runtime.o"]
    outputs, row = stages(start, runtime, source, edited=edited)
    inputs = [Case(label, envelope(start, runtime, source, mode), outputs[mode])
              for mode, label in ((1, "reader"), (2, "compiler"), (3, "writer"), (0, key))]
    actual = batch(prior, inputs)
    return image(tmp, key, actual[key], actual["compiler"], row)
