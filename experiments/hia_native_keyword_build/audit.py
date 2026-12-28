"""Compare native keyword products and every observed compiler and packaging command."""
from contextlib import ExitStack
import json
from pathlib import Path
import stat
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE
from tools import build_hia_selfhost_keyword_bundle as builder
from tools.hia_keyword_native_build import (
    COMPONENTS, COMMAND, OUTPUTS, PACK_COMMAND, PACKER, PROGRAM, SOURCE_PATHS, verify_frame)
from tools.hia_release_native_pack import _images

ORIGINAL = read(Path(__file__).with_name('original.json'))


class Observe(Base):
    def block(self, context, module):
        super().block(context, module)
        for name in ('frame', 'compile_components', 'pack_components'):
            context.enter_context(patch.object(module, name, side_effect=AssertionError('hosted framing or compilation')))


def without_receipts(item):
    if type(item) is not dict:
        return item
    return {k: without_receipts(v) for k, v in item.items()
            if k not in ('native_build_receipt', 'native_compile_receipt', 'native_packing_receipt',
                         'native_packer_receipt')}


def main(work):
    compiler, cold, options = inputs(work)
    observer = Observe()
    results = {}
    for profile, (tag, leaf, expected) in OUTPUTS.items():
        selected = work / ('selected-' + profile)
        ordinary = work / ('ordinary-' + profile)
        directory = work / ('api-' + profile)
        observer.starts.clear()
        observer.runs.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            output = builder.build(directory, compiler, cold, output_format=profile, **options)
        report = read(output)
        proof = read(directory / 'native-pack/receipt.json')
        need(output == directory / 'build.json' and output.read_bytes() == (selected / 'build.json').read_bytes()
             and without_receipts(report) == without_receipts(read(ordinary / 'build.json'))
             and not any(report[k] for k in ('production_activated', 'successor_qualification_complete',
                                            'whole_product_selfhost')), 'build record or authority')
        need(proof == report['native_build_receipt'] and proof['output_format'] == profile
             and not proof['hosted_frame_or_pack_fallback'] and proof['python_compiler_children_started'] == 0
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and proof['source_builder_image_sha256'] == BUILDER, 'wrong provenance')
        for name, row in ORIGINAL[profile].items():
            path = directory / name
            data = path.read_bytes()
            need(row['sha256'] == digest(data) and row['bytes'] == len(data)
                 and data == (ordinary / name).read_bytes() == (selected / name).read_bytes(), 'output ' + name)
            if name.endswith('.elf'):
                need(stat.S_IMODE(path.stat().st_mode) == 0o700, 'executable mode')
        sequence = ([(ENVELOPE, False)]*2 + [(BUILDER, True)])*5
        profiles = ['flat'] if not tag else ['flat', profile]
        sequence += [(COMMAND, False), (PACK_COMMAND, False)]*len(profiles)
        need(sequence == observer.starts and len(observer.runs) == len(sequence), 'command identities')
        records = []
        for i, (label, source, identity) in enumerate([
                ('framer', PROGRAM, COMMAND), ('standalone', PACKER, PACK_COMMAND),
                *((name, SOURCE_PATHS[name], key) for name, key in COMPONENTS.items())]):
            raw = Path(source).read_bytes()
            a, b, c = observer.runs[3*i:3*i+3]
            need(a[0] == b'L'+raw and b[0] == b'P'+a[1] and c[0] == b[1]
                 and digest(_images(c[1], {'cli': raw})['cli']) == identity, 'source or compiler handoff')
            envelope = proof['source_envelopes'][label]
            need(envelope['profile'] == 'P' and not envelope['hosted_wire_fallback']
                 and envelope['wire_sha256'] == digest(c[0]), 'incomplete envelope')
            records.extend(envelope['commands']+[proof['commands'][i]])
        records.extend(proof['commands'][5:])
        for row, (wire, raw) in zip(records, observer.runs, strict=True):
            need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
                 and row['returncode'] == 0 and row['input_sha256'] == digest(wire)
                 and row['output_sha256'] == digest(raw), 'receipt or child limits')
        initial = (directory / 'B1-initializer.image.bin').read_bytes()
        semantic = (directory / 'B1-semantic.image.bin').read_bytes()
        for i, role in enumerate(profiles):
            index, path, key = OUTPUTS[role]
            frame, pack = observer.runs[15+2*i:17+2*i]
            need(frame[0] == bytes([index])+len(initial).to_bytes(8,'little')+initial+semantic
                 and frame[1] == pack[0] and pack[1] == (directory / path).read_bytes()
                 and digest(pack[1]) == key, 'native packing bytes')
            verify_frame(frame[1], role, initial, semantic)
        results[profile] = {'sealed_children': len(observer.runs), 'product_sha256': expected,
                            'bundle_sha256': report['bundle_sha256'], 'table_sha256': report['table']['expected_sha256']}
    print(json.dumps({'schema': 'hepta.hia.native-keyword-products.v1', 'status': 'PASS', 'formats': results,
                      'cold_report_sha256': pin(cold), 'cold_elapsed_ns': read(cold)['wall_elapsed_ns'],
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'hosted_frame_or_pack_fallback': False, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
