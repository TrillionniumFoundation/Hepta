"""Explicit current-Core source domain for the complete package/caller reader.

The original package's default 1913/1912 domain remains unchanged.  This entry
selects the independently named 1917/1916 catalog relation, after the normal
package author has bound the complete current Git input and source history.
It never replaces the physical Capture callback with historical source data.
Source custody is not completed-cold admission, native execution, code
attestation, an installed package, or permission to use an old cold report.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

from tools import hia_build_profile_current_package as package
from tools import hia_current_core_native_profile as core

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_core_package_domain.py'
TEST = 'tests/test_hia_current_core_package_domain.py'
DOCUMENT = 'docs/HIA_CURRENT_CORE_PACKAGE_DOMAIN.md'
SUPPORT = (SELF, TEST, DOCUMENT)
PROFILE = 'current-budgeted-core-components-v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()
CATALOG_INPUTS = (*core.EXTRA_SOURCES, core.reference.CURRENT_BUNDLE,
                  core.original.BUNDLE_RECIPE)
require, pin = package.require, package.pin


def catalog_relation(authority, cold, sources):
    """Check all catalog bytes and every newly selected native source buffer.

    The returned old buffers are named comparisons only.  Neither them nor
    their source counts are supplied to a physical read callback.
    """
    require(type(sources) is dict and set(sources) == set(CATALOG_INPUTS),
            'current Core package requires all three HIA and both complete bundle inputs')
    require(type(authority) is bytes and type(cold) is bytes,
            'current Core package requires complete immutable catalog bytes')
    old_authority = core.predecessor_catalog(authority)
    old_cold = core.predecessor_catalog(cold, cold=True)
    require(authority == core.compose_catalog(old_authority)
            and cold == core.compose_catalog(old_cold, cold=True),
            'current Core package requires the selected catalogs, not their predecessor')
    current_paths = json.loads(authority, object_pairs_hook=core.ndu._object)['paths']
    current_cold = json.loads(cold, object_pairs_hook=core.ndu._object)['files']
    require(len(current_paths) == len(set(current_paths)) == 1917
            and len(current_cold) == len(set(current_cold)) == 1916
            and set(current_paths) == set(current_cold) | {package.native.CONTRACT}
            and not set((*package.SUPPORT, *SUPPORT)).intersection(current_paths),
            'current Core package changed its complete native/cold/support partition')
    for _, role, size, digest, _ in core.COMPONENTS:
        path = core.original.BOOT + role + '.hepta'
        require(core.pin(sources[path]) == (size, digest),
                'current Core package component source differs: ' + path)
    require(core.pin(sources[core.reference.CURRENT_BUNDLE]) == core.ndu.CURRENT_VM_BUNDLE_PIN
            and core.pin(sources[core.original.BUNDLE_RECIPE]) == core.ndu.PARENT_BUNDLE_PIN
            and core.reference.inverse_recipe(sources[core.reference.CURRENT_BUNDLE])
                == sources[core.original.BUNDLE_RECIPE]
            and core.reference.compose_recipe(sources[core.original.BUNDLE_RECIPE])
                == sources[core.reference.CURRENT_BUNDLE],
            'current Core package complete guarded-VM bundle relation differs')
    # The predecessor VM selection itself has an exact 1913-source endpoint.
    # Its cold predecessor is derived only by removing that one declared row;
    # canonical forward replay must reproduce the complete bound 1913-row cold.
    original_authority = core.reference.inverse_authority(old_authority)
    old_cold_value = json.loads(old_cold, object_pairs_hook=core.ndu._object)
    require(old_cold_value['files'].count(core.reference.CURRENT_BUNDLE) == 1,
            'current Core package guarded-VM cold row is absent or repeated')
    original_cold_value = dict(old_cold_value, files=[
        name for name in old_cold_value['files'] if name != core.reference.CURRENT_BUNDLE])
    original_cold = core.document(original_cold_value)
    require(core.document(dict(original_cold_value, files=sorted([
        *original_cold_value['files'], core.reference.CURRENT_BUNDLE]))) == old_cold,
            'current Core package complete guarded-VM cold forward replay differs')
    original_paths = json.loads(original_authority, object_pairs_hook=core.ndu._object)['paths']
    require(len(original_paths) == len(set(original_paths)) == 1913
            and len(original_cold_value['files']) == len(set(original_cold_value['files'])) == 1912
            and set(original_paths) == set(original_cold_value['files']) | {package.native.CONTRACT},
            'current Core package named original partition differs')
    return {
        'schema': 'hepta.hia.current-core-package-native-domain.v1',
        'profile': PROFILE,
        'actual_authority': pin(authority), 'actual_cold_files': pin(cold),
        'actual_native_sources': {name: pin(sources[name]) for name in CATALOG_INPUTS},
        'native_source_count': 1917, 'cold_source_count': 1916,
        'named_vm_predecessor': {'authority': pin(old_authority), 'cold_files': pin(old_cold),
                                 'native_source_count': 1914, 'cold_source_count': 1913},
        'named_original': {'authority': pin(original_authority), 'cold_files': pin(original_cold),
                           'native_source_count': 1913, 'cold_source_count': 1912},
        'complete_inverse_and_forward_checked': True,
        'historical_bytes_supplied_as_physical_reads': False,
        'historical_qualification_transferred': False,
        'executed_python_code_attested': False,
        'native_or_installed_qualification': False,
    }


def checked_catalogs(selected, authority, cold, *, source_profile):
    """Keep the original whole-source owner and its actual base_read method."""
    require(source_profile == PROFILE and core.PROFILE == PROFILE,
            'unknown explicit current Core package source profile')
    require(type(selected) is package.CurrentCompositionSelection
            and type(selected.physical) is package.retained.Capture,
            'current Core package requires the complete original physical selection owner')
    modules = (sys.modules[__name__], core, core.ndu, core.reference)
    namespaces = tuple((module, package.custody._namespace(module)) for module in modules)
    primary = None
    try:
        require(selected.base_read(SELF) == EXECUTED_SOURCE
                and selected.base_read(core.SELF) == core.EXECUTED_SOURCE,
                'current Core package executing helper differs from its bound physical source')
        require(selected.base_read(package.native.AUTHORITY) == authority
                and selected.base_read(package.native.COLD_FILES) == cold,
                'current Core package catalogs are not the actual selected physical bytes')
        for name, expected in core.PARENT_INPUTS.items():
            require(core.pin(selected.base_read(name)) == expected,
                    'current Core package complete source-domain helper differs: ' + name)
        names = package.retained.manifest_names(selected.take(package.retained.MANIFEST))
        inventory = package.lineage.literal_inventory(
            selected.take(package.retained.INVENTORY), 'SOURCE_FILES')
        for name in SUPPORT:
            require(names.count(name) == inventory.count(name) == 1,
                    'current Core package domain support is absent or duplicated: ' + name)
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
                        'current Core package source-domain module changed')
                package.custody._verify_namespace(module, expected)
            except BaseException as error:
                errors.append(repr(error))
        if errors:
            if primary is not None:
                primary.add_note('current Core package namespace postflight also failed: ' + repr(errors))
            else:
                raise ValueError('current Core package namespace postflight failed: ' + repr(errors))


def extend_caller_profile(base, read, extend_previous):
    """Select the new domain while retaining the complete existing caller body."""
    return package.extend_caller_profile(base, read, extend_previous, source_profile=PROFILE)


def current_profile(capture=None):
    """Explicit counterpart of caller.profile(current_package=True)."""
    from tests import hia_current_caller_input_profile as caller
    from tools import hia_borrowed_u64_ndu as previous
    capture = caller.Capture(ROOT) if capture is None else capture
    primary = None
    try:
        base = caller.profile(capture)
        return extend_caller_profile(base, capture.read, previous.extend_caller_profile)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            capture.verify()
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note('current Core caller capture postflight also failed: ' + repr(error))


def additional_sdist_support():
    value = current_profile()
    names = value['additional_sdist_support']
    require(type(names) is list and len(names) == len(set(names))
            and all(type(name) is str and str(PurePosixPath(name)) == name
                    and not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
                    for name in names),
            'current Core additional sdist support is noncanonical')
    return tuple(names)


def current_sdist_support(original, additional):
    """Reuse the original full physical declaration/resource/manifest check."""
    return package.current_sdist_support(original, additional)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    args = parser.parse_args()
    require(args.check, 'the package domain entry only checks source data')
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
            primary.add_note('current Core package terminal capture also failed: ' + repr(error))


if __name__ == '__main__':
    main()
