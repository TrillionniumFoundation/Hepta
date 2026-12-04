"""Construct original and independently named inlined-read native frontends.

All source projection, emission and packing use the unchanged four seed roots.
Both old complete frontend ELFs must reproduce their frozen identities before
new products can pass. This is a 240+3 second component gate, not whole cold.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_worker_config_json import document
from tools.hia_front_inline_reads import PARENTS, getter_fast, inline_calls, inverse_calls, pin, selected_role
from tools.hia_native_seed_test_support import NativeSeeds, PINS

EXPECTED = {
    "assembly": {"bytes": 1172649, "sha256": "0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"},
    "projector": {"bytes": 194621, "sha256": "e574dbb1d589aa77da81c61588917281389539e3d6fdbce7488d85abd3e7a059"},
}
SUPPORT = {"bytes": 3887, "sha256": "de616fcd3f1a8b2b1fabb0deb0bbae41b5262e9600eb58f590c93e8903a49359"}
WORK_SECONDS, CLEANUP_SECONDS, CALL_SECONDS = 240, 3, 30


def write_new(path, raw, executable=False):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    assert path.read_bytes() == raw
    return path


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


class CapturedSeeds(NativeSeeds):
    def invoke(self, tool, raw, *args):
        prefix = self.output / ("call-%04d" % len(self.calls))
        write_new(prefix.with_suffix(".input"), raw)
        image = Path(tool).read_bytes()
        row = {"call": len(self.calls), "tool": Path(tool).name, "tool_image": pin(image),
               "args": list(args), "input": pin(raw), "timeout_seconds": CALL_SECONDS,
               "raw_prefix": prefix.name}
        self.calls.append(row); self.save()
        started = time.monotonic_ns()
        process = None; stdout = stderr = b""
        try:
            process = subprocess.Popen([str(tool), *args], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
            try:
                stdout, stderr = process.communicate(raw, timeout=CALL_SECONDS)
            except BaseException:
                process.kill()
                stdout, stderr = process.communicate(timeout=CLEANUP_SECONDS)
                raise
            row["returncode"] = process.returncode
            assert process.returncode == 0 and stdout and not stderr, row
            assert Path(tool).read_bytes() == image
            return stdout
        finally:
            if process is not None:
                row["returncode"] = process.returncode
                row["child_reaped"] = process.returncode is not None
            write_new(prefix.with_suffix(".stdout"), stdout)
            write_new(prefix.with_suffix(".stderr"), stderr)
            row.update(stdout=pin(stdout), stderr=pin(stderr), elapsed_ns=time.monotonic_ns() - started)
            self.save()


def helper_harness(kind, current):
    assert kind in ("readbuf", "mutbuf")
    view = "s" if kind == "readbuf" else "w"
    body = f"""def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    index = word_load(s,0)
    value = get({view},index)
    word_store(o,0,value)
    return 0

def get(w:{kind},index:u64) -> u64:
    return 0
