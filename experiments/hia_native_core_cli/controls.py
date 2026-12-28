"""Exercise compiler-family, receipt, frame, selection and publication refusal boundaries."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, builder, inputs, need, pin, read
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    record = options['source_builder_manifest']
    keyword = work / 'keyword.json'
    gate = read(keyword)
    need(gate['status'] == 'KEYWORD_MODULE_QUALIFICATION_PASS' and all(gate['checks'].values()),
         'missing initialized family')
    generation = read(Path(gate['nested_report_path']))['original_generations'][-1]
    initialized = Path(generation['bundle']['path'])
    semantic = Path(generation['components']['semantic']['path'])
    root = work / 'refusals'
    root.mkdir(mode=0o700)
    copy = root / 'copy'
    copy.mkdir()
    changed = copy / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', copy / 'hia-source-build')
    stale = root / 'stale.json'
    shadow = read(cold)
    shadow['source_manifest']['examples/hia_bootstrap/core_json_build.hepta'] = '0' * 64
    stale.write_text(json.dumps(shadow))
    names = ['frontend/core-json-frontend.image.bin', 'frontend/build.json', 'frontend/manifest.json',
             'native-packer.image.bin', 'hia-core-json', 'build.json', 'compiler-manifest.json']
    rejected = []
    observer = Observe()
    with ExitStack() as stack:
        observer.block(stack)

        def reject(label, count, *, profile='elf', owner=compiler, qualification=cold, competitor=False, **changes):
            before = len(observer.starts)
            dest = root / label
            try:
                builder.build(dest, owner, qualification, output_profile=profile, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
            need(len(observer.starts) == before + count and (count or not dest.exists())
                 and not any((dest / name).exists() for name in names[:-1])
                 and ((dest / names[-1]).read_bytes() == b'competitor' if competitor
                      else not (dest / names[-1]).exists()), 'fallback or residual publication ' + label)
            if count:
                need(read(dest / 'failure.json')['status'] == 'FAILED', 'missing diagnostics ' + label)
            rejected.append(label)

        reject('wrong-profile', 0, profile='other')
        reject('nontext-profile', 0, profile=True)
        reject('bare-semantic', 0, owner=semantic)
        reject('initialized-with-classic-pin', 0, owner=initialized)
        reject('mixed-initialized', 0, owner=initialized, keyword_qualification=keyword)
        reject('mixed-classic', 0, keyword_qualification=keyword)
        reject('keyword-flat', 0, profile='flat', owner=initialized, keyword_qualification=keyword)
        reject('keyword-exec', 0, profile='exec', owner=initialized, keyword_qualification=keyword)
        reject('wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        reject('missing-pin', 0, source_builder_manifest_sha256=None)
        reject('missing-builder', 0, source_builder_manifest=None)
        reject('stale', 0, qualification=stale)
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject('incomplete-' + version, 0, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
        for label, index, offset in (
                ('frontend-image', 5, -1), ('frontend-manifest', 9, 3), ('packer-source', 11, 32),
                ('packer-image', 12, -1), ('helper-image', 16, -1), ('packer-header', 17, 2),
                ('packer-body', 17, -1), ('packer-command', 20, -1), ('frontend-record', 21, 0),
                ('compiler-record', 22, 0), ('frame-profile', 23, 24), ('frame-compiler', 23, -1),
                ('product', 24, -1), ('cold-digest', 25, 0), ('elf-digest', 27, 0),
                ('source-digest', 33, -1), ('selection-key', 34, 8), ('selection-version', 34, None),
                ('selection-whitespace', 34, None), ('selection-length', 34, None), ('selection-profile', 34, None),
                ('selection-stderr', 34, None), ('timeout', 23, None), ('drift', 34, None)):
            changed.write_bytes(record.read_bytes())
            before = len(observer.starts)

            def alter(*args, **kwargs):
                result = observer.run(*args, **kwargs)
                if len(observer.starts) - before == index:
                    if offset is not None:
                        data = bytearray(result.stdout)
                        data[offset] ^= 1
                        result.stdout = bytes(data)
                    elif label == 'selection-version':
                        result.stdout = result.stdout.replace(b'compiler.v1', b'compiler.v2')
                    elif label == 'selection-profile':
                        result.stdout = result.stdout.replace(b'"elf"', b'"exec"')
                    elif label == 'selection-whitespace':
                        result.stdout += b'\n'
                    elif label == 'selection-length':
                        result.stdout = result.stdout.replace(b'854113,', b'854113.0,')
                    elif label == 'selection-stderr':
                        result.stderr = b'unexpected'
                    elif label == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                    elif label == 'drift':
                        changed.write_text('{}')
                    else:
                        raise AssertionError(label)
                return result

            with patch.object(subprocess, 'run', side_effect=alter):
                reject(label, index, source_builder_manifest=changed)
        folder = root / 'timeout/native-pack/frame'
        need((folder / 'stdout.bin').read_bytes() == b'partial' and (folder / 'stderr.bin').read_bytes() == b'expired'
             and (root / 'selection-stderr/native-pack/selection/stderr.bin').read_bytes() == b'unexpected',
             'lost child diagnostic bytes')
        publisher = artifact_publication.publish_verified
        for label in ('competing', 'frontend-evidence', 'packer-evidence', 'digest-evidence', 'mode', 'late-pin'):
            changed.write_bytes(record.read_bytes())
            order = []
            base = root / label

            def replace(stage, destination, raw):
                result = publisher(stage, destination, raw)
                path = destination.relative_to(base).as_posix()
                if path in names:
                    order.append(path)
                if path == 'compiler-manifest.json':
                    if label == 'competing':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif label == 'frontend-evidence':
                        (base / 'frontend/native-source-builder/receipt.json').write_text('{}')
                    elif label == 'packer-evidence':
                        (base / 'native-pack/frame/stdout.bin').write_bytes(b'x')
                    elif label == 'digest-evidence':
                        (base / 'native-runtime-manifest/executable/stdout.bin').write_bytes(b'x')
                    elif label == 'mode':
                        (base / 'hia-core-json').chmod(0o600)
                    else:
                        changed.write_text('{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=replace):
                reject(label, 34, competitor=label == 'competing', source_builder_manifest=changed)
            need(order == names, 'wrong publication order')
    print(json.dumps({'schema': 'hepta.hia.native-core-cli-controls.v1', 'status': 'PASS',
                      'refused': rejected, 'native_starts': len(observer.starts),
                      'own_links_withdrawn': True, 'competing_selection_preserved': True,
                      'child_diagnostics_preserved': True, 'mixed_keyword_and_classic_accepted': False},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
