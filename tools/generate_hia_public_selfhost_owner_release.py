"""Author the source-bound complete public native container and release DAG.

Assembly is restricted to development-time byte authoring. Native release
uses the checked-in HIA packer and independently compares every output byte.
"""
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_native_filter import bind_adapter, elf_header
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
from hepta.hia_public_selfhost_native import (
    SCHEMA, PROFILE, TARGET, SOURCE_FILES, AUTHORITY, CONTRACT, PUBLIC_METADATA, PUBLIC_PACKER,
)

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'examples/hia_bootstrap/core_public_selfhost_owner.hepta'
PACKER = 'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta'
ADAPTER = 'tools/hia_public_selfhost_owner.S'
RECIPE = 'examples/hia_bootstrap/release_stage_public_selfhost.hiastd'
PRODUCT = 'hia-public-selfhost-native'
PRODUCT_MANIFEST = PRODUCT + '.json'
MAGIC = b'HIAPOK01'
HEADER_BYTES = 192
IMAGE_LIMIT = 1 << 20
PUBLIC_LIMIT = 2 << 20
CONTAINER_LIMIT = 8 << 20
SYMBOLS = ('owner_call_hole', 'public_address_hole', 'public_length_hole',
    'nominal_address_hole', 'nominal_length_hole', 'binding_address_hole')
