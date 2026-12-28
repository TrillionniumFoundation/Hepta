"""Reject invalid admission, every modified native output, ABI drift and publication races."""
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, BUILD, need, read, inputs, pin, ORIGINAL, OBSERVER
from tools.qualify_hia_core_loan_modules import qualify
from hepta import artifact_publication


def main(work):
    options = inputs(work)
    cold, record = options['cold_report'], options['source_builder_manifest']
    root = work / 'negatives'
    root.mkdir(mode=0o700)
    changed = root / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', root / 'hia-source-build')
    publish = artifact_publication.publish_verified
    rows = {}

    def reject(role, label, count=0, event='changed', **kwargs):
        label = role + '-' + label
        entry = qualify if role == 'gate' else BUILD[role]
        filename = 'core-loan-module-' + role + '.image.bin'
        observed = Observe()
        with tempfile.TemporaryDirectory(dir=root) as temp:
            dest = Path(temp) / 'output'
            changed.write_bytes(record.read_bytes())
            config = {**options, **kwargs}
            if count:
                config['source_builder_manifest'] = changed
            seen = []

            def run(argv, *args, **kw):
                result = observed.execute(argv, *args, **kw)
                if not str(argv[0]).startswith('/proc/self/fd/') or len(observed.starts) != count:
                    return result
                seen.append(count)
                def flip(offset):
                    raw = bytearray(result.stdout)
                    raw[offset] ^= 1
                    result.stdout = bytes(raw)
                if event == 'changed':
                    if observed.starts[-1] == OBSERVER:
                        flip(24 + struct.unpack_from('<Q', kw['input'], 16)[0])
                    else:
                        flip(-1)
                elif event == 'tail':
                    flip(24 + struct.unpack_from('<Q', kw['input'], 16)[0] + (1 << 20) - 1)
                elif event == 'echo':
                    flip(24)
                elif event == 'status':
                    flip(12)
                elif event == 'stderr':
                    result.stderr = b'unexpected'
                elif event == 'timeout':
                    raise subprocess.TimeoutExpired(argv, 20, output=b'partial', stderr=b'expired')
                elif event == 'pin':
                    changed.write_text('{}')
                else:
                    raise AssertionError(event)
                return result

            def publication(stage, destination, raw):
                result = publish(stage, destination, raw)
                if destination == dest / 'manifest.json':
                    seen.append(count)
                    product = dest / filename
                    if event == 'competing':
                        product.unlink()
                        product.write_bytes(b'competitor')
                    elif event == 'late-stdout':
                        (dest / 'native-pack/emit-observer/stdout.bin').write_bytes(b'x')
                    elif event == 'late-stdin':
                        (dest / 'native-pack/manifest.stdin.bin').write_bytes(b'x')
                    elif event == 'late-pin':
                        changed.write_text('{}')
                    elif event == 'late-request':
                        (dest / 'native-pack/stage' / ('core-loan-module-' + role + '.request.json')).write_text('{}')
                    elif event == 'late-runtime':
                        (dest / 'native-runtime-manifest/image/stdout.bin').write_bytes(b'x')
                    elif event == 'late-report':
                        destination.write_text('{}')
                    elif event == 'late-image':
                        product.write_bytes(b'x')
                    else:
                        raise AssertionError(event)
                return result

            final = event.startswith('late-') or event == 'competing'
            with ExitStack() as stack:
                observed.block(stack)
                if final:
                    stack.enter_context(patch.object(artifact_publication, 'publish_verified', side_effect=publication))
                elif count:
                    stack.enter_context(patch.object(subprocess, 'run', side_effect=run))
                try:
                    entry(dest, **config)
                except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise AssertionError('accepted ' + label)
            need(label not in rows and len(observed.starts) == count, (label, count, len(observed.starts)))
            if not count:
                need(not dest.exists(), 'admission touched output')
                rows[label] = {'phase': 'admission', 'starts': 0}
                return
            need(seen == [count], 'missed event ' + label)
            for name in (*ORIGINAL[role], 'build.json'):
                if event == 'competing' and name == filename:
                    need((dest / name).read_bytes() == b'competitor', 'competing writer')
                else:
                    need(not (dest / name).exists(), 'residual publication ' + name)
            file = dest / 'failure.json'
            result = read(file)
            need(result['phase'] and result['status'] == 'FAILED' and (not final or result['phase'] == 'publication'),
                 'wrong diagnostic')
            rows[label] = {'phase': result['phase'], 'starts': count, 'failure_sha256': pin(file)}
            shutil.copyfile(file, root / (label + '.json'))
            if count == 17 and event in ('stderr', 'timeout'):
                child = dest / 'native-pack/manifest'
                need((child / 'stderr.bin').read_bytes() == (b'expired' if event == 'timeout' else b'unexpected'),
                     'stderr lost')
                if event == 'timeout':
                    need((child / 'stdout.bin').read_bytes() == b'partial', 'partial output lost')
                shutil.copytree(child, root / label)
        print('REJECTED', label, file=sys.stderr, flush=True)

    for role in ('gate', 'object', 'linker'):
        for key in ('source_builder_manifest', 'source_builder_manifest_sha256'):
            reject(role, 'missing-' + key, **{key: None})
        reject(role, 'wrong-pin', source_builder_manifest_sha256='0'*64)
        reject(role, 'executable-as-compiler', compiler=work/'compiler')
        for version in ('v1', 'v2'):
            manifest = work / version / 'build.json'
            reject(role, version, source_builder_manifest=manifest, source_builder_manifest_sha256=pin(manifest))
        forged = root / 'bad-cold.json'
        for gate in read(cold)['checks']:
            data = read(cold)
            data['checks'][gate] = 1
            forged.write_text(json.dumps(data))
            reject(role, 'invalid-' + gate, cold_report=forged)
        data = read(cold)
        data['source_manifest'].pop('examples/hia_bootstrap/core_loan_module_build.hepta')
        forged.write_text(json.dumps(data))
        reject(role, 'cold-source', cold_report=forged)
        if role == 'gate':
            for key, value in (('qualification_wall_limit_seconds', 181), ('cleanup_wall_limit_seconds', 4),
                               ('nested_report_sha256', '0' * 64)):
                data = read(cold)
                data[key] = value
                forged.write_text(json.dumps(data))
                reject(role, key, cold_report=forged)
            continue
        for index in range(1, 18):
            reject(role, 'child-' + str(index), index)
        for event in ('echo', 'status', 'tail'):
            reject(role, event, 10, event)
        for index in (10, 17):
            for event in ('stderr', 'timeout', 'pin'):
                reject(role, event + '-' + str(index), index, event)
        for event in ('competing', 'late-stdin', 'late-stdout', 'late-pin', 'late-runtime',
                      'late-image', 'late-request', 'late-report'):
            reject(role, event, 17, event)
    print(json.dumps({'schema': 'hepta.hia.native-core-loan-controls.v1', 'status': 'PASS',
                      'cold_report_sha256': pin(cold), 'refused': rows, 'production_activated': False,
                      'competitors_preserved': True, 'own_publications_withdrawn': True,
                      'native_child_diagnostics_retained': True, 'total_starts': sum(r['starts'] for r in rows.values())},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
