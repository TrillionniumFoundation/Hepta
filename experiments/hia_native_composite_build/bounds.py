"""Direct invocation of the sealed HIA group command, with no publication."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import OWNERS, pin, read, need, COMMAND, GROUPS
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_release_native_pack import _images
from tools.hia_composite_native_build import PROGRAM, verify


def main(work):
    path = work / 'selected-functions/native-pack/cli/stdout.bin'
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

    for group, (tag, _, _, deps) in GROUPS.items():
        folder = work / ('selected-' + group)
        wire = (folder / 'native-pack/manifest.stdin.bin').read_bytes()
        wanted = (folder / 'manifest.json').read_bytes()
        need(pin(folder / 'manifest.json') == OWNERS[group], 'original identity')
        run(group + '-original', wire, 0, wanted)
        run(group + '-truncated', wire[:-1], 2)
        run(group + '-trailing', wire + b'x', 2)
        run(group + '-bare', tag, 2)
        for other, (t, *_) in GROUPS.items():
            if t != tag:
                run(group + '-as-' + other, t + wire[1:], 2)
        for i, dep in enumerate(deps):
            item = read(folder / 'manifest.json')
            replacement = bytes((j + 17*i) % 256 for j in range(32))
            offset = 1 + 32*i
            if dep.startswith('function_'):
                item['function_sources_sha256'][dep[9:]] = replacement.hex()
            else:
                item[dep + '_source_sha256'] = replacement.hex()
            raw = (json.dumps(item, sort_keys=True, indent=2) + '\n').encode()
            verify(raw, item)
            run(group + '-changed-' + dep, wire[:offset] + replacement + wire[offset+32:], 0, raw)
    run('empty', b'', 2)
    run('unknown', b'Z' + bytes(32), 2)
    run('limit', b'F' + bytes((1 << 20)-1), 2)
    run('overflow', b'F' + bytes(1 << 20), 3)
    print(json.dumps({'schema': 'hepta.hia.native-composite-bounds.v1', 'status': 'PASS', 'cases': cases,
                      'command_sha256': COMMAND, 'published': False}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