SIGNATURES = (b'\xe8', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35')
MANIFEST_MAGIC = b'HIAPOM01'
SOURCE_DIGESTS_AT = 488
MANIFEST_FRAME_BYTES = SOURCE_DIGESTS_AT + 32 * len(SOURCE_FILES)


@dataclass(frozen=True)
class Field:
    kind: str
    offset: int


def manifest_template(development):
    def component(size, digest):
        return {'bytes': Field('number', size), 'sha256': Field('hex', digest)}
    return {'schema': SCHEMA, 'profile': PROFILE, 'target': TARGET,
        'executable_path': PRODUCT, 'executable_bytes': Field('number', 200),
        'executable_sha256': Field('hex', 208), 'compiler': component(64, 72),
        'source_contract_sha256': Field('hex', 104), 'source_authority_sha256': Field('hex', 136),
        'cold_report_sha256': None if development else Field('hex', 168),
        'components': {'owner': component(40, 240), 'public': component(48, 272),
            'nominal': component(56, 304)}, 'packer_sha256': Field('hex', 336),
        'public_components': {name: component(368 + i * 40, 376 + i * 40)
            for i, name in enumerate(('admission', 'frontend', 'compiler'))},
        'sources': {name: Field('hex', SOURCE_DIGESTS_AT + i * 32) for i, name in enumerate(SOURCE_FILES)}}


def emission_plan(value):
    result = []
    def literal(raw):
        if result and type(result[-1]) is bytes:
            result[-1] += raw
        else:
            result.append(raw)
    def emit(item):
        if isinstance(item, Field):
            if item.kind == 'hex':
                literal(b'"')
            result.append(item)
            if item.kind == 'hex':
                literal(b'"')
        elif type(item) is dict:
            literal(b'{')
            for index, key in enumerate(sorted(item)):
                if index:
                    literal(b',')
                literal(json.dumps(key).encode() + b':')
                emit(item[key])
            literal(b'}')
        elif type(item) in (str, int) or item is None:
            literal(json.dumps(item, ensure_ascii=False, allow_nan=False).encode())
        else:
            raise ValueError('unsupported closed public manifest field')
    emit(value)
    literal(b'\n')
    return result


def manifest_source(prefix_bytes):
    public_prefix_bytes = len(bytes.fromhex(json.loads((ROOT / PUBLIC_METADATA).read_bytes())['prefix_hex']))
    plans = [emission_plan(manifest_template(mode == 0)) for mode in (0, 1)]
    pool, literals = bytearray(), {}
    for plan in plans:
        for item in plan:
            if type(item) is bytes and item not in literals:
                literals[item] = (len(pool), len(item))
                pool.extend(item)
    padded = bytes(pool) + bytes((-len(pool)) % 8)
    maximum = max(sum(len(item) if type(item) is bytes else 64 if item.kind == 'hex' else 20
        for item in plan) for plan in plans)
    if len(padded) > 16384 or maximum > 32768:
        raise ValueError('public manifest exceeds its original finite JSON envelope')
    code = f'''def manifest(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != {MANIFEST_FRAME_BYTES} or length(o) < 32768 or length(w) < {len(padded)}:
        return 4294967295
    if read_word(s, 0) != {int.from_bytes(MANIFEST_MAGIC, 'little')} or read_word(s, 8) != 1:
        return 4294967295
    mode = read_word(s, 16)
    if mode > 1 or read_word(s, 24) != {len(SOURCE_FILES)} or read_word(s, 32) != {prefix_bytes}:
        return 4294967295
    owner = read_word(s, 40)
    public = read_word(s, 48)
    nominal = read_word(s, 56)
    compiler = read_word(s, 64)
    if owner == 0 or owner > 1048576 or public <= 176 or public > 2097152 or nominal <= 176 or nominal > 8388608 or compiler == 0 or compiler > 1048576:
        return 4294967295
    size = {prefix_bytes + 128} + owner + public + nominal
    if size > 8388608 or read_word(s, 200) != size:
        return 4294967295
    admission = read_word(s, 368)
    frontend = read_word(s, 408)
    if admission == 0 or admission > 1048576 or frontend == 0 or frontend > 1048576:
        return 4294967295
    if read_word(s, 448) != compiler or public != {public_prefix_bytes} + admission + frontend + compiler:
        return 4294967295
    if manifest_equal(s, 72, 456) == False or manifest_equal(s, 104, {SOURCE_DIGESTS_AT + 32 * SOURCE_FILES.index(CONTRACT)}) == False or manifest_equal(s, 136, {SOURCE_DIGESTS_AT + 32 * SOURCE_FILES.index(AUTHORITY)}) == False:
        return 4294967295
    nonzero = 0
    i = 0
    while i < 32:
        nonzero = nonzero | byte(s, 168 + i)
        i = i + 1
    if (mode == 0 and nonzero != 0) or (mode == 1 and nonzero == 0):
        return 4294967295
'''
    for index in range(0, len(padded), 512):
        code += f'    manifest_initialize_{index // 512}(w)\n'
    code += '    if mode == 0:\n        return manifest_render_0(s, o, w)\n    return manifest_render_1(s, o, w)\n'
    for mode, plan in enumerate(plans):
        calls = []
        for item in plan:
            if type(item) is bytes:
                at, n = literals[item]
                calls.append(f'    p = manifest_literal(w, o, p, {at}, {n})')
            elif item.kind == 'hex':
                calls.append(f'    p = manifest_digest(s, o, p, {item.offset})')
            elif item.kind == 'number':
                calls.append(f'    p = manifest_decimal(o, p, read_word(s, {item.offset}))')
            else:
                raise ValueError('unknown public manifest field')
        chunks = [calls[index:index + 20] for index in range(0, len(calls), 20)]
        code += f'\ndef manifest_render_{mode}(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    p = 0\n'
        for index in range(len(chunks)):
            code += f'    p = manifest_render_{mode}_{index}(s, o, w, p)\n'
        code += '    return p\n'
        for index, chunk in enumerate(chunks):
            code += f'\ndef manifest_render_{mode}_{index}(s:readbuf, o:mutbuf, w:mutbuf, p:u64) -> u64:\n'
            code += '\n'.join(chunk) + '\n    return p\n'
    for index in range(0, len(padded), 512):
        code += f'\ndef manifest_initialize_{index // 512}(w:mutbuf) -> u64:\n'
        for at in range(index, min(index + 512, len(padded)), 8):
            code += f'    put_word(w, {at}, {int.from_bytes(padded[at:at + 8], "little")})\n'
        code += '    return 0\n'
    code += '''
def manifest_equal(s:readbuf, left:u64, right:u64) -> bool:
    i = 0
    while i < 32:
        if byte(s, left + i) != byte(s, right + i):
            return False
        i = i + 1
    return True

def manifest_literal(w:mutbuf, o:mutbuf, at:u64, start:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o, at + i, byte(w, start + i))
        i = i + 1
    return at + n

def manifest_hex(value:u64) -> u64:
    if value < 10:
        return 48 + value
    return 87 + value

def manifest_digest(s:readbuf, o:mutbuf, at:u64, start:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(s, start + i)
        store(o, at + i * 2, manifest_hex(value >> 4))
        store(o, at + i * 2 + 1, manifest_hex(value & 15))
        i = i + 1
    return at + 64

def manifest_decimal(o:mutbuf, at:u64, value:u64) -> u64:
    position = 7
    while position > 0 and manifest_power(position) > value:
        position = position - 1
    while True:
        digit = 0
        power = manifest_power(position)
        while value >= power:
            value = value - power
            digit = digit + 1
        store(o, at, 48 + digit)
        at = at + 1
        if position == 0:
            return at
        position = position - 1
    return 0
'''
    code += '\ndef manifest_power(position:u64) -> u64:\n'
    for index in range(8):
        code += f'    if position == {index}:\n        return {10 ** index}\n'
    code += '    return 0\n'
    return code


def author_adapter(directory, source):
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = directory / 'owner.S'
    path.write_bytes(source)
    commands = (
        ('assemble', ['/usr/bin/prlimit', '--cpu=10:10', '--as=268435456:268435456',
            '--stack=8388608:8388608', '--fsize=1048576:1048576', '--core=0:0', '--',
            '/usr/bin/as', '--64', '-o', 'owner.o', 'owner.S']),
        ('relocations', ['/usr/bin/readelf', '-r', 'owner.o']),
        ('symbols', ['/usr/bin/nm', '--target=elf64-x86-64', '-n', 'owner.o']),
        ('text', ['/usr/bin/objcopy', '-O', 'binary', '-j', '.text', 'owner.o', 'owner.text.bin']),
    )
    observations = {}
    for label, command in commands:
        result = subprocess.run(command, input=b'', capture_output=True, cwd=directory,
            env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}, timeout=20)
        (directory / (label + '.stdout')).write_bytes(result.stdout)
        (directory / (label + '.stderr')).write_bytes(result.stderr)
        observations[label] = {'argv': command, 'returncode': result.returncode,
            'stdout_sha256': sha256(result.stdout).hexdigest(), 'stderr_sha256': sha256(result.stderr).hexdigest()}
        (directory / 'AUTHORING-COMMANDS.json').write_text(json.dumps(observations, indent=2) + '\n')
        result.check_returncode()
    if (directory / 'relocations.stdout').read_bytes().strip() != b'There are no relocations in this file.':
        raise ValueError('fixed owner adapter has an unresolved ELF relocation')
    symbols = {}
    for line in (directory / 'symbols.stdout').read_bytes().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] in (b'T', b't'):
            symbols[fields[2].decode('ascii')] = int(fields[0], 16)
    raw = (directory / 'owner.text.bin').read_bytes()
    holes = tuple(symbols[name] for name in SYMBOLS)
    if not raw or len(raw) >= 65536 - 176 or symbols.get('_start') != 0 or len(set(holes)) != len(SYMBOLS):
        raise ValueError('invalid fixed owner adapter size or holes')
    for hole, prefix in zip(holes, SIGNATURES, strict=True):
        if not len(prefix) <= hole <= len(raw) - 4 or raw[hole - len(prefix):hole + 4] != prefix + bytes(4):
            raise ValueError('fixed owner adapter patch is not its declared instruction')
    if path.read_bytes() != source:
        raise ValueError('fixed owner source changed while authoring')
    return raw, holes, observations


