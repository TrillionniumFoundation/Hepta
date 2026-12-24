"""Author the HIA source-bundle driver and self-contained ELF packer.

The generator and GNU assembler are bootstrap authoring tools. Produced ELFs
execute only the checked HIA policy/compiler/packer and fixed syscall transport.
"""
from __future__ import annotations

from pathlib import Path
import struct
import subprocess
import tempfile

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_MAGIC = int.from_bytes(b'HIAREL01', 'little')
PACK_MAGIC = int.from_bytes(b'HIASBL01', 'little')
WIRE_LIMIT = 64 << 20
IMAGE_LIMIT = 1 << 20
# Same source/result/workspace bounds as qualify_hia_selfhost.compile_stage.
# This component does not extend the compiler's supported language or limits.
COMPILER_WORK_BYTES = 1 << 20
IMAGE_AT = 65536
POLICY_WORK_BYTES = IMAGE_AT + IMAGE_LIMIT
ROLE_NAMES = ('source_build_policy.hepta', 'selfhost.hepta', 'source_build_packer.hepta')
LAYOUT = {'ARGS': 0, 'WORK': 4096}
LAYOUT['COMPWORK'] = LAYOUT['WORK'] + POLICY_WORK_BYTES
LAYOUT['FRAME'] = LAYOUT['COMPWORK'] + COMPILER_WORK_BYTES
LAYOUT['FRAME_CAP'] = 3 * IMAGE_LIMIT + 4096
LAYOUT['OUT'] = LAYOUT['FRAME'] + LAYOUT['FRAME_CAP']
LAYOUT['WIRE'] = LAYOUT['OUT'] + WIRE_LIMIT
LAYOUT['WIRE_CAP'] = WIRE_LIMIT + 4096
LAYOUT['MAPSIZE'] = LAYOUT['WIRE'] + LAYOUT['WIRE_CAP']

