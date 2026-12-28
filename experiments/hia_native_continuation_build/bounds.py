"""Direct invocation of the sealed HIA continuation build command, with no publication."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import pin, read, need, COMMAND, TAGS, ORIGINAL, PROGRAM, RUNTIME, CONTINUATION_BUILD_FILES
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_release_native_pack import _images
from tools.hia_continuation_native_build import verify_manifest


def main(work):
    path = work / 'selected-execution-observation/native-pack/cli/stdout.bin'
    image = _images(path.read_bytes(), {'cli': Path(PROGRAM).read_bytes()})['cli']
    need(sha256(image).hexdigest() == COMMAND, 'manifest command identity')
    cases = []

    def run(label, request, status, wanted=b''):
        fd, seals = _sealed_executable(image)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], input=request, env={'PATH': ''}, timeout=20,
                               cwd=work, pass_fds=(fd,), capture_output=True)
        finally:
            os.close(fd)
        need(seals & 15 == 15 and p.returncode == status and not p.stderr and p.stdout == wanted, label)
        cases.append({'label': label, 'exit': status, 'output_bytes': len(p.stdout)})

    for kind, tag in TAGS.items():
        folder = work / ('selected-' + kind)
        request = (folder / 'native-pack/header.stdin.bin').read_bytes()
        output = (folder / 'native-pack/header/stdout.bin').read_bytes()
        need(request[0] == tag and pin(folder / 'pack.input') == ORIGINAL[kind]['pack.input']['sha256']
             and (folder / 'pack.input').read_bytes().startswith(output), 'original header')
        run(kind, request, 0, output)
        run(kind + '-bare', request[:1], 2)
        run(kind + '-truncated', request[:-1], 2)
        run(kind + '-trailing', request+b'x', 2)
        for offset in range(1, len(request), 8):
            for length in (0, (1 << 20)+1):
                value = length.to_bytes(8, 'little')
                run(f'{kind}-{offset}-{length}', request[:offset]+value+request[offset+8:], 2)
        for length in (1, 1 << 20):
            value = length.to_bytes(8, 'little')
            run(f'{kind}-valid-{length}', request[:1]+value+request[9:], 0, output[:8]+value+output[16:])
        for transport in ('inprocess', 'subprocess'):
            if transport == 'subprocess' and kind != 'execution-observation':
                continue
            label = kind + '-' + transport
            path = 'manifest.json' if transport == 'subprocess' else 'inprocess-manifest.json'
            request = (folder / ('native-pack/manifest-' + transport + '.stdin.bin')).read_bytes()
            need(pin(folder / path) == ORIGINAL[kind][path]['sha256'], 'original manifest')
            raw = (folder / path).read_bytes()
            run(label, request, 0, raw)
            run(label + '-bare', request[:1], 2)
            run(label + '-truncated', request[:-1], 2)
            run(label + '-trailing', request+b'x', 2)
            for i in range(12):
                item = read(folder / path)
                replacement = bytes((j + 17*i) % 256 for j in range(32))
                if i < 3:
                    item[('compiler_sha256', 'image_sha256', 'policy_bundle_sha256')[i]] = replacement.hex()
                elif i < 7:
                    item['resource_sha256'][sorted(CONTINUATION_BUILD_FILES)[i-3]] = replacement.hex()
                else:
                    item['runtime_sha256'][sorted(RUNTIME)[i-7]] = replacement.hex()
                payload = (json.dumps(item, indent=2, sort_keys=True)+'\n').encode()
                verify_manifest(payload, item)
                offset = 1 + 32*i
                run(f'{label}-digest-{i}', request[:offset]+replacement+request[offset+32:], 0, payload)
    run('empty', b'', 2)
    run('unknown', b'Z' + bytes(32), 2)
    run('limit', b'F' + bytes((1 << 20)-1), 2)
    run('overflow', b'F' + bytes(1 << 20), 3)
    print(json.dumps({'schema': 'hepta.hia.native-continuation-bounds.v1', 'status': 'PASS', 'cases': cases,
                      'command_sha256': COMMAND, 'published': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
