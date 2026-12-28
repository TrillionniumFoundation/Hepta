"""Exercise the standalone profile, manifest ordering and command byte limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import BUILDERS, PROFILES, COMMAND, PROGRAM, digest, need, read, MANIFEST, _images


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.hia_leaf_native_build import verify_manifest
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
        cases.append({'version': version, 'case': case, 'returncode': status, 'output_bytes': len(output)})

    for version, builder in BUILDERS.items():
        directory = work / ('selected-' + PROFILES[version].module)
        transport = directory / 'native-pack'
        program = _images((transport / 'command/stdout.bin').read_bytes(), {'cli': Path(PROGRAM).read_bytes()})['cli']
        need(digest(program) == COMMAND, 'wrong HIA command')
        tag = bytes([version])
        source = builder.SOURCE.read_bytes()
        raw = b'P'+tag+source
        run('profile', raw, 0, builder.executable_source(source))
        run('cross-profile', b'P'+bytes([3-version])+source)
        run('repeated-profile', b'P'+tag+builder.executable_source(source))
        header = source.split(b'\n', 1)[0] + b'\n'
        run('empty-body', b'P'+tag+header)
        run('minimum', b'P'+tag+header+b'x', 0, builder.executable_source(header+b'x'))
        maximum = header + b'x'*((1<<20)-2-len(header))
        run('maximum', b'P'+tag+maximum, 0, builder.executable_source(maximum))
        run('over', b'P'+tag+maximum+b'x', 3)
        run('usage', raw, 64, args=('x',))
        run('empty', b'')
        for i in range(len(header)):
            data = bytearray(raw)
            data[2+i] ^= 1
            run('header-' + str(i), bytes(data))
        value = read(directory / MANIFEST)
        wire = (transport / 'manifest.stdin.bin').read_bytes()
        run('manifest', wire, 0, (directory / MANIFEST).read_bytes())
        for i, data in enumerate((wire[:-1], wire+b'x', wire[:2], b'M'+bytes([3-version])+wire[2:],
                                  b'X'+wire[1:], b'M\x00'+wire[2:], b'M\xff'+wire[2:])):
            run('invalid-' + str(i), data)
        fields = ['cold_report_sha256', 'compiler_sha256', 'executable_sha256', 'image_sha256']
        fields += sorted(value['source_sha256'])
        for i, field in enumerate(fields):
            changed = read(directory / MANIFEST)
            target = changed if i < 4 else changed['source_sha256']
            key = bytes.fromhex(target[field])
            replacement = bytes([key[0]^1]) + key[1:]
            target[field] = replacement.hex()
            data = bytearray(wire)
            data[2+i*32] ^= 1
            output = (json.dumps(changed, indent=2, sort_keys=True)+'\n').encode()
            run('digest-'+str(i), bytes(data), 0, output)
            try:
                verify_manifest(output, value)
            except ValueError:
                pass
            else:
                raise ValueError('accepted changed digest ' + field)
    print(json.dumps({'schema': 'hepta.hia.native-leaf-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
