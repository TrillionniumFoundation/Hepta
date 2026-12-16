"""Explicit 1920-source selection for the normal native Core projector.

The complete 1919-source private-header selection remains unchanged. Only
the fixed projector HIA joins native authority. The ordinary seven-stage
graph remains intact; the explicit source compiler builds the projector
from its own admitted source using its own cold B3. Source registration
does not confer a new cold, native, component or installed qualification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import hia_private_header_core_pipeline_native_profile as parent

component = parent.component
ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_budgeted_core_pipeline_native_profile.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = 'native-budgeted-core-native-pipeline-v1'
NDU_PROFILE = 'native-budgeted-core-native-pipeline-ndu-v1'
PREPARE_PATH = "tools/hia_native_budgeted_core_pipeline_native_prepare.py"
WORKER_PATH = "tools/generate_hia_native_budgeted_core_worker_sources.py"
PROJECTOR = 'examples/hia_bootstrap/native_budgeted_core_projector.hepta'
AUTHORITY, COLD_FILES, SUPPORT = parent.AUTHORITY, parent.COLD_FILES, parent.SUPPORT
PARENT_AUTHORITY = (115403, '8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35')
PARENT_COLD_FILES = (115381, 'b82eaccc48a1d8a2f838815652dfcf6f02f6be6f718b948a2c990f9c6491e174')
INPUT_PINS = {'tools/hia_private_header_core_pipeline_native_profile.py': (17248,
                                                              'bb68d01bece7c7f5e85f7f44a7087f72f8be36e9b65f61b0203cad9a465661fc'),
 'tools/hia_private_header_core_pipeline_native_prepare.py': (17165,
                                                              'b80bc4ec8f9f1c2be2f18991bf4ec22cf0fa072aa2c2920fbcddd2ead8602ae8'),
 'tools/generate_hia_private_header_core_worker_sources.py': (3524,
                                                              'dcec3be3b24c7461332ffc6c53b5fa566ff53f6fccbd5f20f42215a4aa599c47'),
 'hepta/hia_generic_budgeted_core_contract.py': (10458,
                                                 'c5a27d6a924a4802fad8e53c640bf3358665133c012d7e9ecf4d9d015b42487d'),
 'hepta/hia_native_budgeted_projection_wire.py': (3302,
                                                  'b5264ffa322b385c623654ded1d2f33cb4f69d592c289b9382478180b06587a0'),
 'hepta/hia_native_budgeted_core_projector.py': (4661,
                                                 '141eedc8f2b9f9e6663422819c7431af7829a8226f8a809e82f562a7d5d21b6e'),
 'tools/generate_hia_native_budgeted_core_projector.py': (24608,
                                                          'dd9bad24f4e0fc9f44c1674c564870bbc5872686d7ef02d02fde11fcaebc6f5f'),
 'tools/hia_native_budgeted_module_json.py': (4882,
                                              '259d858c59da944f2c70741f6da4f6d44153593ceb009db4d785dbb271fd7773'),
 'examples/hia_bootstrap/native_budgeted_core_projector.hepta': (261662,
                                                                 '845fe74aaa3ec00132e1d4978214c3ad31ac632e265977dcca9afaf2810e4c4a'),
 'hepta/hia_native_budgeted_pipeline_contract.py': (5687,
                                                    'f0f7a069d2ff417fb8ad7b704c5bde52b184d6d89e78283306be0d8ccf1719b0'),
 'tools/hia_native_budgeted_core_pipeline.py': (26779,
                                                '2f7014e63da448b7c985a877add3a565abb09689bccf17667ae386cfc8147b7a'),
 'docs/HIA_NATIVE_BUDGETED_CORE_PIPELINE.md': (4380,
                                               'b6bacf9d427c2b432f948577ce621c8f3a975e198ded428d8efa2c25997580f5'),
 'tools/generate_hia_core_json_frontend.py': (15786,
                                              'b121df3b162f1870326aaf0b3a0d6b64405190778be887f5e8221e33e39c8e51'),
 'tools/generate_hia_selfhost.py': (96283,
                                    'c92ce5fbb986997aca4fb69cf7e45e97ee8e829b4cccfb976db251c9ad9f060a'),
 'hepta/hia_agent_assembly.py': (20612,
                                 '507f6f2e8f79167bf2cf38254d75753d2e700db34519623620f830afe58ea2ab')}
PREPARE_EDITS = (('from tools.hia_private_header_core_pipeline_native_profile import check_wrapper',
  'from tools.hia_native_budgeted_core_pipeline_native_profile import check_wrapper',
  1),
 ('    parser.add_argument("--private-header-profile", required=True, '
  'choices=("private-header-core-native-pipeline-v1",))\n',
  '    parser.add_argument("--private-header-profile", required=True, '
  'choices=("private-header-core-native-pipeline-v1",))\n'
  '    parser.add_argument("--native-budgeted-profile", required=True, '
  'choices=("native-budgeted-core-native-pipeline-v1",))\n',
  1),
 ('    report["private_header_profile"] = args.private_header_profile\n',
  '    report["private_header_profile"] = args.private_header_profile\n'
  '    report["native_budgeted_profile"] = args.native_budgeted_profile\n',
  1),
 ('from tools.hia_private_header_core_pipeline_native_profile import generate',
  'from tools.hia_native_budgeted_core_pipeline_native_profile import generate',
  1),
 ('"tools.generate_hia_private_header_core_worker_sources"',
  '"tools.generate_hia_native_budgeted_core_worker_sources"',
  2))
WORKER_EDITS = (('from tools.hia_private_header_core_pipeline_native_profile import check_wrapper',
  'from tools.hia_native_budgeted_core_pipeline_native_profile import check_wrapper',
  1),
 ("'tools.hia_private_header_core_pipeline_native_profile', '--ndu-package'",
  "'tools.hia_native_budgeted_core_pipeline_native_profile', '--ndu-package'",
  1))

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
            "native-budgeted source catalog fields differ")
    require(value["schema"] == ("hepta.hia.native-source-files.v1" if cold
                                else "hepta.hia.native-source-authority.v1")
            and (not cold or value["mode"] == "native_only"),
            "native-budgeted source catalog schema differs")
    paths = value[field]
    require(type(paths) is list and len(paths) == (1919 if cold else 1920)
            and all(type(name) is str for name in paths)
            and paths == sorted(set(paths)) and paths.count(PROJECTOR) == 1,
            "native-budgeted source set must add exactly one fixed native HIA")
    restored = document(dict(value, **{field: [name for name in paths if name != PROJECTOR]}))
    require(pin(restored) == expected and document(value) == raw,
            "complete native-budgeted catalog inverse or serialization differs")
    parent.predecessor_catalog(restored, cold=cold)
    return restored


def compose_catalog(raw, *, cold=False):
    previous = predecessor_catalog(raw, cold=cold)
    value = json.loads(previous, object_pairs_hook=ndu._object)
    field = "files" if cold else "paths"
    require(PROJECTOR not in value[field], "native-budgeted HIA overlaps predecessor")
    value[field] = sorted([*value[field], PROJECTOR])
    result = document(value)
    require(predecessor_catalog(result, cold=cold) == previous,
            "complete native-budgeted catalog relation differs")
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
        require(result.count(before) == count, "native-budgeted wrapper forward edge differs")
        result = result.replace(before, after, count)
    require(inverse_wrapper(kind, result) == raw,
            "complete native-budgeted wrapper inverse differs")
    return result


def inverse_wrapper(kind, raw):
    name, changes = (
        (parent.PREPARE_PATH, PREPARE_EDITS) if kind == "prepare" else
        (parent.WORKER_PATH, WORKER_EDITS) if kind == "worker" else (None, ()))
    require(name is not None and type(raw) is bytes, "unknown native-budgeted wrapper")
    result = raw
    for before, after, count in reversed(changes):
        before, after = before.encode(), after.encode()
        require(result.count(after) == count, "native-budgeted wrapper inverse edge differs")
        result = result.replace(after, before, count)
    require(pin(result) == INPUT_PINS[name], "complete retained pipeline wrapper pin differs")
    return result


def captured_sources(captured):
    require(captured.read(SELF) == EXECUTED_SOURCE, "executing native-budgeted profile differs")
    for path, expected in INPUT_PINS.items():
        raw = captured.read(path)
        require(pin(raw) == expected, "complete native-budgeted/retained source differs: " + path)
        if path == parent.SELF:
            require(raw == parent.EXECUTED_SOURCE, "executing retained pipeline profile differs")
    retained = parent.captured_sources(captured)
    for kind, path, previous in (
            ("prepare", parent.PREPARE_PATH, parent.parent.PREPARE_PATH),
            ("worker", parent.WORKER_PATH, parent.parent.WORKER_PATH)):
        require(captured.read(path) == parent.wrapper_source(kind, captured.read(previous)),
                "retained pipeline normal-entry ancestor relation differs")
    return {"retained_pipeline": retained, "native_budgeted": {
        "path": PROJECTOR, "bytes": INPUT_PINS[PROJECTOR][0], "sha256": INPUT_PINS[PROJECTOR][1]}}


def selected_authority(captured):
    """Use only actual 1920/1919 bytes for the selected native boundary."""
    captured_sources(captured)
    authority, cold = captured.read(AUTHORITY), captured.read(COLD_FILES)
    require(authority == compose_catalog(authority) and cold == compose_catalog(cold, cold=True),
            "native-budgeted native source selection has not been normally written")
    paths = component.parse_native_source_authority(authority)
    cold_paths = json.loads(cold, object_pairs_hook=ndu._object)["files"]
    require(len(paths) == 1920 and len(cold_paths) == 1919
            and set(paths) - set(cold_paths) == {SUPPORT}
            and not set(cold_paths) - set(paths), "native-budgeted support exclusion differs")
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
    require(target is not None and path == root / target, "native-budgeted normal wrapper path differs")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        require(captured.read(target) == wrapper_source(kind, captured.read(previous)),
                "whole selected native-budgeted normal wrapper differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)


def selected_ndu_source(raw):
    """Extend only the source count; retain all real observation/author checks."""
    previous = parent.selected_ndu_source(raw)
    before, after = b"    expected_paths = 1919\n", b"    expected_paths = 1920\n"
    require(previous.count(before) == 1 and after not in previous,
            "retained pipeline NDU source-domain edge differs")
    selected = previous.replace(before, after, 1)
    require(selected.replace(after, before, 1) == previous,
            "whole selected pipeline NDU inverse differs")
    return selected


def package_policy(*, profile, root=ROOT, read=None):
    require(profile == NDU_PROFILE, "unknown explicit native-budgeted NDU selection")
    captured, primary = ndu.Capture(root, read), None
    try:
        selected_authority(captured)
        raw = captured.read(ndu.SELF)
        namespace = ndu._captured_namespace(selected_ndu_source(raw),
            captured.root / ndu.SELF, "tools._native_budgeted_core_pipeline_ndu_comparison")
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
            "selected complete native-budgeted preparation source differs")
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
                      core_pipeline_profile=parent.parent.PROFILE, core_pipeline_source=parent.parent.PACKER,
                      private_header_profile=parent.PROFILE, private_header_source=parent.HEADER,
                      native_budgeted_profile=PROFILE, native_budgeted_source=PROJECTOR,
                      pipeline_packer_native_built=False, private_header_target_native_built=False,
                      native_budgeted_projector_native_built=False)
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
                and not set(cold_paths) - set(paths), "native-budgeted self-hash exclusion differs")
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
    require(root == ROOT, "normal native-budgeted author must run in its selected tree")
    captured, primary = ndu.Capture(root), None
    try:
        captured_sources(captured)
        if args.ndu_package:
            raw = package_policy(profile=NDU_PROFILE, root=root)
            path = root / "examples/hia_bootstrap/ndu_package_members.hepta"
            if args.check:
                require(path.read_bytes() == raw, "normal native-budgeted NDU output differs")
            else:
                path.write_bytes(raw)
            outputs = {str(path.relative_to(root)): raw}
        else:
            outputs = catalog_outputs(root)
            if not args.check:
                from tools.hia_native_release_dependencies import synchronize_authorities
                synchronize_authorities(root, (PROJECTOR,))
            require(all((root / path).read_bytes() == raw for path, raw in outputs.items()),
                    "normal native-budgeted source catalog output differs")
    except BaseException as error:
        primary = error
        raise
    finally:
        component.final_check(captured, primary)
    print(json.dumps({"profile": NDU_PROFILE if args.ndu_package else PROFILE,
                      "outputs": {path: {"bytes": len(raw), "sha256": pin(raw)[1]}
                                  for path, raw in outputs.items()},
                      "native_source_paths": 1920, "cold_input_paths": 1919,
                      "retained_private_header_profile": parent.PROFILE,
                      "additional_build_plan_calls": 0,
                      "development_authoring": True, "pipeline_packer_native_built": False,
                      "private_header_target_native_built": False, "native_budgeted_projector_native_built": False,
                      "native_components_executed": False, "cold_qualified": False,
                      "whole_native_delivery_qualified": False, "installed_release_qualified": False},
                     sort_keys=True))


if __name__ == "__main__":
    main()
