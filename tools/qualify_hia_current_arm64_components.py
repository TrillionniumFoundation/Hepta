"""Build the four recovered ARM64 HIA owners with a fresh native B3.

The existing component bootstrap records the Python B0 boundary and executes
fresh B1, B2 and B3 generations. Actual HIA images then execute the original
component assertions. Full cold, original installed-package, Worker and target
execution gates remain separate and are never inferred from this result.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

PARTS = ('arm64-encoding', 'arm64-object-container', 'arm64-scalar-lowering', 'arm64-scalar-packet')
SOURCE_TESTS = (
    'tests.test_hia_arm64_encoding_native.Arm64EncodingSourceTests',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerSourceTests',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringSourceTests',
)
NATIVE_TESTS = (
    'tests.test_hia_arm64_encoding_native.Arm64EncodingNativeTests.test_actual_installed_image_owns_all_ten_commands',
    'tests.test_hia_arm64_encoding_native.Arm64EncodingNativeTests.test_original_eleven_programs_emit_twenty_two_exact_objects_without_retained_encoding',
    'tests.test_hia_arm64_encoding_native.Arm64EncodingNativeTests.test_maximum_seventy_slots_frame_matches_both_original_containers',
    'tests.test_hia_arm64_encoding_native.Arm64EncodingNativeTests.test_manifest_source_and_image_drift_are_refused_after_warm_selection',
    'tests.test_hia_arm64_encoding_native.Arm64EncodingNativeTests.test_publication_does_not_replace_an_existing_path',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerNativeTests.test_actual_native_container_wraps_two_formats_and_refuses_full_private_packets',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerNativeTests.test_eleven_programs_make_twenty_two_exact_objects_with_both_retained_owners_forbidden',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerNativeTests.test_maximum_seventy_slot_program_matches_both_native_containers',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerNativeTests.test_manifest_source_image_drift_and_cross_compiler_pairs_are_refused',
    'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerNativeTests.test_new_path_publication_keeps_existing_bytes_and_binds_both_owners',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_actual_whole_function_image_and_complete_refusal_boundary',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_eleven_programs_make_twenty_two_objects_with_one_hia_lowering_call_each',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_maximum_names_slots_and_text_match_both_independent_objects',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_lowerer_manifest_source_image_and_warm_selection_remain_bound',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_manifest_source_image_drift_and_cross_compiler_pairs_are_refused',
    'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringNativeTests.test_new_path_publication_keeps_existing_bytes_and_binds_both_owners',
    'tests.test_hia_arm64_current_packet.CurrentArm64PacketComponentTests',
)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save(path, value):
    pending = path.with_suffix('.pending.json')
    pending.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    pending.replace(path)


def qualify(output):
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage
    from tools.run_hia_unittest_gate import load_declared_suite

    if not __debug__:
        raise ValueError('component assertions must remain enabled')
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError('select a new evidence directory outside the checkout')
    output.mkdir(mode=0o700)
    sources = ['examples/hia_bootstrap/' + name.replace('-', '_') + '.hepta' for name in PARTS]
    authors = [name for name in (
        'tools/generate_hia_arm64_encoding.py', 'tools/generate_hia_arm64_object_container.py',
        'tools/generate_hia_arm64_scalar_packet.py', 'tools/qualify_hia_current_arm64_components.py',
        'tests/test_hia_arm64_current_packet.py', 'tools/build_hia_json_preflight.py',
    )]
    controls = ['tests/test_hia_arm64_' + name + '_native.py'
                for name in ('encoding', 'object_container', 'scalar_lowering', 'scalar_packet')]
    bridges = ['hepta/hia_' + name.replace('-', '_') + '_native.py' for name in PARTS]
    bridges += ['hepta/hia_arm64_scalar_native.py', 'hepta/hia_arm64_scalar_native_object.py',
                'hepta/hia_arm64_scalar_native_lowering.py', 'hepta/hia_arm64_scalar.py',
                'hepta/hia_android_arm64_scalar.py', 'tests/test_hia_arm64_scalar.py']
    names = sorted(set(sources + authors + controls + bridges))
    before = {name: pin((ROOT / name).read_bytes()) for name in names}
    report = {'schema': 'hepta.hia.current-arm64-components.v1', 'passed': False,
              'scope': 'FRESH_B3_FOUR_NATIVE_ARM64_COMPONENTS', 'inputs': before,
              'parts': {}, 'tests': {}, 'whole_cold_qualified': False,
              'installed_product_qualified': False, 'native_worker_qualified': False,
              'target_native_execution_qualified': False, 'whole_native_delivery_qualified': False}
    started = time.monotonic_ns()
    save(output / 'components.json', report)
    try:
        compiler = bootstrap(output / 'compiler', source_profile=RECORD_SOURCE_PROFILE)
        report['compiler'] = {'path': str(compiler), **pin(compiler.read_bytes())}
        for name, source in zip(PARTS, sources, strict=True):
            raw = (ROOT / source).read_bytes()
            image, receipt = compile_stage(output, name, compiler, raw, output_extension='.flat')
            manifest = {'schema': 'hepta.hia.' + name + '-native.v1',
                        'source_sha256': pin(raw)['sha256'], 'image_path': image.name,
                        'image_sha256': pin(image.read_bytes())['sha256'],
                        'compiler_sha256': report['compiler']['sha256']}
            manifest_path = output / (name + '.manifest.json')
            save(manifest_path, manifest)
            report['parts'][name] = {**manifest, 'source': source, 'manifest': manifest_path.name,
                'manifest_sha256': pin(manifest_path.read_bytes())['sha256'],
                'native_compile_receipt': receipt}
            save(output / 'components.json', report)
        lower_selection = output / 'lowering-selection.json'
        save(lower_selection, {'lowering_manifest': str(output / report['parts']['arm64-scalar-lowering']['manifest']),
                              'container_manifest': str(output / report['parts']['arm64-object-container']['manifest'])})
        container_selection = output / 'container-selection.json'
        save(container_selection, {'encoding_manifest': str(output / report['parts']['arm64-encoding']['manifest']),
                                  'container_manifest': str(output / report['parts']['arm64-object-container']['manifest'])})
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', HIA_CURRENT_ARM64_COMPONENTS=str(output),
            HEPTA_HIA_ARM64_ENCODING_DEVELOPMENT_SELECTION=str(output / report['parts']['arm64-encoding']['manifest']),
            HEPTA_HIA_ARM64_OBJECT_CONTAINER_DEVELOPMENT_SELECTION=str(container_selection),
            HEPTA_HIA_ARM64_SCALAR_LOWERING_DEVELOPMENT_SELECTION=str(lower_selection))
        for label, selectors, expected in (('source', SOURCE_TESTS, 25), ('native', NATIVE_TESTS, 22)):
            _, planned = load_declared_suite(selectors)
            if len(planned) != expected or len(set(planned)) != expected:
                raise AssertionError('complete component test inventory differs: ' + label)
            run = subprocess.run([sys.executable, '-B', 'tools/run_hia_unittest_gate.py', *selectors],
                                 cwd=ROOT, env=environment, capture_output=True, timeout=180)
            (output / (label + '.stdout')).write_bytes(run.stdout)
            (output / (label + '.stderr')).write_bytes(run.stderr)
            report['tests'][label] = {'planned': list(planned), 'returncode': run.returncode,
                'wall_limit_seconds': 180, 'stdout': pin(run.stdout), 'stderr': pin(run.stderr)}
            save(output / 'components.json', report)
            if run.returncode:
                raise AssertionError(run.stderr.decode(errors='replace')[-10000:])
        if {name: pin((ROOT / name).read_bytes()) for name in names} != before:
            raise AssertionError('current ARM64 component source changed during qualification')
        if pin(compiler.read_bytes()) != {key: report['compiler'][key] for key in ('bytes', 'sha256')}:
            raise AssertionError('current ARM64 component compiler changed during qualification')
        for row in report['parts'].values():
            if (pin((output / row['image_path']).read_bytes())['sha256'] != row['image_sha256']
                    or pin((output / row['manifest']).read_bytes())['sha256'] != row['manifest_sha256']):
                raise AssertionError('current ARM64 component image or manifest changed')
        report.update(passed=True, source_inputs_unchanged=True, component_inputs_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - started
        save(output / 'components.json', report)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    result = qualify(parser.parse_args().output)
    print(json.dumps({key: result[key] for key in ('passed', 'scope', 'compiler',
                      'whole_cold_qualified', 'whole_native_delivery_qualified')}, sort_keys=True))