def packer_source(adapter, holes):
    prefix = elf_header() + adapter
    code = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) >= 8 and read_word(s, 0) == {int.from_bytes(MANIFEST_MAGIC, 'little')}:
        return manifest(s, o, w)
    if length(s) < {HEADER_BYTES} or length(s) > {CONTAINER_LIMIT}:
        return 4294967295
    if read_word(s, 0) != {int.from_bytes(MAGIC, 'little')} or read_word(s, 8) != 1 or read_word(s, 16) != 3:
        return 4294967295
    owner = read_word(s, 24)
    public = read_word(s, 32)
    nominal = read_word(s, 40)
    if owner == 0 or owner > {IMAGE_LIMIT} or public <= 176 or public > {PUBLIC_LIMIT} or nominal <= 176 or nominal > {CONTAINER_LIMIT}:
        return 4294967295
    if read_word(s, 48) != 0 or read_word(s, 56) != 0 or length(s) != {HEADER_BYTES} + owner + public + nominal:
        return 4294967295
    i = 0
    compiler = 0
    contract = 0
    while i < 64:
        if byte(s, 64 + i) != byte(s, 128 + i):
            return 4294967295
        if i < 32:
            compiler = compiler | byte(s, 64 + i)
        else:
            contract = contract | byte(s, 64 + i)
        i = i + 1
    if compiler == 0 or contract == 0:
        return 4294967295
    public_at = {HEADER_BYTES} + owner
    nominal_at = public_at + public
    if child(s, public_at, public, False) == False or child(s, nominal_at, nominal, True) == False:
        return 4294967295
    size = {len(prefix)} + owner + public + nominal + 128
    if size > {CONTAINER_LIMIT} or length(o) < size:
        return 4294967294
