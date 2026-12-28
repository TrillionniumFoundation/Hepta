"""Fault-inject the selected command boundary without changing the executable or live source."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from matrix import Observe, builder, inputs, need, pin, read
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    root = work / 'refusals'
    root.mkdir(mode=0o700)
    original = options['source_builder_manifest']
    mirror = root / 'copy'
    mirror.mkdir()
    shutil.copyfile(original.parent / 'hia-source-build', mirror / 'hia-source-build')
    changed = mirror / 'build.json'
    stale = root / 'expired.json'
    shadow = read(cold)
    shadow['source_manifest']['examples/hia_bootstrap/candidate_build.hepta'] = '0' * 64
    stale.write_text(json.dumps(shadow))
    failed = []
    observer = Observe()
    with ExitStack() as stack:
        observer.block(stack)

        def reject(label, count, *, role='preflight', report=cold, competitor=False, **changes):
            directory = root / label
            before = len(observer.starts)
            try:
                builder.build(directory, compiler, report, candidate=role, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
            need(len(observer.starts) == before + count and (count or not directory.exists())
                 and not list(directory.glob('*.image.bin')) and not (directory / 'build.json').exists()
                 and ((directory / 'manifest.json').read_bytes() == b'competitor' if competitor
                      else not (directory / 'manifest.json').exists()), 'unexpected fallback or publication ' + label)
            if count:
                path = directory / 'native-source-builder/receipt.json'
                if (directory / 'failure.json').exists():
                    path = directory / 'failure.json'
                need(read(path)['status'] == 'FAILED', 'failure evidence ' + label)
            failed.append(label)

        reject('unreviewed', 0, role='nonexistent')
        reject('wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        reject('missing-pin', 0, source_builder_manifest_sha256=None)
        reject('missing-builder', 0, source_builder_manifest=None)
        reject('stale-cold', 0, report=stale)
        reject('mixed-compiler', 0, role='core-frontend', keyword_qualification=cold)
        reject('foreign-keyword', 0, keyword_qualification=cold)
        for version in ('v1', 'v2'):
            record = work / version / 'build.json'
            reject('incomplete-' + version, 0, source_builder_manifest=record, source_builder_manifest_sha256=pin(record))

        for label, index, offset in (
            ('length', 1, 0), ('command-envelope-mode', 2, 32), ('command-identity', 3, -1),
            ('source-name', 4, 48), ('source-count', 4, 8), ('source-mode', 4, 32),
            ('source-echo', 5, 62), ('image', 5, -1), ('trailing-image', 5, None),
            ('compiler-digest', 6, -1), ('image-digest', 7, 0), ('source-digest', 8, 5),
            ('manifest-key', 9, 6), ('manifest-schema', 9, None), ('manifest-path', 9, None),
            ('manifest-extra-whitespace', 9, None), ('nonzero-command', 5, None),
            ('child-stderr', 9, None), ('partial-timeout', 4, None), ('pin-drift', 9, None)):
            changed.write_bytes(original.read_bytes())
            before = len(observer.starts)

            def mutate(*args, **kwargs):
                result = observer.run(*args, **kwargs)
                if len(observer.starts) - before == index:
                    if offset is not None:
                        out = bytearray(result.stdout)
                        out[offset] ^= 1
                        result.stdout = bytes(out)
                    elif label == 'trailing-image':
                        result.stdout += b'x'
                    elif label == 'manifest-schema':
                        result.stdout = result.stdout.replace(b'-native.v1', b'-native.v2')
                    elif label == 'manifest-path':
                        result.stdout = result.stdout.replace(b'json-preflight.image', b'json-canonical.image')
                    elif label == 'manifest-extra-whitespace':
                        result.stdout += b'\n'
                    elif label == 'nonzero-command':
                        result.returncode = 2
                    elif label == 'child-stderr':
                        result.stderr = b'unexpected'
                    elif label == 'partial-timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'timeout')
                    elif label == 'pin-drift':
                        changed.write_text('{}')
                    else:
                        raise AssertionError(label)
                return result

            with patch.object(subprocess, 'run', side_effect=mutate):
                reject(label, index, source_builder_manifest=changed)
        files = root / 'partial-timeout/native-source-builder/source'
        need((files / 'stdout.bin').read_bytes() == b'partial' and (files / 'stderr.bin').read_bytes() == b'timeout'
             and (root / 'child-stderr/native-source-builder/manifest/stderr.bin').read_bytes() == b'unexpected',
             'lost child diagnostics')

        publish = artifact_publication.publish_verified
        for label in ('competing-replacement', 'command-drift', 'digest-drift', 'receipt-drift', 'publication-pin'):
            changed.write_bytes(original.read_bytes())
            order = []

            def interfere(stage, destination, data):
                result = publish(stage, destination, data)
                order.append(destination.name)
                if destination.name == 'manifest.json':
                    if label == 'competing-replacement':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif label == 'command-drift':
                        (destination.parent / 'native-source-builder/source/stdin.bin').write_bytes(b'x')
                    elif label == 'digest-drift':
                        (destination.parent / 'native-runtime-manifest/source/stdout.bin').write_bytes(b'x')
                    elif label == 'receipt-drift':
                        (destination.parent / 'native-source-builder/receipt.json').write_bytes(b'{}')
                    else:
                        changed.write_text('{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=interfere):
                reject(label, 9, competitor=label == 'competing-replacement', source_builder_manifest=changed)
            need(order == ['json-preflight.image.bin', 'build.json', 'manifest.json'], 'manifest order')
    print(json.dumps({'status': 'PASS', 'schema': 'hepta.hia.native-candidate-controls.v1',
                      'rejected': failed, 'native_starts': len(observer.starts), 'own_links_withdrawn': True,
                      'competing_replacement_preserved': True, 'diagnostic_output_preserved': True,
                      'host_fallback': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
