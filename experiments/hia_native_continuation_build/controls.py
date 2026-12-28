"""Refuse stale admission, altered compilation and packer bytes and final custody races."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import (Observe, builder, inputs, TAGS, KERNELS, CONTINUATION_BUILD_FILES, RUNTIME, STREAM, PROGRAM,
                   NativeSha256Stream, need, pin, read, digest)
from hepta import artifact_publication


def main(work):
    compiler, cold, options = inputs(work)
    root = work / 'negative-complete'
    root.mkdir(mode=0o700)
    observer = Observe()
    rows = {}
    publish = artifact_publication.publish_verified
    record = options['source_builder_manifest']
    saved = record.read_bytes()
    changed = root / 'build.json'
    shutil.copyfile(record.parent / 'hia-source-build', root / 'hia-source-build')

    def reject(label, kind='byte-wrapper', *, qualification=cold, in_process=True, phase=None, event=None, **patches):
        with tempfile.TemporaryDirectory(dir=os.environ.get('PACK_TMPDIR', root) if event else root) as tmp:
            target = Path(tmp) / 'out'
            changed.write_bytes(saved)
            observer.runs.clear()
            observer.streams.clear()
            observer.starts.clear()
            calls = []
            config = {**options, **patches}
            if event:
                config['source_builder_manifest'] = changed

            def run(*args, **kwargs):
                result = observer.run(*args, **kwargs)
                if event.startswith('guard-') and args[0][0] == sys.executable:
                    calls.append('guard')
                    path = Path(kwargs['stdout'].name)
                    receipt = read(path)
                    if event == 'guard-read-only':
                        receipt['input_pages_read_only'] = False
                    elif event == 'guard-bool':
                        receipt['abi_status'] = False
                    elif event in ('guard-rehashed', 'guard-payload'):
                        packed = Path(read(Path(args[0][-1]))['output'])
                        raw = packed.read_bytes()
                        at = len(raw)-1 if event == 'guard-rehashed' else receipt['core_u32']-1
                        raw = raw[:at] + bytes([raw[at]^1]) + raw[at+1:]
                        packed.write_bytes(raw)
                        receipt['output_sha256'] = digest(raw)
                    path.write_text(json.dumps(receipt))
                elif kwargs.get('cwd') == target / 'native-pack' / phase:
                    calls.append(phase)
                    if event == 'changed':
                        result.stdout = result.stdout[:-1] + bytes([result.stdout[-1]^1])
                    elif event == 'timeout':
                        raise subprocess.TimeoutExpired(args[0], 20, output=b'partial', stderr=b'expired')
                    elif event == 'stderr':
                        result.stderr = b'unexpected'
                    elif event == 'spacing':
                        result.stdout = result.stdout.replace(b'  "kind"', b'   "kind"')
                    elif event == 'foreign':
                        result.stdout = (work / 'selected-machine-object/inprocess-manifest.json').read_bytes()
                    else:
                        raise AssertionError(event)
                return result

            def native_digest(state, raw):
                result = observer.hash(state, raw)
                if len(observer.streams) == (1 if event == 'first-digest' else 12):
                    calls.append('digest')
                    return result[:-1] + bytes([result[-1]^1])
                return result

            def publication(stage, destination, raw):
                result = publish(stage, destination, raw)
                if destination == target / 'inprocess-manifest.json':
                    calls.append('publication')
                    if event == 'competing':
                        destination.unlink()
                        destination.write_bytes(b'competitor')
                    elif event == 'transport-mode':
                        (target / 'continuation.image.bin').chmod(0o600)
                    elif event == 'pack-output':
                        (target / 'inprocess.pack.output').write_bytes(b'x')
                    elif event == 'command-evidence':
                        (target / 'native-pack/header/stdout.bin').write_bytes(b'x')
                    elif event == 'policy-evidence':
                        (target / 'policy/native-pack/receipt.json').write_text('{}')
                    elif event == 'manifest-pin':
                        changed.write_text('{}')
                    elif event == 'stream-image':
                        (target / 'native-pack/stream/stdout.bin').write_bytes(b'x')
                    else:
                        raise AssertionError(event)
                return result

            with ExitStack() as stack:
                observer.block(stack, builder)
                if event and event.endswith('-digest'):
                    stack.enter_context(patch.object(NativeSha256Stream, 'digest', new=native_digest))
                elif event and phase == 'publication':
                    stack.enter_context(patch.object(artifact_publication, 'publish_verified', side_effect=publication))
                elif event:
                    stack.enter_context(patch.object(subprocess, 'run', side_effect=run))
                try:
                    builder.build(target, compiler, qualification, kind=kind, in_process=in_process, **config)
                except (ValueError, subprocess.TimeoutExpired):
                    pass
                else:
                    raise AssertionError('accepted ' + label)
            need(label not in rows, 'duplicate case')
            if not event:
                need(not target.exists() and not observer.starts, 'admission mutated output ' + label)
                rows[label] = {'stage': 'admission', 'starts': 0}
                return
            need(len(calls) == 1, 'did not exercise ' + label)
            for name in ('continuation.native', 'continuation.image.bin', 'build.json',
                         'manifest.json', 'inprocess-manifest.json'):
                if name == 'inprocess-manifest.json' and event == 'competing':
                    need((target / name).read_bytes() == b'competitor', 'replaced competing link')
                else:
                    need(not (target / name).exists(), 'residual release ' + label)
            failure = target / 'failure.json'
            result = read(failure)
            need(result['status'] == 'FAILED' and result['phase'] == phase, 'unexpected failure ' + label)
            shutil.copyfile(failure, root / (label + '.json'))
            if event in ('stderr', 'timeout'):
                folder = target / 'native-pack' / phase
                need((folder / 'stderr.bin').read_bytes() == (b'expired' if event == 'timeout' else b'unexpected'),
                     'stderr lost')
                if event == 'timeout':
                    need((folder / 'stdout.bin').read_bytes() == b'partial', 'timeout bytes lost')
                shutil.copytree(folder, root / label)
            rows[label] = {'stage': phase, 'starts': len(observer.starts), 'failure_sha256': pin(failure)}

    reject('unknown-family', kind='not-registered')
    for kind in TAGS:
        if kind != 'execution-observation':
            reject(kind + '-bad-transport', kind, in_process=False)
        reject(kind + '-missing-builder', kind, source_builder_manifest=None)
        reject(kind + '-missing-pin', kind, source_builder_manifest_sha256=None)
        reject(kind + '-wrong-pin', kind, source_builder_manifest_sha256='0' * 64)
        for version in ('v1', 'v2'):
            old = work / version / 'build.json'
            reject(kind + '-' + version, kind, source_builder_manifest=old, source_builder_manifest_sha256=pin(old))
    for name in (STREAM, PROGRAM, *CONTINUATION_BUILD_FILES, *RUNTIME, 'tools/hia_continuation_pack_child.py',
                 'tools/hia_continuation_native_build.py'):
        stale = root / 'stale.json'
        body = read(cold)
        need(name in body['source_manifest'], 'not a cold member')
        body['source_manifest'][name] = '0'*64
        stale.write_text(json.dumps(body))
        reject('stale-' + Path(name).name, qualification=stale)
    for name in ('cli', 'stream', *KERNELS):
        reject('changed-' + name, phase=name, event='changed')
    for event in ('changed', 'timeout', 'stderr'):
        reject('header-' + event, phase='header', event=event)
    for event in ('guard-read-only', 'guard-bool', 'guard-rehashed', 'guard-payload'):
        reject(event, phase='pack-inprocess', event=event)
    for event in ('foreign', 'spacing', 'timeout', 'stderr'):
        reject('manifest-' + event, phase='manifest-inprocess', event=event)
    reject('bad-compiler-digest', phase='compiler-digest', event='first-digest')
    reject('bad-packed-digest', phase='inprocess-digest', event='last-digest')
    for event in ('competing', 'transport-mode', 'pack-output', 'command-evidence',
                  'policy-evidence', 'manifest-pin', 'stream-image'):
        reject(event, phase='publication', event=event)
    reject('dual-tail', 'execution-observation', phase='pack-subprocess', event='guard-rehashed')
    reject('dual-second-manifest', 'execution-observation', phase='manifest-inprocess', event='foreign')
    reject('dual-competing', 'execution-observation', phase='publication', event='competing')
    print(json.dumps({'schema': 'hepta.hia.native-continuation-refusal.v1', 'status': 'PASS', 'refused': rows,
                      'root_outputs_withdrawn': True, 'competing_links_preserved': True,
                      'diagnostics_preserved': True, 'total_starts': sum(row['starts'] for row in rows.values())},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
