# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise the existing cold ARM64 HIA source on the word tools in Linux QEMU."""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType

HERE = Path(__file__).resolve().parent
BASE = "0f20a093e64d27670b19fa3100cbf5401d743a482f1d30336fac38524c8287b0"
FRONT = "5f1b5ac0a22a36a5567e553f5e8e38949a11cc62dae32649abbf3cdbaf4a2cbd"
PINS = "139c9d86ce44638a03d5a4b9d4be456a55a9bf4d989204c7755f6f0f9c6f7f7e"
V2 = "e671a53dc7d3a13e3615d56b51b6601a6e92635996f8c7201c7b2102912f5271"
PAIR = "9fe08772d26d8a907153d65b5e9e327c1f4fc33124b249c7185ff0f5788da760"
INPUT_X = "1cf878c547569ca9d22d37646731b890d0ff596c5a93bb3e7c7e4076d01b358a"
INPUT_FRAMES = "39e8c3fe34a48591c70341719dd5fef799c3a6b5650fcde31d0d247216ef51f3"
LIMIT = 1 << 20
INVALID = 0xffffffff
NO_SPACE = 0xfffffffe
WORDS = ("frontend", "emitter")


def need(ok, reason):
    if not ok:
        raise AssertionError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def frame(raw, mode=0):
    return pack("<8s4Q", b"HIA64CF1", mode, 0, 0, len(raw))+raw


def comparison_modules(root, base, ref, files):
    """Load the retained pure modules with the narrower word-profile helpers.

    Their bare packet/wide imports require only need, WIDTH, number and pin.
    Bind these explicitly for this load to avoid importing the Android device
    orchestration tree. Word SSA identifiers are limited to 1984 slots.
    """
    for name, expected in files.items():
        base["pin"](root/name, expected)

    def load(key):
        name, = [p for p in files if p.endswith("/"+key+".py")]
        spec = spec_from_file_location("word_cold_"+key, root/name)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    helper = ModuleType("word_profile_helpers")
    helper.need, helper.WIDTH = ref["need"], ref["WIDTH"]
    helper.number, helper.pin = ref["number"], digest
    names = ("packet", "wide", "observer")
    need(all(n not in sys.modules for n in names), "isolated comparison imports")
    try:
        sys.modules["packet"] = sys.modules["wide"] = helper
        sys.modules["observer"] = load("observer")
        return load("interpreter"), load("layout"), load("encoding")
    finally:
        for name in names:
            sys.modules.pop(name, None)


def inputs(root, base, locks):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    source = {}
    for role, path in {
        "cold": root/"experiments/hia_a64_cold/cold.hepta",
        "normalizer": root/"examples/hia_bootstrap/assembly_v2_frontend.hepta",
        "cross_compiler": root/"examples/hia_bootstrap/selfhost.hepta",
        "reader": HERE/"word_reader.hepta",
        "reduced": HERE/"word_compiler16.hepta",
        "writer": root/"experiments/hia_a64_self/writer.hepta",
        "indenter": HERE/"word_indent.hepta",
        "quotient": HERE/"word_divide.hepta",
    }.items():
        source[role] = base["pin"](path, locks["roles"][role]["source_sha256"])
    front = base["module"]("word_input.py", FRONT)
    native = base["module"]("native_a64.py", front["NATIVE"])
    win = base["module"]("trial_windows.py", native["TRIAL"])
    trial, matrix, _, arm, coff = win["setup"](root)
    programs = {name: text.encode("ascii") for name, text, _, _ in win["sources"](trial, matrix)}
    left = json.loads(base["pin"](HERE/"input-X.json", INPUT_X))
    right = json.loads(base["pin"](HERE/"input-FRAMES.json", INPUT_FRAMES))
    seeds = {left.pop("seed_sha256"), right.pop("seed_sha256")}
    need(seeds == set(native["SEEDS"]) and left == right and len(programs) == 42 and
         list(programs) == [r["name"] for r in left["rows"]], "fixed x86-64 workload")
    authors = dict(frontend=base["pin"](HERE/"word_input.hepta", front["SOURCE"]),
                   emitter=base["pin"](HERE/"native_a64.hepta", native["EMITTER"]))
    for role, data in authors.items():
        core = assemble_program(data)
        source[role] = render_assembly(core).encode("ascii")
        need(digest(source[role]) == locks["roles"][role]["source_sha256"] and
             assemble_program(source[role]).sha256 == core.sha256, "independent Core check")
    need(set(source) == set(locks["roles"]), "locked population")
    return source, authors, (front, native, arm, coff, programs, left)


