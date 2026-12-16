"""Explicit 1919-source package/caller domain for the private-header pipeline.

The default 1913/1912 reader and separate 1917/1916 and 1918/1917 domains retain
their behavior. Complete catalog relations and actual compiler bytes grant source
custody only. Named predecessor data never replaces the physical source reader.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

from tools import hia_current_core_pipeline_package_domain as previous
from tools import hia_private_header_core_pipeline_native_profile as native

package, core, pipeline = previous.package, previous.core, previous.pipeline
ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_private_header_core_pipeline_package_domain.py'
TEST = 'tests/test_hia_private_header_core_pipeline_package_domain.py'
DOCUMENT = 'docs/HIA_PRIVATE_HEADER_CORE_PIPELINE_PACKAGE_DOMAIN.md'
SUPPORT = (SELF, TEST, DOCUMENT)
PROFILE = 'private-header-core-native-pipeline-v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()
CATALOG_INPUTS = (*previous.CATALOG_INPUTS, native.HEADER)
require, pin = package.require, package.pin


def catalog_relation(authority, cold, sources):
    """Require actual selected catalogs and all seven complete native inputs."""
    require(type(sources) is dict and set(sources) == set(CATALOG_INPUTS)
            and all(type(value) is bytes for value in sources.values()),
            'private-header package requires all seven complete immutable source buffers')
    require(type(authority) is bytes and type(cold) is bytes,
            'private-header package requires complete immutable catalog bytes')
    pipeline_authority = native.predecessor_catalog(authority)
    pipeline_cold = native.predecessor_catalog(cold, cold=True)
    require(authority == native.compose_catalog(pipeline_authority)
            and cold == native.compose_catalog(pipeline_cold, cold=True),
            'private-header package requires the selected catalogs, not their predecessor')
    paths = json.loads(authority, object_pairs_hook=core.ndu._object)['paths']
    cold_paths = json.loads(cold, object_pairs_hook=core.ndu._object)['files']
    require(len(paths) == len(set(paths)) == 1919
            and len(cold_paths) == len(set(cold_paths)) == 1918
            and set(paths) == set(cold_paths) | {package.native.CONTRACT}
            and not set((*package.SUPPORT, *previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths),
            'private-header package changed its complete native/cold/support partition')
    require(native.pin(sources[native.HEADER]) == native.INPUT_PINS[native.HEADER],
            'private-header package actual complete compiler source differs')
    component = previous.catalog_relation(pipeline_authority, pipeline_cold,
        {name: sources[name] for name in previous.CATALOG_INPUTS})
    require(component['profile'] == previous.PROFILE
            and (component['native_source_count'], component['cold_source_count']) == (1918, 1917),
            'private-header package retained pipeline relation differs')
    return {
        'schema': 'hepta.hia.private-header-core-pipeline-package-native-domain.v1',
        'profile': PROFILE,
        'actual_authority': pin(authority), 'actual_cold_files': pin(cold),
        'actual_native_sources': {name: pin(sources[name]) for name in CATALOG_INPUTS},
        'native_source_count': 1919, 'cold_source_count': 1918,
        'named_pipeline_predecessor': {
            'authority': pin(pipeline_authority), 'cold_files': pin(pipeline_cold),
            'native_source_count': 1918, 'cold_source_count': 1917,
        },
        'pipeline_relation': component,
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
            'unknown explicit private-header package source profile')
    require(type(selected) is package.CurrentCompositionSelection
            and type(selected.physical) is package.retained.Capture,
            'private-header package requires the complete original physical selection owner')
    require(native.parent is pipeline and native.component is core
            and previous.package is package and previous.previous.core is core,
            'private-header package source-domain module relationship differs')
    modules = (sys.modules[__name__], previous, native, pipeline,
               previous.previous, core, core.ndu, core.reference)
    namespaces = tuple((module, package.custody._namespace(module)) for module in modules)
    primary = None
    try:
        for module in (sys.modules[__name__], previous, native, pipeline, previous.previous, core):
            require(selected.base_read(module.SELF) == module.EXECUTED_SOURCE,
                    'private-header package executing helper differs from physical source: ' + module.SELF)
        require(selected.base_read(package.native.AUTHORITY) == authority
                and selected.base_read(package.native.COLD_FILES) == cold,
                'private-header package catalogs are not the actual selected physical bytes')
        for name, expected in core.PARENT_INPUTS.items():
            require(core.pin(selected.base_read(name)) == expected,
                    'private-header package retained source-domain helper differs: ' + name)
        for module in (pipeline, native):
            for name, expected in module.INPUT_PINS.items():
                require(module.pin(selected.base_read(name)) == expected,
                        'private-header package complete selected source differs: ' + name)
        names = package.retained.manifest_names(selected.take(package.retained.MANIFEST))
        inventory = package.lineage.literal_inventory(
            selected.take(package.retained.INVENTORY), 'SOURCE_FILES')
        for name in (*previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT):
            require(names.count(name) == inventory.count(name) == 1,
                    'private-header package domain support is absent or duplicated: ' + name)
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
                        'private-header package source-domain module changed')
                package.custody._verify_namespace(module, expected)
            except BaseException as error:
                errors.append(repr(error))
        if errors:
            if primary is not None:
                primary.add_note('private-header package namespace postflight also failed: ' + repr(errors))
            else:
                raise ValueError('private-header package namespace postflight failed: ' + repr(errors))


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
            primary.add_note('private-header caller capture postflight also failed: ' + repr(error))


def additional_sdist_support():
    value = current_profile()
    names = value['additional_sdist_support']
    require(type(names) is list and len(names) == len(set(names))
            and all(type(name) is str and str(PurePosixPath(name)) == name
                    and not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
                    for name in names),
            'private-header additional sdist support is noncanonical')
    return tuple(names)


def current_sdist_support(original, additional):
    return package.current_sdist_support(original, additional)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    args = parser.parse_args()
    require(args.check, 'the private-header package domain entry only checks source data')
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
            primary.add_note('private-header package terminal capture also failed: ' + repr(error))


if __name__ == '__main__':
    main()
