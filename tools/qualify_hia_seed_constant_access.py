"""Native constant-address lowering: entries, traps, aliases and full SHA state.

Both parent and current backends are constructed from HIA through the four
unchanged native seed roots.  Numeric reference wires have independent expected
results.  Every probe compares the entire shared allocation, including partial
writes before a trap.  SHA checks compare all 1184 state bytes, all output bytes
and the return value after every invocation, then use an independent digest.
These finite component checks do not qualify the complete traced cold chain.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import random
import resource
import signal
import struct
import time
import traceback

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tools import generate_hia_seed_cold_endian_shift_backend as endian
from tools import generate_hia_seed_cold_bulk_word_backend as bulk
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_cold_sha_alias import document as sha_document
from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools.hia_seed_constant_access_controls import cases

ROOT = Path(__file__).resolve().parents[1]
PROFILES = (("endian-shift", endian, "seed_cold_endian_shift_backend"),
            ("bulk-word", bulk, "seed_cold_bulk_word_backend"))


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


class Recorder(NativeSeeds):
    def invoke(self, tool, raw, *args):
        prefix = self.output / ("call-" + str(len(self.calls)).zfill(3))
        prefix.with_suffix(".input").write_bytes(raw)
        result = super().invoke(tool, raw, *args)
        prefix.with_suffix(".output").write_bytes(result)
        self.save()
        return result


def memory_call(image, before, views):
    shared = mmap.mmap(-1, len(before), flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE)
    shared[:] = before
    address = ctypes.addressof(ctypes.c_char.from_buffer(shared))
    sa, oa, wa, sl, ol, wl = views
    child = os.fork()
    if child == 0:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        # Disable only this test child's dumpability, equally for both images.
        # Linux piped crash handlers otherwise ignore a zero core-file limit.
        if ctypes.CDLL(None, use_errno=True).prctl(4, 0, 0, 0, 0) != 0:
            os._exit(125)
        signal.alarm(3)
        result = image._entry(address + sa, sl, address + oa, ol, address + wa, wl)
        struct.pack_into("<Q", shared, len(before) - 8, result)
        os._exit(0)
    _, status = os.waitpid(child, 0)
    after = shared[:]
    shared.close()
    assert not (os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGALRM)
    assert not (os.WIFEXITED(status) and os.WEXITSTATUS(status) == 125)
    return status, after


def expected_probe(before, views, big_endian):
    sa, oa, wa, sl, ol, wl = views
    expected = bytearray(before)
    if sl < 15:
        return bytes(expected), True
    value = bytes(expected[sa + 7:sa + 15])
    if wl < 13:
        return bytes(expected), True
    expected[wa + 5:wa + 13] = value
    value = bytes(expected[wa + 5:wa + 13])
    if big_endian:
        value = value[::-1]
    if ol < 11:
        return bytes(expected), True
    expected[oa + 3:oa + 11] = value
    expected[wa + 2] = expected[oa + 3]
    struct.pack_into("<Q", expected, len(before) - 8, expected[wa + 2])
    return bytes(expected), False


def qualify(bootstrap, output, corpus_root=None, corpus_manifest=None):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = Recorder(ROOT, bootstrap, output / "construction")
    report = {"schema": "hepta.seed-constant-access.qualification.v1", "scope": __doc__,
              "passed": False, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "qualification_budgets_changed": False,
              "original_four_root_pins": PINS, "target_or_successor_compiler_used": False,
              "pid": os.getpid(), "started_ns": time.time_ns(), "products": {}, "source_pins": {},
              "entry_programs": 0, "entry_controls": 0, "alias_controls": 0,
              "sha_files": 0, "sha_source_bytes": 0, "sha_state_comparisons": 0,
              "sha_native_cpu_ns": {"original": 0, "current": 0}}
    captured = {}
    observed = (output / "controls.jsonl").open("x", buffering=1)
    sha_rows = (output / "sha-files.jsonl").open("x", buffering=1)

    def save():
        seeds.save()
        (output / "qualification.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    def source(name):
        raw = (ROOT / name).read_bytes()
        captured[name] = raw
        report["source_pins"][name] = pin(raw)
        return raw

    def publish(name, raw, executable=False):
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if executable else 0o400)
        report["products"][name] = pin(raw)
        return path

    def compare(images, before, views, expected, trap, detail):
        outcomes = [memory_call(images[name], before, views) for name in ("original", "current")]
        assert outcomes[0] == outcomes[1], detail
        status, after = outcomes[0]
        if trap:
            assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, (detail, status)
        else:
            assert status == 0, (detail, status)
        assert after == expected, (detail, "independent complete allocation")
        observed.write(json.dumps({**detail, "views": views, "before": pin(before), "after": pin(after),
                                   "wait_status": status, "expected_trap": trap,
                                   "whole_allocation_and_expected_equal": True}, separators=(",", ":")) + "\n")

    save()
    try:
        for name in ("tools/hia_seed_constant_access.py", "tools/hia_seed_constant_access_controls.py",
                     "tools/qualify_hia_seed_constant_access.py", "tools/hia_native_seed_test_support.py",
                     "tools/generate_hia_seed_cold_endian_shift_backend.py",
                     "tools/generate_hia_seed_cold_bulk_word_backend.py"):
            source(name)
        seeds.backend("word")  # Original word backend and original native packer.
        for profile, author, module in PROFILES:
            for name, text in (("original", author.original_program()), ("current", author.program())):
                wire = render_assembly(document(text, module)).encode()
                if name == "current":
                    assert wire == source("examples/hia_bootstrap/" + module + ".hepta")
                publish(profile + "-" + name + ".hepta", wire)
                flat = seeds.compile(wire, "v1")
                publish(profile + "-" + name + ".flat", flat)
                packed = seeds.invoke(seeds.profiles["seed-packer"], b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat)
                tool = publish(profile + "-" + name, packed, executable=True)
                seeds.profiles[profile + "-" + name] = tool
            save()
            print("CONSTANT_ACCESS_BACKENDS", profile, flush=True)

        before = bytes((i * 29 + 7) & 255 for i in range(504)) + bytes(8)
        for profile, author, module in PROFILES:
            for row in cases(profile):
                label = profile + "-" + row["name"]
                publish(label + ".wire", row["wire"])
                flats = {name: seeds.invoke(seeds.profiles[profile + "-" + name], row["wire"])
                         for name in ("original", "current")}
                assert (flats["original"] == flats["current"]) == row["original_image_required"], label
                images = {}
                for name, flat in flats.items():
                    publish(label + "-" + name + ".flat", flat)
                    images[name] = NativeHiaJsonImage(flat, sha256(flat).hexdigest())
                for extent in (0, 3, 7, 8, 9, 10, 14, 15, 24):
                    width = 1 if row["code"] == 4 else 8
                    trap = row["index"] + width > extent
                    expected = bytearray(before)
                    if not trap:
                        raw = before[64 + row["index"]:64 + row["index"] + width]
                        value = int.from_bytes(raw, "big" if row["code"] == 25 else "little") & 0xffffffff
                        struct.pack_into("<Q", expected, len(before) - 8, value)
                    compare(images, before, (64, 192, 320, extent, 24, 24), bytes(expected), trap,
                            {"group": "entry", "program": label, "original_image_equal": row["original_image_required"]})
                    report["entry_controls"] += 1
                report["entry_programs"] += 1
            save()

        for profile, author, module in PROFILES:
            big_endian = profile == "endian-shift"
            probe = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    a = word_load(s,7)
    word_store(w,5,a)
    b = word_load(w,5)
    word_store(o,3,b)
    store(w,2,byte(o,3))
    return byte(w,2)
"""
            if big_endian:
                probe = probe.replace("b = word_load(w,5)", "b = word_load_be(w,5)")
            wire = render_assembly(sha_document(probe, "constant_access_probe")).encode()
            publish(profile + "-probe.hepta", wire)
            images = {}
            for name in ("original", "current"):
                flat = seeds.compile(wire, profile + "-" + name)
                publish(profile + "-probe-" + name + ".flat", flat)
                images[name] = NativeHiaJsonImage(flat, sha256(flat).hexdigest())
            rng = random.Random(0xC0A57A17)
            controls = []
            for layout in ((64, 192, 320), (64, 64, 64), (64, 68, 67), (64, 320, 64), (320, 64, 68)):
                for view in range(3):
                    for extent in range(25):
                        sizes = [24, 24, 24]; sizes[view] = extent
                        controls.append((*layout, *sizes))
            for _ in range(64):
                controls.append((*[rng.randrange(32, 400) for _ in range(3)], *[rng.randrange(25) for _ in range(3)]))
            assert len(controls) == 439
            for index, views in enumerate(controls):
                before = rng.randbytes(504) + bytes(8)
                expected, trap = expected_probe(before, views, big_endian)
                compare(images, before, views, expected, trap,
                        {"group": "alias", "profile": profile, "index": index})
                report["alias_controls"] += 1
            save()
            print("CONSTANT_ACCESS_MEMORY_PASS", profile, len(controls), flush=True)

        fallback = seeds.compile(source("examples/hia_bootstrap/cold_sha256_stream.hepta"), "word")
        publish("sha-original-alias-fallback.flat", fallback)
        packer = seeds.compile(source("examples/hia_bootstrap/cold_sha256_alias_packer.hepta"), "word")
        packer = seeds.invoke(seeds.profiles["seed-packer"], b"HIAFLT01" + struct.pack("<Q", len(packer)) + packer)
        packer_path = publish("sha-original-alias-packer", packer, executable=True)
        sha_source = source("examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta")
        images = {}; prefixes = {}
        for name in ("original", "current"):
            fast = seeds.compile(sha_source, "endian-shift-" + name)
            publish("sha-" + name + "-fast.flat", fast)
            packed = seeds.invoke(packer_path, b"HIASHA01" + struct.pack("<2Q", len(fallback), len(fast)) + fallback + fast)
            publish("sha-" + name + ".flat", packed)
            prefixes[name] = packed[:-len(fast)]
            assert prefixes[name].endswith(fallback)
            images[name] = NativeSha256Stream(packed, sha256(packed).hexdigest())
        assert prefixes["original"] == prefixes["current"]
        report["entire_alias_dispatch_and_fallback_unchanged"] = True
        if corpus_manifest is not None:
            corpus_root = Path(corpus_root or ROOT).resolve()
            raw_manifest = Path(corpus_manifest).read_bytes()
            paths = json.loads(raw_manifest)
            assert isinstance(paths, dict) and paths
            report["corpus_manifest"] = pin(raw_manifest)
            report["corpus_root"] = str(corpus_root)
            def corpus():
                for name, expected in sorted(paths.items()):
                    relative = Path(name)
                    assert not relative.is_absolute() and ".." not in relative.parts
                    raw = (corpus_root / relative).read_bytes()
                    assert sha256(raw).hexdigest() == expected, name
                    yield name, raw
        else:
            def corpus():
                for size in (0, 1, 3, 55, 56, 63, 64, 65, 127, 128, 129, 65535, 65536, 65537, 1048576):
                    yield "deterministic-" + str(size), bytes((i * 37 + 19) & 255 for i in range(size))
        for index, (path, raw) in enumerate(corpus()):
            states = {name: ctypes.create_string_buffer(1184) for name in images}
            outputs = {name: ctypes.create_string_buffer(32) for name in images}
            timing = {name: 0 for name in images}
            order = ("original", "current") if index % 2 == 0 else ("current", "original")
            def call(packet, expected):
                source_buffer = ctypes.create_string_buffer(packet, len(packet)); seen = []
                for name in order:
                    begin = time.thread_time_ns()
                    result = images[name]._entry(source_buffer, len(packet), outputs[name], 32, states[name], 1184)
                    timing[name] += time.thread_time_ns() - begin
                    assert result == expected, (path, name, result, expected)
                    seen.append((result, outputs[name].raw, states[name].raw))
                assert seen[0] == seen[1], (path, "complete SHA state")
                report["sha_state_comparisons"] += 1
            call(b"\0", 0)
            for offset in range(0, len(raw), 65536):
                call(b"\1" + raw[offset:offset + 65536], 0)
            call(b"\2", 32)
            assert outputs["original"].raw == sha256(raw).digest(), path
            report["sha_files"] += 1; report["sha_source_bytes"] += len(raw)
            for name in timing: report["sha_native_cpu_ns"][name] += timing[name]
            sha_rows.write(json.dumps({"path": path, "source": pin(raw), "native_cpu_ns": timing,
                                      "complete_state_output_return_equal": True}, separators=(",", ":")) + "\n")
            if index % 100 == 0:
                save(); print("CONSTANT_ACCESS_SHA_PASS", index + 1, flush=True)
        assert report["entry_programs"] == 49 and report["entry_controls"] == 441
        assert report["alias_controls"] == 878
        for name, raw in captured.items():
            assert (ROOT / name).read_bytes() == raw, name
        report["controls_pin"] = pin((output / "controls.jsonl").read_bytes())
        report["sha_files_pin"] = pin((output / "sha-files.jsonl").read_bytes())
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        observed.close(); sha_rows.close()
        report["finished_ns"] = time.time_ns(); save()
    print("NATIVE_CONSTANT_ACCESS_PASS", report["entry_controls"], report["alias_controls"],
          report["sha_files"], report["sha_native_cpu_ns"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--corpus-root", type=Path)
    parser.add_argument("--corpus-manifest", type=Path)
    args = parser.parse_args()
    if args.corpus_root is not None and args.corpus_manifest is None:
        parser.error("--corpus-root requires --corpus-manifest")
    qualify(args.bootstrap, args.output, args.corpus_root, args.corpus_manifest)
