"""Construct original and guarded-word independent VMs from four native roots.

This bounded component build does not qualify complete cold or delivery. Every
source-to-Core, projection, machine-emission, link and pack operation is native.
The original complete VM ELFs must reproduce their already frozen full hashes.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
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
from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools.hia_reference_word_access import (
    ORIGINALS, PROFILES, function_shape, original_helper, replacement_helper,
)

EXPECTED = {
    "owned": {"bytes": 708381, "sha256": "1f164447c5407662ccf2b4829189adab51d2cd7bcfa023785902e9607c94af69"},
    "export-30m": {"bytes": 708381, "sha256": "86bb8987049bc6a5b6b18deddbcaecfd41f56198fd5bda1559e7ccc1610f5d42"},
}
CURRENT_SOURCE = {
    "owned": {"bytes": 287942, "sha256": "1c02032030248239a41eda6ab26c4afcbaf6c9946829b430990d1a788dc4b1e9"},
    "export-30m": {"bytes": 287951, "sha256": "c19b28fbb3e895602bfdbe20debe12147fc106f816a541c9a3a883468b86e93b"},
}
SUPPORT_PIN = "de616fcd3f1a8b2b1fabb0deb0bbae41b5262e9600eb58f590c93e8903a49359"
BUDGET_SECONDS = 240


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def write(path, raw, *, executable=False):
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    assert path.read_bytes() == raw
    return path


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


class CapturedSeeds(NativeSeeds):
    """Retain every actual native invocation with the original 30-second limit."""
    def invoke(self, tool, raw, *args):
        number = len(self.calls)
        prefix = self.output / ("call-%04d" % number)
        write(prefix.with_suffix(".input"), raw)
        before = Path(tool).read_bytes()
        argv = [str(tool), *args]
        row = {
            "call": number, "tool": Path(tool).name, "tool_sha256": sha256(before).hexdigest(),
            "args": list(args), "input": pin(raw), "timeout_seconds": 30,
        }
        self.calls.append(row)
        self.save()
        start = time.monotonic()
        process = None
        stdout = stderr = b""
        try:
            process = subprocess.Popen(
                argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"},
            )
            try:
                stdout, stderr = process.communicate(raw, timeout=30)
            except BaseException:
                # Retain complete available streams for both a per-call timeout
                # and the outer fixed-budget interruption, after reaping once.
                process.kill()
                stdout, stderr = process.communicate()
                raise
            row["returncode"] = process.returncode
            assert process.returncode == 0 and stdout and not stderr, row
            assert Path(tool).read_bytes() == before, "native tool changed during construction"
            return stdout
        except subprocess.TimeoutExpired:
            row["timed_out"] = True
            raise
        finally:
            if process is not None:
                row["returncode"] = process.returncode
            write(prefix.with_suffix(".stdout"), stdout)
            write(prefix.with_suffix(".stderr"), stderr)
            row.update(stdout=pin(stdout), stderr=pin(stderr))
            row["observer_elapsed_seconds"] = time.monotonic() - start
            self.save()


def helper_harness(name, current):
    """Six-word public ABI around the exact three original or current helpers."""
    selected = {
        "uint": "uint(s, at, size)",
        "get": "get(o, at)",
        "write": "write(o, at, value, size)",
    }[name]
    source = """def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = get(w, 0)
    size = get(w, 8)
    value = get(w, 16)
    result = SELECTED
    write(w, 24, result, 8)
    return 0