POLICY = '''def policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < POLICY_WORK_BYTES:
        return 16
    if get(w, 16) == 255:
        return 16
    phase = get(w, 0)
    if phase == 0:
        if get(w, 16) != 0:
            return bad(w, 16)
        return arguments(s, w)
    if phase == 1:
        if get(w, 16) != 1:
            return bad(w, 16)
        return admit(s, o, w)
    if length(s) != get(w, 40):
        return bad(w, 16)
    if phase == 2:
        return select(s, w)
    if phase == 3:
        return consume(s, o, w)
    if phase == 4:
        return frame(s, o, w)
    if phase == 5:
        if get(w, 16) != 8:
            return bad(w, 16)
        expected = TEMPLATE_SIZE + get(w, 312) + get(w, 328) + get(w, 344)
        if get(w, 72) != expected or expected > length(o) or expected > 67108864:
            return bad(w, 18)
        put(w, 88, expected)
        put(w, 16, 7)
        return 0
    return bad(w, 16)

def arguments(s:readbuf, w:mutbuf) -> u32:
    if length(s) < 16 or uint(s, 0, 8) != 1:
        return bad(w, 16)
    n = uint(s, 8, 8)
    if n > 16 or length(s) != 16 + n:
        return bad(w, 16)
    op = 0
    if n == 5 and uint(s, 16, 5) == BUILD_WORD:
        op = 1
    if n == 4 and uint(s, 16, 4) == PACK_WORD:
        op = 2
    if op == 0:
        return bad(w, 16)
    put(w, 8, op)
    put(w, 16, 1)
    return 0

def admit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 24 or length(s) > 67108864:
        return bad(w, 16)
    if uint(s, 0, 8) != BUNDLE_MAGIC or uint(s, 16, 8) != 0:
        return bad(w, 16)
    count = uint(s, 8, 8)
    op = get(w, 8)
    if count == 0 or count > 128:
        return bad(w, 16)
    if op == 2 and count != 3 and count != 6:
        return bad(w, 16)
    at = 24
    i = 0
    bits = 0
    while i < count:
        if at > length(s) or length(s) - at < 24:
            return bad(w, 16)
        n = uint(s, at, 8)
        mode = uint(s, at + 8, 8)
        size = uint(s, at + 16, 8)
        if n == 0 or n > 127 or mode != 256 or size == 0 or size > 1048576:
            return bad(w, 16)
        at = at + 24
        if n > length(s) - at:
            return bad(w, 16)
        j = 0
        while j < n:
            v = byte(s, at + j)
            if alnum(v) == 0:
                if j == 0 or v != 46 and v != 45 and v != 95:
                    return bad(w, 16)
            j = j + 1
        if op == 1:
            if n < 7 or n > 123 or uint(s, at + n - 6, 6) != SUFFIX_WORD:
                return bad(w, 16)
        j = 0
        while j < i:
            row = 4096 + j * 40
            if get(w, row + 8) == n:
                k = 0
                same = 1
                while k < n:
                    if byte(s, at + k) != byte(s, get(w, row) + k):
                        same = 0
                    k = k + 1
                if same == 1:
                    return bad(w, 16)
            j = j + 1
        row = 4096 + i * 40
        put(w, row, at)
        put(w, row + 8, n)
        if op == 2:
            which = role(s, at, n)
            if which == 0:
                return bad(w, 16)
            which = which - 1
            bits = bits | (1 << which)
            put(w, 256 + which * 16, at + n)
            put(w, 264 + which * 16, size)
        at = at + n
        if size > length(s) - at:
            return bad(w, 16)
        put(w, row + 16, at)
        put(w, row + 24, size)
        at = at + size
        i = i + 1
    if at != length(s):
        return bad(w, 16)
    if op == 2:
        if count == 3 and bits != 56 or count == 6 and bits != 63:
            return bad(w, 16)
        put(w, 16, 5)
    else:
        if length(o) < 24:
            return bad(w, 17)
        write(o, 0, BUNDLE_MAGIC, 8)
        write(o, 8, count * 2, 8)
        write(o, 16, 0, 8)
        put(w, 16, 2)
    put(w, 24, count)
    put(w, 32, 0)
    put(w, 40, length(s))
    put(w, 48, 24)
    return 0

def select(s:readbuf, w:mutbuf) -> u32:
    op = get(w, 8)
    index = get(w, 32)
    if op == 1:
        if get(w, 16) != 2 or index > get(w, 24):
            return bad(w, 16)
        if index == get(w, 24):
            put(w, 88, get(w, 48))
            put(w, 16, 7)
            return 3
        row = 4096 + index * 40
        put(w, 56, get(w, row + 16))
        put(w, 64, get(w, row + 24))
    else:
        if get(w, 16) != 5 or index > 3:
            return bad(w, 16)
        if get(w, 24) == 3 or index == 3:
            put(w, 16, 6)
            return 2
        put(w, 56, get(w, 256 + index * 16))
        put(w, 64, get(w, 264 + index * 16))
    if get(w, 56) > length(s) or get(w, 64) > length(s) - get(w, 56):
        return bad(w, 16)
    put(w, 16, 3)
    return 1

def consume(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if get(w, 16) != 3:
        return bad(w, 16)
    size = get(w, 72)
    if size == 0 or size > 1048576:
        return bad(w, 18)
    index = get(w, 32)
    if get(w, 8) == 2:
        if index >= 3 or get(w, 264 + (index + 3) * 16) != size:
            return bad(w, 19)
        source = get(w, 256 + (index + 3) * 16)
        if source > length(s) or size > length(s) - source:
            return bad(w, 16)
        i = 0
        while i < size:
            if byte(s, source + i) != byte(w, 65536 + i):
                return bad(w, 19)
            i = i + 1
        put(w, 16, 5)
    else:
        if index >= get(w, 24) or index >= 128:
            return bad(w, 16)
        row = 4096 + index * 40
        n = get(w, row + 8)
        source = get(w, row + 16)
        source_size = get(w, row + 24)
        at = get(w, 48)
        need = 52 + n * 2 + source_size + size
        if at > length(o) or need > length(o) - at or at > 67108864 or need > 67108864 - at:
            return bad(w, 17)
        write(o, at, n, 8)
        write(o, at + 8, 256, 8)
        write(o, at + 16, source_size, 8)
        copy_bytes(s, o, get(w, row), at + 24, n)
        at = at + 24 + n
        copy_bytes(s, o, source, at, source_size)
        at = at + source_size
        write(o, at, n + 4, 8)
        write(o, at + 8, 256, 8)
        write(o, at + 16, size, 8)
        copy_bytes(s, o, get(w, row), at + 24, n)
        write(o, at + 24 + n, IMAGE_SUFFIX_WORD, 4)
        at = at + 28 + n
        i = 0
        while i < size:
            store(o, at + i, byte(w, 65536 + i))
            i = i + 1
        put(w, 48, at + size)
        put(w, 16, 2)
    put(w, 32, index + 1)
    return 0

def frame(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if get(w, 16) != 6:
        return bad(w, 16)
    size = 32 + get(w, 312) + get(w, 328) + get(w, 344)
    if size > length(o):
        return bad(w, 17)
    write(o, 0, PACK_MAGIC, 8)
    at = 32
    i = 0
    while i < 3:
        source = get(w, 304 + i * 16)
        n = get(w, 312 + i * 16)
        if n == 0 or n > 1048576 or source > length(s) or n > length(s) - source:
            return bad(w, 16)
        write(o, 8 + i * 8, n, 8)
        copy_bytes(s, o, source, at, n)
        at = at + n
        i = i + 1
    put(w, 80, at)
    put(w, 16, 8)
    return 0

def bad(w:mutbuf, code:u32) -> u32:
    put(w, 16, 255)
    return code

ROLE_FUNCTION

def alnum(v:u64) -> u64:
    if v >= 48 and v <= 57 or v >= 65 and v <= 90 or v >= 97 and v <= 122:
        return 1
    return 0

def copy_bytes(s:readbuf, o:mutbuf, source:u64, target:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, target + i, byte(s, source + i))
        i = i + 1
    return 0

def uint(s:readbuf, at:u64, n:u64) -> u64:
    v = 0
    i = 0
    while i < n:
        v = v | byte(s, at + i) << (i * 8)
        i = i + 1
    return v

def get(w:mutbuf, at:u64) -> u64:
    v = 0
    i = 0
    while i < 8:
        v = v | byte(w, at + i) << (i * 8)
        i = i + 1
    return v

def put(w:mutbuf, at:u64, v:u64) -> u64:
    return write(w, at, v, 8)

def write(o:mutbuf, at:u64, v:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, at + i, v >> (i * 8) & 255)
        i = i + 1
    return 0
'''


