"""Construct complete current prepare and sidecar products, then replay strictly.

Discovery changes only named complete source/product identity literals. The
candidate is independently executed twice with every original comparison and
publication check enabled. This is component construction, not release or
installed Worker qualification. All native source captures are actual files.
"""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import time
import traceback
from types import CodeType, FunctionType, SimpleNamespace

OBSERVER = "tools/build_hia_current_generation_depots.py"
OBSERVER_PIN = {"bytes": 30108, "sha256": "26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7"}
SEED_PIN = {"bytes": 771867, "sha256": "56cd02fb9d93b36eefcf4a3e0bfa6a8d2179577f297be6330190125ddb0b6e2e"}
PREPARE = "generation_prepare"
SIDECAR = "generation_sidecar"
BOOT = "examples/hia_bootstrap/"
TARGETS = {PREPARE: {
    "adapter_source": 12, "adapter_flat": 24, "packer_source": 9, "packer_flat": 21,
    "bridge_source": 455, "plumbing_source": 461, "packer_wrapper": 480,
    "object_packet": 498, "object_product": 503, "library_product": 508}, SIDECAR: {}}
SHAPES = {PREPARE: (768, 246, "hia-generation-prepare.so"),
          SIDECAR: (1250, 392, "hia-generation-sidecar-component.so")}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(ok, message):
    if not ok:
        raise ValueError("current prepare products: " + message)


def extent_consumer(stage, role, field, index, op, handle, args, payload, view):
    if field != "bytes" or op != 16 or payload:
        return False
    if args.count(view) == 1:
        return True
    # The retained wrapper compares both p_filesz and p_memsz to the same
    # actual length. Admit that exact unchanged constructor edge, not a generic
    # duplicated extent or a new data use of an expected identity literal.
    return (stage, role, index, handle, args, view) == (
        PREPARE, "packer_wrapper", 718, 484, (482, 481, 481, 483, 21), 481)


