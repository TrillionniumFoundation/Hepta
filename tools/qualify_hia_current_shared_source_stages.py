"""Reconstruct two consumers with every original native graph comparison.

The retained native-call implementation and Graph/Registry code stay intact.
Only explicitly named source/image/product identities per graph may be proposed.
Two subsequent executions use the whole proposed graph with discovery off.
This observes native component construction, not execution by the HIA DAG owner.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import time
import traceback
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_compiler_source_successor as current

SELF = "tools/qualify_hia_current_shared_source_stages.py"
ORIGINAL = "tools/build_hia_current_generation_depots.py"
ORIGINAL_PIN = {"bytes": 30108, "sha256": "26d3b0a1284acf06daf266d7c311d486b7da602aabeec797c5d4f836679685e7"}
BOOT = "examples/hia_bootstrap/"
TARGETS = {
    "llvm_public": {
        "core_source": 63, "core_image": 75, "canonical_source": 67,
        "canonical_image": 79, "component_packet": 1113,
        "object_product": 1118, "library_product": 1123,
    },
    "generation_prepare": {
        "core_source": 4, "core_image": 16, "canonical_source": 13,
        "canonical_image": 25, "component_packet": 498,
        "object_product": 503, "library_product": 508,
    },
}
SHAPES = {
    "llvm_public": (1650, 513, "hia-program-llvm-public.so"),
    "generation_prepare": (768, 246, "hia-generation-prepare.so"),
}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def require(value, message):
    if not value:
        raise ValueError("current shared-source stages: " + message)


def original_namespace(output, started, report):
    """Select runtime data while retaining every original function/code shape."""
    from tools import build_hia_current_generation_depots as original
    raw = (ROOT / ORIGINAL).read_bytes()
    require(pin(raw) == ORIGINAL_PIN
            and Path(original.__file__).resolve(strict=True) == ROOT / ORIGINAL,
            "complete original producer source differs")
    current._verify_module(original, raw)
    namespace = dict(vars(original), SOURCE=ROOT, OUT=output, started=started,
                     report=report, captured={}, PINS={}, TARGETS=deepcopy(TARGETS))
    for name, value in vars(original).items():
        if type(value) is FunctionType and value.__globals__ is vars(original):
            selected = FunctionType(value.__code__, namespace, name,
                                    value.__defaults__, value.__closure__)
            selected.__kwdefaults__ = value.__kwdefaults__
            require(selected.__code__ is value.__code__, "original function code changed")
            namespace[name] = selected
    compiled = compile(raw, str(ROOT / ORIGINAL), "exec", dont_inherit=True,
                       optimize=sys.flags.optimize)
    classes = {item.co_name: item for item in compiled.co_consts if type(item) is CodeType}
    for name in ("Graph", "Registry"):
        selected = __build_class__(FunctionType(classes[name], namespace), name)
        for method, value in vars(getattr(original, name)).items():
            if type(value) is FunctionType:
                require(current._shape(vars(selected)[method].__code__)
                        == current._shape(value.__code__),
                        "complete original method differs: " + name + "." + method)
        namespace[name] = selected
    require(namespace["LIMIT"] == 1830 and namespace["PER_CALL"] == 120,
            "original native budgets differ")
    return original, namespace


def qualify(compiler_path, builder_path, output, source_base):
    from tools import hia_current_release_toolchain_binding as binding
    from tools import hia_current_public_proof_binding as proof
    from tools import hia_current_ndu_compiler_binding as ndu
    from tools import hia_current_llvm_public_component_layout as layout
    from tools import hia_current_llvm_component_identity as component
    from tools import hia_native_release_dependencies as dependencies
    require(__debug__ and sys.flags.optimize == 0, "enabled original assertions required")
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink()
            and not output.is_relative_to(ROOT), "fresh evidence directory outside source required")
    output.mkdir(mode=0o700)
    for name in ("calls", "candidate", "native-cas", "dependency-products", "products"):
        (output / name).mkdir(mode=0o700)
    started = time.monotonic()
    report = {
        "schema": "hepta.hia.current-shared-source-stages.v1", "passed": False,
        "scope": "CURRENT_NATIVE_COMPONENTS_WITH_COMPLETE_ORIGINAL_GRAPH_COMPARISONS",
        "native_calls": [], "dependencies": {}, "discovery": {}, "strict_replays": {},
        "budget_seconds": 1830, "per_native_call_seconds": 120,
        "original_function_code_changed": False, "physical_source_substitutions": False,
        "historical_qualification_transferred": False, "semantic_groups_rerun": False,
        "native_recipe_qualification_claimed": False, "whole_cold_qualified": False,
        "whole_release_qualified": False, "same_installation_qualified": False,
        "whole_program_retirement": False,
    }
    original, namespace = original_namespace(output, started, report)
    old_globals = {name: vars(original)[name] for name in
                   ("SOURCE", "OUT", "started", "report", "captured", "PINS", "TARGETS", "compiler", "builder")}
    read, save = namespace["read"], namespace["save"]
    execution, code_shapes, checked_codes = {}, {}, set()
    prefix = str(ROOT) + "/"

    def trace(frame, event, argument):
        if event != "call" or not frame.f_code.co_filename.startswith(prefix):
            return
        code = frame.f_code
        name = code.co_filename[len(prefix):]
        if frame.f_globals is namespace:
            require(name == ORIGINAL, "private original namespace executed another source")
        else:
            module = sys.modules.get(frame.f_globals.get("__name__"))
            require(module is not None and vars(module) is frame.f_globals
                    and Path(module.__file__).resolve(strict=True) == ROOT / name,
                    "actual execution escaped its physical module")
        row = execution.setdefault(name, {"calls": 0, "definitions": {}})
        row["calls"] += 1
        if code in checked_codes:
            return
        if name not in code_shapes:
            raw = read(ROOT / name)
            compiled = compile(raw, str(ROOT / name), "exec", dont_inherit=True,
                               optimize=sys.flags.optimize)
            found = {}

            def visit(item):
                if type(item) is CodeType:
                    found.setdefault((item.co_qualname, item.co_firstlineno), []).append(current._shape(item))
                    for value in item.co_consts:
                        visit(value)

            visit(compiled)
            code_shapes[name] = found
        key = (code.co_qualname, code.co_firstlineno)
        require(current._shape(code) in code_shapes[name].get(key, ()),
                "complete actual executing definition differs: " + name + ":" + str(key))
        checked_codes.add(code)
        row["definitions"][str(code.co_firstlineno) + ":" + code.co_qualname] = {
            "complete_nested_code_shape_checked": True,
            "bytecode_sha256": sha256(code.co_code).hexdigest(),
        }

    try:
        state = namespace["source_state"]()
        require(state["commit"] == source_base, "explicit committed source base differs")
        current._verify_module(sys.modules[__name__], read(ROOT / SELF))
        compiler, builder = read(compiler_path), read(builder_path)
        compiler_profile = binding.load_profile(ROOT)
        proof_profile = proof.load_profile(ROOT)
        ndu_profile = ndu.load_profile(ROOT)
        require(pin(compiler) == current.CURRENT_COMPILER
                and pin(builder) == compiler_profile["current_builder"],
                "actual current compiler/source-builder inputs differ")
        namespace.update(compiler=compiler, builder=builder)
        report.update(source_before=state, observer=pin(read(ROOT / SELF)),
                      original_producer=pin(read(ROOT / ORIGINAL)),
                      compiler=namespace["retain"](compiler), source_builder=namespace["retain"](builder),
                      explicit_identity_targets=deepcopy(TARGETS))
        raws = {}
        for stage in dependencies.registered_dags(ROOT):
            name = BOOT + "release_stage_" + stage + ".hiastd"
            raw = read(ROOT / name)
            published, nodes = namespace["parse_graph"](raw)
            require(namespace["encode_graph"](published, nodes) == raw,
                    "complete graph roundtrip differs: " + stage)
            raws[stage] = raw
            namespace["PINS"][stage] = len(raw), sha256(raw).hexdigest(), len(nodes), published
        report["graphs"] = {stage: {"bytes": row[0], "sha256": row[1],
                                   "nodes": row[2], "publications": row[3]}
                            for stage, row in namespace["PINS"].items()}
        for stage, (count, comparisons, product) in SHAPES.items():
            raw = raws[stage]
            published, nodes = namespace["parse_graph"](raw)
            require(published == 1 and len(nodes) == count
                    and sum(node[0] == 8 for node in nodes) == comparisons,
                    "complete original stage domain differs: " + stage)
            before_component = component.predecessor(raw) if stage == "llvm_public" else raw
            require(proof.bind_graph(before_component, stage, profile=proof_profile,
                                     compiler_profile=compiler_profile) == before_component,
                    "stage is outside its complete current compiler binding")
            if stage == "llvm_public":
                report["component_identity_binding"] = {
                    "reader": pin(read(ROOT / component.SELF)),
                    "observation": pin(read(ROOT / component.OBSERVATION)),
                    "previous_graph": pin(before_component), "current_graph": pin(raw),
                    "literal_nodes": [row[0] for row in component.LITERALS],
                    "original_lengths_and_all_operands_unchanged": True,
                }
        for name in (BOOT + "core_admission.hepta", BOOT + "json_canonical.hepta"):
            raw = read(ROOT / name)
            before = ndu.predecessor(name, raw, profile=ndu_profile)
            report.setdefault("changed_source_inverses", {})[name] = {
                "previous": pin(before), "current": pin(raw),
            }
        raw = read(ROOT / layout.SOURCE)
        before = layout.predecessor(raw)
        report["changed_source_inverses"][layout.SOURCE] = {
            "previous": pin(before), "current": pin(raw),
            "exact_layout_profile": pin(read(ROOT / layout.PROFILE)),
        }
        require(sys.getprofile() is None, "another actual-execution observer is active")
        save()
        sys.setprofile(trace)
        registry = namespace["Registry"](raws)
        for stage, (count, comparisons, product) in SHAPES.items():
            discovery = namespace["Graph"](stage, raws[stage], {}, registry,
                                             stage + ":discovery", discover=True)
            products = discovery.execute()
            require(set(products) == {product} and len(discovery.comparisons) == comparisons,
                    "complete discovery publication/comparison inventory differs")
            proposed = discovery.proposed()
            observed = discovery.observation()
            restored = list(namespace["parse_graph"](proposed)[1])
            require(observed["literal_edits"], "no changed current source identities were observed")
            for row in observed["literal_edits"]:
                index = row["node"]
                op, handle, arguments, data = restored[index]
                require(op == 12 and not arguments and handle == row["handle"]
                        and data.hex() == row["after_hex"], "complete candidate inverse differs")
                restored[index] = op, handle, arguments, bytes.fromhex(row["before_hex"])
            require(namespace["encode_graph"](1, restored) == raws[stage],
                    "candidate inverse did not recover the whole original graph")
            target = output / "candidate" / ("release_stage_" + stage + ".hiastd")
            target.write_bytes(proposed)
            report["discovery"][stage] = observed
            report["candidate_graphs"] = report.get("candidate_graphs", {})
            report["candidate_graphs"][stage] = {"path": str(target), **pin(proposed)}
            report["strict_replays"][stage] = []
            save()
            for ordinal in (1, 2):
                require(target.read_bytes() == proposed, "complete candidate changed before strict replay")
                replay = namespace["Graph"](stage, proposed, {}, registry,
                                              stage + ":strict-" + str(ordinal), discover=False)
                actual = replay.execute()
                require(actual == products and not replay.changes
                        and len(replay.comparisons) == comparisons
                        and all(row["matched"] for row in replay.comparisons),
                        "complete strict current graph replay differs")
                report["strict_replays"][stage].append(replay.observation())
                for name, raw in actual.items():
                    destination = output / "products" / (str(ordinal) + "-" + name)
                    destination.write_bytes(raw)
                    destination.chmod(0o400)
                save()
        sys.setprofile(None)
        namespace["finalize_sources"](state)
        require(all(vars(original)[name] is value for name, value in old_globals.items()),
                "original producer global state was mutated")
        current._verify_module(original, read(ROOT / ORIGINAL))
        report["actual_executed_sources"] = {
            name: dict(row, source=pin(read(ROOT / name))) for name, row in sorted(execution.items())}
        report.update(passed=True, actual_complete_function_code_verified=True,
                      complete_captured_inputs_unchanged=True,
                      complete_original_graph_inverses_verified=True,
                      two_current_constructions_identical=True,
                      original_global_state_mutated=False, native_limits_changed=False)
        save()
    except BaseException:
        sys.setprofile(None)
        report["failure"] = traceback.format_exc()
        save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-builder", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-base", required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    report = qualify(args.compiler, args.source_builder, args.output, args.source_base)
    print(json.dumps({"passed": report["passed"], "native_calls": len(report["native_calls"]),
                      "seconds": report["elapsed_seconds"],
                      "products": {stage: values[0]["publications"]
                                   for stage, values in report["strict_replays"].items()},
                      "whole_cold_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    from tools.qualify_hia_current_shared_source_stages import main as selected_main
    selected_main()