def template(*, native_v2=False, observation=None):
    if type(native_v2) is not bool:
        raise ValueError('source-build template profile must be explicit')
    source = ((ROOT / 'tools/hia_source_build_syscalls.S').read_text()
              if observation is None else observation.assembly_source())
    constants = {**LAYOUT, 'LIMIT': WIRE_LIMIT, 'IMAGE_LIMIT': IMAGE_LIMIT,
                 'WORK_BYTES': POLICY_WORK_BYTES, 'COMPILER_WORK_BYTES': COMPILER_WORK_BYTES,
                 'IMAGE_AT': IMAGE_AT}
    if native_v2:
        constants['HIA_SOURCE_V2'] = 1
    source = '\n'.join(f'.equ {k},{v}' for k, v in constants.items()) + '\n' + source
    with tempfile.TemporaryDirectory(prefix='hia-source-build-template-') as directory:
        folder = Path(directory)
        asm, obj, raw = folder/'adapter.S', folder/'adapter.o', folder/'adapter.bin'
        asm.write_text(source)
        run = subprocess.run if observation is None else observation.run
        check_output = subprocess.check_output if observation is None else observation.check_output
        run(['as', '--64', str(asm), '-o', str(obj)], check=True, capture_output=True)
        run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(raw)], check=True, capture_output=True)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in check_output(['nm', '-n', str(obj)], text=True).splitlines())}
        if 'R_X86_64' in check_output(['objdump', '-r', str(obj)], text=True):
            raise ValueError('unresolved source-build syscall relocation')
        code = raw.read_bytes()
    header = (b'\x7fELF\x02\x01\x01' + bytes(9)
              + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    keys = ('policy_initial_hole', 'policy_hole', 'compiler_hole', 'packer_hole')
    if native_v2:
        keys = ('policy_initial_hole', 'policy_hole', 'assembly_hole', 'compiler_hole', 'packer_hole')
    result = header + code, {key: 176 + symbols[key] for key in keys}
    if observation is not None:
        observation.template_complete(native_v2, source, *result)
    return result

def policy_source(*, observation=None):
    roles = ['def role(s:readbuf, at:u64, n:u64) -> u64:']
    for index, name in enumerate((*ROLE_NAMES, *(n + '.bin' for n in ROLE_NAMES)), 1):
        raw = name.encode('ascii')
        terms = [f'n == {len(raw)}']
        terms += [f'uint(s, at + {at}, {len(raw[at:at+8])}) == {int.from_bytes(raw[at:at+8], "little")}'
                  for at in range(0, len(raw), 8)]
        roles += ['    if ' + ' and '.join(terms) + ':', f'        return {index}']
    roles += ['    return 0']
    source = POLICY.replace('ROLE_FUNCTION', '\n'.join(roles))
    values = {'POLICY_WORK_BYTES': POLICY_WORK_BYTES, 'TEMPLATE_SIZE': len(template(observation=observation)[0]),
              'BUNDLE_MAGIC': BUNDLE_MAGIC, 'PACK_MAGIC': PACK_MAGIC,
              'BUILD_WORD': int.from_bytes(b'build', 'little'), 'PACK_WORD': int.from_bytes(b'pack', 'little'),
              'SUFFIX_WORD': int.from_bytes(b'.hepta', 'little'),
              'IMAGE_SUFFIX_WORD': int.from_bytes(b'.bin', 'little')}
    # Replace longer tokens first because IMAGE_SUFFIX_WORD contains SUFFIX_WORD.
    for key in sorted(values, key=len, reverse=True):
        source = source.replace(key, str(values[key]))
    return source


def packer_source(*, observation=None):
    prefix, holes = template(observation=observation)
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 35 or length(s) > {32 + 3 * IMAGE_LIMIT}:
        return 4294967295
    if uint(s, 0, 8) != {PACK_MAGIC}:
        return 4294967295
    policy = uint(s, 8, 8)
    compiler = uint(s, 16, 8)
    packer = uint(s, 24, 8)
    if policy == 0 or compiler == 0 or packer == 0 or policy > 1048576 or compiler > 1048576 or packer > 1048576:
        return 4294967295
    if length(s) != 32 + policy + compiler + packer:
        return 4294967295
    size = {len(prefix)} + policy + compiler + packer
    if length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at+8]
        source += f'    write(o, {at}, {int.from_bytes(chunk, "little")}, {len(chunk)})\n'
    source += '    write(o, 96, size, 8)\n    write(o, 104, size, 8)\n'
    for name, at in holes.items():
        target = str(len(prefix))
        if name in ('compiler_hole', 'packer_hole'):
            target += ' + policy'
        if name == 'packer_hole':
            target += ' + compiler'
        source += f'    write(o, {at}, {target} - {at + 4}, 4)\n'
    source += f'    copy_bytes(s, o, 32, {len(prefix)}, policy + compiler + packer)\n    return size\n'
    helpers = POLICY[POLICY.index('\ndef copy_bytes('):]
    return source + helpers

