# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise reciprocal AArch64 and x86-64 HIA builds for the fixed word tools."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
V2 = "3d40f6b75296deafd7933050cf62530071dafcbc7c0e247306d5cb54eeb65467"
PINS = "9fe08772d26d8a907153d65b5e9e327c1f4fc33124b249c7185ff0f5788da760"
QUALIFY = {
    "qualify_hia_selfhost.py": "4ecf8bc5029dc2ee6c64bb359deca1a8e3103c5a39e281427c7b04ea4879a80e",
    "hia_selfhost_child.py": "66322d5eee4d5d853df778ce67c1da8c6cf95b2c2e9ebb7d682b98da7498cf23",
    "hia_selfhost_cases.py": "abaef65d2d979ff8f8f67b0a233c6e63db995026ca6130178ded66e7f6d141be",
    "hia_selfhost_names.py": "ffb3aaec6ba5c779e406bda7a647d288fbdf2a64c54d0260be4998da1ec78c3a",
    "hia_selfhost_contract.py": "318fb2964288a58cb711eecc6a1ddebd1fa24faecd4557f380301ec6d2028b06",
}
ROLES = ("reader", "reduced", "writer", "normalizer", "indenter", "cross_compiler", "quotient")
WORDS = ("frontend", "emitter")
INPUTS = ROLES + WORDS + ("original_reader", "original_compiler", "compiler")
LIMIT = 1 << 20


