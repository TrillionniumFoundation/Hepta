"""Exercise builder selection, role confusion, framing, diagnostics and publication."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, builder, need, read, inputs, pin, PROGRAM, PACKER, SOURCE_PATHS, ORIGINAL
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    root = work / 'negatives'
    root.mkdir(mode=0o700)
    observer = Observe()
    rows = {}
    record = options['source_builder_manifest']
    changed = root / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', root / 'hia-source-build')
    publish = artifact_publication.publish_verified

    def reject(label, *, qualification=cold, phase=None, event=None, **kwargs):
        with tempfile.TemporaryDirectory(dir=root) as temp:
            dest = Path(temp) / 'output'
            changed.write_bytes(record.read_bytes())
            config = {**options, **kwargs}
            if event:
                config['source_builder_manifest'] = changed
            observer.runs.clear()
            observer.starts.clear()
            seen = []

            def run(*args, **kw):
                result = observer.run(*args, **kw)
                if kw.get('cwd') == dest / 'native-pack' / phase:
                    seen.append(phase)
                    if event == 'changed':
                        result.stdout = result.stdout[:-1] + bytes([result.stdout[-1]^1])
                    elif event == 'swapped':
                        result.stdout = (work / ('selected-' + profile) / 'native-pack/initializer/stdout.bin').read_bytes()
                    elif event == 'wrong-profile':
                        result.stdout = (work / ('selected-' + profile) / 'native-pack/pack-flat/stdout.bin').read_bytes()
                    elif event == 'wrong-control':
                        result.stdout = result.stdout[:28] + b'\x00'*4 + result.stdout[32:]
                    elif event == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                    elif event == 'stderr':
                        result.stderr = b'unexpected'
                    elif event == 'pin-drift':
                        changed.write_text('{}')
                    else:
                        raise AssertionError(event)
                return result

            def publication(stage, destination, raw):
                result = publish(stage, destination, raw)
                if destination == dest / 'build.json':
                    seen.append('published')
                    if event == 'competing':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif event == 'late-stdout':
                        (dest / 'native-pack/standalone/stdout.bin').write_bytes(b'x')
                    elif event == 'late-stdin':
                        (dest / 'native-pack/frame-flat.stdin.bin').write_bytes(b'x')
                    elif event == 'late-pin':
                        changed.write_text('{}')
                    elif event == 'late-mode':
                        (dest / 'hia-keyword-compile.elf').chmod(0o600)
                    else:
                        raise AssertionError(event)
                return result

            with ExitStack() as stack:
                observer.block(stack, builder)
                if phase == 'publication':
                    stack.enter_context(patch.object(artifact_publication, 'publish_verified', side_effect=publication))
                elif event:
                    stack.enter_context(patch.object(subprocess, 'run', side_effect=run))
                try:
                    builder.build(dest, compiler, qualification, output_format=profile, **config)
                except (ValueError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise AssertionError('accepted ' + label)
            need(label not in rows, 'duplicate name')
            rows[label] = {'phase': phase or 'admission', 'starts': len(observer.starts)}
            if not event:
                need(not dest.exists() and not observer.starts, 'admission touched output')
                return
            need(len(seen) == 1, 'missed selected event ' + label)
            for name in [*ORIGINAL[profile], 'build.json']:
                if event == 'competing' and name == 'build.json':
                    need((dest / name).read_bytes() == b'competitor', 'competing writer')
                else:
                    need(not (dest / name).exists(), 'residual release ' + name)
            file = dest / 'failure.json'
            result = read(file)
            need(result['phase'] == phase and result['status'] == 'FAILED', 'wrong diagnostic')
            rows[label]['failure_sha256'] = pin(file)
            shutil.copyfile(file, root / (label + '.json'))
            if event in ('stderr', 'timeout'):
                child = dest / 'native-pack' / phase
                need((child / 'stderr.bin').read_bytes() == (b'expired' if event == 'timeout' else b'unexpected'),
                     'stderr lost')
                if event == 'timeout':
                    need((child / 'stdout.bin').read_bytes() == b'partial', 'partial output lost')
                shutil.copytree(child, root / label)

    profile = 'unknown'
    reject('unknown-profile')
    for profile in ORIGINAL:
        reject(profile + '-missing-builder', source_builder_manifest=None)
        reject(profile + '-missing-pin', source_builder_manifest_sha256=None)
        reject(profile + '-wrong-pin', source_builder_manifest_sha256='0'*64)
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject(profile + '-' + version, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
        for path in [PROGRAM, PACKER, *SOURCE_PATHS.values()]:
            stale = root / 'stale.json'
            data = read(cold)
            need(path in data['source_manifest'], 'stale pin is not covered')
            data['source_manifest'][path] = '0'*64
            stale.write_text(json.dumps(data))
            reject(profile + '-stale-' + Path(path).stem, qualification=stale)
        for phase in ('framer', 'standalone', 'initializer', 'semantic', 'packer', 'frame-flat', 'pack-flat'):
            reject(profile + '-changed-' + phase, phase=phase, event='changed')
        reject(profile + '-swapped', phase='semantic', event='swapped')
        if profile != 'flat':
            reject(profile + '-control', phase='frame-' + profile, event='wrong-control')
            reject(profile + '-cross-delivery', phase='pack-' + profile, event='wrong-profile')
        for event in ('timeout', 'stderr', 'pin-drift'):
            reject(profile + '-' + event, phase='pack-' + profile, event=event)
        for event in ('competing', 'late-stdout', 'late-stdin', 'late-pin'):
            reject(profile + '-' + event, phase='publication', event=event)
        if profile == 'elf-executable':
            reject(profile + '-late-mode', phase='publication', event='late-mode')
    print(json.dumps({'schema': 'hepta.hia.native-keyword-controls.v1', 'status': 'PASS',
                      'refused': rows, 'total_starts': sum(row['starts'] for row in rows.values()),
                      'own_publications_withdrawn': True, 'competitors_preserved': True,
                      'native_child_diagnostics_retained': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
