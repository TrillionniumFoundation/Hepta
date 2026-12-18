"""Explicit current source exporter selection in the original native build.

All seven native plans and their publications are preserved. One orchestration
source binding selects the complete batched-sync HIA exporter. The retained
exporter and argument-journal profiles remain independently reproducible.
Source preparation does not grant a cold or installed qualification.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from tools import hia_current_argument_journal_profile as previous
from tools import generate_hia_cold_source_export_batched_sync as exporter_author

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_export_sync_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-source-export-batched-sync-v1"
NDU_PROFILE = "current-source-export-batched-sync-ndu-v1"
PREPARE_PATH = "tools/hia_current_export_sync_prepare.py"
WORKER_PATH = "tools/generate_hia_current_export_sync_worker_sources.py"
OLD_EXPORTER = "examples/hia_bootstrap/cold_source_export.hepta"
EXPORTER = exporter_author.OUTPUT
EXPORTER_ROLE = Path(EXPORTER).stem
AUTHORITY, COLD_FILES, SUPPORT = previous.AUTHORITY, previous.COLD_FILES, previous.SUPPORT
CURRENT_BUNDLE = previous.CURRENT_BUNDLE
original, component = previous.original, previous.component
require, pin, document, substitute = previous.require, previous.pin, previous.document, previous.substitute
ndu = previous.previous.previous.ndu
INPUT_PINS = {
    previous.SELF: (20999, "9677dea4a5ef1e4292e5f2202b827ba36ee82bdac66d841f8e54a834a97e7de5"),
    previous.PREPARE_PATH: (17894, "ec27ad22bf6f8196d3a9dc814e4d3557df50f5f56bb1ddc679d7a60c36336403"),
    previous.WORKER_PATH: (3521, "96bb0fa94eb390b4b7f8a431e28cd695c57ab6030e0abc275c1b38317ed1827e"),
    "tools/hia_cold_source_export_batched_sync.py": (3100, "d7b54bd5b5067d5cf449341ca3f4880a8fee480c5b05e390c90fa8bdecaa87c4"),
    "tools/generate_hia_cold_source_export_batched_sync.py": (2871, "2b449f4872a95af031e0748da764f760231fb8f671acc1c789dbfa9b2537d6a5"),
    "tools/generate_hia_cold_source_export.py": (16956, "8d62641eace1c3fde8390570d29d18f27324e57af5fe169e65ab0cb9f54df64d"),
    OLD_EXPORTER: (125601, "62f6644f4dd101bd7269d3b04154e620f4230bb2fce47b37f8912b7ab5759f9b"),
    EXPORTER: (126707, "6c135ef45f7b278f524186252e6be198557d10c63799b6dc47ee8ef0b8ea5bf2"),
}

PREPARE_EDITS = (
    ("from tools.hia_current_argument_journal_profile import check_wrapper",
     "from tools.hia_current_export_sync_profile import check_wrapper", 1),
    ('choices=("current-core-argument-journal-ndu-v1",)',
     'choices=("current-source-export-batched-sync-ndu-v1",)', 1),
    ('args.ndu_profile != "current-core-argument-journal-ndu-v1"',
     'args.ndu_profile != "current-source-export-batched-sync-ndu-v1"', 1),
    ('    parser.add_argument("--argument-journal-profile", required=True, choices=("current-core-argument-journal-v1",))\n',
     '    parser.add_argument("--argument-journal-profile", required=True, choices=("current-core-argument-journal-v1",))\n'
     '    parser.add_argument("--source-export-profile", required=True, choices=("current-source-export-batched-sync-v1",))\n', 1),
    ('    report["argument_journal_profile"] = args.argument_journal_profile\n',
     '    report["argument_journal_profile"] = args.argument_journal_profile\n'
     '    report["source_export_profile"] = args.source_export_profile\n', 1),
    ("from tools.hia_current_argument_journal_profile import generate",
     "from tools.hia_current_export_sync_profile import generate", 1),
    ('"tools.generate_hia_current_argument_journal_worker_sources"',
     '"tools.generate_hia_current_export_sync_worker_sources"', 2),
    ('from tools.hia_current_argument_journal_profile import CURRENT_BUNDLE',
     'from tools.hia_current_export_sync_profile import CURRENT_BUNDLE', 1),
)
WORKER_EDITS = (
    ("from tools.hia_current_argument_journal_profile import check_wrapper",
     "from tools.hia_current_export_sync_profile import check_wrapper", 1),
    ("choices=('current-core-argument-journal-ndu-v1',)",
     "choices=('current-source-export-batched-sync-ndu-v1',)", 1),
    ('args.ndu_profile != "current-core-argument-journal-ndu-v1"',
     'args.ndu_profile != "current-source-export-batched-sync-ndu-v1"', 1),
    ("'tools.hia_current_argument_journal_profile', '--ndu-package'",
     "'tools.hia_current_export_sync_profile', '--ndu-package'", 1),
)
WRAPPERS = {
    "prepare": (PREPARE_PATH, previous.PREPARE_PATH, PREPARE_EDITS),
    "worker": (WORKER_PATH, previous.WORKER_PATH, WORKER_EDITS),
}


def wrapper_source(kind, raw):
    require(kind in WRAPPERS and type(raw) is bytes, "unknown current exporter normal entry")
    _, parent, edits = WRAPPERS[kind]
    require(pin(raw) == INPUT_PINS[parent], "complete predecessor normal entry differs")
    result = substitute(raw.decode(), edits).encode()
    require(inverse_wrapper(kind, result) == raw, "complete normal entry inverse differs")
    return result


def inverse_wrapper(kind, raw):
    require(kind in WRAPPERS and type(raw) is bytes, "unknown current exporter normal entry")
    _, parent, edits = WRAPPERS[kind]
    result = substitute(raw.decode(), edits, inverse=True).encode()
    require(pin(result) == INPUT_PINS[parent], "unrelated normal-entry source changed")
    return result


def predecessor_catalog(raw, *, cold=False):
    require(type(raw) is bytes, "complete native authority bytes required")
    value = json.loads(raw, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    require(type(value) is dict and set(value) == ({"schema", "mode", "files"} if cold else {"schema", "paths"})
            and type(value[field]) is list and all(type(name) is str for name in value[field])
            and value[field] == sorted(set(value[field])) and document(value) == raw,
            "complete current exporter authority shape differs")
    if EXPORTER not in value[field]:
        require(previous.compose_catalog(raw, cold=cold) == raw,
                "retained complete argument-journal authority differs")
        return raw
    require(len(value[field]) == (1922 if cold else 1923)
            and value[field].count(EXPORTER) == 1 and OLD_EXPORTER in value[field],
            "one new exporter source and the complete predecessor are required")
    restored = document(dict(value, **{field: [name for name in value[field] if name != EXPORTER]}))
    require(previous.compose_catalog(restored, cold=cold) == restored,
            "complete current exporter authority inverse differs")
    return restored


def compose_catalog(raw, *, cold=False):
    old = predecessor_catalog(raw, cold=cold)
    value = json.loads(old, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    value[field] = sorted([*value[field], EXPORTER])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == old,
            "complete current exporter source-domain inverse differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing current exporter author differs")
    for name, expected in INPUT_PINS.items():
        require(pin(captured.read(name)) == expected, "complete current exporter input differs: " + name)
    require(captured.read(previous.SELF) == previous.EXECUTED_SOURCE,
            "loaded complete argument-journal predecessor differs")
    previous.captured_sources(captured)


def exporter_relation(captured):
    raw, proof = exporter_author.rendered()
    require(raw == captured.read(EXPORTER) and pin(raw) == INPUT_PINS[EXPORTER]
            and proof["functions"] == 30 and proof["blocks"] == 493
            and proof["operations"] == 1989 and proof["changed_functions"] == ["files", "walk"]
            and proof["full_source_inverse"] is True
            and proof["whole_original_core_reconstructed"] is True,
            "complete current exporter source relation differs")
    return proof


def selected_authority(captured):
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "current exporter complete source selection has not been normally written")
    names = component.parse_native_source_authority(authority)
    cold_names = json.loads(cold, object_pairs_hook=ndu._object)["files"]
    require(len(names) == 1923 and len(cold_names) == 1922
            and set(names) == set(cold_names) | {SUPPORT}, "complete self-hash exclusion differs")
    front = previous.previous
    parent = captured.read(front.reference.CURRENT_BUNDLE)
    require(front.checked_parent_recipe(parent) == parent
            and captured.read(CURRENT_BUNDLE) == front.compose_recipe(parent),
            "all sixty qualification phases and 907 bindings must remain exact")
    previous.driver_relation(captured)
    exporter_relation(captured)
    return authority


def check_wrapper(path, kind):
    require(sys.flags.optimize == 0, "original normal-entry assertions must remain enabled")
    require(kind in WRAPPERS, "unknown current exporter normal entry")
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    target, parent, _ = WRAPPERS[kind]
    require(path == root / target, "current exporter normal entry path differs")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(parent)),
                "complete current exporter normal entry differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


class CurrentStage(previous.CurrentStage):
    def source(self, path):
        if self.name == "orchestration" and path == OLD_EXPORTER:
            self.build.exporter_uses += 1
            path = EXPORTER
        return super().source(path)

    def profile(self, role):
        if self.name == "orchestration" and role == "cold_source_export":
            role = EXPORTER_ROLE
        return super().profile(role)


class CurrentBuild(previous.CurrentBuild):
    def __init__(self, root):
        super().__init__(root)
        self.exporter_uses = 0

    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage


def graph(root, **arguments):
    # The retained function is the complete frontend graph used by the
    # argument-journal predecessor. This subclass keeps its journal selection.
    build = previous.retained_function("graph", {"CurrentBuild": CurrentBuild})(root, **arguments)
    require(build.argument_driver_uses == 1 and build.exporter_uses == 1,
            "one actual journal and one actual exporter substitution required")
    return build


def graph_relation(before, after):
    require(len(before.stages) == len(after.stages) == 7 and before.publications == after.publications
            and before.by_publication == after.by_publication, "complete seven-stage publications differ")
    rows, substitutions = [], 0
    for index, (old, new) in enumerate(zip(before.stages, after.stages, strict=True)):
        bindings = deepcopy(old.bindings)
        for binding in bindings:
            if old.name == "orchestration" and binding.get("source") == OLD_EXPORTER:
                binding["source"] = EXPORTER
                substitutions += 1
        require(old.index == new.index == index and old.name == new.name
                and old.publication_start == new.publication_start
                and old.publications == new.publications and old.p.pack() == new.p.pack()
                and old.p.nodes == new.p.nodes and new.bindings == bindings,
                "unrelated complete stage or native operation differs: " + old.name)
        rows.append({"index": index, "name": old.name, "nodes": len(old.p.nodes),
                     "plan_sha256": sha256(old.p.pack()).hexdigest(),
                     "retained_bindings": old.bindings, "current_bindings": new.bindings})
    require(substitutions == 1 and after.exporter_uses == 1
            and before.argument_driver_uses == after.argument_driver_uses == 1,
            "one complete exporter binding and retained journal selection required")
    return {"schema": "hepta.hia.current-export-sync-plan-relation.v1", "stages": rows,
            "publications": after.publications, "source_substitutions": substitutions,
            "additional_native_calls": 0, "qualification_roots": 60,
            "qualification_phases": 60, "qualification_bindings": 907,
            "whole_cold_work_seconds": 180, "whole_cold_cleanup_seconds": 3,
            "qualification_inherited": False, "whole_cold_qualified": False}


GENERATE_EDITS = (
    ('wrapper_source("prepare", captured.read(_argument_previous.PREPARE_PATH))',
     'wrapper_source("prepare", captured.read(_export_previous.PREPARE_PATH))', 1),
    ('        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,\n',
     '        retained_argument = _export_previous.graph(root, entry=entry,\n'
     '            source_phase_profile=source_phase_profile, qualification_factory_profile=qualification_factory_profile)\n'
     '        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,\n', 1),
    ('        argument_relation = argument_graph_relation(retained_front, current)\n',
     '        argument_relation = argument_graph_relation(retained_front, retained_argument)\n'
     '        export_relation = export_graph_relation(retained_argument, current)\n', 1),
    ('                      argument_journal_plan_relation=argument_relation,',
     '                      argument_journal_plan_relation=argument_relation,\n'
     '                      source_export_profile=_export_PROFILE, source_export_source=_export_EXPORTER,\n'
     '                      source_export_plan_relation=export_relation,', 1),
)


def generate(root=ROOT, **arguments):
    selected = previous.retained_function("generate", {
        "selected_authority": selected_authority, "PREPARE_PATH": PREPARE_PATH,
        "wrapper_source": wrapper_source, "graph": graph,
        "_argument_previous": previous.previous, "argument_graph_relation": previous.graph_relation,
        "_argument_DRIVER": previous.DRIVER, "_argument_PROFILE": previous.PROFILE,
        "_export_previous": previous, "export_graph_relation": graph_relation,
        "_export_EXPORTER": EXPORTER, "_export_PROFILE": PROFILE},
        (*previous.GENERATE_EDITS, *GENERATE_EDITS))
    result = selected(root, **arguments)
    require(EXPORTER in result["source_paths"] and previous.DRIVER in result["source_paths"]
            and result["source_export_profile"] == PROFILE
            and result["argument_journal_profile"] == previous.PROFILE,
            "actual exporter/journal source or complete constructor profile omitted")
    return result


def selected_ndu_source(raw):
    before = previous.selected_ndu_source(raw)
    edits = (("    expected_paths = 1922\n", "    expected_paths = 1923\n", 1),)
    after = substitute(before.decode(), edits).encode()
    require(substitute(after.decode(), edits, inverse=True).encode() == before,
            "complete original NDU selector inverse differs")
    return after


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit current exporter NDU selection")
    captured, primary = ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        emit = previous.previous.previous.emit_ndu
        rank = json.loads(captured.read(emit.RANK), object_pairs_hook=emit._object)
        require(len(rank["source_files"]) == 89
                and not {OLD_EXPORTER, EXPORTER, previous.OLD_DRIVER, previous.DRIVER}.intersection(rank["source_files"]),
                "exporter or journal change entered the actually observed NDU source domain")
        namespace = ndu._captured_namespace(selected_ndu_source(captured.read(emit.SELF)),
            captured.root / emit.SELF, "tools._current_export_sync_ndu_comparison")
        namespace["_argument_actual_authority"] = selected_authority
        return namespace["package_policy"](profile=emit.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        exporter_relation(captured)
        result = {AUTHORITY: compose_catalog(captured.read(AUTHORITY)),
                  COLD_FILES: compose_catalog(captured.read(COLD_FILES), cold=True)}
        for kind, (target, parent, _) in WRAPPERS.items():
            result[target] = wrapper_source(kind, captured.read(parent))
        return result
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
    require(root == ROOT, "current exporter author must run from its complete selected source")
    outputs = ({"examples/hia_bootstrap/ndu_package_members.hepta": package_policy(profile=NDU_PROFILE, root=root)}
               if args.ndu_package else catalog_outputs(root))
    for name, raw in outputs.items():
        path = root / name
        if args.check:
            require(path.read_bytes() == raw, "complete current exporter output differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
        "outputs": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} for name, raw in outputs.items()},
        "native_source_paths": 1923, "cold_input_paths": 1922, "qualification_phases": 60,
        "qualification_bindings": 907, "native_calls_by_author": 0,
        "whole_cold_qualified": False, "installed_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
