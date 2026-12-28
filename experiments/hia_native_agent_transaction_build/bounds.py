"""Exercise the standalone Agent transaction tags, lengths and command limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import COMMAND, builder, PROFILES, digest, need
from tools.hia_agent_transaction_native_build import PROGRAM, check_wire
from tools.hia_release_native_pack import _images


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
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
        cases.append({'mode': mode, 'case': case, 'returncode': status, 'output_bytes': len(output)})

    transport = work / 'selected-batch/native-pack'
    program = _images((transport / 'transaction-command/stdout.bin').read_bytes(),
                      {'cli': Path(PROGRAM).read_bytes()})['cli']
    need(digest(program) == COMMAND, 'wrong command')
    mode = 'protocol'
    run('empty', b'')
    for mode, (tag, roles, _, _) in PROFILES.items():
        root = work / ('selected-' + mode)
        wire = (root / 'native-pack/transaction-frame.stdin.bin').read_bytes()
        expected = (root / 'native-pack/transaction-frame/stdout.bin').read_bytes()
        parts = tuple((root / (label + '.image.bin')).read_bytes() for label in roles)
        need(wire[:2] == b'F' + tag, 'wrong mode')
        check_wire(expected, builder.VARIANTS[mode][1], parts)
        run('original', wire, 0, expected)
        run('usage', wire, 64, args=('x',))
        for index, bad in enumerate((wire[:1], wire[:2], wire[:-1], wire+b'x', b'P'+wire[1:])):
            run('wire-' + str(index), bad)
        for value in range(256):
            if bytes([value]) != tag:
                run('wrong-tag-' + str(value), b'F' + bytes([value]) + wire[2:])
        offset = 2
        for i, raw in enumerate(parts):
            for byte in range(8):
                bad = bytearray(wire)
                bad[offset+byte] ^= 1
                run('bad-length-' + str(i) + '-' + str(byte), bytes(bad))
            offset += len(raw) + 8
        need(offset == len(wire), 'extent')
        run('max', wire.ljust(1<<20, b'x'))
        run('over', wire.ljust((1<<20)+1, b'x'), 3)
    print(json.dumps({'schema': 'hepta.hia.native-agent-transaction-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