# This explicit bootstrap-author profile leaves ROLE_NAMES, PACK_MAGIC and
# the default three-role source builder unchanged. Its generated sources are
# recovered from original CI before any runtime or package registry uses them.
V2_ROLE_NAMES = (
    'source_build_v2_policy.hepta', 'assembly_v2_frontend.hepta',
    'selfhost.hepta', 'source_build_v2_packer.hepta',
)
V2_PACK_MAGIC = int.from_bytes(b'HIASBL02', 'little')
V2_SOURCE_NAMES = ('source_build_v2_policy', 'source_build_v2_packer')
V2_CAPTURE_SCHEMA = 'hepta.hia.source-build-v2-author-capture.v1'
V2_INPUT_SCHEMA = 'hepta.hia.source-build-v2-author-inputs.v1'
V2_READY_SCHEMA = 'hepta.hia.source-build-v2-author-ready.v1'
V2_SUCCESS_NAME = 'SOURCE_BUILD_V2_GENERATION.json'
V2_FAILURE_NAME = 'SOURCE_BUILD_V2_GENERATION_FAILURE.json'
V2_INPUT_NAME = 'INPUT_SOURCE_MANIFEST.json'
V2_FAILURE_RESERVE = 4096
V2_SELF = 'tools/generate_hia_source_build.py'
V2_SYSCALLS = 'tools/hia_source_build_syscalls.S'
V2_CUSTODY = 'tools/capture_hia_agent_journal_generation.py'
V2_WORKFLOW = '.github/workflows/hia-core.yml'
V2_TOOL_NAMES = ('as', 'objcopy', 'nm', 'objdump')
V2_DEFAULT_SOURCE_PATHS = tuple('examples/hia_bootstrap/' + name
                                for name in (ROLE_NAMES[0], ROLE_NAMES[2]))


def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('source-build v2 policy anchor is not unique')
    return source.replace(before, after, 1)


def policy_source_v2(*, observation=None):
    source = POLICY
    replacements = (
        ('expected = TEMPLATE_SIZE + get(w, 312) + get(w, 328) + get(w, 344)',
         'expected = TEMPLATE_SIZE + get(w, 328) + get(w, 344) + get(w, 360) + get(w, 376)'),
        ('if op == 2 and count != 3 and count != 6:',
         'if op == 2 and count != 4 and count != 8:'),
        ('if count == 3 and bits != 56 or count == 6 and bits != 63:',
         'if count == 4 and bits != 240 or count == 8 and bits != 255:'),
        ('if get(w, 16) != 5 or index > 3:',
         'if get(w, 16) != 5 or index > 4:'),
        ('if get(w, 24) == 3 or index == 3:',
         'if get(w, 24) == 4 or index == 4:'),
        ('if index >= 3 or get(w, 264 + (index + 3) * 16) != size:',
         'if index >= 4 or get(w, 264 + (index + 4) * 16) != size:'),
        ('source = get(w, 256 + (index + 3) * 16)',
         'source = get(w, 256 + (index + 4) * 16)'),
        ('size = 32 + get(w, 312) + get(w, 328) + get(w, 344)\n    if size > length(o):',
         'size = 40 + get(w, 328) + get(w, 344) + get(w, 360) + get(w, 376)\n'
         '    if size > length(o) or size > FRAME_CAP:'),
        ('at = 32\n    i = 0\n    while i < 3:\n'
         '        source = get(w, 304 + i * 16)\n        n = get(w, 312 + i * 16)',
         'at = 40\n    i = 0\n    while i < 4:\n'
         '        source = get(w, 320 + i * 16)\n        n = get(w, 328 + i * 16)'),
    )
    for before, after in replacements:
        source = _replace_once(source, before, after)
    roles = ['def role(s:readbuf, at:u64, n:u64) -> u64:']
    for index, name in enumerate((*V2_ROLE_NAMES, *(n + '.bin' for n in V2_ROLE_NAMES)), 1):
        raw = name.encode('ascii')
        terms = [f'n == {len(raw)}']
        terms += [f'uint(s, at + {at}, {len(raw[at:at+8])}) == {int.from_bytes(raw[at:at+8], "little")}'
                  for at in range(0, len(raw), 8)]
        roles += ['    if ' + ' and '.join(terms) + ':', f'        return {index}']
    roles += ['    return 0']
    source = _replace_once(source, 'ROLE_FUNCTION', '\n'.join(roles))
    prefix, _ = template(native_v2=True, observation=observation)
    values = {'POLICY_WORK_BYTES': POLICY_WORK_BYTES, 'TEMPLATE_SIZE': len(prefix),
              'BUNDLE_MAGIC': BUNDLE_MAGIC, 'PACK_MAGIC': V2_PACK_MAGIC,
              'FRAME_CAP': LAYOUT['FRAME_CAP'],
              'BUILD_WORD': int.from_bytes(b'build', 'little'), 'PACK_WORD': int.from_bytes(b'pack', 'little'),
              'SUFFIX_WORD': int.from_bytes(b'.hepta', 'little'),
              'IMAGE_SUFFIX_WORD': int.from_bytes(b'.bin', 'little')}
    for key in sorted(values, key=len, reverse=True):
        source = source.replace(key, str(values[key]))
    return source


