"""Refuse altered dependencies, candidate evidence, owner identity, and late publication races."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, inputs, names, need, pin, read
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
    rejected = []
    observer = Observe()

    def reject(label, count, *, qualification=cold, competitor=False, **changes):
        before = len(observer.starts)
        dest = root / label
        with ExitStack() as stack:
            observer.block(stack, builder)
            if fault:
                stack.enter_context(patch.object(subprocess, 'run', side_effect=fault))
            try:
                builder.build(dest, compiler, qualification, **{**options, **changes})
            except (ValueError, subprocess.TimeoutExpired):
                pass
            else:
                raise ValueError('accepted ' + label)
        need(len(observer.starts) == before + count and (count or not dest.exists())
             and not any((dest / name).exists() for name in files[:-1])
             and ((dest / files[-1]).read_bytes() == b'competitor' if competitor
                  else not (dest / files[-1]).exists()), 'fallback or residual publication ' + label)
        if count:
            need(read(dest / 'failure.json')['status'] == 'FAILED', 'missing diagnostics ' + label)
        observer.runs.clear()
        rejected.append(label)

    publisher = artifact_publication.publish_verified
    for group, total, first, deps, foreign in (
            ('functions', 51, 'admit', ['helpers', 'types'], 'constructor'),
            ('constructor', 23, 'owner', ['types'], 'outer'),
            ('outer', 29, 'owner', ['function_admit', 'function_advanced', 'function_records', 'function_render',
                                    'function_terms', 'helpers', 'types'], 'functions')):
        fault = None
        builder = import_module('tools.build_hia_composite_' + group)
        files = names(group)
        reject(group + '-missing-pin', 0, source_builder_manifest_sha256=None)
        reject(group + '-missing-builder', 0, source_builder_manifest=None)
        reject(group + '-wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject(group + '-' + version, 0, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
        for name in deps + ['command']:
            path = {'command': 'composite_build', 'helpers': 'task_helpers',
                    'types': 'composite_types'}.get(name, 'composite_' + name)
            stale = root / ('stale-' + group + '-' + name + '.json')
            copy_report = read(cold)
            copy_report['source_manifest']['examples/hia_bootstrap/' + path + '.hepta'] = '0'*64
            stale.write_text(json.dumps(copy_report))
            reject(group + '-stale-' + name, 0, qualification=stale)
        changes = [('kernel-image', 5, -1), ('kernel-manifest', 9, 3),
                   ('command-image', total-len(deps)-1, -1), ('foreign-group', total, None),
                   ('changed-identity', total, 8), ('extra-space', total, None),
                   ('stderr', total, None), ('timeout', total, None), ('pin-drift', total, None)]
        changes.extend(('digest-' + key, total-len(deps)+i, 0) for i, key in enumerate(deps))
        for variant, index, offset in changes:
            changed.write_bytes(record.read_bytes())
            before = len(observer.starts)

            def fault(*args, **kwargs):
                result = observer.run(*args, **kwargs)
                if len(observer.starts) - before == index:
                    if offset is not None:
                        data = bytearray(result.stdout)
                        data[offset] ^= 1
                        result.stdout = bytes(data)
                    elif variant == 'foreign-group':
                        result.stdout = (work / ('selected-' + foreign) / 'manifest.json').read_bytes()
                    elif variant == 'extra-space':
                        result.stdout = result.stdout.replace(b'  "schema"', b'   "schema"')
                    elif variant == 'stderr':
                        result.stderr = b'unexpected'
                    elif variant == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                    elif variant == 'pin-drift':
                        changed.write_text('{}')
                    else:
                        raise AssertionError(variant)
                return result

            reject(group + '-' + variant, index, source_builder_manifest=changed)
        fault = None
        folder = root / (group + '-timeout') / 'native-pack/manifest'
        need((folder / 'stdout.bin').read_bytes() == b'partial'
             and (folder / 'stderr.bin').read_bytes() == b'expired'
             and (root / (group + '-stderr') / 'native-pack/manifest/stderr.bin').read_bytes() == b'unexpected',
             'lost child diagnostic bytes')
        for variant in ('competing', 'late-pin', 'candidate-evidence', 'digest-evidence', 'manifest-evidence'):
            changed.write_bytes(record.read_bytes())
            label = group + '-' + variant
            order = []
            base = root / label

            def replace(stage, destination, raw):
                result = publisher(stage, destination, raw)
                path = destination.relative_to(base).as_posix()
                if path in files:
                    order.append(path)
                if path == files[-1]:
                    if variant == 'competing':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif variant == 'candidate-evidence':
                        (base / first / 'native-source-builder/receipt.json').write_text('{}')
                    elif variant == 'digest-evidence':
                        (base / 'native-runtime-manifest/types/stdout.bin').write_bytes(b'x')
                    elif variant == 'manifest-evidence':
                        (base / 'native-pack/manifest/stdout.bin').write_bytes(b'x')
                    else:
                        changed.write_text('{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=replace):
                reject(label, total, competitor=variant == 'competing', source_builder_manifest=changed)
            need(order == files, 'wrong publication order')
    print(json.dumps({'schema': 'hepta.hia.native-composite-controls.v1', 'status': 'PASS',
                      'refused': rejected, 'native_starts': len(observer.starts),
                      'own_links_withdrawn': True, 'competing_publication_preserved': True,
                      'child_diagnostics_preserved': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
