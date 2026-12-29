# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Continue a completed cold_word.sh replay through native tools and final A64 calls."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
COLD = "1abbe9103a07413ec24d38f84bc797a4a39aadeb1262e71f698f81c59434dc79"
CALLER = "230f3d1a11bba6d20acdf6cfa405d78f75b7fc2f97fb195ce87be95432cca86f"
MANIFEST = "de0e350aeed55e4ff269ddacece80f773b808adfa24b4c4e40c391db8af81c39"
RECEIPTS = "54cfd65a32c61284897151627a2c72f54a3bc13bc99cacd027a99b1ec7d07b85"
WITNESS = ("031c081485c3cdb029afc3a82aff7230dfc7ea36ac749de7a8addb9551b04d1c",
           "f815f2b538eabab7f1c3f54b889b939f0565db1f48e778f4351b709bc1486a93",
           "43997b99f587df677f2aa246250ff144e57eef4afd6e59253cd816879269963d")


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 1 << 22, path.name)
    raw = path.read_bytes()
    need(digest(raw) == expected, "changed "+path.name)
    return raw


def module(name, expected):
    path = HERE / name
    pinned(path, expected)
    return runpy.run_path(str(path))


def products(directory):
    """Read bytes once. Paths come only from the pinned published manifest."""
    manifest = pinned(HERE/"cold_expected_products.sha256", MANIFEST)
    need(pinned(directory/"products.sha256", MANIFEST) == manifest, "cold product manifest")
    result = {}
    for line in manifest.decode("ascii").splitlines():
        identity, name = line.split("  ")
        path = Path(name)
        need(not path.is_absolute() and ".." not in path.parts and name not in result and
             not (directory/path).parent.is_symlink(), "manifest paths")
        result[name] = pinned(directory/path, identity)
    need(len(result) == 73 and digest(result["receipts.txt"]) == RECEIPTS, "cold observations")
    return result


def executable(folder, name, data):
    path = folder/name
    with path.open("xb") as stream:
        stream.write(data)
    path.chmod(0o500)
    need(path.read_bytes() == data, "private executable")
    return path


class Native:
    """Raw x86-64 tool stdin/stdout. Adapt status 2 to the private refusal row."""
    def __init__(self, folder, images, expected):
        need(set(images) == set(expected) == {"frontend", "emitter"}, "two tools")
        self.folder, self.images = folder, images
        self.paths, self.first, self.calls = {}, {}, []
        for role, data in images.items():
            need(digest(data) == expected[role] and data[:7] == b"\x7fELF\x02\x01\x01" and
                 unpack_from("<HH", data, 16) == (2, 62), "required x86-64 ELF "+role)
            self.paths[role] = executable(folder, "x64-"+role, data)

    def run(self, key, item):
        path = self.paths[key]
        need(len(item) <= 65536 and path.read_bytes() == self.images[key], "native input")
        p = subprocess.run([str(path)], cwd=self.folder, input=item, capture_output=True,
                           env={"LC_ALL": "C", "LANG": "C"}, timeout=15)
        out = p.stdout
        need(not p.stderr and path.read_bytes() == self.images[key] and
             ((p.returncode == 2 and not out) or (p.returncode == 0 and 0 < len(out) <= 8192)),
             (key, digest(item), p.returncode, len(out)))
        self.calls.append((key, p.returncode))
        return out

    def execute(self, key, lines):
        # Each request starts a separate, pinned HIA selfhost_exec product.
        need(lines.endswith(b"\n"), "corpus framing")
        items = [bytes.fromhex(x.decode("ascii")) for x in lines[:-1].split(b"\n")]
        results = [self.run(key, item) for item in items]
        self.first.setdefault(key, results)
        return b"".join((f"{len(raw) if raw else 0xffffffff:016x}"+raw.hex()+"\n").encode("ascii")
                        for raw in results)