'''
    chunks = [prefix[i:i + 1024] for i in range(0, len(prefix), 1024)]
    for index in range(len(chunks)):
        code += f'    template_{index}(o)\n'
    code += '    put_word(o, 96, size)\n    put_word(o, 104, size)\n'
    patches = ('0', 'owner', None, 'owner + public', None, 'owner + public + nominal')
    for index, (hole, preceding) in enumerate(zip(holes, patches, strict=True)):
        value = 'public' if index == 2 else 'nominal' if index == 4 else f'{len(adapter) - hole - 4} + {preceding}'
        code += f'    put_four(o, {176 + hole}, {value})\n'
    code += f'''    i = {HEADER_BYTES}
    while i < length(s):
        store(o, {len(prefix)} + i - {HEADER_BYTES}, byte(s, i))
        i = i + 1
    i = 0
    while i < 128:
        store(o, size - 128 + i, byte(s, 64 + i))
        i = i + 1
    return size

def child(s:readbuf, at:u64, n:u64, complete:bool) -> bool:
    if read_word(s, at) != {int.from_bytes(b'\x7fELF\x02\x01\x01\0', 'little')} or read_word(s, at + 8) != 0:
        return False
    if read_word(s, at + 16) != {2 + (62 << 16) + (1 << 32)}:
        return False
    if read_word(s, at + 32) != 64 or read_word(s, at + 40) != 0 or read_word(s, at + 48) != {64 << 32 | 56 << 48}:
        return False
    if read_word(s, at + 64) != {1 + (5 << 32)}:
        return False
    if read_word(s, at + 72) != 0 or read_word(s, at + 80) != 4194304 or read_word(s, at + 88) != 4194304:
        return False
    if read_word(s, at + 112) != 4096:
        return False
    stack = 120
    if complete:
        if n < 232 or read_word(s, at + 24) != 4194536 or read_word(s, at + 56) != 3:
            return False
        rx = read_word(s, at + 96)
        data = read_word(s, at + 128)
        size = read_word(s, at + 152)
        if rx < 232 or rx > n or read_word(s, at + 104) != rx or data < rx or data > n or (data & 4095) != 0:
            return False
        if read_word(s, at + 120) != {1 + (6 << 32)} or read_word(s, at + 136) != 4194304 + data or read_word(s, at + 144) != 4194304 + data:
            return False
        if size == 0 or size != n - data or read_word(s, at + 160) != size or read_word(s, at + 168) != 4096:
            return False
        stack = 176
    else:
        if read_word(s, at + 24) != 4194480 or read_word(s, at + 56) != 2 or read_word(s, at + 96) != n or read_word(s, at + 104) != n:
            return False
    return stack_segment(s, at + stack)

def stack_segment(s:readbuf, at:u64) -> bool:
    if read_word(s, at) != {0x6474e551 + (6 << 32)} or read_word(s, at + 8) != 0 or read_word(s, at + 16) != 0:
        return False
    return read_word(s, at + 24) == 0 and read_word(s, at + 32) == 0 and read_word(s, at + 40) == 0 and read_word(s, at + 48) == 16
'''
    for index, chunk in enumerate(chunks):
        code += f'\ndef template_{index}(o:mutbuf) -> u64:\n'
        for at in range(0, len(chunk), 8):
            piece = chunk[at:at + 8]
            offset = index * 1024 + at
            if len(piece) == 8:
                code += f'    put_word(o, {offset}, {int.from_bytes(piece, "little")})\n'
            else:
                for byte_index, value in enumerate(piece):
                    code += f'    store(o, {offset + byte_index}, {value})\n'
        code += '    return 0\n'
    code += '''
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''
    return code + manifest_source(len(prefix))


def document(source, adapter, holes):
    nodes = ast.parse(packer_source(adapter, holes)).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id) for node in nodes}
    total, functions = total_scalar_functions(nodes), []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'], 'entry': 'b0', 'blocks': builder.blocks})
    doc = compact_authoring_cfg({'schema': 'hepta.hia.program.v8', 'module': 'core_public_selfhost_owner_packer', 'functions': functions})
    return bind_adapter(doc, source, adapter, holes)


