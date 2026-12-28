"""Compare all publisher routes and observe fresh native calls, failures and link withdrawal."""
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from hepta import artifact_publication
from tools import build_hia_artifact_publication as builder
from tools import build_hia_release_install as installer, hia_release_native_pack as release
from tools.hia_source_envelope import IMAGE as ENVELOPE
from tools.hia_source_build_bootstrap import BUILDER
from tools.hia_publication_native_build import IMAGES, FRAMER, PRODUCT, PACKER, PROGRAM


def need(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def pin(path):
    return digest(path.read_bytes())


def main(work):
    cold = work / 'cold1.json'
    gate = read(cold)
    need(gate['status'] == 'COLD_SELFHOST_REPLAY_PASS' and len(gate['checks']) == 11
         and all(gate['checks'].values()) and gate['qualification_wall_limit_seconds'] == 180, 'cold')
    compiler = Path(read(Path(gate['nested_report']))['generations'][-1]['produced_image'])
    record = work / 'builder/build.json'
    ordinary = work / 'ordinary'
    original = read(ordinary / 'build.json')
    files = [key + '.image.bin' for key in IMAGES] + ['hia-artifact']
    need(original['image_sha256'] == IMAGES and original['executable_sha256'] == PRODUCT, 'original identity')
    for kind in ('selected', 'envelopes'):
        target = work / kind
        report = read(target / 'build.json')
        for name in files:
            need((target / name).read_bytes() == (ordinary / name).read_bytes(), 'changed ' + name)
        for field, value in original.items():
            if field not in ('native_packer_receipt', 'compile_receipts'):
                need(report[field] == value, 'different publisher property ' + field)
        need(report['python_compiler_children_started'] == 0 and report['host_pack_child_retained'] is False
             and stat.S_IMODE((target / 'hia-artifact').stat().st_mode) == 0o700
             and report['source_builder_manifest_sha256'] ==
             pin(work / ('builder' if kind == 'selected' else 'v2') / 'build.json')
             and report['source_builder_image_sha256'] == BUILDER, 'native custody')
        need((target / 'native-pack/frame/stdout.bin').read_bytes() ==
             (ordinary / 'publication-pack.input.bin').read_bytes(), 'different pack frame')
    root = work / 'audit'
    root.mkdir(mode=0o700)
    observed, transfers = [], []
    actual_run = subprocess.run

    def hook(event, args):
        if event != 'subprocess.Popen':
            return
        path, argv, _, env = args
        need(path.startswith('/proc/self/fd/') and env == {'PATH': ''}
             and argv in ([path], [path, 'build']), 'unexpected hosted child')
        fd = int(path.rsplit('/', 1)[1])
        need(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15 == 15, 'unsealed code')
        observed.append((pin(Path(path)), 'standalone' if len(argv) == 1 else 'build'))

    def inspect(*args, **kwargs):
        before = len(observed)
        result = actual_run(*args, **kwargs)
        need(len(observed) == before + 1 and kwargs['timeout'] == 20 and not result.returncode
             and not result.stderr, 'unexpected command status')
        transfers.append((kwargs['input'], result.stdout))
        return result

    sys.addaudithook(hook)
    options = {'source_builder_manifest': record, 'source_builder_manifest_sha256': pin(record)}
    with ExitStack() as context:
        for module, names in ((builder, ('compile_stage', 'invoke')), (release, ('_batch',)),
                              (installer, ('_release_source_bundle',))):
            for method in names:
                context.enter_context(patch.object(module, method, side_effect=AssertionError('host fallback')))
        context.enter_context(patch.object(subprocess, 'run', side_effect=inspect))
        dest = root / 'replay'
        product = builder.build(dest, compiler, cold, **options)
        for name in [*files, 'build.json']:
            need((dest / name).read_bytes() == (work / 'selected' / name).read_bytes(), 'fresh product ' + name)
        folder = dest / 'native-pack'
        receipt = read(folder / 'receipt.json')
        need(read(dest / 'build.json')['native_packer_receipt'] == receipt
             and receipt['kind'] == 'publication' and receipt['host_pack_child_retained'] is False,
             'pack receipt')
        expected = []
        for row in receipt['commands']:
            label = row['label']
            if row['operation'] == 'build':
                env = receipt['source_envelopes'][label]
                need(env['profile'] == {'publication': 'I', 'helpers': 'H', 'cli': 'P'}[label]
                     and env['hosted_wire_fallback'] is False, 'source envelope selection')
                for call in env['commands']:
                    data, result = transfers[len(expected)]
                    need(call['input_sha256'] == digest(data) and call['output_sha256'] == digest(result)
                         and call['kernel_seals'] & 15 == 15 and call['returncode'] == 0, 'envelope I/O')
                    expected.append((ENVELOPE, 'standalone'))
                need(env['wire_sha256'] == row['input_sha256'], 'builder did not receive exact native envelope')
            data, result = transfers[len(expected)]
            need(data == (folder / (label + '.stdin.bin')).read_bytes() and digest(data) == row['input_sha256']
                 and result == (folder / label / 'stdout.bin').read_bytes() and digest(result) == row['output_sha256']
                 and (folder / label / 'stderr.bin').stat().st_size == 0, 'captured command evidence')
            expected.append((row['executable_sha256'], row['operation']))
        need(expected == observed and len(observed) == 17, 'native process sequence')
        for index, name in enumerate(('policy', 'packer', 'sha256')):
            need(transfers[index][0] == b'L' + (ordinary / (name + '.input.bin')).read_bytes(),
                 'different compiler source')
        need(transfers[6][0] == b'L' + Path(PROGRAM).read_bytes()
             and transfers[9][0] == b'P' + (ordinary / 'packer.input.bin').read_bytes()
             and transfers[9][1].split(b'\n', 1)[1] == (ordinary / 'packer.input.bin').read_bytes().split(b'\n', 1)[1]
             and transfers[13][0] == b'L' + (ordinary / 'policy.image.bin').read_bytes()
             and transfers[14][0] == b'L' + (ordinary / 'sha256.image.bin').read_bytes()
             and transfers[15][0] == b'F' + transfers[13][1] + transfers[14][1]
             and transfers[15][1] == transfers[16][0] == (ordinary / 'publication-pack.input.bin').read_bytes()
             and transfers[16][1] == product.read_bytes(), 'original packer handoff')
        failures = []

        def reject(label, count, *, report=cold, competitor=False, **changes):
            path = root / label
            start = len(observed)
            try:
                builder.build(path, compiler, report, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
            need(len(observed) == start + count and (count or not path.exists())
                 and not any((path / name).exists() for name in files)
                 and ((path / 'build.json').read_bytes() == b'competitor' if competitor
                      else not (path / 'build.json').exists()), 'unexpected fallback or publication ' + label)
            if count:
                need(read(path / 'failure.json')['status'] == 'FAILED', 'lost failure receipt')
            failures.append(label)

        reject('wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        wrong = root / 'bad-cold.json'
        wrong.write_text('{}')
        reject('invalid-cold', 0, report=wrong)
        old = work / 'v1/build.json'
        reject('incomplete-v1', 0, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
        with patch.dict(os.environ, {'HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST': str(ordinary / 'build.json')}):
            reject('recursive-bootstrap', 0)
        mirror = root / 'copy'
        mirror.mkdir()
        shutil.copyfile(record.parent / 'hia-source-build', mirror / 'hia-source-build')
        changed = mirror / 'build.json'
        for label, index, at in (
                ('source-length', 1, 0), ('source-mode', 4, 32), ('source-echo', 5, 48),
                ('role-image', 5, -1), ('helper-image', 9, -1), ('changed-profile', 10, 4),
                ('changed-packer-body', 10, -1), ('changed-command', 13, -1),
                ('policy-length', 14, 0), ('sha-length', 15, 0), ('frame-header', 16, 8),
                ('frame-payload', 16, -1), ('changed-product', 17, -1),
                ('stderr', 17, None), ('timeout', 16, None), ('pin-drift', 17, None)):
            changed.write_bytes(record.read_bytes())
            before = len(observed)

            def tamper(*args, **kwargs):
                result = inspect(*args, **kwargs)
                if len(observed) - before == index:
                    if label == 'pin-drift':
                        changed.write_text('{}')
                    elif label == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'timeout')
                    elif label == 'stderr':
                        result.stderr = b'unexpected'
                    else:
                        data = bytearray(result.stdout)
                        data[at] ^= 1
                        result.stdout = bytes(data)
                return result

            with patch.object(subprocess, 'run', side_effect=tamper):
                reject(label, index, source_builder_manifest=changed)
            if label == 'timeout':
                path = root / label / 'native-pack/frame'
                need((path / 'stdout.bin').read_bytes() == b'partial'
                     and (path / 'stderr.bin').read_bytes() == b'timeout', 'lost timeout')
            if label == 'stderr':
                need((root / label / 'native-pack/pack/stderr.bin').read_bytes() == b'unexpected', 'lost stderr')

        publish = artifact_publication.publish_verified
        for label in ('competing-replacement', 'changed-evidence', 'changed-mode', 'publication-pin'):
            changed.write_bytes(record.read_bytes())
            order = []

            def interfere(stage, destination, raw):
                result = publish(stage, destination, raw)
                order.append(destination.name)
                if destination.name == 'build.json':
                    if label == 'competing-replacement':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif label == 'changed-evidence':
                        (destination.parent / 'native-pack/frame/stdout.bin').write_bytes(b'x')
                    elif label == 'changed-mode':
                        (destination.parent / 'hia-artifact').chmod(0o600)
                    else:
                        changed.write_text('{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=interfere):
                reject(label, 17, competitor=label == 'competing-replacement', source_builder_manifest=changed)
            need(order == [*files, 'build.json'], 'selection record not last')
    print(json.dumps({'schema': 'hepta.hia.publisher-native-comparison.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'cold_checks': 11, 'cold_elapsed_ns': gate['wall_elapsed_ns'],
                      'source_builder_manifest_sha256': pin(record), 'source_builder_sha256': BUILDER,
                      'framer_sha256': FRAMER, 'packer_command_sha256': PACKER,
                      'component_sha256': IMAGES, 'operations': original['operations'],
                      'frame_sha256': original['frame_sha256'], 'frame_bytes': len(transfers[15][1]),
                      'product_sha256': PRODUCT, 'product_bytes': product.stat().st_size,
                      'selected_receipt_sha256': pin(dest / 'build.json'), 'verified_native_children': 17,
                      'hosted_compile_or_pack_fallback': False, 'hosted_admission_and_publication': True,
                      'automatic_activation': False, 'rejections': failures}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