def packer_source_v2(*, observation=None):
    prefix, holes = template(native_v2=True, observation=observation)
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 44 or length(s) > {LAYOUT['FRAME_CAP']}:
        return 4294967295
    if uint(s, 0, 8) != {V2_PACK_MAGIC}:
        return 4294967295
    policy = uint(s, 8, 8)
    assembly = uint(s, 16, 8)
    compiler = uint(s, 24, 8)
    packer = uint(s, 32, 8)
    if policy == 0 or assembly == 0 or compiler == 0 or packer == 0:
        return 4294967295
    if policy > 1048576 or assembly > 1048576 or compiler > 1048576 or packer > 1048576:
        return 4294967295
    if length(s) != 40 + policy + assembly + compiler + packer:
        return 4294967295
    size = {len(prefix)} + policy + assembly + compiler + packer
    if length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at+8]
        source += f'    write(o, {at}, {int.from_bytes(chunk, "little")}, {len(chunk)})\n'
    source += '    write(o, 96, size, 8)\n    write(o, 104, size, 8)\n'
    for name, at in holes.items():
        target = str(len(prefix))
        if name in ('assembly_hole', 'compiler_hole', 'packer_hole'):
            target += ' + policy'
        if name in ('compiler_hole', 'packer_hole'):
            target += ' + assembly'
        if name == 'packer_hole':
            target += ' + compiler'
        source += f'    write(o, {at}, {target} - {at + 4}, 4)\n'
    source += (f'    copy_bytes(s, o, 40, {len(prefix)}, policy + assembly + compiler + packer)\n'
               '    return size\n')
    return source + POLICY[POLICY.index('\ndef copy_bytes('):]


class _TemplateObservation:
    """Observe the existing bootstrap calls; never run a second tool for version discovery."""

    def __init__(self, root, custody, sources, toolchain):
        self.root, self.custody = root, custody
        self.sources, self.toolchain = sources, toolchain
        self.calls, self.templates = [], []
        self.completed_calls = 0

    def assembly_source(self):
        record = self.sources[V2_SYSCALLS]
        raw, identity = self.custody.capture_regular(
            self.root / V2_SYSCALLS, record['limit'], record['stamp'])
        self.custody.require(identity == record['stamp']
                             and self.custody.pin(raw) == record['pin'],
                             'source-build syscall source changed before template authoring')
        # Match Path.read_text() universal-newline decoding used by the default author.
        return raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')

    def _recheck_tool(self, name):
        record = self.toolchain[name]
        raw, identity = self.custody.capture_regular(
            Path(record['path']), record['limit'], record['stamp'])
        self.custody.require(identity == record['stamp']
                             and self.custody.pin(raw) == record['pin'],
                             'source-build bootstrap tool changed: ' + name)

    def _command(self, arguments):
        self.custody.require(type(arguments) is list and arguments
                             and arguments[0] in V2_TOOL_NAMES
                             and all(type(value) is str for value in arguments)
                             and len(self.calls) < 16,
                             'source-build bootstrap command is outside the original bounded calls')
        name = arguments[0]
        self._recheck_tool(name)
        return name, [self.toolchain[name]['path'], *arguments[1:]]

    def run(self, arguments, *, check, capture_output):
        self.custody.require(check is True and capture_output is True,
                             'original bootstrap run flags changed')
        name, command = self._command(arguments)
        record = {'tool': name, 'argv': command, 'mode': 'run', 'completed': False}
        self.calls.append(record)
        try:
            result = subprocess.run(command, check=check, capture_output=capture_output)
            record.update(completed=True, returncode=result.returncode,
                          stdout=self.custody.pin(result.stdout),
                          stderr=self.custody.pin(result.stderr))
            return result
        finally:
            self._recheck_tool(name)

    def check_output(self, arguments, *, text):
        self.custody.require(text is True, 'original bootstrap output mode changed')
        name, command = self._command(arguments)
        record = {'tool': name, 'argv': command, 'mode': 'check_output', 'completed': False}
        self.calls.append(record)
        try:
            result = subprocess.check_output(command, text=text)
            record.update(completed=True, returncode=0,
                          decoded_stdout=self.custody.pin(result.encode('utf-8')))
            return result
        finally:
            self._recheck_tool(name)

    def template_complete(self, native_v2, source, prefix, holes):
        calls = self.calls[self.completed_calls:]
        expected_holes = {'policy_initial_hole', 'policy_hole', 'compiler_hole', 'packer_hole'}
        if native_v2:
            expected_holes.add('assembly_hole')
        self.custody.require(type(native_v2) is bool and len(self.templates) < 4
                             and [row['tool'] for row in calls] == list(V2_TOOL_NAMES)
                             and all(row['completed'] is True for row in calls)
                             and set(holes) == expected_holes
                             and all(type(at) is int and 176 <= at <= len(prefix) - 4
                                     for at in holes.values()),
                             'original template command sequence or complete holes differ')
        self.templates.append({
            'profile': 'explicit-native-v2' if native_v2 else 'default-v1',
            'assembler_input': self.custody.pin(source.encode('utf-8')),
            'prefix': self.custody.pin(prefix), 'holes': holes,
            'tool_call_start': self.completed_calls, 'tool_call_count': len(calls),
        })
        self.completed_calls = len(self.calls)
        self.assembly_source()

    def recheck(self):
        for name in self.toolchain:
            self._recheck_tool(name)


