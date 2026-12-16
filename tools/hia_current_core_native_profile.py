"""Explicit normal-source registration of the three complete-Core components.

The 1,914-path predecessor, its NDU observation and its complete guarded-VM
topology remain separate, fixed domains.  This profile adds exactly three HIA
sources and three non-executable raw-flat publications.  Source registration
and plan serialization do not confer cold, component or compiler qualification.
The ordinary HIANAM batch consumer still requires a newly completed matching
cold report and retains its own actual B3 compiler/request/reply provenance.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from tools import generate_hia_cold_toolchain_build as original
from tools import hia_current_base_ndu_profile as ndu
from tools import hia_reference_word_current_cold_profile as reference
from tools.hia_native_worker_source_authority import parse_native_source_authority

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_core_native_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-budgeted-core-components-v1"
NDU_PROFILE = "current-core-components-ndu-v1"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
COLD_FILES = "docs/HIA_COLD_NATIVE_SOURCE_FILES.json"
SUPPORT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
PARENT_AUTHORITY = (115076, "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38")
PARENT_COLD_FILES = (115054, "1be88a27628e2fab2e7dee89b16667349e5e361e61ce24d3e6a6472cadb1ae5d")
PARENT_INPUTS = {
    "tools/hia_current_base_ndu_profile.py": (22554, "6a286a714e09b06547c7dacd87687ba5021e0171f396726a1a459367883272a5"),
    "tools/hia_reference_word_current_cold_profile.py": (15763, "3ad5f4e459a1e33449f9c24167980adfffca4ce976990c41ffba20595124aa75"),
    "tools/generate_hia_cold_toolchain_build.py": (44025, "e209a937885727880e6925d6e6b20b520f6acd58377188d26be58e1b70b79a75"),
    "tools/hia_native_cold_prepare.py": (15975, "723961d22a42128f3c796f273ef00fd128f47162bf030a291c98fd50412a8871"),
    "tools/generate_hia_native_worker_sources.py": (3427, "5b8b5bf169912084876bb8fedd8b00a012bcdc5784ef16c41021215bcf081662"),
    "tools/hia_native_release_dependencies.py": (14361, "35a3f2bd0efe29f9dbce70dc7a98bbe2fb77001647c96bab7c7fc27f5ae43451"),
}
# Order is binding: it is also the ordinary batch's frontend/object/linker order.
COMPONENTS = (
    ("frontend", "current_budgeted_core_frontend", 205470,
     "b5486579c8cb546a43cec48974af4fe1958f15774e371a87249674c72d9b6234", "v1"),
    ("object", "current_budgeted_core_object", 346599,
     "1b17c214eebc55f9e67485a872c6c5e44087ca797f73021c1f7a0afffbc26e58", "v1"),
    ("linker", "current_budgeted_core_linker", 127774,
     "dc870a0ca0732044504acd202e1883e251815fbcf0f45ef5d2874d2875ad7052", "div"),
)
EXTRA_SOURCES = tuple(original.BOOT + row[1] + ".hepta" for row in COMPONENTS)
PUBLICATIONS = tuple({"name": "current-budgeted-core-" + row[0] + ".flat",
                      "path": "components/current-budgeted-core/" + row[0] + ".flat",
                      "mode": 0o400, "flags": 1, "max_bytes": 1 << 20}
                     for row in COMPONENTS)
PREPARE_PATH = "tools/hia_current_core_native_prepare.py"
WORKER_PATH = "tools/generate_hia_current_core_native_worker_sources.py"
PREPARE_EDITS = (
    ("def main():\n", "def main():\n    from tools.hia_current_core_native_profile import check_wrapper\n    check_wrapper(Path(__file__), 'prepare')\n", 1),
    ('    parser.add_argument("--reference-vm-profile", choices=("current-guarded-word-v1",))\n',
     '    parser.add_argument("--reference-vm-profile", choices=("current-guarded-word-v1",))\n'
     '    parser.add_argument("--core-components-profile", required=True, choices=("current-budgeted-core-components-v1",))\n', 1),
    ('    args = parser.parse_args()\n',
     '    args = parser.parse_args()\n'
     '    if (args.ndu_profile != "current-base-ndu-v1"\n'
     '            or args.source_phase_profile != "current-source-length-frame-v1"\n'
     '            or args.qualification_factory_profile != "current-word-factory-v1"\n'
     '            or args.reference_vm_profile != "current-guarded-word-v1"):\n'
     '        parser.error("current Core components require the complete current-base/source-frame/factory/guarded-VM selection")\n', 1),
    ('    def save():\n', '    report["core_component_profile"] = args.core_components_profile\n    def save():\n', 1),
    ('        from tools.generate_hia_cold_source_bootstrap import build_plans\n',
     '        from tools.hia_current_core_native_profile import generate\n'
     '        from tools.generate_hia_cold_source_bootstrap import build_plans\n', 1),
    ('"tools.generate_hia_native_worker_sources"',
     '"tools.generate_hia_current_core_native_worker_sources"', 2),
)
WORKER_EDITS = (
    ('def main():\n', "def main():\n    from tools.hia_current_core_native_profile import check_wrapper\n    check_wrapper(Path(__file__), 'worker')\n", 1),
    ('    args = p.parse_args()\n',
     '    args = p.parse_args()\n'
     '    if args.ndu_profile != "current-base-ndu-v1":\n'
     '        p.error("current Core components require the fixed current-base NDU observation")\n', 1),
    ("            selector = ('tools.hia_current_base_ndu_profile'\n"
     "                        if args.ndu_profile == 'current-base-ndu-v1'\n"
     "                        else 'tools.hia_current_composition_ndu_profile')\n"
     "            command = [sys.executable, '-m', selector, '--profile', args.ndu_profile]\n",
     "            command = [sys.executable, '-m', 'tools.hia_current_core_native_profile', '--ndu-package']\n", 1),
)


def require(condition, message):
    if not condition:
        raise ValueError("current Core native profile: " + message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable bytes required")
    return len(raw), sha256(raw).hexdigest()


def document(value):
    return (json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def predecessor_catalog(raw, *, cold=False):
    """Remove only the declared three rows, checking the complete old bytes."""
    expected = PARENT_COLD_FILES if cold else PARENT_AUTHORITY
    if pin(raw) == expected:
        return raw
    value = json.loads(raw, object_pairs_hook=ndu._object)
    keys = {"schema", "mode", "files"} if cold else {"schema", "paths"}
    field = "files" if cold else "paths"
    require(type(value) is dict and set(value) == keys,
            "complete source catalog fields differ")
    require(value["schema"] == ("hepta.hia.native-source-files.v1" if cold
                                else "hepta.hia.native-source-authority.v1")
            and (not cold or value["mode"] == "native_only"), "source catalog schema differs")
    paths = value[field]
    require(type(paths) is list and len(paths) == (1916 if cold else 1917)
            and all(type(name) is str for name in paths)
            and paths == sorted(set(paths)) and set(EXTRA_SOURCES) <= set(paths),
            "only the three exact complete-Core source rows may be added")
    previous = dict(value, **{field: [name for name in paths if name not in EXTRA_SOURCES]})
    restored = document(previous)
    require(pin(restored) == expected and document(value) == raw,
            "complete source catalog inverse or serialization differs")
    return restored


def compose_catalog(raw, *, cold=False):
    old = predecessor_catalog(raw, cold=cold)
    value = json.loads(old, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    require(not set(EXTRA_SOURCES).intersection(value[field]), "new sources overlap predecessor")
    value[field] = sorted([*value[field], *EXTRA_SOURCES])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == old, "full catalog relation changed")
    return result


def wrapper_source(kind, original_raw):
    name, changes = (("tools/hia_native_cold_prepare.py", PREPARE_EDITS) if kind == "prepare"
                     else ("tools/generate_hia_native_worker_sources.py", WORKER_EDITS)
                     if kind == "worker" else (None, ()))
    require(name is not None and pin(original_raw) == PARENT_INPUTS[name],
            "complete retained normal entry differs")
    raw = original_raw
    for before, after, count in changes:
        before, after = before.encode(), after.encode()
        require(raw.count(before) == count, "normal entry source selection is not unique")
        raw = raw.replace(before, after, count)
    restored = raw
    for before, after, count in reversed(changes):
        before, after = before.encode(), after.encode()
        require(restored.count(after) == count, "normal entry inverse selection is not unique")
        restored = restored.replace(after, before, count)
    require(restored == original_raw, "complete normal entry inverse differs")
    return raw


def check_wrapper(path, kind):
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    expected_path, previous = ((PREPARE_PATH, "tools/hia_native_cold_prepare.py")
                               if kind == "prepare" else
                               (WORKER_PATH, "tools/generate_hia_native_worker_sources.py")
                               if kind == "worker" else (None, None))
    require(expected_path is not None and path == root / expected_path, "normal entry path differs")
    captured = ndu.Capture(root)
    primary = None
    try:
        require(captured.read(SELF) == EXECUTED_SOURCE, "executing profile source differs")
        require(captured.read(expected_path) == wrapper_source(kind, captured.read(previous)),
                "complete selected normal entry differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        final_check(captured, primary)


def final_check(captured, primary):
    try:
        captured.verify()
    except BaseException as error:
        if primary is None:
            raise
        primary.add_note("complete native profile source postflight also failed: " + repr(error))


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing profile source differs")
    for path, expected in PARENT_INPUTS.items():
        require(pin(captured.read(path)) == expected, "complete retained source differs: " + path)
    result = {}
    for short, role, size, digest, backend in COMPONENTS:
        path = original.BOOT + role + ".hepta"
        raw = captured.read(path)
        require(pin(raw) == (size, digest), "complete component source differs: " + path)
        result[short] = {"path": path, "bytes": size, "sha256": digest,
                         "normal_backend_profile": backend}
    return result


def selected_authority(captured):
    """Read actual new bytes; historical buffers are comparisons only."""
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority), "new native authority has not been selected")
    require(cold == compose_catalog(cold, cold=True), "new cold-source catalog has not been selected")
    paths = parse_native_source_authority(authority)
    cold_paths = json.loads(cold, object_pairs_hook=ndu._object)["files"]
    require(set(paths) - set(cold_paths) == {SUPPORT}
            and not set(cold_paths) - set(paths), "contract self-hash exclusion differs")
    require(pin(captured.read(reference.CURRENT_BUNDLE)) == ndu.CURRENT_VM_BUNDLE_PIN
            and pin(captured.read(original.BUNDLE_RECIPE)) == ndu.PARENT_BUNDLE_PIN,
            "complete guarded-VM bundle inputs differ")
    return authority


def selected_ndu_source(raw):
    """Two explicit source substitutions; all old observation checks remain."""
    require(pin(raw) == PARENT_INPUTS[ndu.SELF], "complete current-base NDU selector differs")
    text = raw.decode("utf-8")
    module = ast.parse(text)
    definitions = [node for node in module.body if isinstance(node, ast.FunctionDef)
                   and node.name == "_actual_authority"]
    require(len(definitions) == 1, "fixed NDU authority function is not unique")
    before = ast.get_source_segment(text, definitions[0])
    after = 'def _actual_authority(captured):\n    return _current_core_authority(captured)'
    require(text.count(before) == 1 and text.count('    expected_paths = 1914\n') == 1,
            "fixed NDU authority source substitutions differ")
    selected = text.replace(before, after, 1).replace(
        '    expected_paths = 1914\n', '    expected_paths = 1917\n', 1)
    restored = selected.replace(after, before, 1).replace(
        '    expected_paths = 1917\n', '    expected_paths = 1914\n', 1)
    require(restored.encode() == raw, "complete NDU selector inverse differs")
    return selected.encode()


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit NDU source-domain selection")
    captured = ndu.Capture(root, read)
    primary = None
    try:
        selected_authority(captured)
        source = captured.read(ndu.SELF)
        namespace = ndu._captured_namespace(selected_ndu_source(source),
            captured.root / ndu.SELF, "tools._current_core_native_ndu_comparison")
        namespace["_current_core_authority"] = selected_authority
        # The original profile still identifies the same 89 sources/99 inputs/
        # eight observed products. Only its complete authority relation differs.
        return namespace["package_policy"](profile=ndu.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        final_check(captured, primary)


def append_components(stage):
    require(stage.name == "complete-vms" and stage.index == 3,
            "component publications require the retained stage-three prefix")
    for (_, role, _, _, backend), expected in zip(COMPONENTS, PUBLICATIONS, strict=True):
        require(stage.profile(role) == backend, "actual component backend selection differs: " + role)
        raw = stage.flat(role)
        stage.publish(raw, expected["name"], expected["path"], executable=False,
                      maximum=expected["max_bytes"])
        require(stage.publications[-1] == expected, "raw component publication descriptor differs")


def graph(root, *, entry=True, source_phase_profile=None, qualification_factory_profile=None):
    """The entire old graph plus a separately counted stage-three suffix."""
    reference.author_bytes()
    require(source_phase_profile == original.SOURCE_FRAME_PROFILE
            and qualification_factory_profile == original.QUALIFICATION_FACTORY_PROFILE,
            "current Core components require the complete current source/factory selection")
    root = Path(root)
    parent = reference.checked_parent_recipe((root / original.BUNDLE_RECIPE).read_bytes())
    require((root / reference.CURRENT_BUNDLE).read_bytes() == reference.compose_recipe(parent),
            "complete current guarded-VM recipe differs")
    reference.source_profiles(root)
    build = reference.CurrentBuild(root)
    original.stage_semantic(build, qualification_factory_profile=qualification_factory_profile)
    original.stage_orchestration(build, entry=entry)
    original.stage_tools(build)
    original.stage_vms(build)
    reference.appended_vm_author()(build.stages[-1])
    append_components(build.stages[-1])
    original.stage_inventories(build, original.phase_sources(parent))
    original.stage_binding(build, entry=entry)
    require(len(build.stages) == 7 and build.reference_bundle_uses == 1,
            "the complete seven-stage/guarded-VM topology differs")
    require(all(len(stage.bindings) <= 64 for stage in build.stages), "original stage import bound")
    return build


def graph_relation(previous, current):
    """Compare every retained node/descriptor, including shifted prior indices."""
    require(len(previous.stages) == len(current.stages) == 7, "complete stage inventory differs")
    insertion = previous.stages[3].publication_start + len(previous.stages[3].publications)
    expected_publications = (previous.publications[:insertion] + list(PUBLICATIONS)
                             + previous.publications[insertion:])
    require(current.publications == expected_publications, "complete publication inverse differs")
    rows = []
    for index, (old, new) in enumerate(zip(previous.stages, current.stages, strict=True)):
        require(old.index == new.index == index and old.name == new.name, "stage identity differs")
        expected_start = old.publication_start + (3 if index > 3 else 0)
        require(new.publication_start == expected_start, "stage publication interval differs")
        bindings = deepcopy(old.bindings)
        for binding in bindings:
            if binding["kind"] == 2 and binding["index"] >= insertion:
                binding["index"] += 3
        if index == 3:
            require(new.p.nodes[:len(old.p.nodes)] == old.p.nodes
                    and new.bindings[:len(bindings)] == bindings
                    and new.publications == old.publications + list(PUBLICATIONS),
                    "complete retained stage-three prefix differs")
            additions = new.bindings[len(bindings):]
            require({row["source"] for row in additions if row["kind"] == 1} == set(EXTRA_SOURCES)
                    and len(additions) == 4
                    and [row for row in additions if row["kind"] != 1] == [{
                        "alias": "tmp-seed-div", "kind": 2,
                        "index": previous.by_publication["tmp-seed-div"]}],
                    "component stage imports differ from three sources and existing div backend")
            calls = [meta for _, meta in new.p.nodes[len(old.p.nodes):] if meta["operation"] == 5]
            require(len(calls) == 9, "three source/Core/project/flat productions require nine new calls")
        else:
            require(new.p.pack() == old.p.pack() and new.p.nodes == old.p.nodes
                    and new.bindings == bindings and new.publications == old.publications,
                    "complete unrelated stage differs: " + old.name)
            calls = []
        rows.append({"index": index, "name": old.name, "retained_nodes": len(old.p.nodes),
                     "current_nodes": len(new.p.nodes), "additional_calls": len(calls),
                     "retained_plan_sha256": sha256(old.p.pack()).hexdigest(),
                     "current_plan_sha256": sha256(new.p.pack()).hexdigest(),
                     "retained_bindings": old.bindings, "current_bindings": new.bindings,
                     "retained_publications": old.publications, "current_publications": new.publications})
    require(sum(row["additional_calls"] for row in rows) == 9, "new operation inventory differs")
    return {"schema": "hepta.hia.current-core-native-plan-relation.v1",
            "stages": rows, "publication_insertion_index": insertion,
            "retained_publications": previous.publications,
            "current_publications": current.publications,
            "retained_nodes": sum(len(stage.p.nodes) for stage in previous.stages),
            "current_nodes": sum(len(stage.p.nodes) for stage in current.stages),
            "additional_native_calls": 9, "qualification_roots": 58,
            "qualification_phases": 60, "qualification_bindings": 907,
            "qualification_inherited": False}


def generate(root=ROOT, entry=True, *, source_phase_profile=None, qualification_factory_profile=None):
    captured = ndu.Capture(root)
    primary = None
    try:
        selected_authority(captured)
        require(captured.read(PREPARE_PATH) == wrapper_source(
            "prepare", captured.read("tools/hia_native_cold_prepare.py")),
            "selected complete normal preparation source differs")
        previous = reference.graph(root, entry=entry, source_phase_profile=source_phase_profile,
                                   qualification_factory_profile=qualification_factory_profile)
        current = graph(root, entry=entry, source_phase_profile=source_phase_profile,
                        qualification_factory_profile=qualification_factory_profile)
        relation = graph_relation(previous, current)
        result = current.finish(Path(root) / original.PLANS)
        require(set(EXTRA_SOURCES) <= set(result["source_paths"]), "new HIA source dependency omitted")
        result.update(reference_vm_profile=reference.PROFILE, original_roots_retained=56,
                      current_vm_roots=[row[0] for row in reference.VM_ROWS],
                      core_component_profile=PROFILE, core_component_sources=list(EXTRA_SOURCES),
                      core_component_publications=list(PUBLICATIONS),
                      core_component_plan_relation=relation)
        return result
    except BaseException as error:
        primary = error
        raise
    finally:
        final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured = ndu.Capture(root)
    primary = None
    try:
        captured_sources(captured)
        authority = captured.read(AUTHORITY)
        cold = captured.read(COLD_FILES)
        outputs = {AUTHORITY: compose_catalog(authority),
                   COLD_FILES: compose_catalog(cold, cold=True)}
        paths = parse_native_source_authority(outputs[AUTHORITY])
        cold_paths = json.loads(outputs[COLD_FILES], object_pairs_hook=ndu._object)["files"]
        require(set(paths) - set(cold_paths) == {SUPPORT}
                and not set(cold_paths) - set(paths), "contract self-hash exclusion differs")
        return outputs
    except BaseException as error:
        primary = error
        raise
    finally:
        final_check(captured, primary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ndu-package", action="store_true")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    require(root == ROOT, "normal author must run from the selected source tree")
    captured = ndu.Capture(root)
    primary = None
    try:
        captured_sources(captured)
        if args.ndu_package:
            raw = package_policy(profile=NDU_PROFILE, root=root)
            path = root / "examples/hia_bootstrap/ndu_package_members.hepta"
            if args.check:
                require(path.read_bytes() == raw, "normal current-base package output differs")
            else:
                path.write_bytes(raw)
            outputs = {str(path.relative_to(root)): raw}
        else:
            outputs = catalog_outputs(root)
            if not args.check:
                # Use the existing normal catalog writer; no support/metadata
                # bytes are synthesized here. The completed producer regenerates them.
                from tools.hia_native_release_dependencies import synchronize_authorities
                synchronize_authorities(root, EXTRA_SOURCES)
            require(all((root / path).read_bytes() == raw for path, raw in outputs.items()),
                    "normal source catalog output differs from complete selected relation")
    except BaseException as error:
        primary = error
        raise
    finally:
        final_check(captured, primary)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
                      "outputs": {path: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                                  for path, raw in outputs.items()},
                      "native_source_paths": 1917, "cold_input_paths": 1916,
                      "development_authoring": True, "native_components_executed": False,
                      "cold_qualified": False, "whole_native_delivery_qualified": False,
                      "installed_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
