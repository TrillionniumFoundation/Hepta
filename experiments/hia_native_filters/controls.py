"""Refuse incomplete selections, swaps, damaged receipts and late publication changes."""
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
    rows = read(Path(__file__).with_name('original.json'))
    root = work / 'refusals'
    root.mkdir(mode=0o700)
    copy = root / 'copy'
    copy.mkdir()
    changed = copy / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', copy / 'hia-source-build')
    stale = root / 'stale.json'
    shadow = read(cold)
    shadow['source_manifest']['examples/hia_bootstrap/filter_build.hepta'] = '0' * 64
    stale.write_text(json.dumps(shadow))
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

    fault = None
    for row in rows:
        files = names(row)
        key = row['key']
        builder = import_module('tools.build_hia_' + row['module'])
        reject(key + '-wrong-pin', 0, source_builder_manifest_sha256='0' * 64)
        reject(key + '-missing-pin', 0, source_builder_manifest_sha256=None)
        reject(key + '-missing-builder', 0, source_builder_manifest=None)
        reject(key + '-stale', 0, qualification=stale)
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject(key + '-' + version, 0, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))

    # The final row is the workspace linker. Swap it against the facts-only command
    # with an identical ELF filename and wire magic, retaining the original pin.
    need(key == 'core-workspace-json', 'wrong swap direction')
    other = work / 'selected-core_workspace_facts'
    swaps = {
        'foreign-kernel-batch': (5, 'kernel/native-source-builder/candidate/stdout.bin'),
        'foreign-manifest': (9, 'kernel/manifest.json'),
        'foreign-packer-batch': (12, 'native-pack/packer/stdout.bin'),
        'foreign-cli-batch': (20, 'native-pack/cli/stdout.bin'),
        'foreign-frame': (22, 'native-pack/frame/stdout.bin'),
        'foreign-product': (23, 'hia-workspace-json'),
    }
    changes = [('kernel-image', 5, -1), ('kernel-manifest', 9, 3), ('packer-source', 11, 32),
               ('packer-image', 12, -1), ('helper-image', 16, -1), ('packer-header', 17, 2),
               ('packer-body', 17, -1), ('packer-command', 20, -1), ('kernel-record', 21, 0),
               ('frame-magic', 22, 0), ('frame-extent', 22, 8), ('frame-image', 22, -1),
               ('product', 23, -1), ('pack-stderr', 23, None), ('timeout', 22, None), ('drift', 23, None)]
    changes += [(k, v[0], None) for k, v in swaps.items()]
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
                elif label in swaps:
                    result.stdout = (other / swaps[label][1]).read_bytes()
                elif label == 'pack-stderr':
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
    folder = root / 'timeout/native-pack/frame'
    need((folder / 'stdout.bin').read_bytes() == b'partial' and (folder / 'stderr.bin').read_bytes() == b'expired'
         and (root / 'pack-stderr/native-pack/pack/stderr.bin').read_bytes() == b'unexpected',
         'lost child diagnostic bytes')
    publisher = artifact_publication.publish_verified
    for row in rows:
        files = names(row)
        key = row['key']
        builder = import_module('tools.build_hia_' + row['module'])
        count = 23 if row['compiled_file'] else 29
        variants = ['competing', 'late-pin']
        if key in ('core-workspace-facts', 'agent-slice'):
            variants += ['candidate-evidence', 'packer-evidence', 'mode']
        if not row['compiled_file']:
            variants += ['secondary-evidence']
        for variant in variants:
            changed.write_bytes(record.read_bytes())
            label = key + '-' + variant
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
                        prefix = '' if key == 'agent-slice' else 'kernel'
                        (base / prefix / 'native-source-builder/receipt.json').write_text('{}')
                    elif variant == 'secondary-evidence':
                        prefix = 'filter' if key == 'agent-slice' else 'native-filter'
                        (base / prefix / 'native-source-builder/receipt.json').write_text('{}')
                    elif variant == 'packer-evidence':
                        (base / 'native-pack/frame/stdout.bin').write_bytes(b'x')
                    elif variant == 'mode':
                        (base / row['name']).chmod(0o600)
                    else:
                        changed.write_text('{}')
                return result

            with patch.object(artifact_publication, 'publish_verified', side_effect=replace):
                reject(label, count, competitor=variant == 'competing', source_builder_manifest=changed)
            need(order == files, 'wrong publication order')
    print(json.dumps({'schema': 'hepta.hia.native-filter-controls.v1', 'status': 'PASS',
                      'refused': rejected, 'native_starts': len(observer.starts),
                      'own_links_withdrawn': True, 'competing_publication_preserved': True,
                      'child_diagnostics_preserved': True, 'workspace_swaps_refused': sorted(swaps)},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
