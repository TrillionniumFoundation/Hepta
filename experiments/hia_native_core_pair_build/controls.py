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
from audit import Observe, BUILDERS, PROFILES, need, read, inputs, pin, FRAMER, BRIDGE, TRANSPORT, ORIGINAL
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
                        result.stdout = (work / ('selected-' + other) / 'native-pack/bundle-pack/stdout.bin').read_bytes()
                    elif event == 'wrong-magic':
                        result.stdout = PROFILES[other].magic.to_bytes(8, 'little') + result.stdout[8:]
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
                    seen.append(count)
                    if event == 'competing':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif event == 'late-stdout':
                        (dest / 'native-pack/packer/stdout.bin').write_bytes(b'x')
                    elif event == 'late-stdin':
                        (dest / 'native-pack/bundle-pack.stdin.bin').write_bytes(b'x')
                    elif event == 'late-pin':
                        changed.write_text('{}')
                    elif event == 'late-manifest':
                        path = ('materializer/native-source-builder/manifest/stdout.bin' if kind == 'workspace'
                                else 'native-pack/patch-manifest/stdout.bin')
                        (dest / path).write_bytes(b'x')
                    elif event == 'late-digest':
                        prefix = 'materializer/' if kind == 'workspace' else ''
                        (dest / (prefix + 'native-runtime-manifest/receipt.json')).write_text('{}')
                    elif event == 'late-mode':
                        (dest / PROFILES[kind].name).chmod(0o600)
                    else:
                        raise AssertionError(event)
                return result

            final = event.startswith('late-') or event == 'competing'
            with ExitStack() as stack:
                observer.block(stack, builder)
                if final:
                    stack.enter_context(patch.object(artifact_publication, 'publish_verified', side_effect=publication))
                elif count:
                    stack.enter_context(patch.object(subprocess, 'run', side_effect=run))
                try:
                    builder.build(dest, image, qualification, **config)
                except (ValueError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise AssertionError('accepted ' + label)
            key = kind + '-' + label
            need(key not in rows and len(observer.starts) == count, 'unexpected starts ' + key)
            if not count:
                need(not dest.exists(), 'admission touched output')
                rows[key] = {'phase': 'admission', 'starts': 0}
                return
            need(seen == [count], 'missed event ' + key)
            checks = [*ORIGINAL[kind], 'build.json']
            if kind == 'workspace':
                checks.append('materializer/build.json')
            for name in checks:
                if event == 'competing' and name == 'build.json':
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
                child = dest / 'native-pack/bundle-pack'
                need((child / 'stderr.bin').read_bytes() == (b'expired' if event == 'timeout' else b'unexpected'),
                     'stderr lost')
                if event == 'timeout':
                    need((child / 'stdout.bin').read_bytes() == b'partial', 'partial output lost')
                shutil.copytree(child, root / key)

    for kind, builder in BUILDERS.items():
        count = 33 if kind == 'workspace' else 37
        other = 'patch_result' if kind == 'patch' else 'patch'
        reject('missing-builder', source_builder_manifest=None)
        reject('missing-pin', source_builder_manifest_sha256=None)
        reject('wrong-pin', source_builder_manifest_sha256='0'*64)
        reject('executable-as-compiler', image=work / 'compiler')
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject(version, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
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
        names = [Path(FRAMER), Path(BRIDGE), Path(TRANSPORT), builder.SOURCE, builder.PACKER]
        if kind != 'workspace':
            names.append(builder.ADMISSION)
        for path in names:
            data = read(cold)
            path = path.resolve().relative_to(Path.cwd())
            need(str(path) in data['source_manifest'], 'source not covered')
            data['source_manifest'][str(path)] = '0'*64
            stale.write_text(json.dumps(data))
            reject('stale-' + path.stem, qualification=stale)
        for index in range(1, count+1):
            reject('changed-' + str(index), index)
        reject('wrong-magic', count-1, event='wrong-magic')
        for event in ('swapped', 'timeout', 'stderr', 'pin-drift', 'competing', 'late-stdout',
                      'late-stdin', 'late-pin', 'late-mode', 'late-manifest', 'late-digest'):
            reject(event, count, event=event)
        print('completed', kind, len(rows), file=sys.stderr, flush=True)
    print(json.dumps({'schema': 'hepta.hia.native-core-pair-controls.v1', 'status': 'PASS',
                      'refused': rows, 'total_starts': sum(r['starts'] for r in rows.values()),
                      'own_publications_withdrawn': True, 'competitors_preserved': True,
                      'native_child_diagnostics_retained': True}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
