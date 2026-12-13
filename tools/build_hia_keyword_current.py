"""Build the current 106-token keyword compiler from matching native-v2 cold input.

Development Python owns input custody. The admitted HIA compiler emits all
three components and the HIA packer emits the flat bundle and syscall-only
executable. No hosted cold report, historical result, external compiler or
linker can supply the native qualification for this entry.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from tools.build_hia_json_preflight import ROOT, admit_cold_build, current_sources
from tools.hia_component_input_custody import capture_component_custody, verify_component_custody
from tools.hia_native_cold_admission import SCHEMA as NATIVE_COLD_SCHEMA, read_json
from tools.generate_hia_selfhost_keyword_modules import SOURCE_PATHS, KEYWORD_PROFILE, table_bytes
from tools.build_hia_selfhost_keyword_bundle import compile_components, pack_components, frame, inspect_bundle
from tools.hia_selfhost_keyword_delivery import executable_template
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

AUTHORING_FILES = (
    'tools/build_hia_keyword_current.py', 'tools/build_hia_selfhost_keyword_bundle.py',
    'tools/generate_hia_selfhost_keyword_modules.py', 'tools/generate_hia_selfhost.py',
    'tools/hia_selfhost_keyword_delivery.py', 'tools/hia_component_input_custody.py',
    'tools/build_hia_json_preflight.py', 'tools/hia_native_cold_admission.py',
    'tools/qualify_hia_selfhost.py', 'tools/qualify_hia_selfhost_cli.py',
)


def digest(raw):
    return sha256(raw).hexdigest()


def inspect_delivery(raw, initializer, semantic, bundle):
    inspection = inspect_executable(raw)
    prefix, holes = executable_template()
    expected = bytearray(prefix)
    struct.pack_into('<Q', expected, 96, len(raw))
    struct.pack_into('<Q', expected, 104, len(raw))
    struct.pack_into('<i', expected, holes['bundle'], len(prefix) - holes['bundle'] - 4)
    if raw != bytes(expected) + bundle:
        raise ValueError('current keyword executable is not the complete native bundle composition')
    inspection['bundle'] = inspect_bundle(bundle, initializer, semantic)
    inspection['fixed_one_MiB_source_output_workspace_ABI'] = True
    return inspection


def build(output, compiler, cold_report):
    output, compiler, cold_report = Path(output), Path(compiler), Path(cold_report)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    report = read_json(cold_raw)
    if type(report) is not dict or report.get('schema') != NATIVE_COLD_SCHEMA:
        raise ValueError('current keyword build requires matching native-v2 cold evidence')
    admitted = admit_cold_build(compiler_raw, cold_raw)
    captured = {name: (ROOT / name).read_bytes() for name in (*SOURCE_PATHS.values(), *AUTHORING_FILES)}
    if any(admitted.get(name) != digest(captured[name]) for name in SOURCE_PATHS.values()):
        raise ValueError('current keyword HIA components are absent from the native cold source domain')
    custody = capture_component_custody(compiler_raw, cold_raw, admitted, captured, root=ROOT)
    source = {key: captured[name] for key, name in SOURCE_PATHS.items()}
    output.mkdir(mode=0o700)
    images, compile_receipts = compile_components(output, 'current', compiler, source)
    bundle, bundle_receipt, bundle_inspection, frame_sha = pack_components(output, 'current', images)
    components = {key: path.read_bytes() for key, path in images.items()}
    wire = frame(components['initializer'], components['semantic'], output_format='elf-executable')
    executable, delivery_receipt = compile_stage(output, 'hia-keyword-compile', images['packer'], wire,
                                                 output_extension='.elf')
    bundle_raw, executable_raw = bundle.read_bytes(), executable.read_bytes()
    inspection = inspect_delivery(executable_raw, components['initializer'], components['semantic'], bundle_raw)
    if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
            or current_sources() != admitted
            or any((ROOT / name).read_bytes() != raw for name, raw in captured.items())
            or any(images[key].read_bytes() != raw for key, raw in components.items())):
        raise ValueError('current keyword build inputs changed before publication')
    verify_component_custody(custody, compiler_raw, cold_raw, admitted, captured, root=ROOT)
    executable.chmod(0o500)
    value = {
        'schema': 'hepta.hia.keyword-current-native-build.v1', 'profile': KEYWORD_PROFILE,
        'status': 'BUILT_FROM_MATCHING_NATIVE_COLD_SOURCES',
        'compiler_sha256': digest(compiler_raw), 'cold_report_sha256': digest(cold_raw),
        'component_input_custody': custody,
        'native_sources': {name: digest(captured[name]) for name in SOURCE_PATHS.values()},
        'authoring_sources': {name: digest(captured[name]) for name in AUTHORING_FILES},
        'components': {key: {'path': path.name, 'bytes': len(components[key]),
                            'sha256': digest(components[key]), 'native_compile_receipt': compile_receipts[key]}
                       for key, path in images.items()},
        'bundle': {'path': bundle.name, 'bytes': len(bundle_raw), 'sha256': digest(bundle_raw),
                   'inspection': bundle_inspection, 'native_pack_receipt': bundle_receipt,
                   'input_frame_sha256': frame_sha},
        'executable': {'path': executable.name, 'bytes': len(executable_raw),
                       'sha256': digest(executable_raw), 'inspection': inspection,
                       'native_pack_receipt': delivery_receipt, 'input_frame_sha256': digest(wire)},
        'table': {'tokens': 106, 'layout_version': 2, 'start': 1035032, 'end': 1040712,
                  'bytes': len(table_bytes()), 'sha256': digest(table_bytes())},
        'claims': {'native_components_emitted': True, 'native_syscall_executable_emitted': True,
                   'python_emitter_used': False, 'external_compiler_or_linker_used': False,
                   'historical_qualification_transferred': False, 'keyword_successor_qualification_complete': False,
                   'whole_cold_qualified': False, 'whole_native_delivery_qualified': False},
    }
    manifest = output / 'keyword-native-build.json'
    manifest.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report))
