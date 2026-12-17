"""Independent data validation for the proposed HIACPR01 private Core packet.

This module does not import an author, compiler, loader, FFI or native image. It
reads every packet/source byte and checks the current seven-type source subset,
complete calls and CFG edges, then resolves explicit typed module interfaces.
Successful decoding does not establish borrowed-region ownership, lifetime,
exclusion, termination, emitted-instruction correctness or native qualification.

The private ABI has RDI argument slots, RSI caller-owned results and a packed
remaining live-depth/private-stack value in RDX. Scalar slot word one is unused
by existing internal calls. Only external canonical transport inputs require it
to be zero; requiring that from every internal call would change the current ABI.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re
import struct


MAGIC = b'HIACPR01'
PROFILE = 'hia.core-private-slots-budget.v1-linux-x86_64'
PRIVATE_NAMESPACE = '.hia_core_slots_budget_v1.'
PACKET_LIMIT = 1 << 20
DATA_WORKSPACE_LIMIT = 8 << 20
DATA_MODULE_LIMIT = 64
FUNCTION_LIMIT = 128
BLOCK_LIMIT = 1536
FUNCTION_BLOCK_LIMIT = 256
OPERATION_LIMIT = 8192
LOGICAL_SLOT_LIMIT = 16
LOCAL_VALUE_LIMIT = 2048
TYPE_NAMES = {1: 'u64', 2: 'usize', 3: 'u32', 4: 'u8', 5: 'bool',
              6: 'readbuf', 7: 'mutbuf'}
TYPE_NUMBERS = {name: number for number, name in TYPE_NAMES.items()}
PARAMETER_TYPES = frozenset(('u64', 'bool', 'readbuf', 'mutbuf'))
RESULT_TYPES = frozenset(('u64', 'u32'))
INTEGER_WIDTHS = {'u64': 64, 'usize': 64, 'u32': 32, 'u8': 8}
SCALAR_TYPES = frozenset((*INTEGER_WIDTHS, 'bool'))
RESOURCE_TYPES = frozenset(('readbuf', 'mutbuf'))
EFFECT_MASK = 14
DEPTH_BITS = 9
DEPTH_MASK = (1 << DEPTH_BITS) - 1
MAX_LIVE_DEPTH = 256
MAX_PRIVATE_STACK_BYTES = 6 << 20
INITIAL_LIVE_BUDGET = (MAX_PRIVATE_STACK_BYTES << DEPTH_BITS) | MAX_LIVE_DEPTH
MIN_FRAME_BYTES = 672
MAX_FRAME_BYTES = 33424

_NAME = re.compile(r'[A-Za-z_][A-Za-z_0-9]{0,127}\Z')
_VALUE = re.compile(r'v[0-9]{1,127}\Z')
_FUNCTION = re.compile(r'fn (f[0-9]{1,127})\(([^()]*)\) -> \((u64|u32)\) '
                       r'effects\(read,write,trap\) entry\((b[0-9]{1,127})\)\Z')
_BLOCK = re.compile(r'block (b[0-9]{1,127})\(([^()]*)\)\Z')
_OPERATION = re.compile(r'  (_|v[0-9]{1,127}:[a-z0-9]+) = ([a-z0-9_.]+)\(([^()]*)\)'
                        r'(?: (\{.*\}))?\Z')
_EDGE = re.compile(r'(b[0-9]{1,127})\(([^()]*)\)\Z')
_COMPARISONS = frozenset(('compare.eq', 'compare.ne', 'compare.lt', 'compare.le',
                          'compare.gt', 'compare.ge'))
_INTEGER_BINARY = frozenset(('int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
                             'int.shl.checked', 'int.shr.checked',
                             'int.div.checked', 'int.rem.checked',
                             'bit.and', 'bit.or', 'bit.xor'))


class PacketError(ValueError):
    """A complete packet or proposed ABI encoding violates this exact profile."""


def _need(condition, reason):
    if not condition:
        raise PacketError(reason)


def _name(value, reason='invalid interface name'):
    _need(type(value) is str and _NAME.fullmatch(value) is not None, reason)
    return value


def _word(value, reason='an exact unsigned 64-bit integer is required'):
    _need(type(value) is int and 0 <= value < (1 << 64), reason)
    return value


@dataclass(frozen=True)
class Signature:
    module: str
    symbol: str
    parameters: tuple[str, ...]
    result: str
    effects: int = EFFECT_MASK

    def validate(self):
        _name(self.module)
        _name(self.symbol)
        _need(type(self.parameters) is tuple and 1 <= len(self.parameters) <= LOGICAL_SLOT_LIMIT,
              'interface needs one to sixteen logical slots')
        _need(all(type(item) is str and item in PARAMETER_TYPES for item in self.parameters),
              'parameter type is outside the current private interface')
        _need(type(self.result) is str and self.result in RESULT_TYPES,
              'result is outside the current private scalar interface')
        _need(type(self.effects) is int and self.effects == EFFECT_MASK,
              'the current private interface requires exact effect mask 14')

    def private_symbol(self):
        self.validate()
        parts = (PRIVATE_NAMESPACE, 'm', format(len(self.module), '04x'), self.module,
                 'f', format(len(self.symbol), '04x'), self.symbol, 'p',
                 format(len(self.parameters), '02x'),
                 ''.join(format(TYPE_NUMBERS[item], '02x') for item in self.parameters),
                 'r', format(TYPE_NUMBERS[self.result], '02x'), 'e0e')
        return ''.join(parts)


@dataclass(frozen=True)
class ImportedFunction:
    alias: str
    signature: Signature


@dataclass(frozen=True)
class CallSite:
    block: str
    operation_index: int
    target: str
    parameters: tuple[str, ...]
    result: str


@dataclass(frozen=True)
class SourceBlock:
    name: str
    parameters: tuple[tuple[str, str], ...]
    edges: tuple[tuple[str, tuple[str, ...]], ...]
    operation_count: int


@dataclass(frozen=True)
class SourceFunction:
    name: str
    parameters: tuple[tuple[str, str], ...]
    result: str
    entry: str
    blocks: tuple[SourceBlock, ...]
    calls: tuple[CallSite, ...]
    operation_count: int
    distinct_value_names: int
    body: bytes

    def signature(self, module):
        return Signature(module, self.name, tuple(item[1] for item in self.parameters), self.result)


@dataclass(frozen=True)
class ModulePacket:
    module: str
    imports: tuple[ImportedFunction, ...]
    exports: tuple[str, ...]
    source: bytes
    functions: tuple[SourceFunction, ...]
    packet_sha256: str
    source_sha256: str
    profile: str = PROFILE
    native_qualified: bool = False
    borrowed_authority_proved: bool = False


@dataclass(frozen=True)
class WorkspaceView:
    modules: tuple[ModulePacket, ...]
    entry: tuple[str, str]
    resolved_imports: tuple[tuple[str, str, str], ...]
    reachable_functions: tuple[tuple[str, str], ...]
    function_count: int
    block_count: int
    operation_count: int
    native_qualified: bool = False
    full_semantic_admission_proved: bool = False


class _Cursor:
    def __init__(self, raw):
        self.raw, self.at = raw, 0

    def take(self, size):
        _need(type(size) is int and 0 <= size <= len(self.raw) - self.at,
              'truncated packet field')
        start = self.at
        self.at += size
        return self.raw[start:self.at]

    def words(self, count):
        return struct.unpack('<' + 'Q' * count, self.take(count * 8))

    def identifier(self, size):
        _need(type(size) is int and 1 <= size <= 128, 'interface name extent is outside one to 128 bytes')
        try:
            value = self.take(size).decode('ascii')
        except UnicodeError as failure:
            raise PacketError('interface name is not ASCII') from failure
        return _name(value)


def _typed_names(text):
    result = []
    for item in text.split(',') if text else ():
        pair = item.split(':')
        _need(len(pair) == 2 and _VALUE.fullmatch(pair[0]) is not None and pair[1] in TYPE_NUMBERS,
              'invalid typed SSA parameter')
        result.append((pair[0], pair[1]))
    _need(len(result) <= LOGICAL_SLOT_LIMIT and len({name for name, _ in result}) == len(result),
          'duplicate or excessive logical parameters')
    return tuple(result)


def _arguments(text, local):
    values = tuple(text.split(',')) if text else ()
    _need(len(values) <= LOGICAL_SLOT_LIMIT
          and all(_VALUE.fullmatch(name) is not None and name in local for name in values),
          'operation or edge uses an unavailable local value')
    return tuple(local[name] for name in values)


def _attributes(text):
    if text is None:
        return {}

    def pairs(items):
        result = {}
        for key, value in items:
            _need(key not in result, 'duplicate operation attribute')
            result[key] = value
        return result

    try:
        value = json.loads(text, object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(PacketError('nonfinite attribute')))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as failure:
        raise PacketError('invalid operation attribute JSON') from failure
    _need(type(value) is dict, 'operation attributes must be one object')
    return value


def _operation_types(op, args, output, attrs):
    """Local types for this profile, not an ownership or code-generation proof."""
    if op == 'const':
        _need(not args and output in SCALAR_TYPES and set(attrs) == {'value'}, 'invalid scalar constant')
        value = attrs['value']
        if output == 'bool':
            _need(type(value) is bool, 'a bool literal must be true or false')
        else:
            _need(type(value) is int and 0 <= value < (1 << INTEGER_WIDTHS[output]),
                  'constant is outside its declared unsigned width')
        return
    if op == 'call':
        _need(set(attrs) == {'function'} and type(attrs['function']) is str
              and _NAME.fullmatch(attrs['function']) is not None
              and args and output in RESULT_TYPES, 'invalid declared scalar call')
        return
    if op == 'int.cast':
        _need(len(args) == 1 and args[0] in INTEGER_WIDTHS and output in INTEGER_WIDTHS
              and attrs == {'mode': 'wrap'}, 'this private profile accepts only an unsigned wrap cast')
        return
    _need(not attrs, 'this operation does not accept attributes')
    if op in _INTEGER_BINARY:
        # Checked unsigned div/rem retain a runtime trap on a zero divisor.
        # This data reader checks types only. It neither evaluates division
        # nor rejects every variable or zero literal divisor at source level.
        _need(len(args) == 2 and args[0] == args[1] == output and output in INTEGER_WIDTHS,
              'integer operation needs equal unsigned operand and result types')
    elif op in ('bool.and', 'bool.or'):
        _need(args == ('bool', 'bool') and output == 'bool', 'bool operation has nonboolean operands or result')
    elif op in _COMPARISONS:
        allowed = SCALAR_TYPES if op in ('compare.eq', 'compare.ne') else INTEGER_WIDTHS
        _need(len(args) == 2 and args[0] == args[1] and args[0] in allowed and output == 'bool',
              'comparison operand or result types differ')
    elif op == 'select':
        _need(len(args) == 3 and args[0] == 'bool' and args[1] == args[2] == output
              and output in SCALAR_TYPES, 'select needs a bool condition and equal scalar alternatives')
    elif op == 'buffer.len':
        _need(len(args) == 1 and args[0] in RESOURCE_TYPES and output == 'usize', 'invalid borrowed length')
    elif op in ('buffer.load', 'buffer.load.u64.le'):
        wanted = 'u8' if op == 'buffer.load' else 'u64'
        _need(len(args) == 2 and args[0] in RESOURCE_TYPES and args[1] == 'usize' and output == wanted,
              'invalid borrowed load types')
    elif op in ('buffer.store', 'buffer.store.u64.le'):
        wanted = 'u8' if op == 'buffer.store' else 'u64'
        _need(args == ('mutbuf', 'usize', wanted) and output is None, 'invalid mutable store types')
    elif op == 'buffer.fill_range':
        _need(args == ('mutbuf', 'usize', 'usize', 'u8') and output is None, 'invalid mutable fill types')
    else:
        raise PacketError('operation is outside the current private Core subset')


def inspect_source(source, module, imports=()):
    """Independently check every function body, local type and declared CFG edge."""
    _name(module)
    _need(type(source) is bytes and 0 < len(source) <= PACKET_LIMIT
          and source.endswith(b'\n') and b'\r' not in source, 'invalid complete source extent or line framing')
    try:
        lines = source.decode('ascii').splitlines(keepends=True)
    except UnicodeError as failure:
        raise PacketError('module source must be ASCII') from failure
    _need(all(line != '\n' and line.endswith('\n') for line in lines),
          'native source framing does not allow blank lines')
    _need(lines[0] == f'hia-asm.v1 hepta.hia.program.v9 {module}\n', 'packet/source module identity differs')
    _need(type(imports) is tuple and len(imports) < FUNCTION_LIMIT, 'invalid imported interface inventory')
    imported = {}
    for item in imports:
        _need(type(item) is ImportedFunction and type(item.signature) is Signature, 'invalid imported interface')
        _name(item.alias)
        item.signature.validate()
        _need(item.alias not in imported and item.signature.module != module, 'duplicate or same-module import')
        imported[item.alias] = item.signature
    index, functions, total_blocks, total_ops = 1, [], 0, 0
    while index < len(lines):
        start = index
        declaration = _FUNCTION.fullmatch(lines[index][:-1])
        _need(declaration is not None, 'unrecognized function header')
        name, parameter_text, result_type, entry = declaration.groups()
        parameters = _typed_names(parameter_text)
        Signature(module, name, tuple(typ for _, typ in parameters), result_type).validate()
        index += 1
        definitions, blocks, calls, operation_count = set(), [], [], 0
        while index < len(lines) and lines[index] != 'end\n':
            block_header = _BLOCK.fullmatch(lines[index][:-1])
            _need(block_header is not None, 'unrecognized block header')
            block_name, block_parameter_text = block_header.groups()
            block_parameters = _typed_names(block_parameter_text)
            _need(all(value not in definitions for value, _ in block_parameters), 'SSA parameter redefined')
            definitions.update(value for value, _ in block_parameters)
            _need(len(definitions) <= LOCAL_VALUE_LIMIT, 'source exceeds unchanged local-value capacity')
            local, block_operations = dict(block_parameters), 0
            index += 1
            while index < len(lines):
                operation = _OPERATION.fullmatch(lines[index][:-1])
                if operation is None:
                    break
                output_text, opcode, argument_text, attribute_text = operation.groups()
                args = _arguments(argument_text, local)
                if output_text == '_':
                    output_name = output_type = None
                else:
                    output_name, output_type = _typed_names(output_text)[0]
                    _need(output_name not in definitions, 'SSA operation output redefined')
                attrs = _attributes(attribute_text)
                _operation_types(opcode, args, output_type, attrs)
                if opcode == 'call':
                    calls.append(CallSite(block_name, operation_count, attrs['function'], args, output_type))
                if output_name is not None:
                    definitions.add(output_name)
                    local[output_name] = output_type
                block_operations += 1
                operation_count += 1
                _need(operation_count + total_ops <= OPERATION_LIMIT and len(definitions) <= LOCAL_VALUE_LIMIT,
                      'source exceeds unchanged operation or local-value capacity')
                index += 1
            _need(index < len(lines), 'missing block terminator')
            terminator, edges = lines[index][:-1], []
            if terminator.startswith('  ret(') and terminator.endswith(')'):
                _need(_arguments(terminator[6:-1], local) == (result_type,), 'return differs from the scalar signature')
            else:
                if terminator.startswith('  jump '):
                    targets = (terminator[7:],)
                else:
                    pieces = terminator.split(' ')
                    _need(len(pieces) == 6 and pieces[:3] == ['', '', 'branch']
                          and local.get(pieces[3]) == 'bool', 'invalid conditional branch')
                    targets = pieces[4:]
                for text in targets:
                    edge = _EDGE.fullmatch(text)
                    _need(edge is not None, 'invalid CFG edge framing')
                    target, argument_text = edge.groups()
                    edges.append((target, _arguments(argument_text, local)))
            blocks.append(SourceBlock(block_name, block_parameters, tuple(edges), block_operations))
            _need(len(blocks) <= FUNCTION_BLOCK_LIMIT, 'function exceeds unchanged 256-block capacity')
            _need(len(blocks) + total_blocks <= BLOCK_LIMIT, 'source exceeds unchanged block capacity')
            index += 1
        _need(index < len(lines) and lines[index] == 'end\n' and blocks, 'missing function end or body')
        index += 1
        _need(blocks[0].name == entry and blocks[0].parameters == parameters, 'entry block and function slots differ')
        block_map = {block.name: block for block in blocks}
        _need(len(block_map) == len(blocks), 'duplicate block identifier')
        for block in blocks:
            for target, argument_types in block.edges:
                _need(target != entry, 'explicit CFG edge cannot target the private entry block')
                _need(target in block_map and argument_types == tuple(typ for _, typ in block_map[target].parameters),
                      'CFG edge differs from the target logical slots')
        reached, pending = set(), [entry]
        while pending:
            block = pending.pop()
            if block not in reached:
                reached.add(block)
                pending.extend(target for target, _ in block_map[block].edges)
        _need(reached == set(block_map), 'function contains a block unreachable from its declared entry')
        functions.append(SourceFunction(name, parameters, result_type, entry, tuple(blocks), tuple(calls),
                                        operation_count, len(definitions), ''.join(lines[start:index]).encode('ascii')))
        total_blocks += len(blocks)
        total_ops += operation_count
        _need(len(functions) + len(imported) <= FUNCTION_LIMIT, 'definitions plus imports exceed 128 records')
    locals_by_name = {fn.name: fn for fn in functions}
    _need(functions and len(locals_by_name) == len(functions)
          and not set(locals_by_name).intersection(imported), 'duplicate function or body/import collision')
    interfaces = {fn.name: fn.signature(module) for fn in functions}
    interfaces.update(imported)
    for fn in functions:
        for call in fn.calls:
            _need(call.target in interfaces, 'unresolved declared call')
            signature = interfaces[call.target]
            _need(call.parameters == signature.parameters and call.result == signature.result,
                  'call does not preserve the complete logical signature')
    return tuple(functions)


def decode_packet(raw, *, expected_sha256=None):
    """Read exactly one complete new-profile packet; never reinterpret old magic."""
    _need(type(raw) is bytes and 64 <= len(raw) <= PACKET_LIMIT, 'invalid complete module packet extent')
    digest = sha256(raw).hexdigest()
    if expected_sha256 is not None:
        _need(type(expected_sha256) is str and re.fullmatch(r'[0-9a-f]{64}', expected_sha256) is not None
              and digest == expected_sha256, 'externally bound complete packet SHA256 differs')
    cursor = _Cursor(raw)
    _need(cursor.take(8) == MAGIC, 'packet does not select HIACPR01')
    version, module_bytes, import_count, export_count, source_bytes, zero_a, zero_b = cursor.words(7)
    _need(version == 1 and zero_a == zero_b == 0, 'unsupported version or reserved header words')
    _need(import_count < FUNCTION_LIMIT and export_count <= FUNCTION_LIMIT and 0 < source_bytes <= PACKET_LIMIT,
          'packet counts exceed the original bounded profile')
    module = cursor.identifier(module_bytes)
    imports, aliases = [], set()
    for _ in range(import_count):
        alias_size, module_size, symbol_size, count, result, effects, *types = cursor.words(22)
        _need(1 <= count <= LOGICAL_SLOT_LIMIT and all(value == 0 for value in types[count:]),
              'invalid parameter count or unused parameter type words')
        _need(result in TYPE_NAMES and all(value in TYPE_NAMES for value in types[:count]), 'unrecognized type code')
        alias, target_module, symbol = (cursor.identifier(size) for size in (alias_size, module_size, symbol_size))
        signature = Signature(target_module, symbol, tuple(TYPE_NAMES[value] for value in types[:count]),
                              TYPE_NAMES[result], effects)
        signature.validate()
        _need(alias not in aliases and target_module != module, 'duplicate alias or same-module import')
        aliases.add(alias)
        imports.append(ImportedFunction(alias, signature))
    exports = []
    for _ in range(export_count):
        local_size, symbol_size = cursor.words(2)
        local, symbol = cursor.identifier(local_size), cursor.identifier(symbol_size)
        _need(local == symbol and local not in exports, 'renamed or duplicate private export')
        exports.append(local)
    source = cursor.take(source_bytes)
    _need(cursor.at == len(raw), 'trailing bytes after the complete source')
    functions = inspect_source(source, module, tuple(imports))
    _need(set(exports) <= {fn.name for fn in functions}, 'export has no real local body')
    return ModulePacket(module, tuple(imports), tuple(exports), source, functions, digest, sha256(source).hexdigest())


def resolve_packets(raw_packets, *, entry, require_all_reachable=False):
    """Resolve full private interfaces as data; this neither links nor runs ELF."""
    _need(type(raw_packets) is tuple and 1 <= len(raw_packets) <= DATA_MODULE_LIMIT
          and all(type(raw) is bytes for raw in raw_packets)
          and sum(len(raw) for raw in raw_packets) <= DATA_WORKSPACE_LIMIT, 'workspace exceeds the data-reader envelope')
    _need(type(entry) is tuple and len(entry) == 2 and type(require_all_reachable) is bool, 'explicit module/entry required')
    _name(entry[0])
    _name(entry[1])
    modules = tuple(decode_packet(raw) for raw in raw_packets)
    by_module = {module.module: module for module in modules}
    _need(len(by_module) == len(modules), 'duplicate provider module')
    functions = {(module.module, fn.name): fn for module in modules for fn in module.functions}
    exported = {(module.module, name): functions[module.module, name].signature(module.module)
                for module in modules for name in module.exports}
    _need(entry in exported, 'entry must select one explicitly exported real body')
    _need(len({signature.private_symbol() for signature in exported.values()}) == len(exported), 'private symbol collision')
    graph, resolved = {}, []
    for module in modules:
        imports = {item.alias: item.signature for item in module.imports}
        local = {fn.name for fn in module.functions}
        for alias, signature in imports.items():
            key = (signature.module, signature.symbol)
            _need(key in exported and exported[key] == signature, 'missing or differently typed exported provider')
            resolved.append((module.module, alias, signature.private_symbol()))
        for fn in module.functions:
            targets = []
            for call in fn.calls:
                if call.target in local:
                    targets.append((module.module, call.target))
                else:
                    target = imports[call.target]
                    targets.append((target.module, target.symbol))
            graph[module.module, fn.name] = tuple(targets)
    reached, pending = set(), [entry]
    while pending:
        node = pending.pop()
        if node not in reached:
            reached.add(node)
            pending.extend(graph[node])
    _need(not require_all_reachable or reached == set(functions), 'entry does not reach every retained function')
    return WorkspaceView(modules, entry, tuple(resolved), tuple(sorted(reached)), len(functions),
                         sum(len(fn.blocks) for fn in functions.values()),
                         sum(fn.operation_count for fn in functions.values()))


@dataclass(frozen=True)
class SlotView:
    signature: Signature
    words: tuple[tuple[int, int], ...]
    external_canonical: bool
    borrowed_authority_proved: bool = False
    native_qualified: bool = False


def _validate_slots(signature, slots, *, external):
    _need(type(signature) is Signature, 'an explicit private signature is required')
    signature.validate()
    _need(type(slots) is tuple and len(slots) == len(signature.parameters), 'logical argument slot count differs')
    for typ, pair in zip(signature.parameters, slots, strict=True):
        _need(type(pair) is tuple and len(pair) == 2, 'each logical slot has exactly two words')
        first, second = (_word(value) for value in pair)
        if typ in RESOURCE_TYPES:
            _need(first + second < (1 << 64), 'borrowed descriptor address interval wraps')
        else:
            _need(not external or second == 0, 'external scalar reserved word is not zero')
            _need(typ != 'bool' or first in (0, 1), 'bool word must be exactly zero or one')
    return SlotView(signature, slots, external)


def validate_external_slots(signature, slots):
    """Validate canonical transport words; pointed-to regions still need an owner."""
    return _validate_slots(signature, slots, external=True)


def validate_private_slots(signature, slots):
    """Check private logical values while leaving unused scalar word one uninterpreted."""
    return _validate_slots(signature, slots, external=False)


def decode_external_slots(signature, raw):
    _need(type(signature) is Signature, 'an explicit private signature is required')
    signature.validate()
    _need(type(raw) is bytes and len(raw) == 16 * len(signature.parameters), 'complete external slot bytes differ')
    slots = tuple(struct.unpack_from('<2Q', raw, index * 16) for index in range(len(signature.parameters)))
    return validate_external_slots(signature, slots)


def validate_result_word(signature, value):
    _need(type(signature) is Signature, 'an explicit private signature is required')
    signature.validate()
    _word(value)
    _need(value < (1 << INTEGER_WIDTHS[signature.result]), 'result does not fit its complete declared scalar width')
    return value


def pack_live_budget(depth, stack_bytes):
    _need(type(depth) is int and 0 <= depth <= MAX_LIVE_DEPTH
          and type(stack_bytes) is int and 0 <= stack_bytes <= MAX_PRIVATE_STACK_BYTES,
          'remaining live budget exceeds the admitted owner limits')
    return (stack_bytes << DEPTH_BITS) | depth


def unpack_live_budget(word):
    _word(word)
    depth, stack_bytes = word & DEPTH_MASK, word >> DEPTH_BITS
    _need(pack_live_budget(depth, stack_bytes) == word, 'noncanonical remaining live budget')
    return depth, stack_bytes


def enter_private_frame(incoming_word, frame_bytes):
    """Model the existing pre-probe guard/subtraction, not emitted-code correctness."""
    depth, stack_bytes = unpack_live_budget(incoming_word)
    _need(type(frame_bytes) is int and MIN_FRAME_BYTES <= frame_bytes <= MAX_FRAME_BYTES
          and frame_bytes % 16 == 0, 'frame is outside the existing aligned private layout')
    cost_bytes = frame_bytes + 16
    _need(depth > 0 and stack_bytes >= cost_bytes, 'private depth or stack budget is exhausted')
    result = incoming_word - ((cost_bytes << DEPTH_BITS) + 1)
    _need(result == pack_live_budget(depth - 1, stack_bytes - cost_bytes), 'packed budget subtraction differs')
    return result


def validate_call_handoff(parent_remaining_word, transmitted_word):
    """A direct private call must transmit the parent's saved value without reset."""
    unpack_live_budget(parent_remaining_word)
    unpack_live_budget(transmitted_word)
    _need(transmitted_word == parent_remaining_word, 'private import reset or changed the shared live budget')
    return transmitted_word
