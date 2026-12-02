"""Construct both cold backends and compare complete native emission and reads.

The original constant-access profile is rebuilt from its retained source.
All five construction inputs are freshly projected by the original four native
roots. Whole images and diagnostics must agree. Separate actual native helper
probes compare complete shared allocations and traps, including short views.
This component suite does not qualify the complete cold chain.
"""
import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import resource
import signal
import struct
import subprocess
import time
import traceback

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_seed_cold_endian_shift_backend as endian
from tools import generate_hia_seed_cold_bulk_word_backend as bulk
from tools.generate_hia_worker_config_json import document
from tools.hia_native_seed_test_support import PINS
from tools.hia_seed_constant_access_controls import cases
from tools.hia_seed_word_reads import PARENTS
from tools.qualify_hia_seed_constant_access import Recorder, memory_call

ROOT = Path(__file__).resolve().parents[1]
PROFILES = (("endian-shift", endian, "seed_cold_endian_shift_backend"),
            ("bulk-word", bulk, "seed_cold_bulk_word_backend"))
INPUTS = (("source_contract_generate", "bulk-word"),
          ("cold_sha256_nonalias", "endian-shift"),
          ("cold_qualification_driver", "bulk-word"),
          ("cold_build_entry", "bulk-word"),
          ("cold_source_bootstrap_entry", "bulk-word"))


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def child_cpu():
    row = resource.getrusage(resource.RUSAGE_CHILDREN)
    return row.ru_utime + row.ru_stime