def observer_view(source, output, started, report):
    sys.path.insert(0, str(source))
    from tools import build_hia_current_generation_depots as original
    from hepta import hia_loaded_source as loaded
    raw = (source / OBSERVER).read_bytes()
    require(pin(raw) == OBSERVER_PIN and Path(original.__file__).resolve() == source / OBSERVER,
            "complete retained constructor source differs")
    before = ("need(field == 'bytes' and op == 16\n"
              "                            and not payload and args.count(view) == 1,\n")
    after = "need(_current_extent_consumer(stage, role, field, index, op, h, args, payload, view),\n\n"
    text = raw.decode()
    require(text.count(before) == 1 and after not in text, "exact extent comparison source span differs")
    chosen = text.replace(before, after, 1)
    require(chosen.count(after) == 1 and chosen.replace(after, before, 1) == text
            and ast.dump(ast.parse(chosen.replace(after, before, 1)), include_attributes=False) ==
                ast.dump(ast.parse(text), include_attributes=False),
            "complete original observer source/AST inverse differs")
    namespace = dict(vars(original), SOURCE=source, OUT=output, started=started,
                     report=report, captured={}, PINS={}, TARGETS=deepcopy(TARGETS),
                     _current_extent_consumer=extent_consumer)
    for name, value in vars(original).items():
        if type(value) is FunctionType and value.__globals__ is vars(original):
            function = FunctionType(value.__code__, namespace, name, value.__defaults__, value.__closure__)
            function.__kwdefaults__ = value.__kwdefaults__
            namespace[name] = function
    code = compile(chosen, str(source / OBSERVER), "exec", dont_inherit=True, optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
    for name in ("Graph", "Registry"):
        selected = __build_class__(FunctionType(codes[name], namespace), name)
        for method, value in vars(getattr(original, name)).items():
            if type(value) is FunctionType and (name, method) != ("Graph", "__init__"):
                require(loaded._code_shape(vars(selected)[method].__code__) == loaded._code_shape(value.__code__),
                        "complete retained constructor method changed: " + name + "." + method)
        namespace[name] = selected
    return namespace


def run(source, compiler_path, builder_path, seed_path, output):
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("calls", "candidate", "native-cas", "dependency-products", "products"):
        (output / name).mkdir()
    started = time.monotonic()
    report = {"schema": "hepta.hia.current-prepare-sidecar-native-construction.v1", "passed": False,
              "scope": "COMPLETE_CURRENT_COMPONENT_CONSTRUCTION", "native_calls": [], "dependencies": {},
              "discovery": {}, "strict_replays": {}, "source_modified": False,
              "historical_source_substitutions": False, "historical_qualification_transferred": False,
              "whole_cold_qualified": False, "whole_release_qualified": False,
              "same_installation_qualified": False, "native_recipe_qualification_claimed": False,
              "budget_seconds": 1830, "per_native_call_seconds": 120}
    namespace = observer_view(source, output, started, report)
    read, save = namespace["read"], namespace["save"]
    try:
        state = namespace["source_state"]()
        report["source_before"] = state
        compiler, builder, seed = read(compiler_path), read(builder_path), read(seed_path)
        require(pin(compiler) == namespace["COMPILER_PIN"] and pin(builder) == namespace["BUILDER_PIN"]
                and pin(seed) == SEED_PIN, "actual normal construction inputs differ")
        provenance = json.loads(seed)
        require(provenance["passed"] is True and provenance["scope"] == "EXPLICIT_SEED_ONLY_INPUT_CONSTRUCTION"
                and provenance["whole_native_delivery_qualified"] is False
                and provenance["generations"][-1]["product"] == pin(compiler)
                and provenance["source_builder"]["product"] == pin(builder),
                "complete normal seed provenance chain differs")
        namespace.update(compiler=compiler, builder=builder)
        report["inputs"] = {"compiler": namespace["retain"](compiler),
                            "source_builder": namespace["retain"](builder),
                            "seed_report": namespace["retain"](seed)}
        report["observer"] = pin(read(Path(__file__).resolve()))
        report["retained_observer"] = pin(read(source / OBSERVER))
        from tools import generate_hia_prepare_compiler_admission as admission
        from tools import hia_prepare_admission_release_successor as previous_prepare
        from tools import hia_sidecar_callback_release_binding as sidecar
        for name in admission.NATIVE_PATHS:
            raw = read(source / name)
            old = admission.predecessor(name, raw)
            require(admission.TRANSFORMS[name](old) == raw and old != raw,
                    "complete current prepare native source relationship differs")
        report["prepare_source_relations"] = {name: {
            "before": pin(admission.predecessor(name, read(source / name))),
            "after": pin(read(source / name))} for name in admission.NATIVE_PATHS}
        sidecar.context(source, read=lambda name: read(source / name))
        raws = {}
        for stage, (count, comparisons, product) in SHAPES.items():
            raw = read(source / (BOOT + "release_stage_" + stage + ".hiastd"))
            publications, nodes = namespace["parse_graph"](raw)
            require(publications == 1 and len(nodes) == count
                    and sum(op == 8 for op, h, a, p in nodes) == comparisons
                    and namespace["encode_graph"](publications, nodes) == raw,
                    "complete current original graph domain differs: " + stage)
            if stage == PREPARE:
                require(pin(raw) == previous_prepare.CONSTANTS["after"][previous_prepare.GRAPH],
                        "complete first-admission graph predecessor differs")
            raws[stage] = raw
            namespace["PINS"][stage] = len(raw), sha256(raw).hexdigest(), count, publications
        registry = namespace["Registry"](raws)
        namespace["save"]()
        for stage, (count, comparisons, product) in SHAPES.items():
            discovery = namespace["Graph"](stage, raws[stage], {}, registry, stage + ":discovery",
                                             discover=stage == PREPARE)
            products = discovery.execute()
            require(set(products) == {product} and len(discovery.comparisons) == comparisons,
                    "complete current component inventory differs: " + stage)
            candidate = discovery.proposed()
            observation = discovery.observation()
            restored = list(namespace["parse_graph"](candidate)[1])
            for row in observation["literal_edits"]:
                index = row["node"]
                op, handle, args, payload = restored[index]
                require(op == 12 and handle == row["handle"] and not args
                        and payload.hex() == row["after_hex"], "candidate identity inverse differs")
                restored[index] = op, handle, args, bytes.fromhex(row["before_hex"])
            require(namespace["encode_graph"](1, restored) == raws[stage],
                    "complete graph inverse did not reproduce every original node")
            if stage == SIDECAR:
                require(not observation["literal_edits"] and candidate == raws[stage]
                        and all(row["matched"] for row in observation["comparisons"]),
                        "actual current sidecar graph failed an original comparison")
            report["discovery"][stage] = observation
            target = output / "candidate" / (BOOT + "release_stage_" + stage + ".hiastd")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(candidate)
            for name, raw in products.items():
                (output / "products" / ("discovery-" + name)).write_bytes(raw)
            report["strict_replays"][stage] = []
            save()
            for ordinal in (1, 2):
                replay = namespace["Graph"](stage, read(target), {}, registry,
                                              stage + ":strict-replay-" + str(ordinal))
                actual = replay.execute()
                require(actual == products and not replay.changes
                        and len(replay.comparisons) == comparisons
                        and all(row["matched"] for row in replay.comparisons),
                        "complete current graph strict replay differs: " + stage)
                report["strict_replays"][stage].append(replay.observation())
                for name, raw in actual.items():
                    (output / "products" / (str(ordinal) + "-" + name)).write_bytes(raw)
                save()
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if name and Path(name).is_relative_to(source) and name.endswith(".py"):
                read(name)
        namespace["finalize_sources"](state)
        report.update(passed=True, complete_captured_inputs_unchanged=True,
                      two_current_constructions_identical=True,
                      complete_original_graph_inverses_verified=True)
        save()
        print(json.dumps({"passed": True, "source": state, "calls": len(report["native_calls"]),
            "products": {stage: rows[0]["publications"] for stage, rows in report["strict_replays"].items()},
            "elapsed_seconds": report["elapsed_seconds"], "whole_release_qualified": False}, sort_keys=True), flush=True)
    except BaseException:
        report["failure"] = traceback.format_exc()
        save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--seed-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    run(args.source, args.compiler, args.source_builder, args.seed_report, args.output)


if __name__ == "__main__":
    main()