def _v2_input_domain(custody, support_raw):
    import json
    import re

    support = json.loads(support_raw, object_pairs_hook=custody.unique,
                         parse_constant=custody.reject_constant)
    custody.require(type(support) is dict
                    and support.get('schema') == 'hepta.hia.selfhost-core-support.v1'
                    and support.get('profile') == custody.PROFILE,
                    'source-build input support schema or profile differs')
    identity = support.get('source_identity')
    custody.require(type(identity) is dict and type(identity.get('files')) is dict,
                    'source-build support input inventory is absent')
    files = identity['files']
    required = {V2_SELF, V2_SYSCALLS, V2_CUSTODY, V2_WORKFLOW, *V2_DEFAULT_SOURCE_PATHS,
                'hepta/hia_agent_assembly.py', 'tools/generate_hia_artifact_publication.py'}
    custody.require(0 < len(files) <= custody.MEMBER_COUNT_LIMIT and required <= set(files),
                    'source-build input domain omits an actual author input')
    for name, digest in files.items():
        custody.relative_path(name)
        custody.require(type(digest) is str and re.fullmatch(r'[0-9a-f]{64}', digest),
                        'source-build support input digest differs')
    inputs = tuple(sorted({name for name in files
                           if name.endswith('.py') and name.startswith(('hepta/', 'tools/'))}
                          | {V2_SYSCALLS, V2_WORKFLOW}))
    custody.require(required - set(V2_DEFAULT_SOURCE_PATHS) <= set(inputs),
                    'source-build input closure is incomplete')
    return files, inputs


def _admit_v2_evidence_group(custody, group):
    custody.require(type(group) is dict and set(group) == {
                        *(name + '.hepta' for name in V2_SOURCE_NAMES),
                        V2_INPUT_NAME, V2_SUCCESS_NAME}
                    and all(type(raw) is bytes and 0 < len(raw) <= custody.MEMBER_LIMIT
                            for raw in group.values())
                    and sum(map(len, group.values())) + V2_FAILURE_RESERVE
                    <= custody.RETAINED_TOTAL_LIMIT,
                    'complete source-build evidence group exceeds its existing joint bounds')


