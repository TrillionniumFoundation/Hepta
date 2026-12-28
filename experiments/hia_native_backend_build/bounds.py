"""Direct invocation of the sealed HIA machine manifest command, with no publication."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import OWNERS, pin, read, need, COMMAND, TAGS, ORIGINAL
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_release_native_pack import _images
from tools.hia_machine_native_build import BACKEND_PROGRAM as PROGRAM, verify, verify_bundle


def main(work):
    path = work / 'selected-core_lowering/native-pack/cli/stdout.bin'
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

    for group, members in OWNERS.items():
        folder = work / ('selected-' + group)
        bundle = len(members) > 1
        for name in (*members, *((group,) if bundle else ())):
            aggregate = name == group and bundle
            label = 'bundle' if aggregate else 'manifest-' + name
            wire = (folder / ('native-pack/' + label + '.stdin.bin')).read_bytes()
            rel = 'manifest.json' if aggregate or not bundle else name + '/manifest.json'
            leaf = folder / rel
            wanted = leaf.read_bytes()
            need(pin(leaf) == ORIGINAL[group][rel]['manifest_sha256'] and wire[:1] == TAGS[name], 'identity')
            run(name + '-original', wire, 0, wanted)
            run(name + '-truncated', wire[:-1], 2)
            run(name + '-trailing', wire + b'x', 2)
            run(name + '-bare', wire[:1], 2)
            other = TAGS['core_lowering_pool' if aggregate else 'core_lowering']
            run(name + '-cross-format', other + wire[1:], 2)
            run(name + '-old-command', (b'\x10' if aggregate else b'\x01') + wire[1:], 2)
            keys = ['abi', 'compiler'] if aggregate else ['compiler', 'image', 'source']
            for i, key in enumerate(keys):
                item = read(leaf)
                replacement = bytes((j + 17*i) % 256 for j in range(32))
                offset = 1 + 32*i
                item[key + '_sha256'] = replacement.hex()
                raw = (json.dumps(item, sort_keys=True, indent=2) + '\n').encode()
                (verify_bundle if aggregate else verify)(raw, item)
                run(name + '-changed-' + key, wire[:offset] + replacement + wire[offset+32:], 0, raw)
    run('empty', b'', 2)
    run('unknown', b'\xff' + bytes(96), 2)
    run('limit', b'F' + bytes((1 << 20)-1), 2)
    run('overflow', b'F' + bytes(1 << 20), 3)
    print(json.dumps({'schema': 'hepta.hia.native-backend-bounds.v1', 'status': 'PASS', 'cases': cases,
                      'command_sha256': COMMAND, 'published': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
