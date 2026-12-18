"""Explicit complete-current Core selection with full argument journals.

Only one orchestration source binding changes. All seven construction plans,
all sixty qualification plans, the 907 qualification bindings, original roots,
full producer checks and original 180+3-second cold limits remain required.
The retained frontend and 32-byte journal profiles are separate predecessors.
This development author does not grant a cold or installed qualification.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from tools import hia_current_front_inline_profile as previous
from tools import generate_hia_cold_argument_record_driver as driver_author

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_argument_journal_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-core-argument-journal-v1"
NDU_PROFILE = "current-core-argument-journal-ndu-v1"
PREPARE_PATH = "tools/hia_current_argument_journal_prepare.py"
WORKER_PATH = "tools/generate_hia_current_argument_journal_worker_sources.py"
PRESEED_PATH = "tools/hia_current_argument_journal_preseed.py"
OLD_PRESEED = "tools/hia_native_cold_preseed.py"
OLD_DRIVER = "examples/hia_bootstrap/cold_qualification_driver.hepta"
DRIVER = driver_author.OUTPUT
DRIVER_ROLE = Path(DRIVER).stem
AUTHORITY, COLD_FILES, SUPPORT = previous.AUTHORITY, previous.COLD_FILES, previous.SUPPORT
CURRENT_BUNDLE = previous.CURRENT_BUNDLE
original, component = previous.original, previous.component
require, pin, document = previous.require, previous.pin, previous.document
INPUT_PINS = {
    previous.SELF: (31308, "592334cee82b90e599cef6383c2bbda36275a47a06ba4fe1177c47a9cffc7924"),
    previous.PREPARE_PATH: (17679, "cb09f1557a985cf31b8152fd153d793f3c4cb0b969679d6867b780c144ab3c94"),
    previous.WORKER_PATH: (3505, "e9f580178eeb9bc714525820d59e8d7ca214eef2dca10b63db99852b3562b739"),
    OLD_PRESEED: (17142, "60b2c24d6a7592f38cfde3d2c4dd08acfaecd9255401344706ab3c1118e83bdb"),
    "tools/hia_cold_argument_record_coalescing.py": (3780, "f8f399f5a3e1bfd95777e5c201a3ddde8e7ce939bb4ec6731bdfff80763b04b5"),
    "tools/generate_hia_cold_argument_record_driver.py": (2812, "e659b36d58bfaaef90eceb669c552620d457650dd38674a08a84b6b4fd8b50d2"),
    OLD_DRIVER: (386764, "c1b38b792e50de452ad26e34e01f6fcaeceeac9741b7bdac9563b3843bd9d058"),
    DRIVER: (386766, "d202ea776270029149609602ca9b4e4e27de416e2374b7bf14a1d66d539ffae1"),
}

PREPARE_EDITS = (
    ("from tools.hia_current_front_inline_profile import check_wrapper",
     "from tools.hia_current_argument_journal_profile import check_wrapper", 1),
    ('choices=("current-core-front-inline-ndu-v1",)',
     'choices=("current-core-argument-journal-ndu-v1",)', 1),
    ('args.ndu_profile != "current-core-front-inline-ndu-v1"',
     'args.ndu_profile != "current-core-argument-journal-ndu-v1"', 1),
    ('    parser.add_argument("--frontend-profile", required=True, choices=("current-core-front-inline-v1",))\n',
     '    parser.add_argument("--frontend-profile", required=True, choices=("current-core-front-inline-v1",))\n'
     '    parser.add_argument("--argument-journal-profile", required=True, choices=("current-core-argument-journal-v1",))\n', 1),
    ('    report["frontend_profile"] = args.frontend_profile\n',
     '    report["frontend_profile"] = args.frontend_profile\n'
     '    report["argument_journal_profile"] = args.argument_journal_profile\n', 1),
    ("from tools.hia_current_front_inline_profile import generate",
     "from tools.hia_current_argument_journal_profile import generate", 1),
    ('"tools.generate_hia_current_front_inline_worker_sources"',
     '"tools.generate_hia_current_argument_journal_worker_sources"', 2),
    ('from tools.hia_current_front_inline_profile import CURRENT_BUNDLE',
     'from tools.hia_current_argument_journal_profile import CURRENT_BUNDLE', 1),
)
WORKER_EDITS = (
    ("from tools.hia_current_front_inline_profile import check_wrapper",
     "from tools.hia_current_argument_journal_profile import check_wrapper", 1),
    ("choices=('current-core-front-inline-ndu-v1',)",
     "choices=('current-core-argument-journal-ndu-v1',)", 1),
    ('args.ndu_profile != "current-core-front-inline-ndu-v1"',
     'args.ndu_profile != "current-core-argument-journal-ndu-v1"', 1),
    ("'tools.hia_current_front_inline_profile', '--ndu-package'",
     "'tools.hia_current_argument_journal_profile', '--ndu-package'", 1),
)
PRESEED_EDITS = (
    ('self.flat("cold_qualification_driver", "cold-bulk-word")',
     'self.flat("cold_qualification_driver_argument_records", "cold-bulk-word")', 1),
    ('"examples/hia_bootstrap/cold_qualification_driver.hepta"',
     '"examples/hia_bootstrap/cold_qualification_driver_argument_records.hepta"', 2),
    ('def main():\n    parser = argparse.ArgumentParser(description=__doc__)\n',
     'def main():\n    from tools.hia_current_argument_journal_profile import check_wrapper\n'
     '    check_wrapper(Path(__file__), "preseed")\n'
     '    parser = argparse.ArgumentParser(description=__doc__)\n', 1),
    ('    parser.add_argument("--root-receipt", type=Path, required=True)\n',
     '    parser.add_argument("--root-receipt", type=Path, required=True)\n'
     '    parser.add_argument("--argument-journal-profile", required=True, choices=("current-core-argument-journal-v1",))\n', 1),
    ('    builder = Builder(args.source, args.output, args.root_receipt)\n',
     '    if args.source.resolve(strict=True) != Path(__file__).resolve(strict=True).parents[1]:\n'
     '        raise ValueError("argument-journal preseed must use its complete selected source")\n'
     '    builder = Builder(args.source, args.output, args.root_receipt)\n'
     '    builder.record["argument_journal_profile"] = args.argument_journal_profile\n', 1),
)
WRAPPERS = {
    "prepare": (PREPARE_PATH, previous.PREPARE_PATH, PREPARE_EDITS),
    "worker": (WORKER_PATH, previous.WORKER_PATH, WORKER_EDITS),
    "preseed": (PRESEED_PATH, OLD_PRESEED, PRESEED_EDITS),
}


def substitute(text, edits, *, inverse=False):
    require(type(text) is str, "complete source text required")
    for before, after, count in (reversed(edits) if inverse else edits):
        old, new = (after, before) if inverse else (before, after)
        require(text.count(old) == count, "exact complete-source substitution differs")
        text = text.replace(old, new, count)
    return text


def wrapper_source(kind, raw):
    require(kind in WRAPPERS and type(raw) is bytes, "unknown argument-journal normal entry")
    _, parent, edits = WRAPPERS[kind]
    require(pin(raw) == INPUT_PINS[parent], "complete predecessor normal entry differs")
    result = substitute(raw.decode(), edits).encode()
    require(inverse_wrapper(kind, result) == raw, "complete normal entry inverse differs")
    return result


def inverse_wrapper(kind, raw):
    require(kind in WRAPPERS and type(raw) is bytes, "unknown argument-journal normal entry")
    _, parent, edits = WRAPPERS[kind]
    result = substitute(raw.decode(), edits, inverse=True).encode()
    require(pin(result) == INPUT_PINS[parent], "unrelated normal-entry source changed")
    return result


def predecessor_catalog(raw, *, cold=False):
    require(type(raw) is bytes, "complete native authority bytes required")
    value = json.loads(raw, object_pairs_hook=previous.previous.ndu._object)
    field = "files" if cold else "paths"
    require(type(value) is dict and set(value) == ({"schema", "mode", "files"} if cold else {"schema", "paths"})
            and type(value[field]) is list and all(type(name) is str for name in value[field])
            and value[field] == sorted(set(value[field])) and document(value) == raw,
            "complete argument-journal native authority shape differs")
    if DRIVER not in value[field]:
        require(previous.compose_catalog(raw, cold=cold) == raw,
                "retained complete frontend authority differs")
        return raw
    require(len(value[field]) == (1921 if cold else 1922)
            and value[field].count(DRIVER) == 1 and OLD_DRIVER in value[field],
            "one new journal source and the complete predecessor are required")
    restored = document(dict(value, **{field: [name for name in value[field] if name != DRIVER]}))
    require(previous.compose_catalog(restored, cold=cold) == restored,
            "complete argument-journal authority inverse differs")
    return restored


def compose_catalog(raw, *, cold=False):
    old = predecessor_catalog(raw, cold=cold)
    value = json.loads(old, object_pairs_hook=previous.previous.ndu._object)
    field = "files" if cold else "paths"
    value[field] = sorted([*value[field], DRIVER])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == old,
            "complete argument-journal source-domain inverse differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing argument-journal author differs")
    for name, expected in INPUT_PINS.items():
        require(pin(captured.read(name)) == expected, "complete argument-journal input differs: " + name)
    require(captured.read(previous.SELF) == previous.EXECUTED_SOURCE,
            "loaded complete frontend predecessor differs")
    previous.captured_sources(captured)


def driver_relation(captured):
    raw, proof = driver_author.rendered()
    require(raw == captured.read(DRIVER) and pin(raw) == INPUT_PINS[DRIVER]
            and proof["retained_functions"] == 74 and proof["blocks"] == 1292
            and proof["operations"] == 6544 and proof["full_source_inverse"] is True
            and proof["full_core_inverse"] is True, "complete HIA journal source relation differs")
    return proof


def selected_authority(captured):
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "argument-journal complete source selection has not been normally written")
    names = component.parse_native_source_authority(authority)
    cold_names = json.loads(cold, object_pairs_hook=previous.previous.ndu._object)["files"]
    require(len(names) == 1922 and len(cold_names) == 1921
            and set(names) == set(cold_names) | {SUPPORT}, "complete self-hash exclusion differs")
    parent = captured.read(previous.reference.CURRENT_BUNDLE)
    require(previous.checked_parent_recipe(parent) == parent
            and captured.read(CURRENT_BUNDLE) == previous.compose_recipe(parent),
            "all sixty qualification phases and 907 bindings must remain exact")
    driver_relation(captured)
    return authority


def check_wrapper(path, kind):
    require(sys.flags.optimize == 0, "original normal-entry assertions must remain enabled")
    require(kind in WRAPPERS, "unknown argument-journal normal entry")
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    target, parent, _ = WRAPPERS[kind]
    require(path == root / target, "argument-journal normal entry path differs")
    captured, primary = previous.previous.ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(parent)),
                "complete argument-journal normal entry differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


class CurrentStage(previous.CurrentStage):
    def source(self, path):
        if self.name == "orchestration" and path == OLD_DRIVER:
            self.build.argument_driver_uses += 1
            path = DRIVER
        return super().source(path)

    def profile(self, role):
        if self.name == "orchestration" and role == "cold_qualification_driver":
            role = DRIVER_ROLE
        return super().profile(role)


class CurrentBuild(previous.CurrentBuild):
    def __init__(self, root):
        super().__init__(root)
        self.argument_driver_uses = 0

    def stage(self, name):
        stage = CurrentStage(self, len(self.stages), name)
        self.stages.append(stage)
        return stage


def retained_function(name, namespace, edits=()):
    raw = (ROOT / previous.SELF).read_bytes()
    require(pin(raw) == INPUT_PINS[previous.SELF] and raw == previous.EXECUTED_SOURCE,
            "complete frontend constructor source differs")
    text = raw.decode()
    nodes = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, "one complete retained constructor required")
    before = ast.get_source_segment(text, nodes[0])
    after = substitute(before, edits)
    require(substitute(after, edits, inverse=True) == before, "whole retained constructor inverse differs")
    scope = dict(vars(previous), **namespace)
    exec(compile(after, str(ROOT / previous.SELF), "exec", dont_inherit=True), scope)
    return scope[name]


def graph(root, **arguments):
    build = retained_function("graph", {"CurrentBuild": CurrentBuild})(root, **arguments)
    require(build.argument_driver_uses == 1, "exactly one actual driver source substitution required")
    return build


def graph_relation(before, after):
    require(len(before.stages) == len(after.stages) == 7 and before.publications == after.publications
            and before.by_publication == after.by_publication, "complete seven-stage publications differ")
    rows, substitutions = [], 0
    for index, (old, new) in enumerate(zip(before.stages, after.stages, strict=True)):
        bindings = deepcopy(old.bindings)
        for binding in bindings:
            if old.name == "orchestration" and binding.get("source") == OLD_DRIVER:
                binding["source"] = DRIVER
                substitutions += 1
        require(old.index == new.index == index and old.name == new.name
                and old.publication_start == new.publication_start
                and old.publications == new.publications and old.p.pack() == new.p.pack()
                and old.p.nodes == new.p.nodes and new.bindings == bindings,
                "unrelated complete stage or native operation differs: " + old.name)
        rows.append({"index": index, "name": old.name, "nodes": len(old.p.nodes),
                     "plan_sha256": sha256(old.p.pack()).hexdigest(),
                     "retained_bindings": old.bindings, "current_bindings": new.bindings})
    require(substitutions == 1 and after.argument_driver_uses == 1,
            "one complete original driver source binding must change")
    return {"schema": "hepta.hia.current-argument-journal-plan-relation.v1", "stages": rows,
            "publications": after.publications, "source_substitutions": substitutions,
            "additional_native_calls": 0, "qualification_roots": 60,
            "qualification_phases": 60, "qualification_bindings": 907,
            "whole_cold_work_seconds": 180, "whole_cold_cleanup_seconds": 3,
            "qualification_inherited": False, "whole_cold_qualified": False}


GENERATE_EDITS = (
    ('wrapper_source("prepare", captured.read(previous.PREPARE_PATH))',
     'wrapper_source("prepare", captured.read(_argument_previous.PREPARE_PATH))', 1),
    ('        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,\n',
     '        retained_front = _argument_previous.graph(root, entry=entry,\n'
     '            source_phase_profile=source_phase_profile, qualification_factory_profile=qualification_factory_profile)\n'
     '        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,\n', 1),
    ('        relation = graph_relation(old, current)\n',
     '        relation = _argument_previous.graph_relation(old, retained_front)\n'
     '        argument_relation = argument_graph_relation(retained_front, current)\n', 1),
    ('optimized_driver_source="examples/hia_bootstrap/cold_qualification_driver.hepta",',
     'optimized_driver_source=_argument_DRIVER,\n'
     '                      argument_journal_profile=_argument_PROFILE,\n'
     '                      argument_journal_plan_relation=argument_relation,', 1),
)


def generate(root=ROOT, **arguments):
    selected = retained_function("generate", {
        "selected_authority": selected_authority, "PREPARE_PATH": PREPARE_PATH,
        "wrapper_source": wrapper_source, "graph": graph,
        "_argument_previous": previous, "argument_graph_relation": graph_relation,
        "_argument_DRIVER": DRIVER, "_argument_PROFILE": PROFILE}, GENERATE_EDITS)
    result = selected(root, **arguments)
    require(DRIVER in result["source_paths"] and result["argument_journal_profile"] == PROFILE,
            "actual argument-journal source or constructor profile omitted")
    return result


def selected_ndu_source(raw):
    # Retain the complete original 205-call, 89-source validation function.
    name = "tools/hia_current_emit64_ndu_profile.py"
    require(pin(raw) == previous.INPUT_PINS[name] and raw == previous.previous.emit_ndu.EXECUTED_SOURCE,
            "complete actual observed NDU selector differs")
    text = raw.decode()
    nodes = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == "_actual_authority"]
    require(len(nodes) == 1, "one original NDU authority function required")
    before = ast.get_source_segment(text, nodes[0])
    edits = ((before, "def _actual_authority(captured):\n    return _argument_actual_authority(captured)", 1),
             ("    expected_paths = 1920\n", "    expected_paths = 1922\n", 1))
    result = substitute(text, edits)
    require(substitute(result, edits, inverse=True).encode() == raw,
            "whole original NDU selector inverse differs")
    return result.encode()


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit argument-journal NDU selection")
    captured, primary = previous.previous.ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        emit = previous.previous.emit_ndu
        rank = json.loads(captured.read(emit.RANK), object_pairs_hook=emit._object)
        require(len(rank["source_files"]) == 89 and not {OLD_DRIVER, DRIVER}.intersection(rank["source_files"]),
                "journal change entered the actually observed NDU source domain")
        namespace = previous.previous.ndu._captured_namespace(selected_ndu_source(captured.read(emit.SELF)),
            captured.root / emit.SELF, "tools._current_argument_journal_ndu_comparison")
        namespace["_argument_actual_authority"] = selected_authority
        return namespace["package_policy"](profile=emit.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured, primary = previous.previous.ndu.Capture(root), None
    try:
        captured_sources(captured)
        driver_relation(captured)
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
    require(root == ROOT, "current journal author must run from its complete selected source")
    outputs = ({"examples/hia_bootstrap/ndu_package_members.hepta": package_policy(profile=NDU_PROFILE, root=root)}
               if args.ndu_package else catalog_outputs(root))
    for name, raw in outputs.items():
        path = root / name
        if args.check:
            require(path.read_bytes() == raw, "complete argument-journal output differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
        "outputs": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} for name, raw in outputs.items()},
        "native_source_paths": 1922, "cold_input_paths": 1921, "qualification_phases": 60,
        "qualification_bindings": 907, "native_calls_by_author": 0,
        "whole_cold_qualified": False, "installed_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