def capture_v2_sources(output, *, root=None, context=None):
    """Generate both new sources in the original author call, then retain one bounded group."""
    import os
    import shutil
    import stat
    import sys

    from tools import capture_hia_agent_journal_generation as custody

    source_root = ROOT if root is None else Path(root)
    source_root = Path(os.path.abspath(source_root))
    output = Path(os.path.abspath(output))
    context = custody.observed_context(os.environ if context is None else context)
    custody.unaliased(source_root)
    custody.unaliased(output)
    custody.require(source_root == Path(os.path.abspath(ROOT)) and source_root.is_dir()
                    and not output.is_relative_to(source_root),
                    'source-build generation evidence must be outside its exact original source tree')
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    retained, retained_identities, observations, toolchain = {}, {}, {}, {}
    stage = 'admit-inputs'
    observation = None
    try:
        support_raw, support_stamp = custody.capture_regular(
            source_root / custody.SUPPORT, custody.MEMBER_LIMIT)
        files, inputs = _v2_input_domain(custody, support_raw)
        admitted, total = {}, len(support_raw)
        # Complete source and executable-size admission precedes their body reads.
        for name in (*inputs, *V2_DEFAULT_SOURCE_PATHS):
            path = source_root / name
            custody.unaliased(path)
            info = path.lstat()
            custody.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                            and 0 <= info.st_size <= custody.SOURCE_LIMIT,
                            'source-build original input exceeds its custody or byte bound')
            total += info.st_size
            admitted[name] = custody.stamp(info)
        for name in (*V2_TOOL_NAMES, 'python'):
            resolved = sys.executable if name == 'python' else shutil.which(name)
            custody.require(type(resolved) is str and resolved,
                            'source-build bootstrap executable is unavailable: ' + name)
            executable = Path(resolved).resolve(strict=True)
            custody.unaliased(executable)
            info = executable.lstat()
            custody.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                            and 0 < info.st_size <= custody.SOURCE_LIMIT,
                            'source-build executable exceeds its custody or byte bound')
            total += info.st_size
            toolchain[name] = {
                'path': str(executable), 'lookup_path': str(Path(resolved).absolute()),
                'stamp': custody.stamp(info),
                'limit': custody.SOURCE_LIMIT,
            }
        custody.require(total <= custody.INPUT_TOTAL_LIMIT,
                        'source-build complete input group exceeds its original bound')
        observations[custody.SUPPORT] = {
            'pin': custody.pin(support_raw), 'stamp': support_stamp,
            'limit': custody.MEMBER_LIMIT,
        }
        input_pins = {}
        for name in inputs:
            raw, identity = custody.capture_regular(
                source_root / name, custody.SOURCE_LIMIT, admitted[name])
            custody.require(custody.pin(raw)['sha256'] == files[name],
                            'source-build support-bound author input differs: ' + name)
            observations[name] = {
                'pin': custody.pin(raw), 'stamp': identity, 'limit': custody.SOURCE_LIMIT,
            }
            input_pins[name] = {**custody.pin(raw), 'stamp': custody.stamp_document(identity)}
        default_before = {}
        for name in V2_DEFAULT_SOURCE_PATHS:
            raw, identity = custody.capture_regular(
                source_root / name, custody.SOURCE_LIMIT, admitted[name])
            custody.require(custody.pin(raw)['sha256'] == files[name],
                            'original default source differs from its support identity')
            default_before[name] = raw
        for name, record in toolchain.items():
            raw, identity = custody.capture_regular(
                Path(record['path']), record['limit'], record['stamp'])
            record['pin'] = custody.pin(raw)
            custody.require(identity == record['stamp'], 'bootstrap executable identity changed')
        observation = _TemplateObservation(source_root, custody, observations, toolchain)
        stage = 'original-default-author'
        main(observation=observation)
        default_sources = {}
        for name, original in default_before.items():
            actual, identity = custody.capture_regular(source_root / name, custody.SOURCE_LIMIT)
            custody.require(actual == original, 'explicit capture changed an original default source')
            observations[name] = {'pin': custody.pin(actual), 'stamp': identity,
                                  'limit': custody.SOURCE_LIMIT}
            default_sources[name] = {
                'before': custody.pin(original), 'after': custody.pin(actual),
                'after_stamp': custody.stamp_document(identity), 'complete_bytes_equal': True,
            }
        stage = 'explicit-v2-author'
        generated = {}
        for name, source in (
            (V2_SOURCE_NAMES[0], policy_source_v2(observation=observation)),
            (V2_SOURCE_NAMES[1], packer_source_v2(observation=observation)),
        ):
            # Keep the original document validation and assembly renderer intact.
            generated[name + '.hepta'] = render_assembly(document(source, name)).encode('utf-8')
        custody.require([row['profile'] for row in observation.templates]
                        == ['default-v1', 'default-v1', 'explicit-native-v2', 'explicit-native-v2']
                        and len(observation.calls) == observation.completed_calls == 16,
                        'source-build actual default/v2 generation sequence differs')
        for left, right in ((0, 1), (2, 3)):
            custody.require(observation.templates[left]['prefix'] == observation.templates[right]['prefix']
                            and observation.templates[left]['holes'] == observation.templates[right]['holes'],
                            'same-profile bootstrap templates differ within the original author')
        stage = 'admit-complete-evidence'
        manifest = {
            'schema': V2_INPUT_SCHEMA, 'support': custody.pin(support_raw),
            'support_declared_member_count': len(files),
            'observation_domain': 'all support-declared hepta/tools Python plus syscall source and workflow',
            'observed_input_count': len(input_pins), 'files': input_pins,
            'default_outputs': default_sources,
            'toolchain': {
                name: {'path': row['path'], 'lookup_path': row['lookup_path'], **row['pin'],
                       'stamp': custody.stamp_document(row['stamp'])}
                for name, row in toolchain.items()
            },
            'tool_calls': observation.calls, 'templates': observation.templates,
            'ci_environment_observation': context,
            'trusted_host': {
                'python_version': sys.version, 'dynamic_linker_and_libraries_in_trusted_base': True,
                'complete_host_dependency_audit_claimed': False,
            },
            'runtime_import_trace_claimed': False,
        }
        manifest_raw = custody.encoded(manifest)
        report = {
            'schema': V2_CAPTURE_SCHEMA, 'status': 'CAPTURED_COMPLETE_ORIGINALS',
            'diagnostic_ready': True, 'qualification_granted': False,
            'scope': {
                'original_author_invoked_once': True, 'original_default_sources_preserved': True,
                'explicit_v2_sources_generated_by_original_document_and_renderer': True,
                'runtime_profile_registered': False, 'native_sourcekit_executed': False,
                'new_sources_written_to_checkout': False,
                'old_three_role_sourcekit_changed': False,
                'schema_or_catalog_capture_group_changed': False,
            },
            'required_original_count': 2,
            'generated': {
                name: {'source_path': 'examples/hia_bootstrap/' + name, **custody.pin(raw)}
                for name, raw in generated.items()
            },
            'input_manifest': {'path': V2_INPUT_NAME, **custody.pin(manifest_raw)},
            'ci_environment_observation': context,
            'input_sources_rechecked': True, 'bootstrap_tools_rechecked': True,
            'complete_originals_rechecked': True,
            'limits': {
                'member_bytes': custody.MEMBER_LIMIT, 'group_bytes': custody.RETAINED_TOTAL_LIMIT,
                'failure_receipt_reserve_bytes': V2_FAILURE_RESERVE,
                'future_native_image_bytes': IMAGE_LIMIT,
                'future_native_frame_bytes': LAYOUT['FRAME_CAP'],
                'future_bootstrap_invoke_output_bytes': IMAGE_LIMIT,
            },
            'future_runtime_admission_required': True,
            'original_cli_ready_required': True,
        }
        report_raw = custody.encoded(report)
        group = {**generated, V2_INPUT_NAME: manifest_raw, V2_SUCCESS_NAME: report_raw}
        _admit_v2_evidence_group(custody, group)
        custody.recheck_inputs(source_root, observations)
        observation.recheck()
        stage = 'retain-complete-originals'
        for name in (*generated, V2_INPUT_NAME):
            retained_identities[name] = custody.write_new(output / name, group[name])
            retained[name] = group[name]
        custody.recheck_inputs(source_root, observations)
        observation.recheck()
        custody.recheck_retained(output, retained, retained_identities)
        stage = 'publish-ready-receipt'
        retained_identities[V2_SUCCESS_NAME] = custody.write_new(output / V2_SUCCESS_NAME, report_raw)
        retained[V2_SUCCESS_NAME] = report_raw
        custody.recheck_retained(output, retained, retained_identities)
        custody.recheck_inputs(source_root, observations)
        observation.recheck()
        return report
    except BaseException as error:
        failure = {
            'schema': V2_CAPTURE_SCHEMA, 'status': 'FAILED', 'diagnostic_ready': False,
            'qualification_granted': False, 'stage': stage,
            'error_type': type(error).__name__[:128],
            'retained': {name: custody.pin(raw) for name, raw in retained.items()},
            'ci_environment_sha256': custody.pin(custody.encoded(context))['sha256'],
            'full_error_in_original_ci_log': True,
        }
        failure_raw = custody.encoded(failure)
        custody.require(len(failure_raw) <= V2_FAILURE_RESERVE,
                        'source-build failure receipt exceeds its reserved bound')
        custody.write_new(output / V2_FAILURE_NAME, failure_raw)
        raise


