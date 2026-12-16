"""Separate 1918-source selection for the explicit five-call Core pipeline.

The retained 1917-source component profile and all seven construction stages
stay byte-for-byte unchanged. This profile adds only the normally authored
pipeline HIA source to the actual authority and cold-source catalogs. It adds
no build-plan operation or raw-flat publication: the explicit CLI compiles its
packer later with the admitted same-source B3 compiler. No old cold, NDU,
component, compiler, Worker or installation qualification is transferred.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import hia_current_core_native_profile as parent

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_core_pipeline_native_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-core-native-pipeline-v1"
NDU_PROFILE = "current-core-native-pipeline-ndu-v1"
PREPARE_PATH = "tools/hia_current_core_pipeline_native_prepare.py"
WORKER_PATH = "tools/generate_hia_current_core_pipeline_worker_sources.py"
PACKER = "examples/hia_bootstrap/current_core_pipeline_packer.hepta"
AUTHORITY, COLD_FILES, SUPPORT = parent.AUTHORITY, parent.COLD_FILES, parent.SUPPORT
PARENT_AUTHORITY = (115273, "05cc6dabfc7c0cfa74804eda0c556ef67fc3371992ef97b22708bc66641a49bd")
PARENT_COLD_FILES = (115251, "eb59b7e088c8d7bd7aa8b55c3559a6e89fc8b81c3756015c2e707714b1cd1e40")
INPUT_PINS = {
    "tools/hia_current_core_native_profile.py": (24136, "4b6e42500d1adfc1fcf0e74a77421a9772aae051931957365ae227855de7dc6e"),
    "tools/hia_current_core_native_prepare.py": (16769, "4264a62e05f0ae0d559a4e8274e3a75fc5df130f9b135725fa13bd3e32880e23"),
    "tools/generate_hia_current_core_native_worker_sources.py": (3492, "6f3c01251414e1bd6de0cfaf33fb8449ed2617f1b287759850fc3a7311130f78"),
    "hepta/hia_current_core_pipeline_protocol.py": (8124, "1eabb5be8683d33cd399daa30d041dd39842d48483ef2f328d0302e3a911f563"),
    "tools/generate_hia_current_core_pipeline.py": (16523, "0500ea007809975d98d3536b123373e4deff3785f58e7c5efe5d3c8aad1096bf"),
    "examples/hia_bootstrap/current_core_pipeline_packer.hepta": (90916, "38f9d1126273070aa47bba35e5e6f08b3e085f0134effc4971b072cab6c09c22"),
}
PREPARE_EDITS = (
    ("from tools.hia_current_core_native_profile import check_wrapper",
     "from tools.hia_current_core_pipeline_native_profile import check_wrapper", 1),
    ('    parser.add_argument("--core-components-profile", required=True, choices=("current-budgeted-core-components-v1",))\n',
     '    parser.add_argument("--core-components-profile", required=True, choices=("current-budgeted-core-components-v1",))\n'
     '    parser.add_argument("--core-pipeline-profile", required=True, choices=("current-core-native-pipeline-v1",))\n', 1),
    ('    report["core_component_profile"] = args.core_components_profile\n',
     '    report["core_component_profile"] = args.core_components_profile\n'
     '    report["core_pipeline_profile"] = args.core_pipeline_profile\n', 1),
    ("from tools.hia_current_core_native_profile import generate",
     "from tools.hia_current_core_pipeline_native_profile import generate", 1),
    ('"tools.generate_hia_current_core_native_worker_sources"',
     '"tools.generate_hia_current_core_pipeline_worker_sources"', 2),
)
WORKER_EDITS = (
    ("from tools.hia_current_core_native_profile import check_wrapper",
     "from tools.hia_current_core_pipeline_native_profile import check_wrapper", 1),
    ("'tools.hia_current_core_native_profile', '--ndu-package'",
     "'tools.hia_current_core_pipeline_native_profile', '--ndu-package'", 1),
)

require, pin, document = parent.require, parent.pin, parent.document
ndu = parent.ndu


def predecessor_catalog(raw, *, cold=False):
    """The whole retained 1917/1916 bytes are a comparison, never a fake read."""
    expected = PARENT_COLD_FILES if cold else PARENT_AUTHORITY
    if pin(raw) == expected:
        parent.predecessor_catalog(raw, cold=cold)
        return raw
    value = json.loads(raw, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    keys = {"schema", "mode", "files"} if cold else {"schema", "paths"}
    require(type(value) is dict and set(value) == keys,
            "pipeline source catalog fields differ")
    require(value["schema"] == ("hepta.hia.native-source-files.v1" if cold
                                else "hepta.hia.native-source-authority.v1")
            and (not cold or value["mode"] == "native_only"),
            "pipeline source catalog schema differs")
    paths = value[field]
    require(type(paths) is list and len(paths) == (1917 if cold else 1918)
            and all(type(name) is str for name in paths)
            and paths == sorted(set(paths)) and paths.count(PACKER) == 1,
            "pipeline source set must add exactly one fixed packer")
    restored = document(dict(value, **{field: [name for name in paths if name != PACKER]}))
    require(pin(restored) == expected and document(value) == raw,
            "complete pipeline catalog inverse or serialization differs")
    parent.predecessor_catalog(restored, cold=cold)
    return restored


def compose_catalog(raw, *, cold=False):
    previous = predecessor_catalog(raw, cold=cold)
    value = json.loads(previous, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    require(PACKER not in value[field], "pipeline packer already overlaps predecessor")
    value[field] = sorted([*value[field], PACKER])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == previous,
            "complete pipeline catalog relation differs")
    return result


def wrapper_source(kind, raw):
    name, changes = (
        (parent.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
        (parent.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and pin(raw) == INPUT_PINS[name],
            "whole retained component normal entry differs")
    result = raw
    for before, after, count in changes:
        before, after = before.encode(), after.encode()
        require(result.count(before) == count, "pipeline wrapper forward edge differs")
        result = result.replace(before, after, count)
    require(inverse_wrapper(kind, result) == raw, "complete pipeline wrapper inverse differs")
    return result


def inverse_wrapper(kind, raw):
    name, changes = (
        (parent.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
        (parent.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and type(raw) is bytes, "unknown pipeline wrapper")
    result = raw
    for before, after, count in reversed(changes):
        before, after = before.encode(), after.encode()
        require(result.count(after) == count, "pipeline wrapper inverse edge differs")
        result = result.replace(after, before, count)
    require(pin(result) == INPUT_PINS[name], "complete retained normal wrapper pin differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing pipeline profile source differs")
    for path, expected in INPUT_PINS.items():
        raw = captured.read(path)
        require(pin(raw) == expected, "complete pipeline/retained source differs: " + path)
        if path == parent.SELF:
            require(raw == parent.EXECUTED_SOURCE, "executing retained component profile differs")
    # Preserve all six fixed predecessor-module and three component-byte checks.
    components = parent.captured_sources(captured)
    for kind, path, previous in (
            ("prepare", parent.PREPARE_PATH, "tools/hia_native_cold_prepare.py"),
            ("worker", parent.WORKER_PATH, "tools/generate_hia_native_worker_sources.py")):
        require(captured.read(path) == parent.wrapper_source(kind, captured.read(previous)),
                "retained normal-entry ancestor relation differs")
    return {"components": components, "pipeline_packer": {
        "path": PACKER, "bytes": INPUT_PINS[PACKER][0], "sha256": INPUT_PINS[PACKER][1]}}


def selected_authority(captured):
    """Use only actual 1918/1917 bytes for the selected source boundary."""
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "pipeline native source selection has not been normally written")
    paths = parent.parse_native_source_authority(authority)
    cold_paths = json.loads(cold, object_pairs_hook=ndu._object)["files"]
    require(len(paths) == 1918 and len(cold_paths) == 1917
            and set(paths) - set(cold_paths) == {SUPPORT}
            and not set(cold_paths) - set(paths), "pipeline support self-hash exclusion differs")
    require(pin(captured.read(parent.reference.CURRENT_BUNDLE)) == ndu.CURRENT_VM_BUNDLE_PIN
            and pin(captured.read(parent.original.BUNDLE_RECIPE)) == ndu.PARENT_BUNDLE_PIN,
            "complete retained guarded-VM bundles differ")
    return authority


def check_wrapper(path, kind):
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    target, previous = (
        (PREPARE_PATH, parent.PREPARE_PATH) if kind == "prepare" else
        (WORKER_PATH, parent.WORKER_PATH) if kind == "worker" else (None, None))
    require(target is not None and path == root / target, "pipeline normal wrapper path differs")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(previous)),
                "whole selected pipeline normal wrapper differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        parent.final_check(captured, primary)


def selected_ndu_source(raw):
    """Retain every observation and author check; extend only actual source count."""
    previous = parent.selected_ndu_source(raw)
    before, after = b"    expected_paths = 1917\n", b"    expected_paths = 1918\n"
    require(previous.count(before) == 1 and after not in previous,
            "retained component NDU source-domain edge differs")
    selected = previous.replace(before, after, 1)
    require(selected.replace(after, before, 1) == previous,
            "whole selected component NDU inverse differs")
    return selected


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit pipeline NDU source-domain selection")
    captured, primary = ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        raw = captured.read(ndu.SELF)
        namespace = ndu._captured_namespace(selected_ndu_source(raw),
            captured.root / ndu.SELF, "tools._current_core_pipeline_ndu_comparison")
        namespace["_current_core_authority"] = selected_authority
        # Same real report/calls, 89 sources, 99 inputs and eight observed members.
        # This normal author relation is not a new 205-call product observation.
        return namespace["package_policy"](profile=ndu.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        parent.final_check(captured, primary)


def generate(root=ROOT, entry=True, *, source_phase_profile=None, qualification_factory_profile=None):
    captured, primary = ndu.Capture(root), None
    try:
        selected_authority(captured)
        require(captured.read(PREPARE_PATH) == wrapper_source(
            "prepare", captured.read(parent.PREPARE_PATH)),
            "selected complete pipeline preparation source differs")
        # Call the unchanged, fully pinned component graph. There is no new
        # stage, binding, plan instruction, component call or publication here.
        previous = parent.reference.graph(root, entry=entry,
            source_phase_profile=source_phase_profile,
            qualification_factory_profile=qualification_factory_profile)
        current = parent.graph(root, entry=entry,
            source_phase_profile=source_phase_profile,
            qualification_factory_profile=qualification_factory_profile)
        relation = parent.graph_relation(previous, current)
        result = current.finish(Path(root) / parent.original.PLANS)
        require(set(parent.EXTRA_SOURCES) <= set(result["source_paths"]),
                "retained component construction source omitted")
        result.update(reference_vm_profile=parent.reference.PROFILE, original_roots_retained=56,
                      current_vm_roots=[row[0] for row in parent.reference.VM_ROWS],
                      core_component_profile=parent.PROFILE,
                      core_component_sources=list(parent.EXTRA_SOURCES),
                      core_component_publications=list(parent.PUBLICATIONS),
                      core_component_plan_relation=relation,
                      core_pipeline_profile=PROFILE, core_pipeline_source=PACKER,
                      pipeline_packer_native_built=False)
        return result
    except BaseException as error:
        primary = error
        raise
    finally:
        parent.final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
        outputs = {AUTHORITY: compose_catalog(authority),
                   COLD_FILES: compose_catalog(cold, cold=True)}
        paths = parent.parse_native_source_authority(outputs[AUTHORITY])
        cold_paths = json.loads(outputs[COLD_FILES], object_pairs_hook=ndu._object)["files"]
        require(set(paths) - set(cold_paths) == {SUPPORT}
                and not set(cold_paths) - set(paths), "pipeline self-hash exclusion differs")
        return outputs
    except BaseException as error:
        primary = error
        raise
    finally:
        parent.final_check(captured, primary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--ndu-package", action="store_true")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    require(root == ROOT, "normal pipeline author must run in its selected source tree")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        if args.ndu_package:
            raw = package_policy(profile=NDU_PROFILE, root=root)
            path = root / "examples/hia_bootstrap/ndu_package_members.hepta"
            if args.check:
                require(path.read_bytes() == raw, "normal pipeline NDU output differs")
            else:
                path.write_bytes(raw)
            outputs = {str(path.relative_to(root)): raw}
        else:
            outputs = catalog_outputs(root)
            if not args.check:
                from tools.hia_native_release_dependencies import synchronize_authorities
                synchronize_authorities(root, (PACKER,))
            require(all((root / path).read_bytes() == raw for path, raw in outputs.items()),
                    "normal pipeline source catalog output differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        parent.final_check(captured, primary)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
                      "outputs": {path: {"bytes": len(raw), "sha256": pin(raw)[1]}
                                  for path, raw in outputs.items()},
                      "native_source_paths": 1918, "cold_input_paths": 1917,
                      "retained_component_profile": parent.PROFILE,
                      "additional_build_plan_calls": 0,
                      "development_authoring": True, "pipeline_packer_native_built": False,
                      "native_components_executed": False, "cold_qualified": False,
                      "whole_native_delivery_qualified": False, "installed_release_qualified": False},
                     sort_keys=True))


if __name__ == "__main__":
    main()