def cold_reference(unit, layout, encoding, row):
    from hepta.hia_machine_aarch64_elf import write_elf_object
    text = encoding.reference(unit)
    image, meta = layout.expected(text)
    obj = write_elf_object(text, [{"name": "f0", "global": True, "offset": 0, "size": len(text)}], [])
    observed = dict(source_sha256=digest(unit.raw), text=len(text), text_sha256=digest(text),
                    executable=len(image), executable_sha256=digest(image))
    need(observed == row and meta["text_offset"] == 8192 and len(unit.packet) <= 858112 and
         image[8192:8192+len(text)] == text, ("cold independent reference", observed))
    return image, unit.packet, text, obj


class Qemu:
    """Use the binary observer that cold.hepta emits, including both text readbacks."""
    def __init__(self, folder, command, references):
        self.folder, self.qemu, self.refs = folder, command, references
        self.env = {"LANG": "C", "LC_ALL": "C", "HOME": str(folder), "TMPDIR": str(folder)}
        self.images, self.calls = {}, []
        self.qemu_id = digest(command.read_bytes())
        version = subprocess.run([str(command), "--version"], cwd=folder, env=self.env,
                                 capture_output=True, check=True, timeout=10)
        self.version = version.stdout.decode("ascii").splitlines()[0]
        need(self.version.startswith("qemu-aarch64 version 10.2.1") and not version.stderr, "QEMU 10.2.1")

    def add(self, generation, role, image):
        key = generation+"-"+role
        need(key not in self.images and image == self.refs[role][0], "checked cold image")
        path = self.folder/(key+".elf")
        with path.open("xb") as stream:
            stream.write(image)
        path.chmod(0o500)
        self.images[key] = (path, digest(image), self.refs[role][2])
        return key

    def batch(self, key, items, cap=LIMIT, area=LIMIT, fill=0, full=False, trap=False):
        path, identity, code = self.images[key]
        need(0 < len(items) <= 32 and 0 <= cap <= LIMIT and 0 <= area <= LIMIT and
             all(0 <= len(data) <= LIMIT for data in items) and 0 <= fill <= 255 and
             (not full or area == 8) and (not trap or len(items) == 1), "bounded batch")
        payload = pack("<I", len(items))+b"".join(
            pack("<5I", len(data), cap, area, fill, int(full))+data for data in items)
        need(digest(path.read_bytes()) == identity, "guest before")
        run = subprocess.run([str(self.qemu), str(path)], input=payload, capture_output=True,
                             cwd=self.folder, env=self.env, timeout=60)
        data = run.stdout
        need(digest(path.read_bytes()) == identity and not run.stderr and data.startswith(code) and
             run.returncode == (86 if trap else 0),
             (key, "cold observer", run.returncode, len(data), run.stderr[:120]))
        answers = []
        # The caller checks the complete private mapping, registers, input
        # and canaries itself. The wire includes code bytes and elapsed ns.
        # Omit unstable timings from the reproducible response transcript.
        transcript = sha256()
        if trap:
            need(data == code, "trap after initial readback with no result")
        else:
            pos = len(code)
            for _ in items:
                status, ns, unchanged = unpack_from("<3Q", data, pos)
                pos += 24
                n = cap+8 if full else status if status <= cap else 0
                result = data[pos:pos+n]
                need(unchanged in (0, 1) and 0 < ns <= 20000000000 and status < 1 << 32 and
                     len(result) == n, (key, "result header"))
                answers.append((status, result))
                transcript.update(pack("<QQQ", status, unchanged, n)+result)
                pos += n
            need(data[pos:] == code, (key, "loaded text after"))
        self.calls.append(dict(guest=key, count=len(items), request_sha256=digest(payload),
                               normalized_results_sha256=transcript.hexdigest(),
                               status=run.returncode, text_readbacks=1 if trap else 2))
        return answers

    def returned(self, key, data):
        (n, result), = self.batch(key, [data])
        need(0 < n == len(result) <= LIMIT, (key, n))
        return result

    def execute(self, key, lines):
        """Adapt the existing six test batches to the cold binary transport.

        Only this host-side corpus adapter constructs the reference hex rows.
        No HIA framing shim or host startup object enters the executable.
        """
        need(lines.endswith(b"\n"), "corpus transport")
        items = [bytes.fromhex(line.decode("ascii")) for line in lines[:-1].split(b"\n")]
        rows = []
        for start in range(0, len(items), 24):
            answers = self.batch(key, items[start:start+24], cap=8192, area=4096)
            for status, result in answers:
                rows.append((f"{status:016x}"+result.hex()+"\n").encode("ascii"))
        return b"".join(rows)

    def finish(self):
        need(digest(self.qemu.read_bytes()) == self.qemu_id and all(digest(p.read_bytes()) == expected
             for p, expected, _ in self.images.values()), "changed emulation tool or guest")
        return dict(qemu=self.version, qemu_sha256=self.qemu_id, executions=self.calls,
                    guest_processes=len(self.calls), guest_calls=sum(r["count"] for r in self.calls),
                    text_readbacks=sum(r["text_readbacks"] for r in self.calls))


