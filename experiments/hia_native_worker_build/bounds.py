"""Exercise all Worker tags, digest ordering and standalone CLI byte limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import TAGS, COMMAND, PROGRAM, digest, need, read, _images


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.hia_runtime_manifest import verify
    cases = []

    def run(case, data, status=2, output=b'', args=()):
        fd, seals = _sealed_executable(program)
        try:
            result = subprocess.run(['/proc/self/fd/'+str(fd), *args], input=data, timeout=20,
                                    capture_output=True, pass_fds=(fd,), env={'PATH': ''}, cwd=work)
        finally:
            os.close(fd)
        need(seals & 15 == 15 and not result.stderr and result.returncode == status and output == result.stdout,
             (case, result.returncode, len(result.stdout)))
        cases.append({'role': role, 'case': case, 'returncode': status, 'output_bytes': len(output)})

    need(set(TAGS.values()) == {bytes([i]) for i in range(0x81, 0x8d)}
         and len(TAGS) == 12 and TAGS['owned_lease_transition'] == b'\x8c', 'unexpected Worker tags')
    for role, tag in TAGS.items():
        owner = 'worker_report' if role == 'bundle' else role
        directory = work / ('selected-' + owner)
        transport = directory / 'native-pack'
        program = _images((transport / 'cli/stdout.bin').read_bytes(), {'cli': Path(PROGRAM).read_bytes()})['cli']
        need(digest(program) == COMMAND, 'wrong HIA command')
        label = 'bundle' if role == 'bundle' else 'manifest-' + role
        target = directory / ('policy/manifest.json' if role == 'worker_report' else 'manifest.json')
        value = read(target)
        fields = ['policy_manifest_sha256', 'wire_manifest_sha256'] if role == 'bundle' else [
            'compiler_sha256', 'image_sha256', 'source_sha256']
        wire = (transport / (label + '.stdin.bin')).read_bytes()
        need(wire == tag + b''.join(bytes.fromhex(value[field]) for field in fields), role + ' framing')
        run('manifest', wire, 0, target.read_bytes())
        run('empty', b'')
        run('usage', wire, 64, args=('x',))
        run('maximum', wire.ljust(1<<20, b'x'))
        run('over', wire.ljust((1<<20) + 1, b'x'), 3)
        for i, invalid in enumerate((wire[:-1], wire+b'x', tag, b'\x00'+wire[1:], b'\xff'+wire[1:],
                                     b'\x80'+wire[1:], b'\x8d'+wire[1:],
                                     TAGS['json_wire' if role == 'bundle' else 'bundle'] + wire[1:])):
            run('invalid-' + str(i), invalid)
        for i, field in enumerate(fields):
            data = bytearray(wire)
            data[1+i*32] ^= 1
            changed = dict(value)
            changed[field] = data[1+i*32:1+(i+1)*32].hex()
            output = (json.dumps(changed, indent=2, sort_keys=True)+'\n').encode()
            run('digest-'+str(i), bytes(data), 0, output)
            try:
                verify(output, value)
            except ValueError:
                pass
            else:
                raise ValueError('accepted changed digest ' + field)
    print(json.dumps({'schema': 'hepta.hia.native-worker-build-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