def expected_container(adapter, holes, owner, public, nominal, bindings):
    if len(bindings) != 128:
        raise ValueError('both compiler/contract identities are required')
    prefix = bytearray(elf_header() + adapter)
    result = prefix + owner + public + nominal + bindings
    struct.pack_into('<2Q', result, 96, len(result), len(result))
    values = (len(prefix), len(prefix) + len(owner), len(public),
        len(prefix) + len(owner) + len(public), len(nominal), len(result) - 128)
    for index, (hole, value) in enumerate(zip(holes, values, strict=True)):
        at = 176 + hole
        struct.pack_into('<I', result, at, value if index in (2, 4) else value - at - 4)
    return bytes(result)


def build_recipe(root, adapter, holes):
    from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
    from tools.generate_hia_release_collection_release import CollectionRecipe
    from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe

    class PublicOwnerRecipe(CollectionRecipe):
        def expected_public(self, metadata, images):
            prefix = bytes.fromhex(metadata['prefix_hex'])
            if ([row['role'] for row in metadata['calls']] != ['frontend', 'admission', 'frontend', 'compiler']
                    or metadata['roles'] != ['admission', 'frontend', 'compiler']):
                raise ValueError('original public member source declaration changed')
            ordered = tuple(images[name] for name in metadata['roles'])
            extent = self.length(self.concat(self.literal(prefix), *ordered))
            replacements = {96: (8, extent), 104: (8, extent)}
            for row in metadata['calls']:
                at = row['offset']
                if prefix[at - 1:at + 4] != b'\xe8' + bytes(4):
                    raise ValueError('original public member call site changed')
                before = ordered[:metadata['roles'].index(row['role'])]
                distance = self.length(self.concat(self.literal(prefix[at + 4:]), *before))
                replacements[at] = (4, self.node(15, (distance, 0, 4)))
            return self.concat(self.replaced_prefix(prefix, replacements), *ordered)

        def expected_owner(self, prefix, images, bindings):
            owner, public, nominal = images
            extent = self.length(self.concat(self.literal(prefix), *images, bindings))
            replacements = {96: (8, extent), 104: (8, extent)}
            preceding = ((), (owner,), None, (owner, public), None, images)
            for index, (hole, signature) in enumerate(zip(holes, SIGNATURES, strict=True)):
                at = 176 + hole
                if prefix[at - len(signature):at + 4] != signature + bytes(4):
                    raise ValueError('complete owner independent relocation differs')
                if index in (2, 4):
                    value = self.length(public if index == 2 else nominal)
                else:
                    value = self.length(self.concat(self.literal(prefix[at + 4:]), *preceding[index]))
                replacements[at] = (4, self.node(15, (value, 0, 4)))
            return self.concat(self.replaced_prefix(prefix, replacements), *images, bindings)

        def manifest_wire(self, prefix_bytes, actual, images, public_images, compiler):
            result = self.concat(
                self.literal(struct.pack('<8s4Q', MANIFEST_MAGIC, 1, 1, len(SOURCE_FILES), prefix_bytes)),
                *(self.length(image) for image in images), self.length(compiler), self.digest(compiler),
                self.digest(self.source_views[CONTRACT]), self.digest(self.source_views[AUTHORITY]),
                self.digest(self.import_product('hia-release-cold-report.json')),
                self.length(actual), self.digest(actual), *(self.digest(image) for image in images),
                self.digest(self.compiled[PACKER]),
                *(part for image in public_images for part in (self.length(image), self.digest(image))),
                *(self.digest(self.source_views[name]) for name in SOURCE_FILES))
            self.node(8, (self.length(result), self.q(MANIFEST_FRAME_BYTES)))
            return result

    root = Path(root).resolve(strict=True)
    captured = {name: (root / name).read_bytes() for name in SOURCE_FILES if name != RECIPE}
    recipe = PublicOwnerRecipe()
    for name in SOURCE_FILES:
        recipe.source(name)
    compiled = tuple(sorted({OWNER, PACKER, PUBLIC_PACKER, PROGRAMS + 'selfhost.hepta',
        PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
        PROGRAMS + 'core_admission.hepta', PROGRAMS + 'core_public_json_frontend.hepta'}))
    recipe.compile_exact(compiled)
    recipe.wide_builder = recipe.checked_kit(WIDE_FILTER)
    packer = recipe.native_filter(recipe.compiled[PACKER], wide=True)
    compiler = recipe.import_product('selfhost.image.bin')
    recipe.node(8, (compiler, recipe.compiled[PROGRAMS + 'selfhost.hepta']))
    nominal = recipe.import_product('hia-nominal-constructor')
    public_images = {'admission': recipe.compiled[PROGRAMS + 'core_admission.hepta'],
        'frontend': recipe.compiled[PROGRAMS + 'core_public_json_frontend.hepta'], 'compiler': compiler}
    metadata = json.loads(captured[PUBLIC_METADATA])
    recipe.node(9, (recipe.source_views[PUBLIC_METADATA],), sha256(captured[PUBLIC_METADATA]).digest())
    public_packer = recipe.native_filter(recipe.compiled[PUBLIC_PACKER], wide=True)
    public_ordered = tuple(public_images[name] for name in ('admission', 'frontend', 'compiler'))
    public_request = recipe.concat(recipe.literal(b'HIAPDR01'),
        *(recipe.length(image) for image in public_ordered), *public_ordered)
    public = recipe.run(public_packer, public_request, 0)
    recipe.node(8, (public, recipe.expected_public(metadata, public_images)))
    recipe.node(9, (recipe.source_views[ADAPTER],), sha256(captured[ADAPTER]).digest())
    bindings = recipe.concat(recipe.digest(compiler), recipe.digest(recipe.source_views[CONTRACT]))
    bindings = recipe.concat(bindings, bindings)
    images = (recipe.compiled[OWNER], public, nominal)
    request = recipe.concat(recipe.literal(struct.pack('<8s2Q', MAGIC, 1, 3)),
        *(recipe.length(image) for image in images), recipe.literal(bytes(16)), bindings, *images)
    actual = recipe.run(packer, request, 0)
    prefix = elf_header() + adapter
    recipe.node(8, (actual, recipe.expected_owner(prefix, images, bindings)))
    manifest = recipe.run(packer, recipe.manifest_wire(len(prefix), actual, images,
        tuple(public_images[name] for name in ('admission', 'frontend', 'compiler')), compiler), 0)
    for name in SOURCE_FILES:
        recipe.node(8, (recipe.source_views[name], Recipe.source(recipe, name)))
    if any((root / name).read_bytes() != raw for name, raw in captured.items()):
        raise ValueError('public owner source changed during release authoring')
    recipe.publish(PRODUCT, actual)
    recipe.publish(PRODUCT_MANIFEST, manifest)
    if recipe.published != [PRODUCT, PRODUCT_MANIFEST]:
        raise ValueError('complete public native publication order differs')
    if len(recipe.nodes) > 8192 or recipe.next_handle > 2049 or len(recipe.binary()) > IMAGE_LIMIT:
        raise ValueError('complete public recipe exceeds the original native DAG limits')
    return recipe