def cli(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-v2-sources', type=Path)
    arguments = parser.parse_args(argv)
    if arguments.capture_v2_sources is None:
        main()
    else:
        import json
        from tools.capture_hia_agent_journal_generation import encoded, pin

        report = capture_v2_sources(arguments.capture_v2_sources)
        members = {
            name: {'bytes': row['bytes'], 'sha256': row['sha256']}
            for name, row in report['generated'].items()
        }
        members[V2_INPUT_NAME] = {
            key: report['input_manifest'][key] for key in ('bytes', 'sha256')}
        members[V2_SUCCESS_NAME] = pin(encoded(report))
        if set(members) != {*(name + '.hepta' for name in V2_SOURCE_NAMES),
                            V2_INPUT_NAME, V2_SUCCESS_NAME}:
            raise ValueError('completed source-build group differs')
        print(json.dumps({
            'schema': V2_READY_SCHEMA, 'status': 'READY',
            'diagnostic_ready': True, 'qualification_granted': False,
            'complete_capture_returned': True, 'members': members,
            'ci_environment_observation': report['ci_environment_observation'],
        }, sort_keys=True, separators=(',', ':')), flush=True)




def main(*, observation=None):
    for name, source in (
        ('source_build_policy', policy_source(observation=observation)),
        ('source_build_packer', packer_source(observation=observation)),
    ):
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        path.write_text(render_assembly(document(source, name)))
        print(path.name, path.stat().st_size)


if __name__ == '__main__':
    cli()