def qualify(bootstrap, output):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = Recorder(ROOT, bootstrap, output / "construction")
    report = {"schema": "hepta.seed-word-reads.qualification.v1", "scope": __doc__,
              "passed": False, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "qualification_budgets_changed": False,
              "original_four_root_pins": PINS, "target_or_successor_compiler_used": False,
              "pid": os.getpid(), "started_ns": time.time_ns(), "products": {}, "source_pins": {},
              "entry_programs": 0, "diagnostic_controls": 0, "memory_controls": 0,
              "actual_inputs": 0, "actual_native_invocations": 0,
              "actual_native_cpu_seconds": {"original": 0.0, "current": 0.0}, "calls": []}
    captured = {}
    observed = (output / "memory-controls.jsonl").open("x", buffering=1)
    allocations = (output / "memory-allocations.bin").open("xb")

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

    def invoke(tool, raw, *, label, capture=False):
        cpu = child_cpu(); started = time.monotonic_ns()
        result = subprocess.run([str(tool)], input=raw, capture_output=True, timeout=30,
                                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
        elapsed_cpu = child_cpu() - cpu
        row = {"label": label, "tool": str(tool), "input": pin(raw),
               "returncode": result.returncode, "stdout": pin(result.stdout), "stderr": pin(result.stderr),
               "native_child_cpu_seconds": elapsed_cpu, "wall_elapsed_ns": time.monotonic_ns() - started}
        report["calls"].append(row)
        if capture:
            prefix = "observation-" + str(len(report["calls"])).zfill(4)
            publish(prefix + ".input", raw)
            publish(prefix + ".stdout", result.stdout)
            publish(prefix + ".stderr", result.stderr)
            row["raw_prefix"] = prefix
        return result, elapsed_cpu

    save()
    try:
        for name in ("tools/hia_seed_word_reads.py", "tools/qualify_hia_seed_word_reads.py",
                     "tools/qualify_hia_seed_constant_access.py", "tools/hia_seed_constant_access_controls.py",
                     "tools/hia_native_seed_test_support.py",
                     "tools/generate_hia_seed_cold_endian_shift_backend.py",
                     "tools/generate_hia_seed_cold_bulk_word_backend.py"):
            source(name)
        seeds.backend("word")
        tools = {}
        for profile, author, module in PROFILES:
            tools[profile] = {}
            word_phase = endian.word_program() if profile == "endian-shift" else author.program()
            for name, text in (("original", author.constant_program()), ("current", word_phase)):
                if name == "original":
                    assert sha256(text.encode()).hexdigest() == PARENTS[profile]
                wire = render_assembly(document(text, module)).encode()
                if name == "current":
                    # Keep this component's pure-read comparison separate from
                    # the later scalar-spill phase, while binding the complete
                    # checked-in production author independently.
                    production = render_assembly(document(author.program(), module)).encode()
                    assert production == source("examples/hia_bootstrap/" + module + ".hepta")
                publish(profile + "-" + name + ".hepta", wire)
                flat = seeds.compile(wire, "v1")
                publish(profile + "-" + name + ".flat", flat)
                packed = seeds.invoke(seeds.profiles["seed-packer"], b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat)
                tools[profile][name] = publish(profile + "-" + name, packed, executable=True)
            for row in cases(profile):
                publish(profile + "-" + row["name"] + ".wire", row["wire"])
                before = seeds.invoke(tools[profile]["original"], row["wire"])
                after = seeds.invoke(tools[profile]["current"], row["wire"])
                assert before == after, (profile, row["name"])
                report["entry_programs"] += 1
            save(); print("WORD_READ_BACKEND_PASS", profile, flush=True)

        for role, profile in INPUTS:
            raw = source("examples/hia_bootstrap/" + role + ".hepta")
            core = seeds.invoke(seeds.output / "hia-seed-assembly", raw, "--agent-compact")
            wire = seeds.invoke(seeds.output / "hia-seed-projector", b"[" + core + b',"f0",1]')
            publish(role + ".wire", wire)
            before, _ = invoke(tools[profile]["original"], wire, label=role + "-original", capture=True)
            after, _ = invoke(tools[profile]["current"], wire, label=role + "-current", capture=True)
            assert before.returncode == 0 and before.stdout and not before.stderr
            assert (before.returncode, before.stdout, before.stderr) == (after.returncode, after.stdout, after.stderr)
            report["actual_inputs"] += 1
            for repeat in range(5):
                for name in (("original", "current") if repeat % 2 == 0 else ("current", "original")):
                    result, cpu = invoke(tools[profile][name], wire, label=role + "-" + name + "-" + str(repeat))
                    if result.returncode != 0 or result.stderr or result.stdout != before.stdout:
                        publish("unexpected-" + str(len(report["calls"])) + ".stdout", result.stdout)
                        publish("unexpected-" + str(len(report["calls"])) + ".stderr", result.stderr)
                        raise AssertionError((role, name, repeat, "entire original emission differs"))
                    report["actual_native_cpu_seconds"][name] += cpu
                    report["actual_native_invocations"] += 1
            for cut in (0, 1, 8, 16, 63, 64, len(wire) - 1):
                a, _ = invoke(tools[profile]["original"], wire[:cut], label=role + "-original-cut-" + str(cut), capture=True)
                b, _ = invoke(tools[profile]["current"], wire[:cut], label=role + "-current-cut-" + str(cut), capture=True)
                assert (a.returncode, a.stdout, a.stderr) == (b.returncode, b.stdout, b.stderr)
                report["diagnostic_controls"] += 1
            save(); print("WORD_READ_ACTUAL_INPUT_PASS", role, flush=True)

        rng = random.Random(0x574F524452454144)
        for helper, view in (("word", "s"), ("get", "w")):
            images = {}
            for name, text in (("original", endian.constant_program()), ("current", endian.word_program())):
                fn = next(n for n in ast.parse(text).body if n.name == helper)
                probe = f"""def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    index = word_load(s,0)
    value = {helper}({view},index)
    word_store(o,0,value)
    return 0

""" + ast.unparse(fn) + "\n"
                hia = render_assembly(document(probe, "word_read_probe_" + helper)).encode()
                publish(helper + "-probe-" + name + ".hepta", hia)
                flat = seeds.compile(hia, "word")
                publish(helper + "-probe-" + name + ".flat", flat)
                images[name] = NativeHiaJsonImage(flat, sha256(flat).hexdigest())
            controls = []
            for layout in ((64, 192, 320), (64, 64, 64), (64, 68, 67)):
                for index in (0, 1, 7, 17, (1 << 64) - 1):
                    for short_view in range(3):
                        for extent in range(25):
                            sizes = [24, 24, 24]; sizes[short_view] = extent
                            controls.append((index, (*layout, *sizes)))
            for _ in range(64):
                controls.append((rng.choice((rng.randrange(25), (1 << 64) - 8)),
                                 (*[rng.randrange(32, 400) for _ in range(3)], *[rng.randrange(25) for _ in range(3)])))
            for index, views in controls:
                sa, oa, wa, sl, ol, wl = views
                before = bytearray(rng.randbytes(504) + bytes(8))
                struct.pack_into("<Q", before, sa, index)
                expected = bytearray(before)
                at, extent = (sa, sl) if helper == "word" else (wa, wl)
                trap = sl < 8 or index > extent or extent - index < 8 or ol < 8
                if not trap:
                    expected[oa:oa + 8] = before[at + index:at + index + 8]
                outcomes = [memory_call(images[name], bytes(before), views) for name in ("original", "current")]
                assert outcomes[0] == outcomes[1], (helper, index, views)
                status, after = outcomes[0]
                if trap:
                    assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL
                else:
                    assert status == 0
                assert after == bytes(expected), (helper, index, views, "independent allocation")
                offset = allocations.tell()
                allocations.write(struct.pack("<8Q", *views, index, status) + before + after)
                observed.write(json.dumps({"helper": helper, "views": views, "index": index, "status": status,
                    "expected_trap": trap, "before": pin(before), "after": pin(after),
                    "complete_allocation_equal": True, "raw_offset": offset, "raw_record_bytes": 1088},
                    separators=(",", ":")) + "\n")
                report["memory_controls"] += 1
            save(); print("WORD_READ_MEMORY_PASS", helper, len(controls), flush=True)
        assert report["entry_programs"] == 49 and report["diagnostic_controls"] == 35
        assert report["actual_inputs"] == 5 and report["actual_native_invocations"] == 50
        assert report["memory_controls"] == 2378
        for name, raw in captured.items():
            assert (ROOT / name).read_bytes() == raw, name
        report["passed"] = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        allocations.close(); observed.close()
        report["memory_controls_pin"] = pin((output / "memory-controls.jsonl").read_bytes())
        report["memory_allocations_pin"] = pin((output / "memory-allocations.bin").read_bytes())
        report["finished_ns"] = time.time_ns(); save()
    print("NATIVE_WORD_READ_PASS", report["actual_native_cpu_seconds"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.bootstrap, args.output)