def construct_product(images, source_bytes, nominal, compiler, cold_sha256):
    """Execute the retained HIA packer/formatter on exact compiler products.

    This development helper handles fixed role bytes only. Both container and
    manifest construction execute HIA. It invokes no assembler, HIA parser,
    program verifier or program emitter, and grants no cold qualification.
    """
    import ctypes
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from hepta.hia_public_selfhost_native import inspect_placement, _binding

    if set(source_bytes) != set(SOURCE_FILES):
        raise ValueError('complete public product requires its exact source domain')
    expected = {OWNER, PACKER, PUBLIC_PACKER, 'examples/hia_bootstrap/core_admission.hepta',
                'examples/hia_bootstrap/core_public_json_frontend.hepta',
                'examples/hia_bootstrap/selfhost.hepta'}
    if (set(images) != expected or images['examples/hia_bootstrap/selfhost.hepta'] != compiler
            or any(type(raw) is not bytes or not 0 < len(raw) <= IMAGE_LIMIT for raw in images.values())
            or type(nominal) is not bytes or not 176 < len(nominal) <= CONTAINER_LIMIT):
        raise ValueError('complete public product compiler or native image inventory differs')
    if cold_sha256 is not None and (type(cold_sha256) is not str or len(cold_sha256) != 64
            or any(c not in '0123456789abcdef' for c in cold_sha256) or cold_sha256 == '0' * 64):
        raise ValueError('invalid exact cold report identity')

    def native(image, request, capacity, workspace=0):
        selected = NativeHiaJsonImage(image, sha256(image).hexdigest())
        data = ctypes.create_string_buffer(request, len(request))
        output = ctypes.create_string_buffer(b'\xa5' * capacity, capacity)
        work = ctypes.create_string_buffer(max(1, workspace))
        status = selected._entry(data, len(request), output, capacity, work, workspace)
        if (not 0 < status <= capacity or data.raw != request
                or output.raw[status:] != b'\xa5' * (capacity - status)):
            raise ValueError('native public construction refused or crossed its output extent')
        return output.raw[:status]

    public_images = tuple(images[name] for name in (
        'examples/hia_bootstrap/core_admission.hepta',
        'examples/hia_bootstrap/core_public_json_frontend.hepta',
        'examples/hia_bootstrap/selfhost.hepta'))
    public_request = b'HIAPDR01' + struct.pack('<3Q', *(len(raw) for raw in public_images))
    public = native(images[PUBLIC_PACKER], public_request + b''.join(public_images), PUBLIC_LIMIT)
    binding = sha256(compiler).digest() + sha256(source_bytes[CONTRACT]).digest()
    parts = (images[OWNER], public, nominal)
    request = struct.pack('<8s7Q', MAGIC, 1, 3, *(len(raw) for raw in parts), 0, 0)
    executable = native(images[PACKER], request + binding * 2 + b''.join(parts), CONTAINER_LIMIT)
    _adapter_hash, adapter_bytes, _holes = _binding(source_bytes[PACKER], source_bytes[ADAPTER])
    mode = int(cold_sha256 is not None)
    frame = struct.pack('<8s7Q', MANIFEST_MAGIC, 1, mode, len(SOURCE_FILES),
                        176 + adapter_bytes, *(len(raw) for raw in parts))
    frame += struct.pack('<Q', len(compiler)) + sha256(compiler).digest()
    frame += sha256(source_bytes[CONTRACT]).digest() + sha256(source_bytes[AUTHORITY]).digest()
    frame += bytes(32) if cold_sha256 is None else bytes.fromhex(cold_sha256)
    frame += struct.pack('<Q', len(executable)) + sha256(executable).digest()
    frame += b''.join(sha256(raw).digest() for raw in (*parts, images[PACKER]))
    frame += b''.join(struct.pack('<Q', len(raw)) + sha256(raw).digest() for raw in public_images)
    frame += b''.join(sha256(source_bytes[name]).digest() for name in SOURCE_FILES)
    if len(frame) != MANIFEST_FRAME_BYTES:
        raise ValueError('native public manifest frame differs from its closed inventory')
    manifest = native(images[PACKER], frame, 32768, 16384)
    metadata = json.loads(manifest)
    # This finite byte-layout check includes each low-D image and all original
    # low-D call offsets, plus the whole source-bound complete transport.
    placement = inspect_placement(executable, metadata, source_bytes)
    if (metadata['cold_report_sha256'] != cold_sha256
            or metadata['sources'] != {name: sha256(source_bytes[name]).hexdigest() for name in SOURCE_FILES}):
        raise ValueError('native public manifest changed its captured source or cold identity')
    return executable, manifest, placement


