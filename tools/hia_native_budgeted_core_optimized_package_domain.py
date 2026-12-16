"""Explicit 1920-source package/caller domain for the native Core projector.

All original domains retain their behavior. Complete catalog relations and
actual source buffers establish source custody only. Named predecessor data
never replaces a physical current source or grants historical qualification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
import sys

from tools import hia_private_header_core_pipeline_package_domain as previous
from tools import hia_native_budgeted_core_optimized_profile as native

package, core, pipeline = previous.package, previous.core, previous.pipeline
ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_budgeted_core_optimized_package_domain.py'
TEST = 'tests/test_hia_native_budgeted_core_optimized_profile.py'
DOCUMENT = 'docs/HIA_NATIVE_BUDGETED_CORE_EMIT64_RAW32.md'
SUPPORT = (SELF, TEST, DOCUMENT)
PROFILE = 'native-budgeted-core-emit64-raw32-v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()
CATALOG_INPUTS = (*previous.CATALOG_INPUTS, native.PROJECTOR,
                  "examples/hia_bootstrap/selfhost.hepta",
                  "examples/hia_bootstrap/cold_qualification_driver.hepta")
require, pin = package.require, package.pin


def catalog_relation(authority, cold, sources):
    """Require actual selected catalogs and all ten complete native inputs."""
    require(type(sources) is dict and set(sources) == set(CATALOG_INPUTS)
            and all(type(value) is bytes for value in sources.values()),
            'native-budgeted package requires all ten complete immutable source buffers')
    require(type(authority) is bytes and type(cold) is bytes,
            'native-budgeted package requires complete immutable catalog bytes')
    private_header_authority = native.predecessor_catalog(authority)
    private_header_cold = native.predecessor_catalog(cold, cold=True)
    require(authority == native.compose_catalog(private_header_authority)
            and cold == native.compose_catalog(private_header_cold, cold=True),
            'native-budgeted package requires the selected catalogs, not their predecessor')
    paths = json.loads(authority, object_pairs_hook=core.ndu._object)['paths']
    cold_paths = json.loads(cold, object_pairs_hook=core.ndu._object)['files']
    require(len(paths) == len(set(paths)) == 1920
            and len(cold_paths) == len(set(cold_paths)) == 1919
            and set(paths) == set(cold_paths) | {package.native.CONTRACT}
            and not set((*package.SUPPORT, *previous.previous.previous.SUPPORT,
                         *previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths),
            'native-budgeted package changed its complete native/cold/support partition')
    require(native.pin(sources[native.PROJECTOR]) == native.INPUT_PINS[native.PROJECTOR],
            'native-budgeted package actual complete compiler source differs')
    for changed in CATALOG_INPUTS[-2:]:
        require(native.pin(sources[changed]) == native.INPUT_PINS[changed],
                "actual optimized native source differs: " + changed)
    component = previous.catalog_relation(private_header_authority, private_header_cold,
        {name: sources[name] for name in previous.CATALOG_INPUTS})
    require(component['profile'] == previous.PROFILE
            and (component['native_source_count'], component['cold_source_count']) == (1919, 1918),
            'native-budgeted package retained pipeline relation differs')
    return {
        'schema': 'hepta.hia.native-budgeted-core-emit64-raw32-package-native-domain.v1',
        'profile': PROFILE,
        'actual_authority': pin(authority), 'actual_cold_files': pin(cold),
        'actual_native_sources': {name: pin(sources[name]) for name in CATALOG_INPUTS},
        'native_source_count': 1920, 'cold_source_count': 1919,
        'named_private_header_predecessor': {
            'authority': pin(private_header_authority), 'cold_files': pin(private_header_cold),
            'native_source_count': 1919, 'cold_source_count': 1918,
        },
        'private_header_relation': component,
        'named_pipeline_predecessor': component['named_pipeline_predecessor'],
        'named_component_predecessor': component['named_component_predecessor'],
        'named_vm_predecessor': component['named_vm_predecessor'],
        'named_original': component['named_original'],
        'complete_inverse_and_forward_checked': True,
        'historical_bytes_supplied_as_physical_reads': False,
        'historical_qualification_transferred': False,
        'executed_python_code_attested': False,
        'native_or_installed_qualification': False,
    }


def checked_catalogs(selected, authority, cold, *, source_profile):
    """Use the unchanged whole-source selector and its exact physical owner."""
    require(source_profile == PROFILE == native.PROFILE,
            'unknown explicit native-budgeted package source profile')
    require(type(selected) is package.CurrentCompositionSelection
            and type(selected.physical) is package.retained.Capture,
            'native-budgeted package requires the complete original physical selection owner')
    require(native.parent is previous.native and native.component is core
            and previous.pipeline is pipeline and previous.native.parent is pipeline
            and previous.package is package and previous.previous.core is core,
            'native-budgeted package source-domain module relationship differs')
    modules = (sys.modules[__name__], previous, native, previous.native, pipeline,
               previous.previous, previous.previous.previous, core, core.ndu, core.reference,
               native.retained, native.emit_ndu)
    namespaces = tuple((module, package.custody._namespace(module)) for module in modules)
    primary = None
    try:
        for module in (sys.modules[__name__], previous, native, previous.native,
                       pipeline, previous.previous, previous.previous.previous, core):
            require(selected.base_read(module.SELF) == module.EXECUTED_SOURCE,
                    'native-budgeted package executing helper differs from physical source: ' + module.SELF)
        require(selected.base_read(package.native.AUTHORITY) == authority
                and selected.base_read(package.native.COLD_FILES) == cold,
                'native-budgeted package catalogs are not the actual selected physical bytes')
        for name, expected in core.PARENT_INPUTS.items():
            require(core.pin(selected.base_read(name)) == expected,
                    'native-budgeted package retained source-domain helper differs: ' + name)
        for module in (pipeline, previous.native, native):
            for name, expected in module.INPUT_PINS.items():
                require(module.pin(selected.base_read(name)) == expected,
                        'native-budgeted package complete selected source differs: ' + name)
        native.source_relation(SimpleNamespace(read=selected.base_read))
        names = package.retained.manifest_names(selected.take(package.retained.MANIFEST))
        inventory = package.lineage.literal_inventory(
            selected.take(package.retained.INVENTORY), 'SOURCE_FILES')
        for name in (*previous.previous.previous.SUPPORT, *previous.previous.SUPPORT,
                     *previous.SUPPORT, *SUPPORT):
            require(names.count(name) == inventory.count(name) == 1,
                    'native-budgeted package domain support is absent or duplicated: ' + name)
            selected.base_read(name)
        return catalog_relation(authority, cold,
                                {name: selected.base_read(name) for name in CATALOG_INPUTS})
    except BaseException as error:
        primary = error
        raise
    finally:
        errors = []
        for module, expected in namespaces:
            try:
                require(sys.modules.get(module.__name__) is module,
                        'native-budgeted package source-domain module changed')
                package.custody._verify_namespace(module, expected)
            except BaseException as error:
                errors.append(repr(error))
        if errors:
            if primary is not None:
                primary.add_note('native-budgeted package namespace postflight also failed: ' + repr(errors))
            else:
                raise ValueError('native-budgeted package namespace postflight failed: ' + repr(errors))


def extend_caller_profile(base, read, extend_previous):
    """Select only the new domain in the original complete caller algorithm."""
    return package.extend_caller_profile(base, read, extend_previous, source_profile=PROFILE)


def current_profile(capture=None):
    from tests import hia_current_caller_input_profile as caller
    from tools import hia_borrowed_u64_ndu as earlier
    capture = caller.Capture(ROOT) if capture is None else capture
    primary = None
    try:
        base = caller.profile(capture)
        return extend_caller_profile(base, capture.read, earlier.extend_caller_profile)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            capture.verify()
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note('native-budgeted caller capture postflight also failed: ' + repr(error))


def additional_sdist_support():
    value = current_profile()
    names = value['additional_sdist_support']
    require(type(names) is list and len(names) == len(set(names))
            and all(type(name) is str and str(PurePosixPath(name)) == name
                    and not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
                    for name in names),
            'native-budgeted additional sdist support is noncanonical')
    return tuple(names)


def current_sdist_support(original, additional):
    return package.current_sdist_support(original, additional)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    args = parser.parse_args()
    require(args.check, 'the native-budgeted package domain entry only checks source data')
    selected = package.CurrentCompositionSelection(ROOT)
    primary = None
    try:
        result = selected.checked_current_sources(source_profile=PROFILE)
        print(package.canonical(result).decode('ascii'), end='')
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            selected.verify()
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note('native-budgeted package terminal capture also failed: ' + repr(error))


if __name__ == '__main__':
    main()
