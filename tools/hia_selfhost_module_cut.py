"""Source-only closed module cut for the current borrowed selfhost Core.

This development reference writes a distinct native packet profile whose
machine-code implementation needs separate qualification. It preserves every
function body and checks structural call/edge types;
it does not replace whole-Core semantic admission or emit machine instructions.
The current borrowed v3 producers must reject this profile's different magic.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re
import struct


MAGIC = b'HIACPR01'
VERSION = 1
PROFILE = 'hia.core-private-slots-budget.v1-linux-x86_64'
NAMESPACE = '.hia_core_slots_budget_v1.'
LIMIT = 1 << 20
MAX_FUNCTIONS = 128
MAX_BLOCKS = 1536
MAX_OPERATIONS = 8192
MAX_PARAMETERS = 16
TYPE_CODES = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5,
              'readbuf': 6, 'mutbuf': 7}
PARAMETER_TYPES = frozenset(('u64', 'bool', 'readbuf', 'mutbuf'))
RESULT_TYPES = frozenset(('u64', 'u32'))
EFFECTS = ('read', 'write', 'trap')
EFFECT_MASK = 14
OPERATIONS = frozenset((
    'const', 'buffer.len', 'int.cast', 'compare.lt', 'compare.gt',
    'buffer.fill_range', 'call', 'buffer.store', 'int.sub.wrap', 'compare.ne',
    'buffer.load', 'compare.eq', 'int.add.wrap', 'compare.ge', 'int.mul.wrap',
    'select', 'compare.le', 'bool.and', 'bool.or', 'int.shr.checked', 'bit.and',
    'int.shl.checked', 'bit.or', 'buffer.store.u64.le', 'buffer.load.u64.le', 'bit.xor',
    'int.div.checked', 'int.rem.checked',
))
IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z_0-9]{0,127}\Z')
PARAMETER = re.compile(r'(v[0-9]+):([a-z0-9]+)\Z')
FUNCTION = re.compile(r'fn (f[0-9]+)\(([^()]*)\) -> \((u32|u64)\) '
                      r'effects\(read,write,trap\) entry\((b[0-9]+)\)\Z')
BLOCK = re.compile(r'block (b[0-9]+)\(([^()]*)\)\Z')
OPERATION = re.compile(r'  (_|v[0-9]+:[a-z0-9]+) = ([a-z0-9_.]+)\(([^()]*)\)'
                       r'(?: (\{.*\}))?\Z')
EDGE = re.compile(r'(b[0-9]+)\(([^()]*)\)\Z')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def names(text):
    result = tuple(text.split(',')) if text else ()
    require(all(re.fullmatch(r'v[0-9]+', x) for x in result), 'invalid value names')
    return result


def parameters(text):
    result = []
    for item in text.split(',') if text else ():
        match = PARAMETER.fullmatch(item)
        require(match is not None, 'invalid typed slot')
        name, typ = match.groups()
        require(typ in TYPE_CODES, 'unsupported slot type')
        result.append((name, typ))
    require(len(result) <= MAX_PARAMETERS, 'too many logical slots')
    require(len({name for name, _ in result}) == len(result), 'duplicate logical slot')
    return tuple(result)


@dataclass(frozen=True)
class Function:
    name: str
    params: tuple[tuple[str, str], ...]
    result: str
    entry: str
    body: bytes
    blocks: tuple
    operations: int
    calls: tuple

    @property
    def parameter_types(self):
        return tuple(typ for _, typ in self.params)


@dataclass(frozen=True)
class Interface:
    alias: str
    module: str
    symbol: str
    params: tuple[str, ...]
    result: str
    effects: int = EFFECT_MASK

    def validate(self):
        require(all(type(x) is str and IDENTIFIER.fullmatch(x)
                    for x in (self.alias, self.module, self.symbol)), 'invalid interface name')
        require(type(self.params) is tuple and 1 <= len(self.params) <= MAX_PARAMETERS,
                'invalid interface slot count')
        require(all(x in PARAMETER_TYPES for x in self.params), 'unsupported interface parameter')
        require(self.result in RESULT_TYPES and self.effects == EFFECT_MASK,
                'unsupported result or effect interface')

    def private_symbol(self):
        self.validate()
        # Full logical signature, never machine-register count or an fN offset.
        return (NAMESPACE + f'm{len(self.module):04x}{self.module}'
                + f'f{len(self.symbol):04x}{self.symbol}p{len(self.params):02x}'
                + ''.join(f'{TYPE_CODES[t]:02x}' for t in self.params)
                + f'r{TYPE_CODES[self.result]:02x}e{self.effects:02x}')

    def check_external_slot_encoding(self, slots):
        """Check canonical external encodings, not ownership of pointed-to memory.

        Every logical slot is 16 bytes. A bool is the complete word 0 or 1
        followed by a zero reserved word at this external data boundary. The
        existing private caller writes only scalar word zero and its callee
        ignores word one; no internal call is claimed to clear that word.
        Borrowed descriptors are pointer and length pairs. The owner separately establishes their
        extent, lifetime and exclusion. RDX is a scalar packed remaining
        depth/stack budget, not a third pointer.
        """
        self.validate()
        require(type(slots) is tuple and len(slots) == len(self.params), 'wrong logical slot count')
        for typ, pair in zip(self.params, slots, strict=True):
            require(type(pair) is tuple and len(pair) == 2
                    and all(type(word) is int and 0 <= word < 1 << 64 for word in pair),
                    'logical slots require two exact unsigned words')
            value, extra = pair
            if typ in ('readbuf', 'mutbuf'):
                require(value + extra < 1 << 64, 'borrowed descriptor address wraps')
            else:
                require(extra == 0, 'scalar reserved word must be zero')
                if typ == 'bool':
                    require(value in (0, 1), 'bool slot is not canonical zero or one')


def inspect_source(raw, expected_sha256, *, imports=()):
    """Read every source line; check declaration, call and edge inventories only."""
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT, 'source exceeds unchanged input bound')
    require(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}', expected_sha256),
            'an explicit full source SHA256 is required')
    require(sha256(raw).hexdigest() == expected_sha256, 'full source identity changed')
    require(raw.endswith(b'\n') and b'\r' not in raw, 'source needs canonical line framing')
    require(type(imports) is tuple, 'imports require an immutable declaration inventory')
    for item in imports:
        require(type(item) is Interface, 'invalid imported interface record')
        item.validate()
    require(len({item.alias for item in imports}) == len(imports), 'duplicate imported alias')
    lines = raw.decode('ascii').splitlines(keepends=True)
    require(re.fullmatch(r'hia-asm.v1 hepta.hia.program.v9 [A-Za-z_][A-Za-z_0-9]*\n', lines[0]),
            'this cut supports only the explicit current Core v9 source')
    functions = []
    index = 1
    while index < len(lines):
        if lines[index] == '\n':
            index += 1
            continue
        start = index
        match = FUNCTION.fullmatch(lines[index].rstrip('\n'))
        require(match is not None, 'unrecognized function declaration')
        name, args, result, entry = match.groups()
        params = parameters(args)
        require(params and all(t in PARAMETER_TYPES for _, t in params), 'outside borrowed function interface')
        index += 1
        blocks, calls, op_count, definitions = [], [], 0, set()
        while index < len(lines) and lines[index] != 'end\n':
            match = BLOCK.fullmatch(lines[index].rstrip('\n'))
            require(match is not None, 'unrecognized block declaration')
            block, args = match.groups()
            bp = parameters(args)
            require(all(n not in definitions for n, _ in bp), 'SSA parameter redefined')
            definitions.update(n for n, _ in bp)
            local = dict(bp)
            index += 1
            while index < len(lines):
                match = OPERATION.fullmatch(lines[index].rstrip('\n'))
                if match is None:
                    break
                out, opcode, arg_text, attrs_text = match.groups()
                require(opcode in OPERATIONS, 'operation outside exact selfhost source profile')
                args = names(arg_text)
                require(all(arg in local for arg in args), 'operation uses a nonlocal value')
                attrs = json.loads(attrs_text) if attrs_text else {}
                require(type(attrs) is dict, 'invalid operation attributes')
                out_type = None
                if out != '_':
                    out_name, out_type = parameters(out)[0]
                    require(out_name not in definitions, 'SSA output redefined')
                    definitions.add(out_name)
                if opcode == 'call':
                    require(set(attrs) == {'function'} and type(attrs['function']) is str,
                            'call requires one explicit target')
                    calls.append((block, op_count, attrs['function'],
                                  tuple(local[arg] for arg in args), out_type))
                if out != '_':
                    local[out_name] = out_type
                op_count += 1
                index += 1
            require(index < len(lines), 'unterminated block')
            term = lines[index].strip()
            edges = []
            if term.startswith('ret(') and term.endswith(')'):
                returned = names(term[4:-1])
                require(len(returned) == 1 and local.get(returned[0]) == result,
                        'return differs from declared scalar interface')
            else:
                if term.startswith('jump '):
                    edge_texts = (term[5:],)
                else:
                    parts = term.split(' ')
                    require(len(parts) == 4 and parts[0] == 'branch'
                            and local.get(parts[1]) == 'bool', 'invalid branch condition or framing')
                    edge_texts = parts[2:]
                for edge_text in edge_texts:
                    edge = EDGE.fullmatch(edge_text)
                    require(edge is not None, 'invalid edge framing')
                    target, arg_text = edge.groups()
                    args = names(arg_text)
                    require(all(arg in local for arg in args), 'edge uses a nonlocal value')
                    edges.append((target, tuple(local[arg] for arg in args)))
            blocks.append((block, bp, tuple(edges)))
            index += 1
        require(index < len(lines) and lines[index] == 'end\n', 'unterminated function')
        index += 1
        require(blocks and blocks[0][:2] == (entry, params), 'entry signature or order differs')
        by_block = {block: bp for block, bp, _ in blocks}
        require(len(by_block) == len(blocks), 'duplicate block name')
        for _, _, edges in blocks:
            for target, types in edges:
                require(target in by_block and types == tuple(t for _, t in by_block[target]),
                        'edge differs from target logical slots')
        functions.append(Function(name, params, result, entry,
                                  ''.join(lines[start:index]).encode(), tuple(blocks),
                                  op_count, tuple(calls)))
    by_name = {fn.name: fn for fn in functions}
    require(len(by_name) == len(functions) and 1 <= len(functions)
            and len(functions) + len(imports) <= MAX_FUNCTIONS,
            'duplicate or excessive function inventory')
    require(not set(by_name).intersection(item.alias for item in imports),
            'a declared import must not replace a real source body')
    require(sum(len(fn.blocks) for fn in functions) <= MAX_BLOCKS
            and sum(fn.operations for fn in functions) <= MAX_OPERATIONS,
            'source exceeds unchanged compiler capacities')
    interfaces = {fn.name: (fn.parameter_types, fn.result) for fn in functions}
    interfaces.update({item.alias: (item.params, item.result) for item in imports})
    for fn in functions:
        for _, _, target, types, result in fn.calls:
            require(target in interfaces, 'unresolved source call')
            require((types, result) == interfaces[target],
                    'source call differs from full callee interface')
    return tuple(functions)


def pack_module(module, functions, imports, exports):
    """Reference framing only; the corresponding native producer is still OPEN."""
    require(type(module) is str and IDENTIFIER.fullmatch(module), 'invalid module name')
    require(type(functions) is tuple and functions, 'module needs real source bodies')
    require(type(imports) is tuple and type(exports) is tuple, 'immutable interfaces required')
    require(len(functions) + len(imports) <= MAX_FUNCTIONS and len(exports) <= MAX_FUNCTIONS,
            'definitions plus imports exceed original record count')
    locals_by_name = {fn.name: fn for fn in functions}
    require(len(locals_by_name) == len(functions), 'duplicate local definition')
    aliases = {item.alias for item in imports}
    require(len(aliases) == len(imports) and not aliases.intersection(locals_by_name),
            'import alias collides with a real body or import')
    require(len(set(exports)) == len(exports) and set(exports) <= set(locals_by_name),
            'duplicate or unresolved exported body')
    require(sum(len(fn.blocks) for fn in functions) <= MAX_BLOCKS
            and sum(fn.operations for fn in functions) <= MAX_OPERATIONS,
            'module body exceeds unchanged block/operation limits')
    interfaces = {fn.name: Interface(fn.name, module, fn.name, fn.parameter_types, fn.result)
                  for fn in functions}
    for item in imports:
        item.validate()
        require(item.module != module, 'same-module import must resolve to a local body')
        interfaces[item.alias] = item
    for fn in functions:
        for _, _, target, types, result in fn.calls:
            require(target in interfaces, 'module body has no declared call target')
            wanted = interfaces[target]
            require(types == wanted.params and result == wanted.result,
                    'module call and imported signature differ')
    source = (f'hia-asm.v1 hepta.hia.program.v9 {module}\n'.encode()
              + b''.join(fn.body for fn in functions))
    require(inspect_source(source, sha256(source).hexdigest(), imports=imports) == functions,
            'function records differ from their actual full source bodies')
    output = bytearray(struct.pack('<8s7Q', MAGIC, VERSION, len(module), len(imports),
                                   len(exports), len(source), 0, 0))
    output.extend(module.encode('ascii'))
    for item in imports:
        item.validate()
        types = [TYPE_CODES[t] for t in item.params] + [0] * (16 - len(item.params))
        output.extend(struct.pack('<22Q', len(item.alias), len(item.module), len(item.symbol),
                                  len(item.params), TYPE_CODES[item.result], item.effects, *types))
        output.extend((item.alias + item.module + item.symbol).encode('ascii'))
    for name in exports:
        output.extend(struct.pack('<2Q', len(name), len(name)))
        output.extend((name + name).encode('ascii'))
    output.extend(source)
    require(len(output) <= LIMIT, 'module packet exceeds unchanged one MiB input')
    return bytes(output)


@dataclass(frozen=True)
class ModulePacket:
    module: str
    imports: tuple[Interface, ...]
    exports: tuple[str, ...]
    source: bytes
    functions: tuple[Function, ...]


def unpack_module(raw):
    """Read a complete proposed packet and all actual bodies as data only."""
    require(type(raw) is bytes and 64 <= len(raw) <= LIMIT, 'invalid module packet extent')
    magic, version, nm, ni, ne, ns, reserved_a, reserved_b = struct.unpack_from('<8s7Q', raw)
    require(magic == MAGIC and version == VERSION and reserved_a == reserved_b == 0,
            'unrecognized private budget module profile')
    require(ni < MAX_FUNCTIONS and ne <= MAX_FUNCTIONS and 0 < ns <= LIMIT,
            'module interface or source count exceeds original capacities')
    position = 64

    def take(size):
        nonlocal position
        require(type(size) is int and 0 <= size <= len(raw) - position, 'truncated module field')
        value = raw[position:position + size]
        position += size
        return value

    def name(size):
        require(1 <= size <= 128, 'invalid interface name length')
        value = take(size).decode('ascii')
        require(IDENTIFIER.fullmatch(value), 'invalid module interface name')
        return value

    module = name(nm)
    reverse = {value: key for key, value in TYPE_CODES.items()}
    imported = []
    for _ in range(ni):
        na, nt, nf, count, result, effects, *types = struct.unpack('<22Q', take(176))
        require(1 <= count <= MAX_PARAMETERS and all(value == 0 for value in types[count:]),
                'invalid logical slot inventory or reserved type words')
        require(result in reverse and all(value in reverse for value in types[:count]),
                'unrecognized imported type code')
        alias, target, symbol = name(na), name(nt), name(nf)
        item = Interface(alias, target, symbol, tuple(reverse[value] for value in types[:count]),
                         reverse[result], effects)
        item.validate()
        require(target != module, 'same-module imports require actual local definitions')
        imported.append(item)
    exported = []
    for _ in range(ne):
        local_size, symbol_size = struct.unpack('<2Q', take(16))
        local, symbol = name(local_size), name(symbol_size)
        require(local == symbol, 'this private profile preserves each original exported name')
        exported.append(local)
    source = take(ns)
    require(position == len(raw), 'trailing bytes after complete module source')
    require(source.startswith(f'hia-asm.v1 hepta.hia.program.v9 {module}\n'.encode()),
            'packet and full source module identity differ')
    imported, exported = tuple(imported), tuple(exported)
    functions = inspect_source(source, sha256(source).hexdigest(), imports=imported)
    require(len(set(exported)) == len(exported)
            and set(exported) <= {fn.name for fn in functions}, 'duplicate or unresolved exports')
    result = ModulePacket(module, imported, exported, source, functions)
    require(pack_module(module, functions, imported, exported) == raw, 'noncanonical module packet')
    return result


def closed_cut(raw, expected_sha256, library_root='f6'):
    """Split genuine bodies along a callee-closed graph; never create import stubs."""
    functions = inspect_source(raw, expected_sha256)
    by_name = {fn.name: fn for fn in functions}
    require(library_root in by_name and library_root != functions[0].name, 'invalid closed library root')
    selected, pending = set(), [library_root]
    while pending:
        name = pending.pop()
        if name not in selected:
            selected.add(name)
            pending.extend(call[2] for call in by_name[name].calls)
    require(functions[0].name not in selected and len(selected) < len(functions),
            'library closure consumes the public entry')
    library = tuple(fn for fn in functions if fn.name in selected)
    entry = tuple(fn for fn in functions if fn.name not in selected)
    cross_targets = {call[2] for fn in entry for call in fn.calls if call[2] in selected}
    exports = tuple(fn.name for fn in library if fn.name in cross_targets)
    imports = tuple(Interface(name, 'core_library', name,
                              by_name[name].parameter_types, by_name[name].result) for name in exports)
    packets = {
        'core_library': pack_module('core_library', library, (), exports),
        'core_entry': pack_module('core_entry', entry, imports, (functions[0].name,)),
    }
    # Calls in the selected transitive closure cannot depend on the entry module.
    require(all(call[2] in selected for fn in library for call in fn.calls), 'reverse module dependency')
    return functions, library, entry, imports, packets