def build_package_product(directory, compiler, cold_report, nominal, *, sources, package_custody=None):
    """Build the compatibility wheel's two products under its same cold gate.

    The native release DAG remains the native-only distribution owner. The
    retained Python wheel author performs source custody and invokes only the
    same bounded native compiler, packer and formatter for these two members.
    """
    from tools.build_hia_json_preflight import admit_cold_build
    from tools.qualify_hia_selfhost import compile_stage
    from tools.replay_hia_selfhost_cold import cold_compiler_observer

    directory, compiler, cold_report, nominal = map(Path, (directory, compiler, cold_report, nominal))
    compiler_bytes, cold_bytes, nominal_bytes = compiler.read_bytes(), cold_report.read_bytes(), nominal.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    if admitted != sources:
        raise ValueError('public wheel product differs from the admitted whole source domain')
    captured = {name: (ROOT / name).read_bytes() for name in SOURCE_FILES}
    if any(sources.get(name) != sha256(raw).hexdigest() for name, raw in captured.items()):
        raise ValueError('public wheel product source is outside its qualified cold capture')
    if package_custody is not None:
        package_custody.verify_unchanged()
    directory.mkdir(mode=0o700)
    observer = cold_compiler_observer(cold_bytes)
    images, receipts = {}, {}
    required = (OWNER, PACKER, PUBLIC_PACKER, 'examples/hia_bootstrap/core_admission.hepta',
                'examples/hia_bootstrap/core_public_json_frontend.hepta',
                'examples/hia_bootstrap/selfhost.hepta')
    for index, name in enumerate(required):
        image, receipt = compile_stage(directory, 'public-image-' + str(index), compiler,
                                      captured[name], flat_observer=observer)
        images[name], receipts[name] = image.read_bytes(), receipt
    executable, manifest, placement = construct_product(
        images, captured, nominal_bytes, compiler_bytes, sha256(cold_bytes).hexdigest())
    if (any((ROOT / name).read_bytes() != raw for name, raw in captured.items())
            or compiler.read_bytes() != compiler_bytes or cold_report.read_bytes() != cold_bytes
            or nominal.read_bytes() != nominal_bytes):
        raise ValueError('public wheel product source, compiler, cold report or constructor changed')
    if package_custody is not None:
        package_custody.verify_unchanged()
    members = {PRODUCT: executable, PRODUCT_MANIFEST: manifest}
    for name, raw in members.items():
        path = directory / name
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(0o500 if name == PRODUCT else 0o400)
    report = {'schema': 'hepta.hia.public-native-wheel-products.v1',
        'compiler_sha256': sha256(compiler_bytes).hexdigest(),
        'cold_report_sha256': sha256(cold_bytes).hexdigest(),
        'source_sha256': {name: sha256(raw).hexdigest() for name, raw in captured.items()},
        'products': {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} for name, raw in members.items()},
        'native_compile_receipts': receipts, 'native_layout': placement,
        'source_inputs_unchanged': True, 'native_packer_and_formatter_executed': True,
        'installed_default_public_owner_qualified': False}
    (directory / 'build.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    inputs = {ROOT / name: raw for name, raw in captured.items()}
    inputs.update({compiler: compiler_bytes, cold_report: cold_bytes, nominal: nominal_bytes,
                   directory / 'build.json': (directory / 'build.json').read_bytes()})
    inputs.update({directory / name: raw for name, raw in members.items()})
    return members, inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author-output', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--packer-only', action='store_true')
    args = parser.parse_args()
    source = (ROOT / ADAPTER).read_bytes()
    adapter, holes, commands = author_adapter(args.author_output, source)
    doc = document(source, adapter, holes)
    raw = render_assembly(doc).encode('ascii')
    counts = {'functions': len(doc['functions']), 'blocks': sum(len(f['blocks']) for f in doc['functions']),
        'operations': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'max_function_blocks': max(len(f['blocks']) for f in doc['functions'])}
    if len(raw) > IMAGE_LIMIT or counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192 or counts['max_function_blocks'] > 256:
        raise ValueError('owner packer exceeds the original compiler bounds')
    target = ROOT / PACKER
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError('retained public owner packer differs')
    else:
        target.write_bytes(raw)
    report = {'source': PACKER, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'counts': counts,
        'adapter_source_sha256': sha256(source).hexdigest(), 'adapter_bytes': len(adapter),
        'adapter_sha256': sha256(adapter).hexdigest(), 'holes': dict(zip(SYMBOLS, holes)),
        'authoring_commands': commands, 'whole_cold_qualified': False, 'default_native_owner_installed': False}
    (args.author_output / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    if not args.packer_only:
        recipe = build_recipe(ROOT, adapter, holes)
        recipe_bytes = recipe.binary()
        if args.check:
            if (ROOT / RECIPE).read_bytes() != recipe_bytes:
                raise ValueError('retained complete public release DAG differs')
        else:
            (ROOT / RECIPE).write_bytes(recipe_bytes)
        report['release_recipe'] = {'path': RECIPE, 'bytes': len(recipe_bytes),
            'sha256': sha256(recipe_bytes).hexdigest(), 'nodes': len(recipe.nodes),
            'handles': recipe.next_handle - 1, 'publications': recipe.published}
        (args.author_output / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('source', 'bytes', 'sha256', 'counts', 'adapter_bytes')}, sort_keys=True))


if __name__ == '__main__':
    main()