def build(guest, compiler, generation, role, raw):
    # Existing compiler modes return executable, SSA, text and object.
    modes = (1, 2, 3, 0)
    results = guest.batch(compiler, [frame(raw, i) for i in modes])
    for mode, (length, data) in zip(modes, results, strict=True):
        need(length == len(data) and data == guest.refs[role][mode],
             (generation, role, "mode", mode, length, digest(data)))
    return guest.add(generation, role, results[-1][1])


def generations(guest, first, sources, authors, pins, fixtures):
    root = guest.add("c0", "cold", first)
    chain = {"c0": {"cold": root}}
    actual = dict(sources)
    for i in range(1, 4):
        generation = "c"+str(i)
        compiler = chain["c"+str(i-1)]["cold"]
        tools = chain[generation] = {}
        for role, source in sources.items():
            if role not in WORDS:
                tools[role] = build(guest, compiler, generation, role, source)
        for j, role in enumerate(WORDS):
            compact = guest.returned(tools["normalizer"], authors[role])
            selected = pins["executables"][role]
            need(len(compact) == selected["compact_size"] and digest(compact) == selected["source_sha256"],
                 "guest v2 normalization")
            binary = guest.returned(tools["cross_compiler"], compact)
            need(len(binary) == selected["size"] and
                 digest(binary) == selected["sha256"] == fixtures[j]["EXECUTABLE"],
                 "guest x86-64 product")
            numbered = guest.returned(tools["indenter"], compact)
            need(numbered == sources[role], "guest numbered source")
            actual[role] = numbered
            tools[role] = build(guest, compiler, generation, role, numbered)
    return chain, actual


def recompile(guest, tools, actual, ref, locks, units, x64):
    """Invoke the narrow reader, compiler and writer built by the cold compiler."""
    from hepta.hia_machine_aarch64_elf import write_elf_object
    results = {}
    for role, raw in actual.items():
        packet = guest.returned(tools["reader"], raw)
        need(packet == units[role].packet, (role, "shared packet"))
        text = guest.returned(tools["reduced"], packet)
        need(text == ref["reference"](units[role]), (role, "narrow compiler"))
        envelope = pack("<8s7Q", b"HIA64SE1", 1, 2, len(text), 0, 0, 0, 0)+b"f0"+text
        (rc, data), = guest.batch(tools["writer"], [envelope], cap=590856, area=8, full=True)
        obj = write_elf_object(text, [{"name": "f0", "global": True, "offset": 0, "size": len(text)}], [])
        need(rc == 0 and unpack_from("<Q", data)[0] == len(obj) and
             unpack_from("<Q", data, 590856)[0] == len(obj)+8 and data[8:8+len(obj)] == obj,
             (role, "narrow writer"))
        observed = dict(source_sha256=digest(raw), bytes=len(raw), packet=len(packet),
                        packet_sha256=digest(packet), text=len(text), text_sha256=digest(text),
                        object=len(obj), object_sha256=digest(obj))
        need(observed == locks[role], (role, "narrow path identity"))
        results[role] = observed
    for role, expected in x64.items():
        source = actual[role]
        flat = guest.returned(tools["cross_compiler"], source)
        need(digest(source) == expected["source_sha256"] and
             len(flat) == expected["size"] and digest(flat) == expected["sha256"],
             (role, "x86-64 raw reference"))
    return results


