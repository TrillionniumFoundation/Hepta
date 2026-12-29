"""Compare the actual private helpers in verified Core to a byte and cursor oracle."""
from collections import Counter
from hashlib import sha256
from itertools import product

from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from time_builds import require

MASK32 = (1 << 32) - 1
VALUES = (0, MASK32, 1 << 32, 0xfedcba9876543210, (1 << 64) - 1)


def check(program):
    vm = _Machine(program, 50_000_000, 16 << 20, None, 256)
    counts = Counter()
    stream = sha256()

    def compare(fn, args, buffers, expected, outcome):
        try:
            result, = vm.invoke(vm.functions[fn], args)
        except HIAProgramTrap as exc:
            require(exc.code == 'bounds', 'unexpected trap')
            result = None
        require(result == outcome and all(owner.data == target
                for owner, target in zip(buffers, expected, strict=True)), 'helper or trap state differs')
        counts[fn] += 1
        counts['bounds' if result is None else 'returned'] += 1
        stream.update((fn + '/' + str(result) + '\n').encode())
        for target in expected:
            stream.update(len(target).to_bytes(4, 'little') + target)

    for pos, capacity, value in product((0, 1, 7, (1 << 64) - 1), range(17), VALUES):
        initial = bytes((i * 53 + 0x87) & 255 for i in range(capacity))
        available = min(4, max(capacity - pos, 0))
        correct = bytearray(initial)
        if available:
            correct[pos:pos + available] = value.to_bytes(8, 'little')[:available]
        for fn in ('f26', 'f38'):
            root = _Owner(-1, bytearray(initial))
            compare(fn, [_View(root, True), pos, value], [root], [correct], 0 if available == 4 else None)
        root = _Owner(-1, bytearray(correct))
        compare('f39', [_View(root, True), pos], [root], [correct], value & MASK32 if available == 4 else None)

    for phase, n, pos, capacity, value in product((0, 1, 2), range(10), (0, 1, 7),
                                                  (0, 1, 3, 4, 7, 8, 12, 15), VALUES):
        initial = bytes([0xa5]) * capacity
        state = bytearray([0x59]) * 64
        state[48] = phase
        state[56:60] = pos.to_bytes(4, 'little')
        correct = bytearray(initial)
        final = bytearray(state)
        cursor = pos
        trapped = False
        if phase == 1:
            cursor += n
        if phase == 2:
            for offset in range(n):
                if cursor >= capacity:
                    trapped = True
                    break
                correct[cursor] = (value >> (8 * offset)) & 255
                cursor += 1
        final[56:60] = cursor.to_bytes(4, 'little')
        entries = [('f45', [value, n])]
        if n in (4, 8):
            entries.append(('f23' if n == 8 else 'f24', [value]))
        for fn, tail in entries:
            out, work = _Owner(-1, bytearray(initial)), _Owner(-2, bytearray(state))
            compare(fn, [_View(out, True), _View(work, True), *tail],
                    [out, work], [correct, final], None if trapped else 0)
    return {'checks': dict(counts), 'transcript_sha256': stream.hexdigest()}