def fixtures(root, front, native):
    win = module("trial_windows.py", native["TRIAL"])
    trial, matrix, windows, arm, coff = win["setup"](root)
    programs = list(win["sources"](trial, matrix))
    need(len(programs) == 42 and programs[0][0] == "gray8", "word inventory")
    wrong = programs[0][1].replace("const 32640", "const 32639")
    need(digest(wrong.encode("ascii")) == WITNESS[0] and
         front["request"](wrong.encode("ascii"), 0) == wrong.encode("ascii"), "rounding control")
    programs.append(("wrong_rounding", wrong, None, [([32640], 0)]))
    return programs, windows


def cases(programs):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    for name, text, pin, items in programs:
        core = assemble_program(text)
        need(pin is None or core.sha256 == pin, "retained core")
        fn, = core.as_dict()["functions"]
        widths = [int(p["type"][1:]) for p in fn["params"]]
        returned = int(fn["returns"][0][1:])
        for values, expected in items:
            need(0 <= expected < 1 << returned and len(values) == len(widths) and
                 all(0 <= n < 1 << w for n, w in zip(values, widths, strict=True)) and
                 execute_program(core, fn["name"], values)["result"] == expected, name)
        if name == "gray8":
            need(([32640], 1) in items, "positive rounding witness")
        yield name, core, widths, items


