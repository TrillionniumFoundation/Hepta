"""Author the native wheel CLI policy, mechanical packer and immutable binder.

The original release entry supplies the syscall carrier ABI and the unchanged
directory, process, digest, JSON and failure cleanup machinery. The new policy
uses its own HIAWOWN1 owner request and adds a separately sealed package input.
Package bytes are always streamed in 64 KiB chunks; only the cold report and
source-pin inventory enter the existing bounded request buffers.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ast
import json
import tempfile

from tools import generate_hia_release_build_entry as base

ROOT = Path(__file__).resolve().parents[1]
BASE_GENERATOR_SHA256 = '206caa6e902629c97e191ea9a76f8b65e5331b47c84971f6d7065c55fba32622'
OWNER_MAGIC = int.from_bytes(b'HIAWOWN1', 'little')
PACKAGE_LIMIT = 1_073_872_896
PROGRAMS = ('hia-wheel-owner', 'hia-subprocess-wheel',
            'hia-source-build', 'hia-source-capture')
HELP = (b'Usage: hia-wheel-build --output PATH --compiler PATH --cold-report PATH '
        b'--package ABS --package-sha256 HEX [--source ROOT] '
        b'[--timeout-seconds SECONDS]\n')


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('release entry authoring predecessor differs')
    return text.replace(old, new, 1)


def replace_function(text, name, replacement):
    nodes = [n for n in ast.parse(text).body
             if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(nodes) != 1:
        raise ValueError('release entry function predecessor differs: ' + name)
    node, = nodes
    lines = text.splitlines(keepends=True)
    return ''.join(lines[:node.lineno - 1]) + replacement.rstrip() + '\n' + ''.join(lines[node.end_lineno:])


INPUT_PHASE = r'''def input_phase(s: readbuf, o: mutbuf, w: mutbuf, phase: u64, r: u64) -> u32:
    if phase == 20:
        if failed(r) or r < 3:
            return finish(o, w, 65)
        put(w, 2097152 + 136, r)
        return call(o, w, 21, 5, r, 1200, 0, 0, 0, 0, 12)
    if phase == 21:
        if failed(r) or getn(w, 1224, 4) & 61440 != 32768:
            return finish(o, w, 65)
        size = get(w, 1248)
        index = get(w, 2097152 + 176)
        limit = choose(index == 6, 1073872896, 67108864)
        if size == 0 or size > limit:
            return finish(o, w, 65)
        if index < 4 and getn(w, 1224, 4) & 18 != 0:
            return finish(o, w, 65)
        if get(w, 2097152 + 352) != 0:
            if index != 6 or same_stat(w, 1200, 2097152 + 10400) == 0:
                return finish(o, w, 65)
        copyw(w, 2097152 + 10000, 1200, 144)
        put(w, 2097152 + 152, size)
        put(w, 2097152 + 160, 0)
        if get(w, 2097152 + 352) != 0:
            return sha(o, w, 24, 0, 1)
        return call(o, w, 22, 319, 2097152 + 45888, 3, 0, 0, 0, 0, 3)
    if phase == 22:
        if failed(r) or r < 3:
            return finish(o, w, 74)
        put(w, 2097152 + 144, r)
        return call(o, w, 23, 91, r, choose(get(w, 2097152 + 176) < 4, 320, 256), 0, 0, 0, 0, 0)
    if phase == 23:
        if failed(r):
            return finish(o, w, 74)
        return sha(o, w, 24, 0, 1)
    if phase == 24 or phase == 28:
        if r != 0:
            return finish(o, w, 74)
        return read_input(o, w)
    if phase == 25:
        if r == 18446744073709551612:
            return read_input(o, w)
        if failed(r) or r > 65536:
            return finish(o, w, 74)
        if r == 0:
            if get(w, 2097152 + 160) != get(w, 2097152 + 152):
                return finish(o, w, 65)
            return call(o, w, 29, 5, get(w, 2097152 + 136), 1200, 0, 0, 0, 0, 12)
        if get(w, 2097152 + 160) + r > get(w, 2097152 + 152):
            return finish(o, w, 65)
        put(w, 2097152 + 160, get(w, 2097152 + 160) + r)
        put(w, 2097152 + 240, r)
        put(w, 2097152 + 248, 0)
        if get(w, 2097152 + 352) != 0:
            return sha(o, w, 28, 1, r + 1)
        return write_input(o, w)
    if phase == 26:
        if r == 18446744073709551612:
            return write_input(o, w)
        if failed(r) or r == 0 or r > get(w, 2097152 + 240) - get(w, 2097152 + 248):
            return finish(o, w, 74)
        put(w, 2097152 + 248, get(w, 2097152 + 248) + r)
        if get(w, 2097152 + 248) != get(w, 2097152 + 240):
            return write_input(o, w)
        return sha(o, w, 28, 1, get(w, 2097152 + 240) + 1)
    if phase == 29:
        if failed(r) or same_stat(w, 1200, 2097152 + 10000) == 0:
            return finish(o, w, 65)
        return sha(o, w, 30, 2, 1)
    if phase == 30:
        if r != 32:
            return finish(o, w, 74)
        index = get(w, 2097152 + 176)
        if index < 4 and same_bytes(w, 4096, 2097152 + 512 + index * 32, 32) == 0:
            return finish(o, w, 65)
        if index == 6 and same_bytes(w, 4096, 2097152 + 1024, 32) == 0:
            return finish(o, w, 65)
        if get(w, 2097152 + 352) != 0:
            if index != 6 or same_bytes(w, 4096, 2097152 + 960, 32) == 0:
                return finish(o, w, 65)
            return call(o, w, 81, 3, get(w, 2097152 + 136), 0, 0, 0, 0, 0, 0)
        copyw(w, 2097152 + 768 + index * 32, 4096, 32)
        return call(o, w, 31, 72, get(w, 2097152 + 144), 1033, 15, 0, 0, 0, 0)
    if phase == 31:
        if failed(r):
            return finish(o, w, 74)
        return call(o, w, 32, 72, get(w, 2097152 + 144), 1034, 0, 0, 0, 0, 0)
    if phase == 32:
        if failed(r) or r & 15 != 15:
            return finish(o, w, 74)
        index = get(w, 2097152 + 176)
        if index == 6:
            put(w, 2097152 + 320, get(w, 2097152 + 144))
            put(w, 2097152 + 328, get(w, 2097152 + 152))
            put(w, 2097152 + 336, get(w, 2097152 + 136))
            copyw(w, 2097152 + 10400, 2097152 + 10000, 144)
            put(w, 2097152 + 176, 7)
            put(w, 2097152 + 160, 0)
            return read_cold(o, w)
        put(w, 2097152 + 80 + index * 8, get(w, 2097152 + 144))
        if index == 5:
            put(w, 2097152 + 208, get(w, 2097152 + 152))
        return call(o, w, 33, 3, get(w, 2097152 + 136), 0, 0, 0, 0, 0, 0)
    if phase == 33:
        if failed(r):
            return finish(o, w, 74)
        put(w, 2097152 + 176, get(w, 2097152 + 176) + 1)
        if get(w, 2097152 + 176) < 7:
            return open_input(o, w)
        return finish(o, w, 74)
    return finish(o, w, 74)
'''

OPEN_INPUT = r'''def open_input(o: mutbuf, w: mutbuf) -> u32:
    index = get(w, 2097152 + 176)
    directory = get(w, 2097152 + 64)
    path = 2097152 + 45120 + index * 64
    if index == 4:
        directory = 18446744073709551516
        path = 2097152 + 24576
    elif index == 5:
        directory = 18446744073709551516
        path = 2097152 + 28672
    elif index == 6:
        directory = 18446744073709551516
        path = 2097152 + 57344
    put(w, 2097152 + 8192, 657408)
    put(w, 2097152 + 8200, 0)
    put(w, 2097152 + 8208, 6)
    return call(o, w, 20, 437, directory, path, 2097152 + 8192, 24, 0, 0, 60)
'''

INHERIT = r'''def inherit(o: mutbuf, w: mutbuf) -> u32:
    index = get(w, 2097152 + 176)
    descriptor = 0
    if index < 10:
        descriptor = get(o, 33554432 + 24 + index * 8)
    elif index == 10:
        descriptor = get(w, 2097152 + 320)
    elif index == 11:
        descriptor = get(w, 2097152 + 336)
    else:
        return finish(o, w, 74)
    return call(o, w, 56, 72, descriptor, 2, 0, 0, 0, 0, 0)
'''

ARGUMENTS = r'''def arguments(s: readbuf, w: mutbuf) -> u64:
    if uint(s, 0, 8) != 3544411325348268360:
        return 0
    count = uint(s, 8, 8)
    if count < 1 or count > 16:
        return 0
    at = 144
    first = uint(s, at, 8)
    if first == 0 or first > 4095:
        return 0
    copy(s, w, 2097152 + 53248, at + 8, first)
    store(w, 2097152 + 53248 + first, 0)
    put(w, 2097152 + 264, first)
    at = at + 9 + first
    if count == 2:
        size = uint(s, at, 8)
        if argument_equal(s, w, at + 8, size, 2097152 + 46400, 6) != 0:
            return 2
    if count < 11 or count & 1 == 0:
        return 0
    mask = 0
    index = 1
    while index < count:
        if at + 8 > 65536:
            return 0
        size = uint(s, at, 8)
        if size > 8192 or at + 9 + size > 65536:
            return 0
        bit = 0
        target = 0
        if argument_equal(s, w, at + 8, size, 2097152 + 46080, 8) != 0:
            bit = 1
            target = 2097152 + 16384
        elif argument_equal(s, w, at + 8, size, 2097152 + 46144, 10) != 0:
            bit = 2
            target = 2097152 + 24576
        elif argument_equal(s, w, at + 8, size, 2097152 + 46208, 13) != 0:
            bit = 4
            target = 2097152 + 28672
        elif argument_equal(s, w, at + 8, size, 2097152 + 46272, 8) != 0:
            bit = 8
            target = 2097152 + 20480
        elif argument_equal(s, w, at + 8, size, 2097152 + 46336, 17) != 0:
            bit = 16
        elif argument_equal(s, w, at + 8, size, 2097152 + 46464, 9) != 0:
            bit = 32
            target = 2097152 + 57344
        elif argument_equal(s, w, at + 8, size, 2097152 + 46528, 16) != 0:
            bit = 64
        if bit == 0 or mask & bit != 0:
            return 0
        mask = mask | bit
        at = at + 9 + size
        if at + 8 > 65536:
            return 0
        size = uint(s, at, 8)
        if size == 0 or size > 4095 or at + 9 + size > 65536:
            return 0
        if bit == 16:
            if size > 6:
                return 0
            number = 0
            i = 0
            while i < size:
                ch = byte(s, at + 8 + i)
                if ch < 48 or ch > 57:
                    return 0
                number = number * 10 + ch - 48
                i = i + 1
            if number == 0 or number > 604800:
                return 0
            put(w, 2097152 + 224, number)
        elif bit == 64:
            if size != 64:
                return 0
            i = 0
            value = 0
            while i < 64:
                digit = hexval(byte(s, at + 8 + i))
                if digit > 15:
                    return 0
                if i & 1 == 0:
                    value = digit * 16
                else:
                    store(w, 2097152 + 1024 + (i >> 1), value + digit)
                i = i + 1
        else:
            if bit == 32 and byte(s, at + 8) != 47:
                return 0
            copy(s, w, target, at + 8, size)
            store(w, target + size, 0)
        at = at + 9 + size
        index = index + 2
    if mask & 103 != 103 or split_output(w) == 0:
        return 0
    i = 0
    while i < 4:
        nonzero = 0
        j = 0
        while j < 32:
            nonzero = nonzero | byte(s, 16 + i * 32 + j)
            j = j + 1
        if nonzero == 0:
            return 0
        i = i + 1
    copy(s, w, 2097152 + 512, 16, 128)
    return 1
'''

REQUEST = r'''def request(o: mutbuf, w: mutbuf) -> u64:
    at = 33554432
    namesize = get(w, 2097152 + 216)
    inventorysize = get(w, 2097152 + 200)
    size = 288 + namesize + inventorysize + 64
    if size > 1048576:
        return 0
    put(o, at, OWNER_MAGIC)
    put(o, at + 8, get(w, 2097152 + 272))
    put(o, at + 16, get(w, 2097152 + 16))
    put(o, at + 24, get(w, 2097152 + 24))
    put(o, at + 32, get(w, 2097152 + 32))
    put(o, at + 40, get(w, 2097152 + 40))
    put(o, at + 48, get(w, 2097152 + 88))
    put(o, at + 56, get(w, 2097152 + 96))
    put(o, at + 64, get(w, 2097152 + 104))
    put(o, at + 72, get(w, 2097152 + 112))
    put(o, at + 80, get(w, 2097152 + 120))
    put(o, at + 88, get(w, 2097152 + 48))
    put(o, at + 96, get(w, 2097152 + 56))
    put(o, at + 104, namesize)
    put(o, at + 112, inventorysize)
    put(o, at + 120, 0)
    copy_between(w, o, at + 128, 2097152 + 800, 160)
    copy_between(w, o, at + 288, 2097152 + 40960, namesize)
    copyw(o, at + 288 + namesize, 16777216, inventorysize)
    trailer = at + 288 + namesize + inventorysize
    put(o, trailer, get(w, 2097152 + 320))
    put(o, trailer + 8, get(w, 2097152 + 328))
    copy_between(w, o, trailer + 16, 2097152 + 960, 32)
    put(o, trailer + 48, get(w, 2097152 + 336))
    put(o, trailer + 56, 0)
    put(w, 2097152 + 192, size)
    return 1
'''.replace('OWNER_MAGIC', str(OWNER_MAGIC))


def entry_constants():
    lines = ['def entry_constants(w: mutbuf) -> u64:',
             '    put(w, 2097152 + 224, 3600)']
    data = {
        20480: b'.', 41472: b'.hia-wheel-', 45056: b'/proc/self/exe',
        **{45120 + i * 64: n.encode('ascii') for i, n in enumerate(PROGRAMS)},
        45696: b'stage', 45760: b'work', 45824: b'hia-wheel-request',
        45888: b'hia-wheel-input', 45952: b'', 46080: b'--output',
        46144: b'--compiler', 46208: b'--cold-report', 46272: b'--source',
        46336: b'--timeout-seconds', 46400: b'--help', 46464: b'--package',
        46528: b'--package-sha256', 48000: HELP,
    }
    for offset, raw in sorted(data.items()):
        raw += b'\0'
        for start in range(0, len(raw), 8):
            part = raw[start:start + 8]
            if len(part) == 8:
                lines.append(f'    put(w, {2097152 + offset + start}, {int.from_bytes(part, "little")})')
            else:
                lines.extend(f'    store(w, {2097152 + offset + start + i}, {ch})' for i, ch in enumerate(part))
    lines += ['    return 0', '']
    return '\n'.join(lines)


def policy_source():
    if sha256(Path(base.__file__).read_bytes()).hexdigest() != BASE_GENERATOR_SHA256:
        raise ValueError('native wheel entry requires its reviewed release entry predecessor')
    source = base.POLICY_SOURCE
    for name, replacement in (
        ('input_phase', INPUT_PHASE), ('open_input', OPEN_INPUT),
        ('inherit', INHERIT), ('arguments', ARGUMENTS), ('request', REQUEST),
        ('entry_constants', entry_constants()),
    ):
        source = replace_function(source, name, replacement)
    source = replace_once(source,
        'if get(w, 2097152 + 176) < 10:\n            return inherit(o, w)',
        'if get(w, 2097152 + 176) < 12:\n            return inherit(o, w)')
    source = replace_once(source,
        '        if status & 127 == 0:\n            return finish(o, w, status >> 8 & 255)\n',
        '        if status & 127 == 0:\n'
        '            code = status >> 8 & 255\n'
        '            if code != 0:\n'
        '                return finish(o, w, code)\n'
        '            put(w, 2097152 + 352, 1)\n'
        '            put(w, 2097152 + 176, 6)\n'
        '            return open_input(o, w)\n')
    source = replace_once(source,
        '    if phase == 900:\n',
        '    if phase == 81:\n'
        '        if failed(r):\n'
        '            return finish(o, w, 74)\n'
        '        return finish(o, w, 0)\n'
        '    if phase == 900:\n')
    source = replace_once(source,
        'return call(o, w, 900, 1, 1, 2097152 + 48000, 118, 0, 0, 0, 12)',
        f'return call(o, w, 900, 1, 1, 2097152 + 48000, {len(HELP)}, 0, 0, 0, 12)')
    return source


POLICY_SOURCE = policy_source()


def render():
    with tempfile.TemporaryDirectory(prefix='hia-native-wheel-entry-author-') as directory:
        outputs, metadata = base._render(Path(directory), policy_source=POLICY_SOURCE,
            module_prefix='native_wheel_entry',
            adapter_source=ROOT / 'tools/hia_release_build_entry_syscalls.S')
    metadata.update(owner_request='HIAWOWN1', package_limit=PACKAGE_LIMIT,
                    package_stream_chunk_bytes=65536, owner_programs=list(PROGRAMS),
                    package_captured_in_request=False, final_original_package_recheck_required=True)
    return outputs, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    outputs, metadata = render()
    for module, text in outputs.items():
        path = ROOT / 'examples/hia_bootstrap' / (module + '.hepta')
        if args.check:
            if path.read_text() != text:
                raise SystemExit('native wheel entry source differs: ' + module)
        else:
            path.write_text(text)
    print(json.dumps(metadata, sort_keys=True))


if __name__ == '__main__':
    main()
