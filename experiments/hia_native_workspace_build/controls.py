"""Reject incomplete selections, altered images, compiler mix-ups and late publication changes."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, inputs, builder, block, FILES, need, pin, read
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    record = options['source_builder_manifest']
    root = work / 'negatives'
    root.mkdir(mode=0o700)
    copy = root / 'copy'
    copy.mkdir()
    changed = copy / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', copy / 'hia-source-build')
    stale = root / 'stale.json'
    shadow = read(cold)
    shadow['source_manifest']['examples/hia_bootstrap/workspace_build.hepta'] = '0' * 64
    stale.write_text(json.dumps(shadow))
    rejected = []
    observer = Observe()

    def reject(label, count, *, qualification=cold, compiler_image=compiler, competitor=False, **changes):
        before = len(observer.starts)
        dest = root / label
        with ExitStack() as stack:
            block(observer, stack)
            if fault:
                stack.enter_context(patch.object(subprocess, 'run', side_effect=fault))
            try:
                builder.build(dest, compiler_image, qualification, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
        need(len(observer.starts) == before + count and (count or not dest.exists())
             and not any((dest / name).exists() for name in FILES[:-1])
             and ((dest / FILES[-1]).read_bytes() == b'competitor' if competitor
                  else not (dest / FILES[-1]).exists()), 'fallback or residual publication ' + label)
        if count:
            need(read(dest / 'failure.json')['status'] == 'FAILED', 'missing diagnostics ' + label)
        observer.runs.clear()
        rejected.append(label)

    fault = None
    reject('m3-executable-as-flat-compiler', 0, compiler_image=work / 'compiler')
    reject('missing-pin', 0, source_builder_manifest_sha256=None)
    reject('missing-builder', 0, source_builder_manifest=None)
    reject('wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
    reject('stale-source', 0, qualification=stale)
    for version in ('v1', 'v2'):
        old = work / version / 'build.json'
        reject(version, 0, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
    misidentified = root / 'wrong-generation.json'
    shadow = read(cold)
    shadow['generation_sha256'] = [pin(work / 'compiler')] * 3
    misidentified.write_text(json.dumps(shadow))
    reject('false-m3-identity', 0, qualification=misidentified, compiler_image=work / 'compiler')
    for key in read(cold)['checks']:
        shadow = read(cold)
        shadow['checks'][key] = False
        invalid = root / (key + '.json')
        invalid.write_text(json.dumps(shadow))
        reject('gate-' + key, 0, qualification=invalid)
    changes = [('workspace-image', 5, -1), ('workspace-manifest', 9, 3), ('admission-image', 14, -1),
               ('admission-manifest', 18, 3), ('frontend-image', 23, -1), ('frontend-manifest', 27, 3),
               ('helper-image', 31, -1), ('transport-profile', 32, 0), ('transport-body', 32, -1),
               ('transport-elf', 35, -1), ('framer-image', 38, -1), ('packer-image', 41, -1),
               ('framer-length', 42, 0), ('framer-envelope', 43, 0), ('framer-command', 44, -1),
               ('packer-length', 45, 0), ('packer-envelope', 46, 8), ('packer-command', 47, -1),
               ('workspace-record', 48, -1), ('admission-record', 49, -1), ('frontend-record', 50, -1),
               ('compiler-record', 51, -1), ('frame-magic', 52, 0), ('frame-profile', 52, 40),
               ('frame-admission-extent', 52, 16), ('frame-image', 52, -1), ('product', 53, -1),
               ('bundle-stderr', 53, None), ('timeout', 52, None), ('drift', 53, None)]
    for label, index, offset in changes:
        changed.write_bytes(record.read_bytes())
        before = len(observer.starts)

        def fault(*args, **kwargs):
            result = observer.run(*args, **kwargs)
            if len(observer.starts) - before == index:
                if offset is not None:
                    data = bytearray(result.stdout)
                    data[offset] ^= 1
                    result.stdout = bytes(data)
                elif label == 'bundle-stderr':
                    result.stderr = b'unexpected'
                elif label == 'timeout':
                    raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                elif label == 'drift':
                    changed.write_text('{}')
                else:
                    raise AssertionError(label)
            return result

        reject(label, index, source_builder_manifest=changed)
    fault = None
    folder = root / 'timeout/native-pack/bundle-frame'
    need((folder / 'stdout.bin').read_bytes() == b'partial' and (folder / 'stderr.bin').read_bytes() == b'expired'
         and (root / 'bundle-stderr/native-pack/bundle-pack/stderr.bin').read_bytes() == b'unexpected',
         'lost child diagnostic bytes')
    publisher = artifact_publication.publish_verified
    for label in ('competing', 'late-pin', 'workspace', 'admission', 'frontend', 'frame-evidence',
                  'packer-evidence', 'product-mode'):
        changed.write_bytes(record.read_bytes())
        order = []
        base = root / label

        def replace(stage, destination, raw):
            result = publisher(stage, destination, raw)
            path = destination.relative_to(base).as_posix()
            if path in FILES:
                order.append(path)
            if path == FILES[-1]:
                if label == 'competing':
                    destination.unlink()
                    destination.write_bytes(b'competitor')
                elif label in ('workspace', 'admission', 'frontend'):
                    (base / label / 'native-source-builder/receipt.json').write_text('{}')
                elif label == 'frame-evidence':
                    (base / 'native-pack/bundle-frame/stdout.bin').write_bytes(b'x')
                elif label == 'packer-evidence':
                    (base / 'native-pack/bundle-pack.stdin.bin').write_bytes(b'x')
                elif label == 'product-mode':
                    (base / 'hia-workspace-compile').chmod(0o600)
                else:
                    changed.write_text('{}')
            return result

        with patch.object(artifact_publication, 'publish_verified', side_effect=replace):
            reject(label, 53, competitor=label == 'competing', source_builder_manifest=changed)
        need(order == FILES, 'wrong publication order')
    print(json.dumps({'schema': 'hepta.hia.native-workspace-controls.v1', 'status': 'PASS',
                      'refused': rejected, 'native_starts': len(observer.starts),
                      'own_links_withdrawn': True, 'competing_publication_preserved': True,
                      'child_diagnostics_preserved': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
