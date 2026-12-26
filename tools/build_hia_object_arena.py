"""Build the independent complete-ELF arena image using matching original cold evidence."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage

SOURCE = 'examples/hia_bootstrap/object_arena.hepta'
SOURCE_FILES = (
    SOURCE,
    'hepta/hia_object_arena_native.py',
    'hepta/hia_machine_object_selection.py',
    'tools/generate_hia_object_arena.py',
    'tools/build_hia_object_arena.py',
    'tests/test_hia_object_arena_native.py',
    'docs/HIA_OBJECT_ARENA_NATIVE_V1.md',
)


def build(output, compiler, cold_report):
    output, compiler, cold_report = Path(output), Path(compiler), Path(cold_report)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    try:
        sources = admit_cold_build(compiler_raw, cold_raw)
    except ValueError as exc:
        raise ValueError('completed matching-source cold qualification required for object arena') from exc
    cold = json.loads(cold_raw)
    if cold.get('qualification_wall_limit_seconds') != 180 or cold.get('cleanup_wall_limit_seconds') != 3:
        raise ValueError('original cold qualification budgets differ')
    bound_sources = {}
    for name in SOURCE_FILES:
        raw = (ROOT / name).read_bytes()
        digest = sha256(raw).hexdigest()
        if sources.get(name) != digest:
            raise ValueError('object arena source is outside the admitted cold closure: ' + name)
        bound_sources[name] = digest
    source = (ROOT / SOURCE).read_bytes()
    output.mkdir(mode=0o700)
    image, receipt = compile_stage(output, 'object-arena', compiler, source)
    image_raw = image.read_bytes()

    def recheck():
        if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
                or current_sources() != sources or image.read_bytes() != image_raw
                or any(sha256((ROOT / name).read_bytes()).hexdigest() != digest
                       for name, digest in bound_sources.items())):
            raise ValueError('object arena source, compiler, cold report or native artifact changed')

    recheck()
    manifest = {'schema': 'hepta.hia.object-arena-native.v1',
        'source_sha256': sha256(source).hexdigest(), 'image_path': image.name,
        'image_sha256': sha256(image_raw).hexdigest(),
        'compiler_sha256': sha256(compiler_raw).hexdigest()}
    manifest_raw = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    report = {'schema': 'hepta.hia.object-arena-native-build.v1',
        'status': 'BUILT_FROM_MATCHING_COLD_COMPILER_NOT_QUALIFIED',
        'source_manifest': sources, 'arena_source_bindings': bound_sources,
        'cold_report_sha256': sha256(cold_raw).hexdigest(),
        'compiler_sha256': sha256(compiler_raw).hexdigest(),
        'manifest_sha256': sha256(manifest_raw).hexdigest(),
        'native_compile_receipt': receipt,
        'claims': {'native_complete_ELF_byte_emission': True,
            'native_symbol_and_relocation_sorting': True,
            'host_struct_pack_used_for_record_output': False,
            'Python_object_snapshot_and_name_interning_is_hosted': True,
            'eighteen_object_primitives_retired': False,
            'whole_native_core_qualified': False,
            'worker_registration_added': False, 'default_changed': False}}
    with (output / 'build.json').open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')
    recheck()
    path = output / 'manifest.json'
    with path.open('xb') as stream:
        stream.write(manifest_raw)
    recheck()
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report'):
        parser.add_argument('--' + name, type=Path, required=True)
    arguments = parser.parse_args()
    print(build(arguments.output.resolve(), arguments.compiler.resolve(), arguments.cold_report.resolve()))


if __name__ == '__main__':
    main()
