"""Reject every changed child output, invalid selection and late publication drift."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, BUILDERS, PROFILES, need, read, inputs, pin, PROGRAM, MANIFEST, ORIGINAL
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    root = work / 'negatives'
    root.mkdir(mode=0o700)
    observer = Observe()
    rows = {}
    changed = root / 'build.json'
    record = options['source_builder_manifest']
    shutil.copyfile(record.parent / 'hia-source-build', root / 'hia-source-build')
    publish = artifact_publication.publish_verified

    def reject(label, count=0, *, qualification=cold, image=compiler, event='changed', **kwargs):
        with tempfile.TemporaryDirectory(dir=root) as temp:
            dest = Path(temp) / 'output'
            changed.write_bytes(record.read_bytes())
            config = {**options, **kwargs}
            if count:
                config['source_builder_manifest'] = changed
            observer.runs.clear()
            observer.starts.clear()
            seen = []

            def run(*args, **kw):
                result = observer.run(*args, **kw)
                if len(observer.starts) == count:
                    seen.append(count)
                    if event == 'changed':
                        result.stdout = result.stdout[:-1] + bytes([result.stdout[-1]^1])
                    elif event == 'swapped':
                        result.stdout = (work / ('selected-' + PROFILES[3-version].module) / MANIFEST).read_bytes()
                    elif event == 'whitespace':
                        result.stdout = result.stdout.replace(b': ', b':  ', 1)
                    elif event == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                    elif event == 'stderr':
                        result.stderr = b'unexpected'
                    elif event == 'pin-drift':
                        changed.write_text('{}')
                    else:
                        raise AssertionError(event)
                return result

            def mutate():
                seen.append(count)
                target = dest / MANIFEST
                if event in ('competing', 'post-competing'):
                    target.unlink()
                    target.write_bytes(b'competitor')
                elif event == 'late-stdout':
                    (dest / 'native-pack/executable/stdout.bin').write_bytes(b'x')
                elif event == 'late-stdin':
                    (dest / 'native-pack/manifest.stdin.bin').write_bytes(b'x')
                elif event in ('late-pin', 'post-pin'):
                    changed.write_text('{}')
                elif event == 'late-digest':
                    (dest / 'native-runtime-manifest/receipt.json').write_text('{}')
                elif event == 'late-mode':
                    (dest / (profile.prefix + 'exec.elf')).chmod(0o700)
                elif event == 'late-link':
                    (dest / 'other-link').hardlink_to(target)
                elif event == 'post-bytes':
                    target.write_bytes(b'x')
                else:
                    raise AssertionError(event)

            def publication(stage, destination, raw):
                result = publish(stage, destination, raw)
                if destination == dest / MANIFEST:
                    mutate()
                return result

            def selection(path, key):
                if path == dest / MANIFEST:
                    mutate()
                return owner(path, key)

            final = event.startswith(('late-', 'post-')) or event == 'competing'
            owner = profile.owner._Selection
            with ExitStack() as stack:
                observer.block(stack, builder)
                if event.startswith('post-'):
                    stack.enter_context(patch.object(profile.owner, '_Selection', side_effect=selection))
                elif final:
                    stack.enter_context(patch.object(artifact_publication, 'publish_verified', side_effect=publication))
                elif count:
                    stack.enter_context(patch.object(subprocess, 'run', side_effect=run))
                try:
                    builder.build(dest, image, qualification, **config)
                except (ValueError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise AssertionError('accepted ' + label)
            key = 'v' + str(version) + '-' + label
            need(key not in rows and len(observer.starts) == count, 'unexpected starts ' + key)
            if not count:
                need(not dest.exists(), 'admission touched output')
                rows[key] = {'phase': 'admission', 'starts': 0}
                return
            need(seen == [count], 'missed event ' + key)
            checks = [*ORIGINAL[profile.module]['identities'], 'build.json', MANIFEST]
            for name in checks:
                if event in ('competing', 'post-competing') and name == MANIFEST:
                    need((dest / name).read_bytes() == b'competitor', 'competing writer')
                else:
                    need(not (dest / name).exists(), 'residual publication ' + name)
            file = dest / 'failure.json'
            result = read(file)
            need(result['phase'] and result['status'] == 'FAILED'
                 and (not final or result['phase'] == 'publication'), 'wrong diagnostic')
            rows[key] = {'phase': result['phase'], 'starts': count, 'failure_sha256': pin(file)}
            shutil.copyfile(file, root / (key + '.json'))
            if event in ('stderr', 'timeout'):
                child = dest / 'native-pack/manifest'
                need((child / 'stderr.bin').read_bytes() == (b'expired' if event == 'timeout' else b'unexpected'),
                     'stderr lost')
                if event == 'timeout':
                    need((child / 'stdout.bin').read_bytes() == b'partial', 'partial output lost')
                shutil.copytree(child, root / key)

    for version, builder in BUILDERS.items():
        profile = PROFILES[version]
        count = 26 if version == 1 else 28
        reject('missing-builder', source_builder_manifest=None)
        reject('missing-pin', source_builder_manifest_sha256=None)
        reject('wrong-pin', source_builder_manifest_sha256='0'*64)
        reject('executable-as-compiler', image=work / 'compiler')
        for number in ('v1', 'v2'):
            old = work / number / 'build.json'
            reject(number, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
        stale = root / 'stale.json'
        for key in read(cold)['checks']:
            data = read(cold)
            data['checks'][key] = False
            stale.write_text(json.dumps(data))
            reject('gate-' + key, qualification=stale)
        data = read(cold)
        data['returncode'] = False
        stale.write_text(json.dumps(data))
        reject('boolean-status', qualification=stale)
        for path in (PROGRAM, *profile.owner.SOURCE_FILES):
            data = read(cold)
            need(path in data['source_manifest'], 'source not covered')
            data['source_manifest'][path] = '0'*64
            stale.write_text(json.dumps(data))
            reject('stale-' + Path(path).name, qualification=stale)
        for index in range(1, count+1):
            reject('changed-' + str(index), index)
        for event in ('swapped', 'whitespace', 'timeout', 'stderr', 'pin-drift', 'competing', 'late-stdout',
                      'late-stdin', 'late-pin', 'late-mode', 'late-link', 'late-digest',
                      'post-bytes', 'post-competing', 'post-pin'):
            reject(event, count, event=event)
        print('completed', version, len(rows), file=sys.stderr, flush=True)
    print(json.dumps({'schema': 'hepta.hia.native-leaf-controls.v1', 'status': 'PASS',
                      'refused': rows, 'total_starts': sum(r['starts'] for r in rows.values()),
                      'own_publications_withdrawn': True, 'competitors_preserved': True,
                      'native_child_diagnostics_retained': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
