"""Run the compiled framer and the original HIA packer body at both ABI limits."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import builder, need, digest, COMMAND, PACK_COMMAND, PROGRAM, PACKER, OUTPUTS
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_release_native_pack import _images


def main(work):
    origin = work / 'selected-flat'
    initial = (origin / 'B1-initializer.image.bin').read_bytes()
    semantic = (origin / 'B1-semantic.image.bin').read_bytes()
    programs, cases = {}, []
    for label, role, identity in (('framer', PROGRAM, COMMAND), ('standalone', PACKER, PACK_COMMAND)):
        source = Path(role).read_bytes()
        raw = (origin / 'native-pack' / label / 'stdout.bin').read_bytes()
        programs[label] = _images(raw, {'cli': source})['cli']
        need(digest(programs[label]) == identity, 'wrong standalone identity')

    def run(command, case, wire, status, output=b'', args=()):
        fd, seals = _sealed_executable(programs[command])
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd), *args], input=wire, cwd=work,
                               env={'PATH': ''}, pass_fds=(fd,), capture_output=True, timeout=20)
        finally:
            os.close(fd)
        need(seals & 15 == 15 and not p.stderr and p.returncode == status and p.stdout == output,
             (command, case, p.returncode, len(p.stdout)))
        cases.append({'command': command, 'case': case, 'exit': status, 'bytes': len(output)})

    for profile, (tag, name, _) in OUTPUTS.items():
        frame = builder.frame(initial, semantic, output_format=profile)
        wire = bytes([tag]) + len(initial).to_bytes(8, 'little') + initial + semantic
        run('framer', profile, wire, 0, frame)
        run('standalone', profile, frame, 0, (work / ('selected-' + profile) / name).read_bytes())
        for size in (0, len(initial)+len(semantic), (1 << 64)-1):
            run('framer', profile + '-' + str(size), wire[:1]+size.to_bytes(8, 'little')+wire[9:], 2)
    limit = 1 << 20
    for name in programs:
        run(name, 'empty', b'', 2)
        run(name, 'over-limit', b' '*(limit+1), 3)
        run(name, 'extra-argument', b'', 64, args=('x',))
    valid = builder.frame(initial, semantic)
    for i, data in enumerate([valid[:31], valid[:-1], valid+b'x']):
        run('standalone', 'extent-' + str(i), data, 2)
    for i, (at, value) in enumerate(((0, 0), (8, 0), (16, limit+1), (24, 0), (24, 2), (24, (3 << 32)|1))):
        raw = bytearray(valid)
        struct.pack_into('<Q', raw, at, value)
        run('standalone', 'header-' + str(i), bytes(raw), 2)
    maximum = limit - len(builder.adapter_template()[0])
    wire = b'\x00'+(1).to_bytes(8, 'little')+b'x'*maximum
    run('framer', 'maximum', wire, 0, builder.frame(b'x', b'x'*(maximum-1)))
    run('framer', 'one-over', wire+b'x', 2)
    run('framer', 'unknown', b'\xff'+wire[1:], 2)
    run('framer', 'minimum', wire[:11], 0, builder.frame(b'x', b'x'))
    too_large = struct.pack('<4Q', builder.FRAME_MAGIC, 1, limit-33, 1)+b'x'*(limit-32)
    run('standalone', 'full-input', too_large, 3)
    print(json.dumps({'schema': 'hepta.hia.native-keyword-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