def controls(guest, tools, sample):
    plain = frame(sample)
    wrong = [b"", plain[:39], b"_"+plain[1:], frame(sample, 4), plain+b"!",
             plain[:16]+pack("<Q", 1)+plain[24:], plain[:24]+pack("<Q", 1)+plain[32:],
             plain[:32]+b"\xff"*8+plain[40:], b"HIA64BN1"+plain[8:]]
    need(guest.batch(tools["cold"], wrong) == [(INVALID, b"")]*len(wrong), "frame controls")
    for cap, area in ((LIMIT-1, LIMIT), (LIMIT, LIMIT-1)):
        need(guest.batch(tools["cold"], [plain], cap=cap, area=area) == [(NO_SPACE, b"")],
             "exact extent control")
    values = (0, 1, 2, 3, 255, 65280, 16646400, (1 << 32)-1, 1 << 32, (1 << 63)-1, 1 << 63, (1 << 64)-1)
    pairs = [(a, b) for a in values for b in values if b]
    for i in range(0, len(pairs), 24):
        chunk = pairs[i:i+24]
        answers = guest.batch(tools["quotient"], [pack("<QQ", a, b) for a, b in chunk], cap=8, area=8)
        need(answers == [(8, pack("<Q", a//b)) for a, b in chunk], "guarded quotient")
    for a in (0, 1, 1 << 63, (1 << 64)-1):
        guest.batch(tools["quotient"], [pack("<QQ", a, 0)], cap=8, area=8, trap=True)
    return dict(invalid_frames=len(wrong), short_buffers=2, quotient_cases=len(pairs), zero_divisor_traps=4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    root = parser.parse_args().hepta.resolve(strict=True)
    path = HERE/"bootstrap_word.py"
    need(sys.platform == "linux" and sys.flags.isolated and sys.flags.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ) and
         not path.is_symlink() and digest(path.read_bytes()) == BASE, "clean Linux -IB")
    command = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
    need(command, "existing QEMU AArch64 user emulator required")
    qemu = Path(command).absolute()
    processes = []

    def audit(event, args):
        if event == "subprocess.Popen":
            need(args[0] == str(qemu), "only the retained emulator may be launched")
            processes.append(True)
        elif event in ("os.exec", "os.spawn", "os.system", "os.posix_spawn", "os.fork"):
            raise AssertionError("unexpected additional host process")

    sys.addaudithook(audit)
    base = runpy.run_path(str(path))
    pin = base["pin"]
    pins = json.loads(pin(HERE/"bootstrap_cold_pins.json", PINS))
    v2 = json.loads(pin(HERE/"bootstrap_v2_pins.json", V2))
    pair = json.loads(pin(HERE/"bootstrap_pair_pins.json", PAIR))
    narrow = json.loads(pin(HERE/"bootstrap_pins.json", base["PINS"]))
    narrow.update(v2["aarch64"], reduced=pair["aarch64"], cold=pins["cold_three_buffer"])
    frames = base["module"]("emulate_frames.py", base["FRAMES"])
    sys.path.insert(0, str(root))
    ref = base["module"]("bootstrap_reference.py", base["REFERENCE"])
    interpreter, layout, encoding = comparison_modules(root, base, ref, pins["files"])
    sources, authors, fixtures = inputs(root, base, pins)
    units = {name: ref["admit"](raw) for name, raw in sources.items()}

    # The first executable comes only from evaluating the pinned HIA unit.
    # Nothing emitted by the independent Python encoder goes to QEMU.
    first, steps = interpreter.evaluate(units["cold"], frame(sources["cold"]))
    need(steps == 22651017, "original interpreter trace length")
    refs = {role: cold_reference(unit, layout, encoding, pins["roles"][role])
            for role, unit in units.items()}
    need(first == refs["cold"][0], "retained cold executable")
    with TemporaryDirectory(prefix="hia-word-cold-") as tmp:
        guest = Qemu(Path(tmp).resolve(), qemu, refs)
        chain, actual = generations(guest, first, sources, authors, v2, fixtures)
        final = chain["c3"]
        earlier = recompile(guest, final, actual, ref, narrow, units, pair["x64"])
        checked = controls(guest, final, sources["quotient"])
        application = base["application"](guest, frames, final, *fixtures)
        audit_results = guest.finish()
    need(len(processes) == audit_results["guest_processes"]+1, "QEMU processes and version query")
    records = {role: dict(**pins["roles"][role], core_sha256=units[role].core,
                          packet_sha256=digest(parts[1]), object_sha256=digest(parts[3]))
               for role, parts in refs.items()}
    return dict(schema="hepta.experiment.word-a64-cold.v1", cold_pins_sha256=PINS,
                interpreter_steps=steps, caller_sha256=digest(layout.entry()), generations=chain,
                guarded=records, narrow=earlier, cold_builds=30, modes_per_build=4,
                flat_x64_comparisons=len(pair["x64"]), x64_executable_comparisons=6,
                controls=checked, application=application, audited_host_launches=len(processes),
                emulated_linux_user=True, host_seed_interpreter=True, host_core_verification=True,
                host_comparison_encoders=True, host_assembly_for_execution=False, external_linker=False,
                host_startup_for_execution=False, c_compiler_invoked=False, host_frame_codec_object=False,
                comparison_hex_rows_reconstructed_on_host=True, guest_leaf_execution=False,
                x64_products_executed=False, device_accessed=False, production_selection=False,
                **audit_results)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