"""
    parent = json.loads(assemble_program(render_assembly(document(body, "frontend_inline_read_probe_" + kind))).canonical_bytes)
    helper = copy.deepcopy(getter_fast(kind)); helper["name"] = "f1"
    assert helper["params"] == parent["functions"][1]["params"]
    assert helper["returns"] == parent["functions"][1]["returns"]
    parent["functions"][1] = helper
    candidate, edits = inline_calls(parent)
    assert len(edits) == 1 and inverse_calls(candidate, parent) == parent
    return render_assembly(candidate if current else parent).encode()


def build(bootstrap, output, expected_head):
    output = Path(output).resolve(); output.mkdir(mode=0o700, exist_ok=False)
    products = output / "products"; products.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.frontend-inline-reads.native-construction.v1", "passed": False,
              "whole_cold_qualified": False, "whole_delivery_qualified": False,
              "performance_claimed": False, "target_compiler_used": False,
              "host_machine_codegen_used": False, "products": {}, "original_reproduced": {}}
    seeds = None; started = time.monotonic_ns()
    previous_alarm, previous_term = signal.getsignal(signal.SIGALRM), signal.getsignal(signal.SIGTERM)
    def deadline(signum, frame):
        raise TimeoutError("fixed 240-second frontend construction work budget or external termination")
    signal.signal(signal.SIGALRM, deadline); signal.signal(signal.SIGTERM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WORK_SECONDS)
    try:
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args]).decode().strip()
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        source_paths = {
            "tools/build_hia_front_inline_reads_native.py", "tools/hia_front_inline_reads.py",
            "tools/generate_hia_front_inline_reads.py", "tools/hia_native_seed_test_support.py",
            "tools/generate_hia_seed_front_bulk.py", "tools/hia_seed_front_hot.py",
            "tools/generate_hia_worker_config_json.py",
            "examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta",
            "examples/hia_bootstrap/seed_backend_filter_packer.hepta",
            "examples/hia_bootstrap/seed_backend_assembly_packer.hepta",
            "examples/hia_bootstrap/evaluate_reference_wire_filter_packer.hepta",
        }
        for role in PARENTS:
            source_paths.update("examples/hia_bootstrap/" + selected + ".hepta"
                                for selected in (role, selected_role(role)))
        captured = {path: (ROOT / path).read_bytes() for path in sorted(source_paths)}
        assert pin(captured["tools/hia_native_seed_test_support.py"]) == SUPPORT
        plan = {"schema": "hepta.hia.frontend-inline-reads.native-construction-plan.v1",
                "source": {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")},
                "source_files": {path: pin(raw) for path, raw in captured.items()},
                "four_original_seed_roots": PINS, "expected_original_products": EXPECTED,
                "work_seconds": WORK_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
                "per_native_call_seconds": CALL_SECONDS,
                "front_order": list(PARENTS), "inlined_read_calls": 876,
                "whole_cold_qualified": False, "performance_claimed": False}
        save(output / "FROZEN-PLAN.json", plan)
        report["source"] = plan["source"]; report["plan"] = pin((output / "FROZEN-PLAN.json").read_bytes())
        seeds = CapturedSeeds(ROOT, Path(bootstrap).resolve(), output / "construction")
        seeds.backend("cold-bulk-word")
        def product(name, raw, executable=False):
            path = write_new(products / name, raw, executable)
            report["products"][name] = pin(raw)
            return path
        def packer(role):
            flat = seeds.compile(captured["examples/hia_bootstrap/" + role + ".hepta"])
            product(role + ".flat", flat)
            image = seeds.invoke(seeds.output / "hia-seed-filter-pack",
                                 b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat)
            return product(role + ".elf", image, True)
        assembly_packer = packer("seed_backend_assembly_packer")
        projector_packer = packer("evaluate_reference_wire_filter_packer")
        for variant in ("original", "current"):
            parts = []
            for index, role in enumerate(PARENTS):
                selected = role if variant == "original" else selected_role(role)
                raw = captured["examples/hia_bootstrap/" + selected + ".hepta"]
                flat = seeds.compile(raw, "cold-bulk-word")
                product(variant + "-part-%02d.flat" % index, flat)
                parts.append(flat)
            assert len(parts) == 10
            inner_parts = parts[3:9]
            offsets = [48 + sum(map(len, inner_parts[:i])) for i in range(6)]
            inner = struct.pack("<6Q", *offsets) + b"".join(inner_parts)
            sections = [*parts[:3], inner]
            assembly = seeds.invoke(assembly_packer, b"HIASBA01" + struct.pack("<4Q", *map(len, sections)) + b"".join(sections))
            projector = seeds.invoke(projector_packer, b"HIAEPF01" + struct.pack("<Q", len(parts[9])) + parts[9])
            for name, raw in (("assembly", assembly), ("projector", projector)):
                product(variant + "-" + name + ".elf", raw, True)
                if variant == "original":
                    assert pin(raw) == EXPECTED[name], (name, pin(raw), EXPECTED[name])
                    report["original_reproduced"][name] = pin(raw)
                save(output / "CONSTRUCTION.json", report)
                print("FRONTEND_NATIVE_PRODUCT", variant, name, json.dumps(pin(raw)), flush=True)
        for variant in ("original", "current"):
            for kind in ("readbuf", "mutbuf"):
                stem = "harness-" + variant + "-" + kind
                hia = helper_harness(kind, variant == "current")
                product(stem + ".hepta", hia)
                product(stem + ".flat", seeds.compile(hia, "cold-bulk-word"))
        assert set(report["original_reproduced"]) == set(EXPECTED)
        assert all((ROOT / path).read_bytes() == raw for path, raw in captured.items())
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        report["native_calls"] = len(seeds.calls)
        assert report["native_calls"] == 92, report["native_calls"]
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report["echild"] = True
        else:
            raise AssertionError("unreaped frontend construction child")
        report["passed"] = True
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm); signal.signal(signal.SIGTERM, previous_term)
        report["elapsed_ns"] = time.monotonic_ns() - started
        if seeds is not None:
            seeds.save(); report["native_calls"] = len(seeds.calls)
        save(output / "CONSTRUCTION.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    result = build(args.bootstrap, args.output, args.expected_head)
    print("FRONTEND_NATIVE_CONSTRUCTION_PASS", json.dumps(result, sort_keys=True), flush=True)
