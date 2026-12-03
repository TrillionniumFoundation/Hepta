"""Compare the original root and separately derived native construction frontend.

Both complete images are rebuilt through the four pinned native seed roots.
Each original and cached section consumes the same actual source projection.
The original complete image must equal the pinned bootstrap root. Native
processes then compare the entire stdout, stderr and exit result on every
construction source and retained syntax, resource and diagnostic controls.
This component evidence never qualifies the complete traced cold chain.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time

from hepta.hia_agent_assembly import render_assembly
from tests.test_hia_agent_assembly import SOURCE, integer_attribute_cases, v6
from tests.test_hia_program import resource_program
from tools.generate_hia_cold_toolchain_build import (
    FRONT, Build, BUNDLE_RECIPE, phase_sources, stage_semantic,
    stage_orchestration, stage_tools, stage_vms, stage_inventories, stage_binding,
)
from tools.hia_native_seed_test_support import NativeSeeds, PINS


ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def negative_controls():
    base = SOURCE.encode()
    rows = [("valid-control", base), ("empty", b""), ("garbage", b"not HIA\n"),
            ("nul-prefix", b"\0" + base), ("invalid-utf8", base + b"\xff\n"),
            ("missing-end", base.replace(b"end\n", b"")),
            ("duplicate-function", base + base[base.index(b"fn "):]),
            ("unbound-return", base.replace(b"ret(answer)", b"ret(unbound)")),
            ("duplicate-ssa", base.replace(b"b64:u64", b"a64:u64")),
            ("unknown-operation", base.replace(b"int.add.wrap", b"int.add.guess")),
            ("missing-attribute", base.replace(b' {"mode":"wrap"}', b"", 1)),
            ("wrong-parameter", base.replace(b"block entry(a:u32", b"block entry(a:u64")),
            ("wrong-result", base.replace(b"answer:u64", b"answer:u32")),
            ("unknown-effect", base.replace(b"effects()", b"effects(weird)")),
            ("duplicate-export", base.replace(b"exports(total)", b"exports(total,total)")),
            ("unbound-export", base.replace(b"exports(total)", b"exports(absent)"))]
    for schema in (b"hepta.hia.program.v2", b"hepta.hia.composite.v1", b"hepta.hia.program.v99"):
        rows.append(("profile-" + schema.decode(), base.replace(b"hepta.hia.program.v6", schema)))
    for label, attrs in (("duplicate-key", b'{"mode":"wrap","mode":"checked"}'),
                         ("nonfinite", b'{"mode":NaN}'), ("array", b'["wrap"]'),
                         ("nesting", b'{"mode":' + b"[" * 17 + b"0" + b"]" * 17 + b"}")):
        rows.append(("attribute-" + label, base.replace(b'{"mode":"wrap"}', attrs, 1)))
    owned = render_assembly(v6(resource_program())).encode()
    rows.extend((
        ("valid-resource", owned),
        ("missing-owner-drop", owned.replace(b"  _ = owner.drop(moved)\n", b"")),
        ("use-after-move", owned.replace(b"owner.drop(moved)", b"owner.drop(owner)")),
        ("overlapping-loan", owned.replace(b"  _ = loan.end(writer)\n", b"")),
    ))
    rows.extend(("integer-" + name, source.encode()) for name, source in integer_attribute_cases())
    return rows



def construction_sources(root, recipe):
    """Select current actual graph inputs without writing production plans.

    Development build-plan.json is not tracked. Reconstruct the seven-stage
    topology in memory so a clean checkout and an edited operational profile
    receive the same complete source domain, including newly selected seeds.
    The original sixty qualification phases are unchanged.
    """
    if len(recipe) < 256 or recipe[:8] != b"HIAQBT01":
        raise ValueError("current construction bundle recipe header")
    phases = phase_sources(recipe)
    if len(phases) != 60:
        raise ValueError("current construction requires the original sixty phases")
    build = Build(root)
    stage_semantic(build)
    stage_orchestration(build)
    stage_tools(build)
    stage_vms(build)
    stage_inventories(build, phases)
    stage_binding(build)
    if len(build.stages) != 7 or max(len(stage.bindings) for stage in build.stages) > 64:
        raise ValueError("current construction topology exceeds the original stage domain")
    paths = sorted({binding["source"] for stage in build.stages
                    for binding in stage.bindings if binding["kind"] == 1
                    and binding["source"].endswith(".hepta")})
    if not paths:
        raise ValueError("empty current construction source domain")
    metadata = {
        "schema": "hepta.hia.cold-construction-front-source-selection.v1",
        "method": "current-author-in-memory",
        "bundle_recipe": pin(recipe),
        "qualification_phases": len(phases),
        "source_paths": paths,
        "stages": [{"name": stage.name, "plan": pin(stage.p.pack()),
                    "bindings": stage.bindings} for stage in build.stages],
        "production_plan_files_written": False,
    }
    return paths, metadata

def qualify(bootstrap, output):
    bootstrap = Path(bootstrap).resolve()
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = NativeSeeds(ROOT, bootstrap, output / "construction")
    report = {"schema": "hepta.hia.cold-construction-front-qualification.v1", "passed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "original_four_trust_roots_unchanged": True,
              "historical_qualification_reused": False, "scope": __doc__,
              "source_pins": {}, "products": {}, "groups": {}, "cases": 0,
              "construction_input_bytes": 0, "construction_cpu_seconds": {"original": 0, "cached": 0},
              "construction_wall_ns": {"original": 0, "cached": 0}, "diagnostic_statuses": {},
              "python": sys.version}
    observed = (output / "cases.jsonl").open("x", buffering=1)
    started = time.monotonic_ns()
    captured = {}

    def save():
        seeds.save()
        report["elapsed_ns"] = time.monotonic_ns() - started
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def source(path):
        raw = (ROOT / path).read_bytes()
        captured[path] = raw
        report["source_pins"][path] = pin(raw)
        return raw

    def publish(name, raw, executable=False):
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if executable else 0o400)
        report["products"][name] = pin(raw)
        return path

    try:
        for path in ("tools/generate_hia_cold_toolchain_build.py",
                     "tools/qualify_hia_cold_construction_front.py",
                     "tools/hia_native_seed_test_support.py",
                     "tests/test_hia_agent_assembly.py", "tests/test_hia_program.py",
                     "examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta",
                     "examples/hia_bootstrap/seed_word_backend.hepta",
                     "examples/hia_bootstrap/seed_backend_filter_packer.hepta"):
            source(path)
        fronts = {"original": [], "cached": []}
        for index, role in enumerate(FRONT):
            raw = source("examples/hia_bootstrap/" + role + ".hepta")
            core = seeds.invoke(output / "construction/hia-seed-assembly", raw, "--agent-compact")
            wire = seeds.invoke(output / "construction/hia-seed-projector", b"[" + core + b',"f0",1]')
            publish(str(index) + "-current-core.json", core)
            publish(str(index) + "-current-wire.json", wire)
            profile = "word" if role.startswith("seed_front_bulk/") else "v1"
            for name, selected in (("original", profile), ("cached", "cold-bulk-word")):
                flat = seeds.invoke(seeds.backend(selected), wire)
                fronts[name].append(flat)
                publish(str(index) + "-" + name + ".flat", flat)
        packer_source = source("examples/hia_bootstrap/seed_backend_assembly_packer.hepta")
        body = seeds.compile(packer_source, "v1")
        packed = seeds.invoke(output / "construction/hia-seed-filter-pack",
                               b"HIAFLT01" + struct.pack("<Q", len(body)) + body)
        packer = publish("native-assembly-packer", packed, executable=True)
        images = {}
        for name, front in fronts.items():
            offsets = [48 + sum(map(len, front[3:3 + i])) for i in range(6)]
            inner = struct.pack("<6Q", *offsets) + b"".join(front[3:])
            sections = front[:3] + [inner]
            packet = b"HIASBA01" + struct.pack("<4Q", *map(len, sections)) + b"".join(sections)
            publish(name + ".packet", packet)
            image = seeds.invoke(packer, packet)
            if name == "original":
                assert image == (bootstrap / "hia-seed-assembly").read_bytes()
                assert sha256(image).hexdigest() == PINS["hia-seed-assembly"]
            images[name] = publish(name + "-assembly", image, executable=True)
        report["native_construction_calls"] = len(seeds.calls)
        report["original_entire_image_equals_bootstrap_root"] = True
        save()
        print("NATIVE_DUAL_FRONT_CONSTRUCTION_PASS", len(seeds.calls), flush=True)

        def one(group, name, raw):
            index = report["cases"]
            order = ("original", "cached") if index % 2 == 0 else ("cached", "original")
            outcomes, runs = {}, {}
            for which in order:
                before = resource.getrusage(resource.RUSAGE_CHILDREN)
                begin = time.monotonic_ns()
                child = subprocess.run([str(images[which]), "--agent-compact"], input=raw,
                                       capture_output=True, timeout=30,
                                       env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
                elapsed = time.monotonic_ns() - begin
                after = resource.getrusage(resource.RUSAGE_CHILDREN)
                cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
                outcomes[which] = child.returncode, child.stdout, child.stderr
                runs[which] = {"returncode": child.returncode, "stdout": pin(child.stdout),
                               "stderr": pin(child.stderr), "child_cpu_seconds": cpu, "elapsed_ns": elapsed}
            assert outcomes["original"] == outcomes["cached"], (group, name, runs)
            if group == "construction":
                assert outcomes["original"][0] == 0 and not outcomes["original"][2], (name, runs)
                report["construction_input_bytes"] += len(raw)
                for which in order:
                    report["construction_cpu_seconds"][which] += runs[which]["child_cpu_seconds"]
                    report["construction_wall_ns"][which] += runs[which]["elapsed_ns"]
            else:
                status = str(outcomes["original"][0])
                report["diagnostic_statuses"][status] = report["diagnostic_statuses"].get(status, 0) + 1
                publish("diagnostic-" + str(index) + ".input", raw)
                publish("diagnostic-" + str(index) + ".stdout", outcomes["original"][1])
                publish("diagnostic-" + str(index) + ".stderr", outcomes["original"][2])
            report["cases"] += 1
            report["groups"][group] = report["groups"].get(group, 0) + 1
            observed.write(json.dumps({"group": group, "name": name, "source": pin(raw),
                                       "complete_stdout_stderr_status_equal": True,
                                       "runs": runs}, separators=(",", ":")) + "\n")

        paths, selection = construction_sources(ROOT, source(BUNDLE_RECIPE))
        selected_raw = (json.dumps(selection, indent=2, sort_keys=True) + "\n").encode()
        publish("construction-source-selection.json", selected_raw)
        report["construction_source_selection"] = pin(selected_raw)
        assert len(paths) == len(set(paths)) and paths
        for index, path in enumerate(paths):
            one("construction", path, source(path))
            if index % 10 == 0:
                save()
                print("CURRENT_NATIVE_SOURCE_COMPARE_PASS", index + 1, flush=True)
        for name, raw in negative_controls():
            one("diagnostic", name, raw)
        assert report["diagnostic_statuses"].get("0", 0) >= 2
        assert sum(count for status, count in report["diagnostic_statuses"].items() if status != "0") >= 20
        for path, raw in captured.items():
            assert (ROOT / path).read_bytes() == raw, path
        report["cases_pin"] = pin((output / "cases.jsonl").read_bytes())
        report["cached_over_original_construction_cpu"] = (
            report["construction_cpu_seconds"]["cached"] / report["construction_cpu_seconds"]["original"])
        report["passed"] = True
    finally:
        observed.close()
        save()
    print("NATIVE_CONSTRUCTION_FRONT_PASS", report["groups"],
          report["cached_over_original_construction_cpu"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.bootstrap, args.output)