""".replace("SELECTED", selected) + "\n" + "\n".join(ORIGINALS.values())
    original = json.loads(assemble_program(render_assembly(document(source, "reference_word_harness")).encode()).canonical_bytes)
    assert [fn["name"] for fn in original["functions"]] == ["f0", "f1", "f2", "f3"]
    result = copy.deepcopy(original)
    for index, helper in enumerate(ORIGINALS, 1):
        assert function_shape(result["functions"][index]) == function_shape(original_helper(helper))
        if current:
            changed = replacement_helper(helper)
            changed["name"] = "f" + str(index)
            assert changed["params"] == original["functions"][index]["params"]
            assert changed["returns"] == original["functions"][index]["returns"]
            assert changed["effects"] == original["functions"][index]["effects"]
            result["functions"][index] = changed
    restored = copy.deepcopy(result)
    restored["functions"][1:] = copy.deepcopy(original["functions"][1:])
    assert restored == original
    return render_assembly(result).encode()


def build(bootstrap, output, expected_head):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    report = {
        "schema": "hepta.hia.reference-word-native-construction.v1",
        "passed": False, "target_compiler_used": False, "host_machine_codegen_used": False,
        "development_test_harness_author_used": True,
        "whole_cold_qualified": False, "whole_delivery_qualified": False,
        "performance_claimed": False, "products": {}, "original_reproduced": {},
    }
    seeds = None
    start = time.monotonic()
    previous = signal.getsignal(signal.SIGALRM)
    def deadline(signum, frame):
        raise TimeoutError("fixed 240-second component construction budget expired")
    signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, BUDGET_SECONDS)
    try:
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args]).decode().strip()
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        assert not any((ROOT / ".git" / "refs" / "replace").glob("*"))
        source_paths = [
            "tools/build_hia_reference_words_native.py",
            "tools/hia_reference_word_access.py", "tools/hia_native_seed_test_support.py",
            "tools/generate_hia_worker_config_json.py",
            "examples/hia_bootstrap/seed_vm_backend.hepta",
            "examples/hia_bootstrap/seed_backend_filter_packer.hepta",
            "examples/hia_bootstrap/cold_reference_kernel_linker.hepta",
            "examples/hia_bootstrap/owned_reference_cli_packer.hepta",
        ]
        for spec in PROFILES.values():
            source_paths.extend((spec["parent"], spec["output"]))
        captured = {path: (ROOT / path).read_bytes() for path in source_paths}
        assert pin(captured["tools/hia_native_seed_test_support.py"]) == {"bytes": 3887, "sha256": SUPPORT_PIN}
        for profile, spec in PROFILES.items():
            assert pin(captured[spec["parent"]]) == {"bytes": spec["bytes"], "sha256": spec["sha256"]}
            assert pin(captured[spec["output"]]) == CURRENT_SOURCE[profile]
        plan = {
            "schema": "hepta.hia.reference-word-native-construction-plan.v1",
            "source": {"head": expected_head, "tree": git("rev-parse", "HEAD^{tree}")},
            "source_files": {path: pin(raw) for path, raw in captured.items()},
            "root_pins": PINS, "expected_original_complete_elf": EXPECTED,
            "component_seconds": BUDGET_SECONDS, "cleanup_seconds": 3,
            "per_native_call_seconds": 30,
            "products": ["original-owned", "original-export-30m", "current-owned", "current-export-30m"],
            "harnesses": ["original-" + name for name in ORIGINALS] + ["current-" + name for name in ORIGINALS],
            "whole_cold_qualified": False, "performance_claimed": False,
        }
        save(output / "FROZEN-PLAN.json", plan)
        report["plan"] = pin((output / "FROZEN-PLAN.json").read_bytes())
        report["source"] = plan["source"]
        seeds = CapturedSeeds(ROOT, Path(bootstrap).resolve(), output / "construction")
        products = output / "products"
        products.mkdir(mode=0o700)
        generic = seeds.output / "hia-seed-filter-pack"
        packer_flat = seeds.compile(captured["examples/hia_bootstrap/seed_backend_filter_packer.hepta"])
        write(products / "seed-packer.flat", packer_flat)
        seed_packer = write(products / "seed-packer.elf",
                            seeds.invoke(generic, b"HIAFLT01" + struct.pack("<Q", len(packer_flat)) + packer_flat),
                            executable=True)
        vm_flat = seeds.compile(captured["examples/hia_bootstrap/seed_vm_backend.hepta"])
        write(products / "seed_vm_backend.flat", vm_flat)
        vm_backend = write(products / "seed_vm_backend.elf",
                           seeds.invoke(seed_packer, b"HIAFLT01" + struct.pack("<Q", len(vm_flat)) + vm_flat),
                           executable=True)
        def ordinary_tool(role):
            flat = seeds.compile(captured["examples/hia_bootstrap/" + role + ".hepta"])
            write(products / (role + ".flat"), flat)
            return write(products / (role + ".elf"),
                         seeds.invoke(generic, b"HIAFLT01" + struct.pack("<Q", len(flat)) + flat),
                         executable=True)
        linker = ordinary_tool("cold_reference_kernel_linker")
        packer = ordinary_tool("owned_reference_cli_packer")
        def core(raw):
            return seeds.invoke(seeds.output / "hia-seed-assembly", raw, "--agent-compact")
        def kernel(canonical, entry, mode, stem):
            projected = seeds.invoke(seeds.output / "hia-seed-projector",
                                     b"[" + canonical + b"," + json.dumps(entry).encode() + b",1]")
            assert projected[:8] == b"HIAERW02" and struct.unpack_from("<Q", projected, 56)[0] == 0
            wire = b"HIAVMR01" + projected[8:56] + struct.pack("<Q", mode) + projected[64:]
            obj = seeds.invoke(vm_backend, wire)
            flat = seeds.invoke(linker, b"HIAVLK01" + struct.pack("<2Q", mode, len(obj)) + obj)
            write(products / (stem + ".projected"), projected)
            write(products / (stem + ".input"), wire)
            write(products / (stem + ".o"), obj)
            write(products / (stem + ".flat"), flat)
            return flat
        for variant in ("original", "current"):
            for profile, spec in PROFILES.items():
                name = variant + "-" + profile
                raw = captured[spec["parent"] if variant == "original" else spec["output"]]
                canonical = core(raw)
                write(products / (name + ".core"), canonical)
                plan_flat = kernel(canonical, "f0", 3, name + "-plan")
                run_flat = kernel(canonical, "f3", 7, name + "-run")
                joined = plan_flat + run_flat
                request = b"HIAOPK01" + struct.pack("<2Q", len(joined), len(plan_flat)) + joined
                image = seeds.invoke(packer, request)
                write(products / (name + ".elf"), image, executable=True)
                if variant == "original":
                    assert pin(image) == EXPECTED[profile], (name, pin(image), EXPECTED[profile])
                    report["original_reproduced"][profile] = pin(image)
                report["products"][name] = pin(image)
                save(output / "CONSTRUCTION.json", report)
                print("VM_NATIVE_PRODUCT", name, json.dumps(pin(image), sort_keys=True), flush=True)
        for variant in ("original", "current"):
            for name in ORIGINALS:
                stem = "harness-" + variant + "-" + name
                raw = helper_harness(name, variant == "current")
                write(products / (stem + ".hepta"), raw)
                flat = kernel(core(raw), "f0", 3, stem)
                report["products"][stem] = pin(flat)
        assert all((ROOT / path).read_bytes() == raw for path, raw in captured.items())
        assert git("rev-parse", "HEAD") == expected_head
        assert git("status", "--porcelain=v1", "--untracked-files=all") == ""
        assert set(report["original_reproduced"]) == set(EXPECTED)
        report["native_calls"] = len(seeds.calls)
        report["passed"] = True
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        report["observer_elapsed_seconds"] = time.monotonic() - start
        if seeds is not None:
            seeds.save()
            report["native_calls"] = len(seeds.calls)
        save(output / "CONSTRUCTION.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    result = build(args.bootstrap, args.output, args.expected_head)
    print("VM_NATIVE_CONSTRUCTION_PASS", json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