def leaf_test(folder, qemu, caller, programs, windows, texts):
    from hepta.clang_capture import run_bounded
    leaves, calls, rows = {}, [], []
    for (name, core, widths, items), raw in zip(cases(programs), texts, strict=True):
        label = "leaf"+str(len(leaves))
        expected = windows["emit"](core, target=caller["ANDROID"])
        need(expected.text_bytes == raw, (name, "reference A64 code"))
        leaves[label] = raw
        calls.extend((label, widths, values, result) for values, result in items)
        rows.append(dict(name=name, core_sha256=core.sha256, inputs=len(items), text_sha256=digest(raw)))
    values = b"".join(pack("<Q", row[-1]) for row in calls)
    need(len(leaves) == 43 and len(calls) == 1932 and digest(values[:1917*8]) == caller["EXPECTED"],
         "original 40 and expanded 42 fixtures plus one control")
    image = caller["caller"](leaves, calls)
    guest = executable(folder, "arithmetic.elf", image)
    proc = run_bounded([str(qemu), str(guest)], cwd=str(folder), env={"LC_ALL":"C", "LANG":"C"},
                       timeout=30, stdout_limit=65536, stderr_limit=65536)
    data = proc.raw_stdout
    need(proc.returncode == 0 and not proc.raw_stderr and guest.read_bytes() == image and
         len(data) == len(calls)*32 and all(65 <= digit <= 80 for digit in data), "guest capture")
    for i, (label, _, _, expected) in enumerate(calls):
        for high in (0, 1):
            offset = 32*i + 16*high
            actual = sum((digit-65) << (4*j) for j, digit in enumerate(data[offset:offset+16]))
            need(actual == expected, (label, i, high, actual, expected))
    need(digest(data[:1917*32]) == caller["OUTPUT"], "retained 40-program transcript")
    return dict(elf_sha256=digest(image), elf_bytes=len(image), output_sha256=digest(data),
                output_bytes=len(data), original_output_sha256=caller["OUTPUT"],
                reference_sha256=digest(values[:-8]), inputs=1931, calls=3862, control_inputs=1,
                control_calls=2, wrong_rounding=dict(input=32640, reference=1, observed_wrong=0),
                both_clean_and_high_registers=True, cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--text-only", type=Path, required=True, help="completed cold_word.sh directory")
    args = parser.parse_args()
    need(sys.platform == "linux" and os.uname().machine == "x86_64" and sys.flags.isolated and
         sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux x86-64 -IB")
    root = args.hepta.resolve(strict=True)
    files = products(args.text_only.resolve(strict=True))
    cold, caller = module("bootstrap_cold.py", COLD), module("emulate.py", CALLER)
    base = module("bootstrap_word.py", cold["BASE"])
    frames = module("emulate_frames.py", base["FRAMES"])
    locks = json.loads(pinned(HERE/"bootstrap_cold_pins.json", cold["PINS"]))
    pinned(root/"hepta/clang_capture.py", caller["CAPTURE"])
    sys.path.insert(0, str(root))
    ref = module("bootstrap_reference.py", base["REFERENCE"])
    _, layout, encoding = cold["comparison_modules"](root, base, ref, locks["files"])
    sources, authors, workload = cold["inputs"](root, base, locks)
    front, native, arm, coff, programs, baseline = workload
    need({row["status"] for row in baseline["denied"]} == {2}, "original exit status")
    items, windows = fixtures(root, front, native)
    need([(k, text.encode("ascii")) for k, text, _, _ in items[:-1]] == list(programs.items()),
         "fixture order")
    refs = {role: cold["cold_reference"](ref["admit"](sources[role]), layout, encoding,
                                          locks["roles"][role])
            for role in ("cold", "cross_compiler", "frontend", "emitter")}
    command = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
    need(command, "existing QEMU AArch64 required")
    qemu = Path(command).absolute()

    with TemporaryDirectory(prefix="hia-word-products-") as tmp:
        folder = Path(tmp).resolve()
        q = cold["Qemu"](folder, qemu, refs)
        c3 = q.add("retained", "cold", files["images/c3"])
        compiler = cold["build"](q, c3, "new", "cross_compiler", sources["cross_compiler"])
        images = {key: q.returned(compiler, files["outputs/"+key+".compact"]) for key in authors}
        expected = dict(frontend=front["EXECUTABLE"], emitter=native["EXECUTABLE"])
        x = Native(folder, images, expected)
        prior = {key: q.add("retained", key, files["images/"+key]) for key in authors}
        repeated = base["application"](q, frames, prior, *workload)
        checked = base["application"](x, frames, {k:k for k in authors}, *workload)
        need(repeated == checked, "native and emulated application transcripts")
        for mode in range(7):
            need(files[f"outputs/source.{mode}"] == front["request"](programs["gray8"], mode) and
                 files[f"outputs/packet.{mode}"] == x.first["frontend"][mode] and
                 files[f"outputs/product.{mode}"] == x.first["emitter"][mode], "original gray8 bytes")
        wrong = items[-1][1].encode("ascii")
        packet = x.run("frontend", wrong)
        control = x.run("emitter", packet)
        need(tuple(map(digest, (wrong, packet, control))) == WITNESS, "rounding control changed")
        counts = {key: {str(status): x.calls.count((key, status)) for status in (0, 2)} for key in authors}
        need(counts == {"frontend":{"0":331, "2":68}, "emitter":{"0":325, "2":272}}, counts)
        # Preserve the cold text-only product itself as the first leaf.
        texts = [files["outputs/product.0"], *x.first["emitter"][7:42*7:7], control]
        arithmetic = leaf_test(folder, qemu, caller, items, windows, texts)
        audit = q.finish()
    return dict(schema="hepta.experiment.cold-word-execution.v1",
                original_manifest_sha256=MANIFEST, original_receipts_sha256=RECEIPTS,
                original_products_checked=len(files), original_gray8_modes_compared=7,
                cold_driver_sha256=COLD, caller_sha256=CALLER, native_x64_tools=expected,
                native_x64_exit_counts=counts, native_x64_processes=len(x.calls),
                x64_tool_input_per_process=1, application=checked, emulated_application=repeated,
                tool_emulation=audit, emulated_leaf_batch=arithmetic,
                native_x64_tools_executed=True, native_x64_arithmetic=False,
                shared_a64_text_executed_under_linux_user=True, public_linux_a64_objects=False,
                android_loader=False, apple_loader=False, windows_loader=False,
                host_comparison_encoders=True, host_leaf_caller_encoder=True, external_linker=False,
                device_accessed=False, production_selection=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