def digest(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def successors(block):
    t = block["term"]
    return [t] if t["op"] == "jump" else [t["then"], t["else"]] if t["op"] == "branch" else []


def layout(original, reduced):
    """Check the exact local rewrite and its incoming-value invariant on verified SSA."""
    doc = deepcopy(original.doc)
    fn = doc["functions"][1]
    need(fn["name"] == "f1", "checked parser function")
    before = {block["id"]: block for block in fn["blocks"]}
    after = {b["id"]: b for b in reduced.doc["functions"][1]["blocks"]}
    drop = {"b7": 1258, "b10": 1261, "b11": 1262, "b14": None}
    region = {"b6", "b9"} | set(drop)
    entries = set()

    # v84 = v58 + 40 modulo 2**64. On every internal edge the source
    # passes slots 4 and 15 unchanged. This includes the loop back-edge.
    def operation(op, name, args, attrs):
        return dict(op=op, args=args, attrs=attrs, out=[dict(name=name, type="u64")])

    origin = before["b5"]["ops"]
    need(origin[-4:-2] == [operation("const", "v83", [], {"value": 40}),
                            operation("int.add.wrap", "v84", ["v58", "v83"], {})], "offset definition")
    for label, block in before.items():
        for edge in successors(block):
            target = edge["target"]
            if target in region:
                need(label == "b5" or label in region, "unexpected source block")
                names = ["v58", "v84"] if label == "b5" else [block["params"][k]["name"] for k in (4, 15)]
                need([edge["args"][k] for k in (4, 15)] == names, "offset transfer")
                entries.add((label, target))
    need(entries == {("b5", "b6"), ("b5", "b7"), ("b6", "b7"), ("b7", "b9"), ("b9", "b10"),
                     ("b10", "b11"), ("b11", "b14"), ("b14", "b10")}, "edge inventory")
    edges = 0
    for block in before.values():
        for edge in successors(block):
            if edge["target"] in drop:
                need(len(edge["args"]) == 17, "original edge arity")
                edge["args"].pop(15)
                edges += 1
    for label, fresh in drop.items():
        block = before[label]
        need(len(block["params"]) == 17, "original block arity")
        removed = block["params"].pop(15)
        need(removed["type"] == "u64", "offset type")
        if fresh is not None:
            const = "v"+str(fresh)
            args = [block["params"][4]["name"], const]
            block["ops"][:0] = [operation("const", const, [], {"value": 40}),
                                operation("int.add.wrap", removed["name"], args, {})]
        else:
            # The old b14 only forwarded the removed parameter to b10.
            need(('"'+removed["name"]+'"') not in json.dumps(block), "dead b14 argument")
        need(block == after[label], "reconstruction "+label)
    width = max(len(b["params"]) for f in reduced.doc["functions"] for b in f["blocks"])
    need(edges == 6 and width == 16 and doc == reduced.doc, "only the four reviewed blocks and six edges")
    return dict(function="f1", checked_transfers=len(entries), changed_parameters=len(drop),
                changed_edges=edges, recomputations=3, unchanged_u64_increment=40,
                maximum_block_arity=width)


def reduced_unit(base, ref, units, locks):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    expected = locks["aarch64"]
    raw = base["pin"](HERE/"word_compiler16.hepta", expected["source_sha256"])
    unit = ref["admit"](raw)
    proof = layout(units["compiler"][0], unit)
    code = ref["reference"](unit)
    obj = write_elf_object(code, [{"name": "f0", "global": True, "offset": 0, "size": len(code)}], [])
    observed = dict(source_sha256=digest(raw), bytes=len(raw), packet=len(unit.packet),
                    packet_sha256=digest(unit.packet), text=len(code), text_sha256=digest(code),
                    object=len(obj), object_sha256=digest(obj))
    need(observed == expected, "16-argument compiler identity")
    units["reduced"] = unit, code, obj
    return dict(**observed, core_sha256=unit.core, rows=unit.rows), proof


class Native:
    """Invoke only seven pinned raw images via the repository qualification child."""
    def __init__(self, folder, root, base, locks, blobs):
        for name, pin in QUALIFY.items():
            base["pin"](root/"tools"/name, pin)
        from tools import qualify_hia_selfhost as api
        need(api.ROOT == root and api.CHILD == root/"tools/hia_selfhost_child.py" and
             api.NATIVE_OBSERVER is None, "pinned qualification owner")
        self.invoke = api.invoke
        self.dir, self.images, self.calls = folder, {}, []
        for role in ROLES:
            expected = locks["x64"][role]
            data = blobs[role]
            need(len(data) == expected["size"] and digest(data) == expected["sha256"],
                 (role, "x86-64 qualification image"))
            path = folder/(role+".flat")
            with path.open("xb") as stream:
                stream.write(data)
            self.images[role] = path, digest(data)

    def call(self, role, data, refused=False):
        path, image = self.images[role]
        cap, workspace = (590856, 8) if role == "writer" else (LIMIT, LIMIT)
        need(digest(path.read_bytes()) == image and len(data) <= LIMIT, "native invocation input")
        with TemporaryDirectory(dir=self.dir) as private:
            result, buffer = self.invoke(Path(private), "fixed", path, data,
                                         capacity=cap, workspace_size=workspace)
        need(result.get("status") == "returned" and result.get("abi_status") == 0 and
             type(result.get("core_u32")) is int and result["source_unchanged"] is True and
             result["forbidden_compiler_modules_loaded"] == [] and
             result["format"] == "flat-x86-64" and result["image_sha256"] == image and
             result["source_sha256"] == digest(data) and result["output_sha256"] == digest(buffer) and
             result["runner_sha256"] == QUALIFY["hia_selfhost_child.py"] and
             digest(path.read_bytes()) == image and len(buffer) == cap,
             (role, "qualification receipt", result.get("status"), result.get("returncode")))
        status = result["core_u32"]
        if refused:
            need(status == (0xfffffffd if role == "writer" else 0xffffffff), (role, "expected refusal"))
            output = b""
        elif role == "writer":
            length = result["workspace_header"]["0"]
            need(status == 0 and 8 < length <= cap and unpack_from("<Q", buffer)[0] == length-8,
                 "native writer extent")
            output = buffer[:length]
        else:
            need(0 < status <= cap, (role, "native status", status))
            output = buffer[:status]
        self.calls.append(dict(role=role, image_sha256=image, input_sha256=digest(data),
                               output_sha256=digest(output), output_bytes=len(output), core_u32=status,
                               buffer_sha256=digest(buffer)))
        return output


def x64(reference, pin, folder, units, authors, replay, current, conversions, locks):
    """The independent native assembler qualifies each emulation-produced image."""
    blobs = {}
    expected = {}
    for role in ROLES+WORDS:
        if role in WORDS:
            source = authors[role]
            product = conversions["g4", role][1]
        else:
            source = units[role][0].raw
            locked = locks["x64"][role]
            need(digest(source) == locked["source_sha256"], "x86-64 source")
            product = replay.execute(current["cross_compiler"], source)
            need(len(product) == locked["size"] and digest(product) == locked["sha256"],
                 (role, "x86-64 cross product"))
            blobs[role] = product
        need(digest(reference.read_bytes()) == pin, "reference assembler before")
        run = subprocess.run([str(reference)], cwd=folder, input=source, capture_output=True, timeout=60,
                             env={"LANG": "C", "LC_ALL": "C"})
        need(run.returncode == 0 and not run.stderr and run.stdout == product and
             digest(reference.read_bytes()) == pin,
             (role, "reference assembler", run.returncode, len(run.stdout), digest(run.stdout)))
        expected[role] = dict(source_sha256=digest(source), size=len(product), sha256=digest(product))
    return blobs, expected


def compare_hosts(native, units, current, replay, reference, authors, conversions):
    # Both the original and the 32-tag compiler exceed the 16-argument x64
    # limit. These two declines are required before the narrower control.
    for role in ("original_compiler", "compiler"):
        native.call("cross_compiler", units[role][0].raw, refused=True)
    rebuilt = {}
    for role in ROLES:
        output = native.call("cross_compiler", units[role][0].raw)
        need(output == reference[role], (role, "native x86-64 rebuild"))
        rebuilt[role] = output
    numbered = {}
    for role in WORDS:
        compact = native.call("normalizer", authors[role])
        output = native.call("cross_compiler", compact)
        canonical = native.call("indenter", compact)
        need((compact, output, canonical) == conversions["g4", role], (role, "two-way conversion"))
        numbered[role] = canonical
    for a, b in ((0, 1), (123, 4), (2**64-1, 2**63), (2**64-1, 1)):
        need(native.call("quotient", pack("<QQ", a, b)) == pack("<Q", a//b), "native quotient")
    packet = replay.execute(current["reader"], units["reduced"][0].raw)
    need(packet == units["reduced"][0].packet and
         replay.execute(current["compiler"], packet) == units["reduced"][1],
         "older AArch64 compiler can also build its narrower successor")
    return rebuilt, numbered


def binary(replay, runner, stage, role, obj):
    """Reuse the existing single-message startup, under a distinct source identity."""
    from hepta.object_symbols import inspect_object_symbols
    key = stage+"-"+role
    direct, fixups = replay.read(obj)
    symbols = inspect_object_symbols(obj, "ELF64", 183)
    need(stage in ("a5", "a6") and role in ("normalizer", "indenter", "cross_compiler") and key not in replay.images and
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


def build_a64(replay, runner, units, numbered, stage, call):
    products, linked = {}, {}
    for role in INPUTS:
        unit, expected_text, expected_obj = units[role]
        source = numbered[role] if role in WORDS else unit.raw
        packet = call("reader", source)
        need(packet == unit.packet, (stage, role, "packet"))
        text = call("reduced", packet)
        need(text == expected_text, (stage, role, "AArch64 text"))
        envelope = pack("<8s7Q", b"HIA64SE1", 1, 2, len(text), 0, 0, 0, 0)+b"f0"+text
        response = call("writer", envelope)
        obj = response[8:]
        need(len(response) >= 8 and unpack_from("<Q", response)[0] == len(obj) and
             obj == expected_obj, (stage, role, "AArch64 object"))
        products[role] = packet, text, obj
        if role in ROLES+WORDS:
            if role in ("normalizer", "indenter", "cross_compiler"):
                linked[role] = binary(replay, runner, stage, role, obj)
            else:
                name = "compiler" if role == "reduced" else role
                linked[name] = replay.link(stage, name, obj)
    need(len(products) == 12 and len(linked) == 9, "emitted vs linked populations")
    return products, linked


def close_cycle(replay, base, v2, runner, units, authors, accepted, previous_pins, history,
                reference, conversions, numbered, second):
    # All nine A5 images now consist of AArch64 objects written by native
    # x86-64 HIA tools rebuilt from the emulated outputs.
    a5, five = build_a64(replay, runner, units, numbered, "a5", second.call)
    outputs = {}
    for role in WORDS:
        converted = v2["executable"](replay, five, authors[role], role, units[role][0],
                                     previous_pins, accepted[role])
        need(converted == conversions["g4", role], (role, "A5 conversion or x86-64 ELF"))
        outputs[role] = converted[2]
    for role in ROLES:
        native = replay.execute(five["cross_compiler"], units[role][0].raw)
        need(native == reference[role], (role, "A5 x86-64 flat image"))

    def call(role, data):
        return replay.execute(five["compiler" if role == "reduced" else role], data)

    a6, six = build_a64(replay, runner, units, outputs, "a6", call)
    need(a5 == a6 and all(replay.images[five[k]] == replay.images[six[k]] for k in five),
         "A5/A6 reproducibility")
    for role in five:
        if role != "compiler":
            need(replay.images[five[role]] == replay.images[history["g4"][role]],
                 (role, "unchanged image differs"))
    need(replay.images[five["compiler"]]["text_sha256"] !=
         replay.images[history["g4"]["compiler"]]["text_sha256"], "expected a different compiler")
    packet = a6["quotient"][0]
    controls = base["controls"](replay, {"g1": history["g1"], "g4": six}, units, packet)
    row = pack("<7Q", 32, 7, 0, 64, 2, 5, 6)
    need(packet.count(row) == 1, "division row")
    for index, value in ((0, 33), (2, 1), (3, 32), (4, 1), (4, 3)):
        bad = [32, 7, 0, 64, 2, 5, 6]
        bad[index] = value
        second.call("reduced", packet.replace(row, pack("<7Q", *bad)), refused=True)
    controls.update(native_malformed_division_packets=5, native_original_compiler_refusals=2)
    evidence = {role: dict(packet_sha256=digest(p), text_sha256=digest(t), object_sha256=digest(o))
                for role, (p, t, o) in a6.items()}
    history.update(a5=five, a6=six)
    return controls, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    args = parser.parse_args()
    root = args.hepta.resolve(strict=True)
    path = HERE/"bootstrap_v2.py"
    need(sys.platform == "linux" and platform.machine().lower() in ("x86_64", "amd64") and
         sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ) and not path.is_symlink() and
         digest(path.read_bytes()) == V2, "clean Linux x86-64 -IB")
    v2 = runpy.run_path(str(path))
    path = HERE/"bootstrap_word.py"
    need(not path.is_symlink() and digest(path.read_bytes()) == v2["BASE"], "prior bootstrap")
    base = runpy.run_path(str(path))
    frames = base["module"]("emulate_frames.py", base["FRAMES"])
    old = base["module"]("emulate_tools.py", frames["DRIVER"])
    front, native, arm, coff, finite, reader, builder, _, programs, baseline = old["inventory"](root)
    seed = args.compiler.resolve(strict=True)
    seed_id = digest(seed.read_bytes())
    need(seed_id in native["SEEDS"] and os.access(seed, os.X_OK), "reviewed X or FRAMES assembler")
    runner = base["module"]("bootstrap_runner.py", base["RUNNER"])
    ref = base["module"]("bootstrap_reference.py", base["REFERENCE"])
    pin = base["pin"]
    previous = json.loads(pin(HERE/"bootstrap_pins.json", base["PINS"]))
    older = json.loads(pin(HERE/"bootstrap_v2_pins.json", v2["PINS"]))
    locks = json.loads(pin(HERE/"bootstrap_pair_pins.json", PINS))
    units, records = base["references"](root, front, native, ref, previous)
    v2["extend"](root, base, ref, older, units, records)
    records["reduced"], rewrite = reduced_unit(base, ref, units, locks)
    need(set(units) == set(INPUTS), "paired corpus")
    authors = dict(frontend=pin(HERE/"word_input.hepta", front["SOURCE"]),
                   emitter=pin(HERE/"native_a64.hepta", native["EMITTER"]))
    accepted = dict(frontend=front["EXECUTABLE"], emitter=native["EXECUTABLE"])
    codec = pin(HERE/"word_frames.hepta", frames["FRAME"])
    with TemporaryDirectory(prefix="hia-word-pair-") as tmp:
        folder = Path(tmp).resolve()
        replay = runner["Replay"](folder, old, frames, finite, reader, builder, codec)
        history, builds, _, conversions = v2["generations"](replay, base, runner, units, older,
                                                            authors, accepted)
        current = history["g4"]
        reference, products = x64(seed, seed_id, folder, units, authors, replay, current, conversions, locks)
        for name in ("x1", "x2"):
            (folder/name).mkdir(mode=0o700)
        first = Native(folder/"x1", root, base, locks, reference)
        rebuilt, numbered = compare_hosts(first, units, current, replay, reference, authors, conversions)
        second = Native(folder/"x2", root, base, locks, rebuilt)
        controls, evidence = close_cycle(replay, base, v2, runner, units, authors, accepted, older,
                                          history, reference, conversions, numbered, second)
        division = base["divide"](replay, frames, history["a6"]["quotient"])
        applications = {s: base["application"](replay, frames, history[s], front, native, arm, coff,
                                                programs, baseline) for s in ("a5", "a6")}
        need(applications["a5"] == applications["a6"], "rebuilt application drift")
        audit = replay.finish()
    return dict(schema="hepta.experiment.word-a64-x64-pair.v1", predecessor_sha256=V2,
                seed_sha256=seed_id, seed=native["SEEDS"][seed_id], pins_sha256=PINS,
                qualification_sha256=QUALIFY, compiler_rewrite=rewrite, sources=records,
                generations=history, bootstrap_builds=builds, x86_64_products=products,
                x86_64_invocations=dict(x1=first.calls, x2=second.calls), matched_a64_objects=evidence,
                linked_each=9, controls=controls, division=division, applications=applications,
                host_core_verification=True, host_seed_objects=True, host_codec_object=True,
                host_startup_encoder=True, host_static_link=True, emulated_aarch64_linux_user=True,
                native_x86_64_linux=True, new_generic_loader=False, x86_64_word_executables_run=False,
                c_compiler_invoked=False, guest_leaf_execution=False, device_accessed=False,
                production_selection=False, general_backend_proved=False, **audit)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
