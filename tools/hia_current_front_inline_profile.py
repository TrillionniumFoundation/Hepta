"""Explicit inlined-read frontends for the complete current private Core.

The complete 1920-source emit64/raw32 selection, its guarded VMs, original
frontends, factory and sixty plans remain a named predecessor.  This separate
selection adds one recipe source and two independently built frontend roots.
Only the 52 assembly and 52 projector aliases change.  All eight selected HIA
sources already belong to the predecessor and retain every original function.

This author makes no performance, cold, delivery or installed qualification.
The original full-cold execution/cleanup limits remain 180 and 3 seconds.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import types

from tools import hia_native_budgeted_core_optimized_profile as previous
from tools import hia_front_inline_reads as front
from tools import hia_front_inline_c2_profile as retained_front

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_front_inline_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-core-front-inline-v1"
NDU_PROFILE = "current-core-front-inline-ndu-v1"
PREPARE_PATH = "tools/hia_current_front_inline_prepare.py"
WORKER_PATH = "tools/generate_hia_current_front_inline_worker_sources.py"
component = previous.component
original = component.original
reference = component.reference
AUTHORITY, COLD_FILES, SUPPORT = previous.AUTHORITY, previous.COLD_FILES, previous.SUPPORT
CURRENT_BUNDLE = original.BOOT + "cold_front_inline_current/cold_bundle_recipe.hiadat"
PARENT_AUTHORITY = (115470, "4d7df54ab5947f0a41b29fc1d3198080ee245e3020aad0b48688f5e36be847d3")
PARENT_COLD_FILES = (115448, "1650fc09bf59d2e4b8925755de7c8b1c933e407fa1c9e90e441ae6fcb828290e")
PARENT_BUNDLE = (306784, "8257c65385c2ee2dea01ef96a87cb17ee7a843dd98c4b9efba0c7f0fc62da379")
INPUT_PINS = {
    previous.SELF: (23740, "0c2cca3a6963aea08ba3bc64cd7e804d2df5e441ef882fb1b1c5d9a69a8639cf"),
    previous.PREPARE_PATH: (17535, "22b7615f5e7eb936875fd440b5cb25cf26327c82d18ae4ee9c78a549fe4f4d64"),
    previous.WORKER_PATH: (3503, "c1165405d09e2905255c4d9991084192bd1901c95c9746d424b93edf20a5cc29"),
    "tools/hia_front_inline_reads.py": (10522, "67b0adbd850da1024b66f5fb5be000ae54028b916f6c071a61f3bbf7370d44a3"),
    "tools/hia_front_inline_c2_profile.py": (11155, "bbd4e7ce5eb594f9b48edb1f6a053451114b15543659cb6cf0f596723ecf6a59"),
    "tools/hia_current_core_native_profile.py": (24136, "4b6e42500d1adfc1fcf0e74a77421a9772aae051931957365ae227855de7dc6e"),
    "tools/generate_hia_cold_toolchain_build.py": (44025, "e209a937885727880e6925d6e6b20b520f6acd58377188d26be58e1b70b79a75"),
    "tools/hia_reference_word_current_cold_profile.py": (15763, "3ad5f4e459a1e33449f9c24167980adfffca4ce976990c41ffba20595124aa75"),
    "tools/hia_current_emit64_ndu_profile.py": (21639, "78e4674acd498e140574aa47a88951c8e64641f4b71762ef2f1e7e250a79ea1e"),
}
FRONT_ROWS = ((58, "current_inline_read_assembly", 53, "assembly", 52),
              (59, "current_inline_read_projector", 54, "projector", 52))
FRONT_SOURCES = tuple(original.BOOT + front.selected_role(role) + ".hepta"
                      for role in front.PARENTS)
require, pin, document = previous.require, previous.pin, previous.document

PREPARE_EDITS = (
    ("from tools.hia_native_budgeted_core_optimized_profile import check_wrapper",
     "from tools.hia_current_front_inline_profile import check_wrapper", 1),
    ('    parser.add_argument("--ndu-profile", required=True, choices=("current-emit64-ndu-v1",))\n',
     '    parser.add_argument("--ndu-profile", required=True, choices=("current-core-front-inline-ndu-v1",))\n', 1),
    ('args.ndu_profile != "current-emit64-ndu-v1"',
     'args.ndu_profile != "current-core-front-inline-ndu-v1"', 1),
    ('    parser.add_argument("--optimized-source-profile", required=True, choices=("native-budgeted-core-emit64-raw32-v1",))\n',
     '    parser.add_argument("--optimized-source-profile", required=True, choices=("native-budgeted-core-emit64-raw32-v1",))\n'
     '    parser.add_argument("--frontend-profile", required=True, choices=("current-core-front-inline-v1",))\n', 1),
    ('    report["optimized_source_profile"] = args.optimized_source_profile\n',
     '    report["optimized_source_profile"] = args.optimized_source_profile\n'
     '    report["frontend_profile"] = args.frontend_profile\n', 1),
    ("from tools.hia_native_budgeted_core_optimized_profile import generate",
     "from tools.hia_current_front_inline_profile import generate", 1),
    ('"tools.generate_hia_native_budgeted_optimized_worker_sources"',
     '"tools.generate_hia_current_front_inline_worker_sources"', 2),
    ('from tools.hia_reference_word_current_cold_profile import CURRENT_BUNDLE',
     'from tools.hia_current_front_inline_profile import CURRENT_BUNDLE', 1),
)
WORKER_EDITS = (
    ("from tools.hia_native_budgeted_core_optimized_profile import check_wrapper",
     "from tools.hia_current_front_inline_profile import check_wrapper", 1),
    ("    p.add_argument('--ndu-profile', required=True, choices=('current-emit64-ndu-v1',))\n",
     "    p.add_argument('--ndu-profile', required=True, choices=('current-core-front-inline-ndu-v1',))\n", 1),
    ('args.ndu_profile != "current-emit64-ndu-v1"',
     'args.ndu_profile != "current-core-front-inline-ndu-v1"', 1),
    ("'tools.hia_native_budgeted_core_optimized_profile', '--ndu-package'",
     "'tools.hia_current_front_inline_profile', '--ndu-package'", 1),
)


def checked_parent_recipe(raw):
    require(type(raw) is bytes and pin(raw) == PARENT_BUNDLE,
            "complete current 58-root guarded-VM recipe differs")
    require(reference.compose_recipe(reference.inverse_recipe(raw)) == raw,
            "complete guarded-VM recipe inverse differs")
    return raw


def inverse_recipe(raw):
    require(type(raw) is bytes and len(raw) >= 256 and raw[:8] == b"HIAQBT01",
            "current frontend recipe header differs")
    if pin(raw) == PARENT_BUNDLE:
        return checked_parent_recipe(raw)
    require(struct.unpack_from("<3Q", raw, 16) == (60, 60, 907)
            and len(raw) == 256 + 120 * 384 + 907 * 288
            and struct.unpack_from("<2Q", raw, 96) == (len(raw), len(raw)),
            "current frontend complete recipe inventory differs")
    for index, name, *_ in FRONT_ROWS:
        require(raw[256 + index * 384:256 + (index + 1) * 384]
                == original.qualification_helper_row(index, name),
                "current frontend added root differs")
    end = 256 + 58 * 384
    restored = bytearray(raw[:end] + raw[end + 768:])
    struct.pack_into("<Q", restored, 16, 58)
    struct.pack_into("<2Q", restored, 96, len(restored), len(restored))
    start = 256 + (58 + 60) * 384
    counts = {row[3]: 0 for row in FRONT_ROWS}
    for i in range(907):
        at = start + i * 288
        kind, role = struct.unpack_from("<2Q", restored, at)
        length = struct.unpack_from("<Q", restored, at + 24)[0]
        require(length <= 128, "current frontend binding alias extent differs")
        alias = bytes(restored[at + 160:at + 160 + length])
        for added, _, prior, label, _ in FRONT_ROWS:
            if kind == 0 and role == added:
                require(alias == label.encode(), "current frontend added root has another alias")
                struct.pack_into("<Q", restored, at + 8, prior)
                counts[label] += 1
    require(counts == {row[3]: row[4] for row in FRONT_ROWS},
            "current frontend exact replacement counts differ")
    return checked_parent_recipe(bytes(restored))


def compose_recipe(raw):
    old = inverse_recipe(raw)
    end = 256 + 58 * 384
    added = b"".join(original.qualification_helper_row(index, name)
                     for index, name, *_ in FRONT_ROWS)
    result = bytearray(old[:end] + added + old[end:])
    struct.pack_into("<Q", result, 16, 60)
    struct.pack_into("<2Q", result, 96, len(result), len(result))
    start = 256 + 120 * 384
    counts = {row[3]: 0 for row in FRONT_ROWS}
    for i in range(907):
        at = start + i * 288
        kind, role = struct.unpack_from("<2Q", result, at)
        length = struct.unpack_from("<Q", result, at + 24)[0]
        alias = bytes(result[at + 160:at + 160 + length])
        for added, _, prior, label, _ in FRONT_ROWS:
            if kind == 0 and role == prior and alias == label.encode():
                struct.pack_into("<Q", result, at + 8, added)
                counts[label] += 1
    require(counts == {row[3]: row[4] for row in FRONT_ROWS},
            "prior current frontend binding inventory differs")
    result = bytes(result)
    require(inverse_recipe(result) == old, "complete current frontend recipe inverse differs")
    return result


def predecessor_catalog(raw, *, cold=False):
    expected = PARENT_COLD_FILES if cold else PARENT_AUTHORITY
    if pin(raw) == expected:
        previous.predecessor_catalog(raw, cold=cold)
        return raw
    value = json.loads(raw, object_pairs_hook=previous.ndu._object)
    field = "files" if cold else "paths"
    require(type(value) is dict and set(value) == ({"schema", "mode", "files"} if cold else {"schema", "paths"})
            and value["schema"] == ("hepta.hia.native-source-files.v1" if cold else "hepta.hia.native-source-authority.v1")
            and (not cold or value["mode"] == "native_only"), "current frontend catalog shape differs")
    paths = value[field]
    require(type(paths) is list and len(paths) == (1920 if cold else 1921)
            and all(type(name) is str for name in paths) and paths == sorted(set(paths))
            and paths.count(CURRENT_BUNDLE) == 1, "one current frontend recipe source must be added")
    restored = document(dict(value, **{field: [name for name in paths if name != CURRENT_BUNDLE]}))
    require(pin(restored) == expected and document(value) == raw,
            "complete current frontend catalog inverse differs")
    previous.predecessor_catalog(restored, cold=cold)
    return restored


def compose_catalog(raw, *, cold=False):
    old = predecessor_catalog(raw, cold=cold)
    value = json.loads(old, object_pairs_hook=previous.ndu._object)
    field = "files" if cold else "paths"
    require(set(FRONT_SOURCES) <= set(value[field]) and CURRENT_BUNDLE not in value[field],
            "complete selected frontend sources must already belong to the predecessor")
    value[field] = sorted([*value[field], CURRENT_BUNDLE])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == old, "complete frontend source-domain inverse differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing current frontend author differs")
    for name, expected in INPUT_PINS.items():
        require(pin(captured.read(name)) == expected, "complete current frontend input differs: " + name)
    require(captured.read(previous.SELF) == previous.EXECUTED_SOURCE,
            "executing complete 1920-source selector differs")
    previous.captured_sources(captured)
    for name, expected in front.AUTHOR_PINS.items():
        require(sha256(captured.read(name)).hexdigest() == expected,
                "complete fixed-read HIA author differs: " + name)


def source_profiles(captured):
    result = {}
    for role, spec in front.PARENTS.items():
        source = original.BOOT + role + ".hepta"
        raw = captured.read(source)
        require(pin(raw) == (spec["bytes"], spec["sha256"]), "complete original frontend source differs")
        name = original.BOOT + front.selected_role(role) + ".hepta"
        selected = captured.read(name)
        require(selected == front.rendered(role, root=captured.root),
                "complete inlined frontend is not the fixed author output")
        result[role] = {"path": name, "bytes": len(selected), "sha256": sha256(selected).hexdigest(),
                        "retained_functions": spec["functions"], "inlined_calls": spec["calls"]}
    require(len(result) == 10 and sum(row["inlined_calls"] for row in result.values()) == 876,
            "complete current frontend function/call inventory differs")
    return result


def selected_authority(captured):
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "current frontend source selection has not been normally written")
    names = component.parse_native_source_authority(authority)
    cold_names = json.loads(cold, object_pairs_hook=previous.ndu._object)["files"]
    require(len(names) == 1921 and len(cold_names) == 1920
            and set(names) == set(cold_names) | {SUPPORT}, "current frontend self-hash exclusion differs")
    old = captured.read(reference.CURRENT_BUNDLE)
    require(checked_parent_recipe(old) == old and captured.read(CURRENT_BUNDLE) == compose_recipe(old),
            "actual current frontend recipe is not its complete source author output")
    return authority


def appended_front_author():
    """Keep the entire prior ten-module constructor; change only root labels."""
    name = "tools/hia_front_inline_c2_profile.py"
    path = Path(retained_front.__file__).resolve(strict=True)
    raw = path.read_bytes()
    require(pin(raw) == INPUT_PINS[name], "complete retained frontend constructor differs")
    tree = ast.parse(raw, filename=str(path))
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name == "append_frontends"]
    code = compile(raw, str(path), "exec", dont_inherit=True)
    codes = [item for item in code.co_consts if isinstance(item, types.CodeType)
             and item.co_name == "append_frontends"]
    require(len(nodes) == len(codes) == 1
            and retained_front.append_frontends.__code__ == codes[0],
            "executing retained frontend constructor differs from captured source")
    old = nodes[0]
    current = deepcopy(old)
    calls = [node for node in ast.walk(current) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "publish_root"]
    require(len(calls) == 2 and all(len(call.args) == 3 and not call.keywords for call in calls),
            "two complete retained frontend publications required")
    before = ((55, "inline_read_assembly"), (56, "inline_read_projector"))
    for call, expected, selected in zip(calls, before, FRONT_ROWS, strict=True):
        require(ast.literal_eval(call.args[1]) == expected[0]
                and ast.literal_eval(call.args[2]) == expected[1],
                "retained frontend publication selection differs")
        call.args[1], call.args[2] = ast.Constant(selected[0]), ast.Constant(selected[1])
    restored = deepcopy(current)
    restored_calls = [node for node in ast.walk(restored) if isinstance(node, ast.Call)
                      and isinstance(node.func, ast.Attribute) and node.func.attr == "publish_root"]
    for call, expected in zip(restored_calls, before, strict=True):
        call.args[1], call.args[2] = ast.Constant(expected[0]), ast.Constant(expected[1])
    require(ast.dump(restored, include_attributes=False) == ast.dump(old, include_attributes=False),
            "complete retained ten-module frontend constructor AST inverse differs")
    namespace = dict(vars(retained_front))
    module = ast.fix_missing_locations(ast.Module(body=[current], type_ignores=[]))
    exec(compile(module, str(path), "exec", dont_inherit=True), namespace)
    return namespace["append_frontends"]


class CurrentStage(original.Stage):
    def source(self, path):
        if self.name == "descriptor-and-entries" and path == original.BUNDLE_RECIPE:
            self.build.front_bundle_uses += 1
            path = CURRENT_BUNDLE
        return super().source(path)


class CurrentBuild(original.Build):
    def __init__(self, root):
        super().__init__(root)
        self.front_bundle_uses = 0

    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage


def graph(root, *, entry=True, source_phase_profile=None, qualification_factory_profile=None):
    require(source_phase_profile == original.SOURCE_FRAME_PROFILE
            and qualification_factory_profile == original.QUALIFICATION_FACTORY_PROFILE,
            "current frontends require the complete source-frame/factory selection")
    reference.author_bytes()
    root = Path(root)
    parent = checked_parent_recipe((root / reference.CURRENT_BUNDLE).read_bytes())
    require((root / CURRENT_BUNDLE).read_bytes() == compose_recipe(parent),
            "complete current frontend recipe differs")
    reference.source_profiles(root)
    build = CurrentBuild(root)
    original.stage_semantic(build, qualification_factory_profile=qualification_factory_profile)
    original.stage_orchestration(build, entry=entry)
    original.stage_tools(build)
    original.stage_vms(build)
    reference.appended_vm_author()(build.stages[-1])
    component.append_components(build.stages[-1])
    appended_front_author()(build.stages[-1])
    original.stage_inventories(build, original.phase_sources(parent))
    original.stage_binding(build, entry=entry)
    require(len(build.stages) == 7 and build.front_bundle_uses == 1,
            "complete current seven-stage/frontend topology differs")
    require(all(len(stage.bindings) <= 64 for stage in build.stages), "original stage import bound")
    return build


def graph_relation(before, after):
    """Check every original node, root, binding and publication before writing."""
    require(len(before.stages) == len(after.stages) == 7, "complete seven-stage inventory differs")
    old_stage = before.stages[3]
    at = old_stage.publication_start + len(old_stage.publications)
    extra = [{"name": original.artifact(index, name), "path": original.root_path(index, name),
              "mode": 0o500, "flags": 1, "max_bytes": 64 << 20}
             for index, name, *_ in FRONT_ROWS]
    require(after.publications == before.publications[:at] + extra + before.publications[at:],
            "complete current publication list inverse differs")
    rows = []
    for index, (old, new) in enumerate(zip(before.stages, after.stages, strict=True)):
        require(old.index == new.index == index and old.name == new.name
                and new.publication_start == old.publication_start + (2 if index > 3 else 0),
                "current stage identity/publication interval differs")
        bindings = deepcopy(old.bindings)
        for binding in bindings:
            if binding["kind"] == 2 and binding["index"] >= at:
                binding["index"] += 2
            if index == 6 and binding.get("source") == reference.CURRENT_BUNDLE:
                binding["source"] = CURRENT_BUNDLE
        if index == 3:
            require(new.p.nodes[:len(old.p.nodes)] == old.p.nodes
                    and new.bindings[:len(bindings)] == bindings
                    and new.publications == old.publications + extra,
                    "complete current stage-three prefix differs")
            expected_sources = set(FRONT_SOURCES) | {original.BOOT + name + ".hepta" for name in (
                "seed_backend_assembly_packer", "evaluate_reference_wire_filter_packer")}
            expected_sources -= {row["source"] for row in old.bindings if row["kind"] == 1}
            added = new.bindings[len(bindings):]
            require({row["source"] for row in added if row["kind"] == 1} == expected_sources,
                    "current frontend actual source import inventory differs")
            require(all(row["kind"] == 1 or row == {"alias": "tmp-seed-cold-bulk-word", "kind": 2,
                    "index": before.by_publication["tmp-seed-cold-bulk-word"]} for row in added),
                    "current frontend introduced an unrelated compiler input")
            calls = [meta for _, meta in new.p.nodes[len(old.p.nodes):] if meta["operation"] == 5]
            require(len(calls) == 40, "ten complete modules, two packers and two products require forty calls")
        else:
            require(new.p.pack() == old.p.pack() and new.p.nodes == old.p.nodes
                    and new.bindings == bindings and new.publications == old.publications,
                    "complete unrelated stage differs: " + old.name)
            calls = []
        rows.append({"index": index, "name": old.name, "retained_nodes": len(old.p.nodes),
                     "current_nodes": len(new.p.nodes), "additional_native_calls": len(calls),
                     "retained_plan_sha256": sha256(old.p.pack()).hexdigest(),
                     "current_plan_sha256": sha256(new.p.pack()).hexdigest(),
                     "retained_bindings": old.bindings, "current_bindings": new.bindings})
    return {"schema": "hepta.hia.current-front-inline-plan-relation.v1", "stages": rows,
            "retained_publications": before.publications, "current_publications": after.publications,
            "additional_native_calls": 40, "original_roots_retained": 58,
            "qualification_roots": 60, "qualification_phases": 60, "qualification_bindings": 907,
            "qualification_inherited": False, "performance_claimed": False,
            "whole_cold_work_seconds": 180, "whole_cold_cleanup_seconds": 3}


def wrapper_source(kind, raw):
    name, edits = ((previous.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
                   (previous.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and pin(raw) == INPUT_PINS[name],
            "complete retained current normal entry differs")
    result = raw
    for before, after, count in edits:
        before, after = before.encode(), after.encode()
        require(result.count(before) == count, "frontend normal entry substitution is not exact")
        result = result.replace(before, after, count)
    require(inverse_wrapper(kind, result) == raw, "whole current normal entry inverse differs")
    return result


def inverse_wrapper(kind, raw):
    name, edits = ((previous.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
                   (previous.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and type(raw) is bytes, "unknown current frontend normal entry")
    result = raw
    for before, after, count in reversed(edits):
        before, after = before.encode(), after.encode()
        require(result.count(after) == count, "frontend normal entry inverse is not exact")
        result = result.replace(after, before, count)
    require(pin(result) == INPUT_PINS[name], "complete retained normal entry inverse bytes differ")
    return result


def check_wrapper(path, kind):
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    target, prior = ((PREPARE_PATH, previous.PREPARE_PATH) if kind == "prepare" else
                     (WORKER_PATH, previous.WORKER_PATH) if kind == "worker" else (None, None))
    require(target is not None and path == root / target, "frontend normal entry path differs")
    captured, primary = previous.ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(prior)),
                "complete current frontend normal entry differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def selected_ndu_source(raw):
    """Retain every actual 205-call/89-source check; add one unrelated recipe."""
    name = "tools/hia_current_emit64_ndu_profile.py"
    require(pin(raw) == INPUT_PINS[name] and raw == previous.emit_ndu.EXECUTED_SOURCE,
            "complete current observed NDU selector differs")
    text = raw.decode("utf-8")
    nodes = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)
             and node.name == "_actual_authority"]
    require(len(nodes) == 1, "one original NDU authority function required")
    before = ast.get_source_segment(text, nodes[0])
    after = "def _actual_authority(captured):\n    return _frontend_actual_authority(captured)"
    require(text.count(before) == 1 and text.count("    expected_paths = 1920\n") == 1
            and "    expected_paths = 1921\n" not in text,
            "exact current NDU authority/count edges required")
    result = text.replace(before, after, 1).replace("    expected_paths = 1920\n",
                                                  "    expected_paths = 1921\n", 1)
    inverse = result.replace(after, before, 1).replace("    expected_paths = 1921\n",
                                                      "    expected_paths = 1920\n", 1)
    require(inverse.encode() == raw, "whole current observed NDU selector inverse differs")
    return result.encode()


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit current frontend NDU source domain")
    captured, primary = previous.ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        name = "tools/hia_current_emit64_ndu_profile.py"
        namespace = previous.ndu._captured_namespace(selected_ndu_source(captured.read(name)),
            captured.root / name, "tools._current_front_inline_ndu_comparison")
        namespace["_frontend_actual_authority"] = selected_authority
        # Original observations, inputs and product bytes are all rechecked.
        # The added recipe is outside that 89-source construction domain.
        return namespace["package_policy"](profile=previous.emit_ndu.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def generate(root=ROOT, entry=True, *, source_phase_profile=None, qualification_factory_profile=None):
    captured, primary = previous.ndu.Capture(root), None
    try:
        selected_authority(captured)
        require(captured.read(PREPARE_PATH) == wrapper_source("prepare", captured.read(previous.PREPARE_PATH)),
                "selected current frontend preparation source differs")
        profiles = source_profiles(captured)
        core_previous = component.reference.graph(root, entry=entry,
                              source_phase_profile=source_phase_profile,
                              qualification_factory_profile=qualification_factory_profile)
        old = component.graph(root, entry=entry, source_phase_profile=source_phase_profile,
                              qualification_factory_profile=qualification_factory_profile)
        core_relation = component.graph_relation(core_previous, old)
        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,
                        qualification_factory_profile=qualification_factory_profile)
        relation = graph_relation(old, current)
        result = current.finish(Path(root) / original.PLANS)
        require(set(FRONT_SOURCES) | {CURRENT_BUNDLE} <= set(result["source_paths"]),
                "current frontend construction omitted actual sources")
        result.update(reference_vm_profile=reference.PROFILE, original_roots_retained=58,
                      current_vm_roots=[row[0] for row in reference.VM_ROWS],
                      core_component_profile=component.PROFILE,
                      core_component_sources=list(component.EXTRA_SOURCES),
                      core_component_publications=list(component.PUBLICATIONS),
                      core_component_plan_relation=core_relation,
                      core_pipeline_profile=previous.parent.parent.PROFILE,
                      core_pipeline_source=previous.parent.parent.PACKER,
                      private_header_profile=previous.parent.PROFILE,
                      private_header_source=previous.parent.HEADER,
                      native_budgeted_profile=previous.retained.PROFILE,
                      native_budgeted_source=previous.PROJECTOR,
                      optimized_source_profile=previous.PROFILE,
                      optimized_compiler_source="examples/hia_bootstrap/selfhost.hepta",
                      optimized_driver_source="examples/hia_bootstrap/cold_qualification_driver.hepta",
                      frontend_profile=PROFILE, current_frontend_roots=[row[0] for row in FRONT_ROWS],
                      current_frontend_sources=profiles, current_frontend_plan_relation=relation,
                      pipeline_packer_native_built=False, private_header_target_native_built=False,
                      native_budgeted_projector_native_built=False,
                      whole_cold_qualified=False, performance_claimed=False)
        return result
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured, primary = previous.ndu.Capture(root), None
    try:
        captured_sources(captured)
        old_recipe = captured.read(reference.CURRENT_BUNDLE)
        return {AUTHORITY: compose_catalog(captured.read(AUTHORITY)),
                COLD_FILES: compose_catalog(captured.read(COLD_FILES), cold=True),
                CURRENT_BUNDLE: compose_recipe(old_recipe),
                PREPARE_PATH: wrapper_source("prepare", captured.read(previous.PREPARE_PATH)),
                WORKER_PATH: wrapper_source("worker", captured.read(previous.WORKER_PATH))}
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ndu-package", action="store_true")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    require(root == ROOT, "current frontend author must run from its actual selected source tree")
    if args.ndu_package:
        raw = package_policy(profile=NDU_PROFILE, root=root)
        outputs = {"examples/hia_bootstrap/ndu_package_members.hepta": raw}
    else:
        outputs = catalog_outputs(root)
    for name, raw in outputs.items():
        path = root / name
        if args.check:
            require(path.read_bytes() == raw, "complete current frontend author output differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
        "outputs": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} for name, raw in outputs.items()},
        "original_roots_retained": 58, "qualification_roots": 60, "qualification_phases": 60,
        "native_source_paths": 1921, "cold_input_paths": 1920, "additional_build_native_calls": 40,
        "native_calls_by_author": 0, "performance_claimed": False, "whole_cold_qualified": False,
        "installed_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
