"""Prepare explicit current inputs for the public 21-stage product chain.

This external CI adapter selects inputs from the current public authors and
actual prepared products. It does not qualify or execute HIA products.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--core-root", type=Path, required=True)
parser.add_argument("--input", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
ROOT = args.core_root.resolve(strict=True)
sys.path.insert(0, str(ROOT))
from tools import hia_current_installation_inputs as inputs
from tools import hia_current_release_source_view as sv
from tools import hia_release_prelude_recipe as prelude
require = inputs.require
START = time.monotonic_ns()
DEADLINE = START + 180_000_000_000
SCHEMA = "hepta.audit.current-product-input-plan.v1"

def remaining():
    require(time.monotonic_ns() < DEADLINE, "current input plan observation expired")

def run():
    cap = sv.Capture()
    binding = None
    native = None
    tool_relations = None
    created = False
    result = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "native_product_executions": 0, "installation_qualified": False,
              "runtime_qualified": False, "final_tuple": None}
    try:
        input_path = sv.canonical(args.input)
        raw = cap.read(input_path, limit=64 << 20)
        spec = sv.document(raw)
        inputs.exact(spec, {"schema", "common", "prepared8_report", "source27_report"},
                     "complete current planning input required")
        require(spec["schema"] == SCHEMA, "current planning schema differs")
        inputs.checked_common_shape(spec["common"])
        require(inputs.ROOT == ROOT and sv.ROOT == ROOT, "selected ordinary Core differs")
        output = inputs.independent_output(args.output)
        output.mkdir(mode=0o700)
        created = True
        result["input"] = sv.pin(raw, input_path)
        result["common"] = spec["common"]
        binding = inputs.Binding(spec["common"])
        binding.admit()
        require(os.environ.get("PATH") == binding.common["environment"].get("PATH"),
                "actual planner PATH differs from explicit common environment")
        native = binding.module("tools.hia_current_native_installation")
        tool_relations = native.admit_native_tools(binding)
        result["mechanical_tool_aliases"] = tool_relations
        phase_reports = {}
        for phase in ("prepared8", "source27"):
            reference = spec[phase + "_report"]
            doc = sv.document(cap.pinned(reference))
            require(doc["schema"] == inputs.SCHEMA and doc["phase"] == phase
                    and doc["status"] == "PASS_PUBLIC_INPUT_PREPARATION"
                    and doc["error"] is None and doc["closure"] == []
                    and sv.same(doc["common"], binding.common),
                    "actual same-Core preparation success required: " + phase)
            phase_reports[phase] = doc
        prepared_refs = phase_reports["prepared8"]["result"]["prepared_inputs"]
        prepared = inputs.admit_eight(binding, prepared_refs)
        source27_ref = phase_reports["source27"]["result"]["source_author"]
        source27, source27_report = inputs.admit_source27(binding, source27_ref)
        member = binding.module("tools.generate_hia_current_release_member_sources")
        historical = binding.capture.read(ROOT / member.HISTORICAL_TABLE, limit=64 << 20)
        current = binding.capture.read(ROOT / member.CURRENT_TABLE, limit=64 << 20)
        member_rows = member.selected_rows(historical, current)
        initial = [row[0] for row in member_rows]
        require(len(initial) == len(set(initial)) == 201, "original201 member domain differs")
        member_paths = member.source_paths(member_rows)

        recipes = {}
        blocks = []
        for kind in inputs.GROUPS:
            report = prepared[kind].report
            pair = list(report["stage_paths"])
            require(len(pair) == 2 and len(set(pair)) == 2, "one complete stage pair required")
            for path in pair:
                require(path not in recipes, "duplicate prepared stage")
                recipes[path] = binding.capture.pinned(report["stages"][path])
            blocks.append(pair)
        helper = binding.module("tools.generate_hia_current_worker_helper_prelude")
        for kind in ("helpers", "machine-plan"):
            remaining()
            recipe, generated = helper.build_recipe(ROOT, kind)
            path = helper.STAGES[kind]
            require(path not in recipes, "helper stage shadows actual prepared stage")
            recipes[path] = recipe.binary()
            blocks.append([path])
        for module_name in (
            "tools.generate_hia_current_collection_release",
            "tools.generate_hia_current_scalar_workspace_release",
            "tools.generate_hia_current_worker_launchers",
        ):
            remaining()
            module = binding.module(module_name)
            recipe = module.build_recipe(ROOT)
            require(module.RECIPE not in recipes, "current stage domain collision")
            recipes[module.RECIPE] = recipe.binary()
            blocks.append([module.RECIPE])
        require(len(recipes) == 21 and len(blocks) == 13, "complete8 pairs plus5 stages required")
        decoded = {path: prelude.decode_prelude(raw) for path, raw in recipes.items()}
        reserved = {"selfhost.image.bin", "hia-release-cold-report.json", "hia-source-build"}
        require(not set(initial) & reserved, "initial member domain contains a reserved owner product")
        available = set(initial) | {"selfhost.image.bin", "hia-release-cold-report.json"}
        order, graph = [], []
        waiting = sorted(blocks, key=lambda pair: tuple(pair))
        while waiting:
            remaining()
            chosen = None
            for block in waiting:
                pending = set(available)
                legal = True
                for path in block:
                    node = decoded[path]
                    produced = list(node["outputs"])
                    require(produced and len(produced) == len(set(produced)),
                            "empty or duplicated actual stage publications")
                    if not set(node["imports"]) <= pending:
                        legal = False
                        break
                    require(not set(produced) & (pending | reserved),
                            "stage overwrites a declared earlier or reserved owner product")
                    pending.update(produced)
                if legal:
                    chosen = block
                    break
            require(chosen is not None, "actual current stage graph has unresolved imports or a cycle")
            for path in chosen:
                node = decoded[path]
                available.update(node["outputs"])
                require(len(available) <= 514, "original512 products plus2 owner inputs exceeded")
                order.append(path)
                graph.append({"stage": path, "imports": list(node["imports"]),
                              "outputs": list(node["outputs"]),
                              "captures": [{"alias": alias, "source": name}
                                           for alias, name in node["captures"]],
                              "sha256": sv.digest(recipes[path])})
            waiting.remove(chosen)
        inputs.checked_stage_order(order, recipes)
        require(all(order.index(pair[1]) == order.index(pair[0]) + 1
                    for pair in blocks if len(pair) == 2), "actual prepared pair adjacency changed")

        planner = binding.module("tools.hia_release_source_plan")
        plan = {"schema": planner.SCHEMA,
                "member_recipe": inputs.BOOT + "current_selected_release_member_sources.tsv",
                "stage_paths": order}
        plan_ref = sv.new_file(output / "SOURCE_PLAN.json", sv.wire(plan), mode=0o600)
        binding.capture.pinned(plan_ref)
        require(planner.parse(cap.pinned(plan_ref)).document() == plan, "canonical plan relation differs")
        owner = binding.module("tools.generate_hia_release_owner")
        worker = binding.module("tools.generate_hia_worker_install_owner")
        declarations = binding.module("tools.hia_worker_installation_declarations")
        decoder = binding.module("tools.hia_worker_install_recipe_admission")
        worker_author_raw = binding.capture.read(ROOT / "tools/generate_hia_worker_install_owner.py",
                                                 limit=64 << 20)
        with planner.configured_owner(owner, ROOT, Path(plan_ref["path"]),
                                      current_core_inventory=True) as selected:
            require(selected.document() == plan, "configured owner selected another explicit plan")
            release_required = sv.native_capture_requirements(
                owner, plan, member_paths, {"stages": graph})
            worker_required = sv.native_worker_capture_requirements(
                owner, worker, worker_author_raw, declarations.protocol("03"))
            worker_stages = {
                name: binding.capture.pinned(source27.report["outputs"][name])
                for name in worker_required["stage_paths"]
            }
            worker_required = sv.worker_stage_capture_requirements(
                worker_required, worker_stages, decoder.decode_installation_recipe)
            required = sv.complete_native_capture_requirements(release_required, worker_required)
        native_sources = sv.document(binding.capture.pinned(binding.context["native_sources"]))
        inputs.exact(native_sources, {"schema", "source_inputs"}, "complete native authority required")
        require(native_sources["schema"] == sv.NATIVE_SCHEMA, "native source authority schema differs")
        needed = set(required["required_paths"]) | set(member_paths) | set(native_sources["source_inputs"])
        needed.update(name for row in graph for name in
                      (capture["source"] for capture in row["captures"]))
        cold_paths = set(sv.support_paths(binding.capture.read(ROOT / sv.CONTRACT, limit=64 << 20)))
        additional = sorted((needed & set(binding.core.rows)) - cold_paths)
        generated_names = set(source27.report["outputs"]) | set(recipes) | {plan["member_recipe"]}
        for kind in ("helpers", "machine-plan"):
            generated_names.update(helper.kind_paths(kind).values())
        for stem in ("current_release", "current_worker_install"):
            generated_names.update(inputs.BOOT + stem + "_" + part + ".hepta"
                                   for part in ("owner", "dag", "owner_packer"))
        prepared_names = set()
        for kind in inputs.GROUPS:
            prepared_names.update(prepared[kind].report["source_view_inputs"])
        require(not generated_names & set(binding.core.rows),
                "preview generated inputs shadow current Core")
        require(not prepared_names & (generated_names | set(binding.core.rows)),
                "prepared inputs shadow another authority domain")
        require(needed <= cold_paths | set(additional) | generated_names | prepared_names,
                {"unresolved_current_capture_paths": sorted(needed -
                 (cold_paths | set(additional) | generated_names | prepared_names))})
        preview_dir = output / "recipe-preview"
        preview_dir.mkdir(mode=0o700)
        previews = {}
        for index, name in enumerate(order):
            previews[name] = sv.new_file(preview_dir / ("%02d.bin" % index), recipes[name], mode=0o400)
            cap.pinned(previews[name])
        dynamic_input = {
            "schema": inputs.SCHEMA, "phase": "dynamic21", "common": binding.common,
            "prepared_inputs": prepared_refs, "source27_author": source27_ref,
            "stage_order": order, "additional_core_paths": additional,
        }
        inputs.validate_phase_shape(dynamic_input)
        result.update(status="PLANNED_CURRENT_PRODUCT_INPUTS", source_plan=plan_ref,
            dynamic_input=dynamic_input, recipe_previews=previews,
            ordered_blocks=[pair for path in order for pair in blocks if pair[0] == path],
            planning_graph={"initial_products": initial, "owner_inputs":
                ["selfhost.image.bin", "hia-release-cold-report.json"], "stages": graph},
            actual_capture_requirements=required,
            additional_core_paths=additional,
            complete_needed_source_paths=sorted(needed),
            generated_source_paths=sorted(generated_names),
            prepared_source_paths=sorted(prepared_names),
            ordering_rule="lexicographically_first_available_atomic_block_from_declared_imports",
            derived_from_actual_current_sources=True)
        remaining()
    except BaseException as error:
        result.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        if native is not None and tool_relations is not None:
            try:
                native.recheck_native_tools(binding, tool_relations)
            except BaseException as error:
                result["closure"].append({"mechanical_tool_aliases": repr(error)})
        if binding is not None:
            result["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            result["closure"].append({"complete_planning_inputs": repr(error)})
        result["finished_ns"] = time.monotonic_ns()
        result["elapsed_ns"] = result["finished_ns"] - START
        if result["finished_ns"] >= DEADLINE:
            result["closure"].append({"whole180": "planning observation expired"})
        if result["closure"]:
            result["status"] = "FAIL"
        if created:
            if result["status"] == "PLANNED_CURRENT_PRODUCT_INPUTS":
                result["dynamic_input_reference"] = sv.new_file(
                    output / "DYNAMIC_INPUT.json", sv.wire(result["dynamic_input"]), mode=0o600)
            reference = sv.new_file(output / "REPORT.json", sv.wire(result), mode=0o600)
            print(sv.wire({"schema": SCHEMA, "status": result["status"],
                          "report": reference}).decode(), end="", flush=True)
        else:
            print(sv.wire(result).decode(), end="", flush=True)
    return 0 if result["status"] == "PLANNED_CURRENT_PRODUCT_INPUTS" and time.monotonic_ns() < DEADLINE else 1

raise SystemExit(run())
