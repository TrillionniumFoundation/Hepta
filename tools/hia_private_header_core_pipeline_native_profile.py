"""Explicit 1919-source selection for the normal private-header target.

The retained 127-function/1918 pipeline and 1917 component selectors stay
unchanged. Only the actual fixed 128-function HIA joins native authority.
Construction still uses the same seven stages and three raw component roles.
Old cold, NDU, component and compiler observations confer no new qualification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import hia_current_core_pipeline_native_profile as parent

component = parent.parent
ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_private_header_core_pipeline_native_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "private-header-core-native-pipeline-v1"
NDU_PROFILE = "private-header-core-native-pipeline-ndu-v1"
PREPARE_PATH = "tools/hia_private_header_core_pipeline_native_prepare.py"
WORKER_PATH = "tools/generate_hia_private_header_core_worker_sources.py"
HEADER = "examples/hia_bootstrap/selfhost_private_header_word.hepta"
AUTHORITY, COLD_FILES, SUPPORT = parent.AUTHORITY, parent.COLD_FILES, parent.SUPPORT
PARENT_AUTHORITY = (115338, "c4069c43dcb913c1b2f1b21aca121f89cf901dcdba76d61ecf610c127226f3eb")
PARENT_COLD_FILES = (115316, "e5f610cf6c970c3dca2891c97fce0d630dc60bdd1af7a270508c71b80b0473e8")
INPUT_PINS = {
    "tools/hia_current_core_pipeline_native_profile.py": (16280, "8df91eaf3251d35c5da3cd79dee41df5480ea12538d867d99b7350f189400ecc"),
    "tools/hia_current_core_pipeline_native_prepare.py": (16968, "42d8ff38b18d80e1d1fdc619ccbbe34f192b300062c669d5e4dd16effdc80dfa"),
    "tools/generate_hia_current_core_pipeline_worker_sources.py": (3510, "3eda00f2759de16be27f5c6ca62b820c72a5e95cf7f4648147749f4c3d5dd799"),
    "tools/hia_current_core_pipeline.py": (35653, "041dd827cb57ffc0bdf0397e4bd911460f3524ac78ba33146eb8e8b813fc208c"),
    "tools/hia_private_header_core_pipeline.py": (13391, "c495068cefe8abafc4a507081f2e38581e27443b8f9e80b988a9ab25e7fd259b"),
    "examples/hia_bootstrap/selfhost_private_header_word.hepta": (477549, "04cdb3aa1baf9cb0da7f14a58b47e30d74207cc637e62c38500d664578e0e2a7"),
    "hepta/hia_private_header_core_compiler.py": (21002, "698ad9e22b963ecdde0e70ab4f9df61dffb5277b4d9277c783b8fa566f4518c3"),
    "hepta/hia_private_header_core_contract.py": (23008, "6316a9224151324f8da2f83f991019a3479485f77793dfebf8ec963fbe3df299"),
    "tools/build_hia_private_header_core_compiler.py": (27470, "649996d33896715a089b1c86f1700f50ebf22ec1a7946eca2426f32385a632a4"),
    "tools/generate_hia_private_header_compiler.py": (2998, "b1354920a11f3c97a15905ead6c3422b932d4f42301d475247aa0825024b8db8"),
    "tools/hia_private_header_core_build_phase.py": (21091, "3538c09d576f6dbe5572bbe792b34c599974cdf595903649733f4210bb9a3e38"),
    "tools/hia_selfhost_private_header_words.py": (2752, "6cd0821c9b5b92c16eaf07ee8b5dfcb1a41136fb14f906a9b4ee2a95983e0f11"),
    "tools/prepare_hia_private_header_core_requests.py": (2101, "67b4bc49bdae39bc1e2dd9159ccd64ff41e689e070378d69b5c1f3951f7fc26e"),
}
PREPARE_EDITS = (
    ("from tools.hia_current_core_pipeline_native_profile import check_wrapper",
     "from tools.hia_private_header_core_pipeline_native_profile import check_wrapper", 1),
    ("    parser.add_argument(\"--core-pipeline-profile\", required=True, choices=(\"current-core-native-pipeline-v1\",))\n",
     "    parser.add_argument(\"--core-pipeline-profile\", required=True, choices=(\"current-core-native-pipeline-v1\",))\n    parser.add_argument(\"--private-header-profile\", required=True, choices=(\"private-header-core-native-pipeline-v1\",))\n", 1),
    ("    report[\"core_pipeline_profile\"] = args.core_pipeline_profile\n",
     "    report[\"core_pipeline_profile\"] = args.core_pipeline_profile\n    report[\"private_header_profile\"] = args.private_header_profile\n", 1),
    ("from tools.hia_current_core_pipeline_native_profile import generate",
     "from tools.hia_private_header_core_pipeline_native_profile import generate", 1),
    ("\"tools.generate_hia_current_core_pipeline_worker_sources\"",
     "\"tools.generate_hia_private_header_core_worker_sources\"", 2),
)
WORKER_EDITS = (
    ("from tools.hia_current_core_pipeline_native_profile import check_wrapper",
     "from tools.hia_private_header_core_pipeline_native_profile import check_wrapper", 1),
    ("'tools.hia_current_core_pipeline_native_profile', '--ndu-package'",
     "'tools.hia_private_header_core_pipeline_native_profile', '--ndu-package'", 1),
)

require, pin, document = parent.require, parent.pin, parent.document
ndu = parent.ndu


def predecessor_catalog(raw, *, cold=False):
    """Compare the complete retained bytes; never impersonate a physical read."""
    expected = PARENT_COLD_FILES if cold else PARENT_AUTHORITY
    if pin(raw) == expected:
        parent.predecessor_catalog(raw, cold=cold)
        return raw
    value = json.loads(raw, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    keys = {"schema", "mode", "files"} if cold else {"schema", "paths"}
    require(type(value) is dict and set(value) == keys,
            "private-header source catalog fields differ")
    require(value["schema"] == ("hepta.hia.native-source-files.v1" if cold
                                else "hepta.hia.native-source-authority.v1")
            and (not cold or value["mode"] == "native_only"),
            "private-header source catalog schema differs")
    paths = value[field]
    require(type(paths) is list and len(paths) == (1918 if cold else 1919)
            and all(type(name) is str for name in paths)
            and paths == sorted(set(paths)) and paths.count(HEADER) == 1,
            "private-header source set must add exactly one fixed native HIA")
    restored = document(dict(value, **{field: [name for name in paths if name != HEADER]}))
    require(pin(restored) == expected and document(value) == raw,
            "complete private-header catalog inverse or serialization differs")
    parent.predecessor_catalog(restored, cold=cold)
    return restored


def compose_catalog(raw, *, cold=False):
    previous = predecessor_catalog(raw, cold=cold)
    value = json.loads(previous, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    require(HEADER not in value[field], "private-header HIA overlaps predecessor")
    value[field] = sorted([*value[field], HEADER])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == previous,
            "complete private-header catalog relation differs")
    return result


def wrapper_source(kind, raw):
    name, changes = (
        (parent.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
        (parent.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and pin(raw) == INPUT_PINS[name],
            "whole retained pipeline normal entry differs")
    result = raw
    for before, after, count in changes:
        before, after = before.encode(), after.encode()
        require(result.count(before) == count, "private-header wrapper forward edge differs")
        result = result.replace(before, after, count)
    require(inverse_wrapper(kind, result) == raw,
            "complete private-header wrapper inverse differs")
    return result


def inverse_wrapper(kind, raw):
    name, changes = (
        (parent.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
        (parent.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and type(raw) is bytes, "unknown private-header wrapper")
    result = raw
    for before, after, count in reversed(changes):
        before, after = before.encode(), after.encode()
        require(result.count(after) == count, "private-header wrapper inverse edge differs")
        result = result.replace(after, before, count)
    require(pin(result) == INPUT_PINS[name], "complete retained pipeline wrapper pin differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing private-header profile differs")
    for path, expected in INPUT_PINS.items():
        raw = captured.read(path)
        require(pin(raw) == expected, "complete private-header/retained source differs: " + path)
        if path == parent.SELF:
            require(raw == parent.EXECUTED_SOURCE, "executing retained pipeline profile differs")
    retained = parent.captured_sources(captured)
    for kind, path, previous in (
            ("prepare", parent.PREPARE_PATH, component.PREPARE_PATH),
            ("worker", parent.WORKER_PATH, component.WORKER_PATH)):
        require(captured.read(path) == parent.wrapper_source(kind, captured.read(previous)),
                "retained pipeline normal-entry ancestor relation differs")
    return {"retained_pipeline": retained, "private_header": {
        "path": HEADER, "bytes": INPUT_PINS[HEADER][0], "sha256": INPUT_PINS[HEADER][1]}}


def selected_authority(captured):
    """Use only actual 1919/1918 bytes for the selected native boundary."""
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "private-header native source selection has not been normally written")
    paths = component.parse_native_source_authority(authority)
    cold_paths = json.loads(cold, object_pairs_hook=ndu._object)["files"]
    require(len(paths) == 1919 and len(cold_paths) == 1918
            and set(paths) - set(cold_paths) == {SUPPORT}
            and not set(cold_paths) - set(paths), "private-header support exclusion differs")
    require(pin(captured.read(component.reference.CURRENT_BUNDLE)) == ndu.CURRENT_VM_BUNDLE_PIN
            and pin(captured.read(component.original.BUNDLE_RECIPE)) == ndu.PARENT_BUNDLE_PIN,
            "complete retained guarded-VM bundles differ")
    return authority


def check_wrapper(path, kind):
    path = Path(path).resolve(strict=True)
    root = path.parents[1]
    target, previous = (
        (PREPARE_PATH, parent.PREPARE_PATH) if kind == "prepare" else
        (WORKER_PATH, parent.WORKER_PATH) if kind == "worker" else (None, None))
    require(target is not None and path == root / target, "private-header normal wrapper path differs")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(previous)),
                "whole selected private-header normal wrapper differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def selected_ndu_source(raw):
    """Extend only the source count; retain all real observation/author checks."""
    previous = parent.selected_ndu_source(raw)
    before, after = b"    expected_paths = 1918\n", b"    expected_paths = 1919\n"
    require(previous.count(before) == 1 and after not in previous,
            "retained pipeline NDU source-domain edge differs")
    selected = previous.replace(before, after, 1)
    require(selected.replace(after, before, 1) == previous,
            "whole selected pipeline NDU inverse differs")
    return selected


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit private-header NDU selection")
    captured, primary = ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        raw = captured.read(ndu.SELF)
        namespace = ndu._captured_namespace(selected_ndu_source(raw),
            captured.root / ndu.SELF, "tools._private_header_core_pipeline_ndu_comparison")
        namespace["_current_core_authority"] = selected_authority
        # All actual 89 sources, 99 inputs, eight members and original calls
        # remain required. This author relation is not a new 205-call run.
        return namespace["package_policy"](profile=ndu.PROFILE, root=root, read=read)
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def generate(root=ROOT, entry=True, *, source_phase_profile=None, qualification_factory_profile=None):
    captured, primary = ndu.Capture(root), None
    try:
        selected_authority(captured)
        require(captured.read(PREPARE_PATH) == wrapper_source(
            "prepare", captured.read(parent.PREPARE_PATH)),
            "selected complete private-header preparation source differs")
        previous = component.reference.graph(root, entry=entry,
            source_phase_profile=source_phase_profile,
            qualification_factory_profile=qualification_factory_profile)
        current = component.graph(root, entry=entry,
            source_phase_profile=source_phase_profile,
            qualification_factory_profile=qualification_factory_profile)
        relation = component.graph_relation(previous, current)
        result = current.finish(Path(root) / component.original.PLANS)
        require(set(component.EXTRA_SOURCES) <= set(result["source_paths"]),
                "retained component construction source omitted")
        result.update(reference_vm_profile=component.reference.PROFILE, original_roots_retained=56,
                      current_vm_roots=[row[0] for row in component.reference.VM_ROWS],
                      core_component_profile=component.PROFILE,
                      core_component_sources=list(component.EXTRA_SOURCES),
                      core_component_publications=list(component.PUBLICATIONS),
                      core_component_plan_relation=relation,
                      core_pipeline_profile=parent.PROFILE, core_pipeline_source=parent.PACKER,
                      private_header_profile=PROFILE, private_header_source=HEADER,
                      pipeline_packer_native_built=False, private_header_target_native_built=False)
        return result
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def catalog_outputs(root=ROOT):
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
        outputs = {AUTHORITY: compose_catalog(authority),
                   COLD_FILES: compose_catalog(cold, cold=True)}
        paths = component.parse_native_source_authority(outputs[AUTHORITY])
        cold_paths = json.loads(outputs[COLD_FILES], object_pairs_hook=ndu._object)["files"]
        require(set(paths) - set(cold_paths) == {SUPPORT}
                and not set(cold_paths) - set(paths), "private-header self-hash exclusion differs")
        return outputs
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
    require(root == ROOT, "normal private-header author must run in its selected tree")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        if args.ndu_package:
            raw = package_policy(profile=NDU_PROFILE, root=root)
            path = root / "examples/hia_bootstrap/ndu_package_members.hepta"
            if args.check:
                require(path.read_bytes() == raw, "normal private-header NDU output differs")
            else:
                path.write_bytes(raw)
            outputs = {str(path.relative_to(root)): raw}
        else:
            outputs = catalog_outputs(root)
            if not args.check:
                from tools.hia_native_release_dependencies import synchronize_authorities
                synchronize_authorities(root, (HEADER,))
            require(all((root / path).read_bytes() == raw for path, raw in outputs.items()),
                    "normal private-header source catalog output differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
                      "outputs": {path: {"bytes": len(raw), "sha256": pin(raw)[1]}
                                  for path, raw in outputs.items()},
                      "native_source_paths": 1919, "cold_input_paths": 1918,
                      "retained_pipeline_profile": parent.PROFILE,
                      "additional_build_plan_calls": 0,
                      "development_authoring": True, "pipeline_packer_native_built": False,
                      "private_header_target_native_built": False,
                      "native_components_executed": False, "cold_qualified": False,
                      "whole_native_delivery_qualified": False, "installed_release_qualified": False},
                     sort_keys=True))


if __name__ == "__main__":
    main()
