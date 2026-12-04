"""Bind the fixed Core policy to complete current template records as data.

This authoring reader accepts only the existing literal template profile. It
does not interpret arbitrary HIA, compile a program, or relax a policy check.
"""
from hashlib import sha256
import re
import struct


ROLE_ORDER = (
    'catalog', 'capabilities', 'normalize_core', 'verify_core_json',
    'inspect_core_json', 'render_assembly', 'publish_program', 'publish_assembly',
    'import_assembly', 'dispatch', 'selfhost_component', 'emit_object', 'packed_exec',
)
STATIC_ROLES = {
    'packed_exec': 0, 'dispatch': 1, 'selfhost_component': 2, 'normalize_core': 3,
    'verify_core_json': 4, 'inspect_core_json': 5, 'catalog': 6, 'import_assembly': 7,
    'render_assembly': 8, 'capabilities': 9, 'emit_object': 10,
    'publish_program': 11, 'publish_assembly': 12,
}
_PROFILES = {
    'a': (7, '67f4b1011dc6ed037161e95d1bdcc11e0316706881927cbedc691664c8f8161c',
          'f6a1cafda66e8e524f7307ca6717143847c75fc0ad1a1e031a08605b65c8f3f9'),
    'b': (6, 'd8caf0cea712c45957fd21aea57b3e9ecd4162ee1ee55254762e399e4fa25e00',
          '5ced1dd825ab1f64be160a01ce5491a7f8dc298dec3a02916262725550c792b6'),
}
_POLICY_SHAPE = '9c4a6bd4eb56783a64065a089b31aa382f1934d6caab7b00e4bcf82bf9fe2f47'
_FUNCTION = re.compile(r'^fn f\d+\(.*?^end\n', re.M | re.S)
_CONSTANT = re.compile(r'  (v\d+):u64 = const\(\) \{"value":(\d+)\}')


def _text(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= 1 << 20:
        raise ValueError('static Core source extent differs')
    try:
        return raw.decode('ascii')
    except UnicodeDecodeError as error:
        raise ValueError('static Core source spelling differs') from error


def _literal_record(function, number, writer):
    guard = re.fullmatch(
        rf'fn f{number}\(v0:mutbuf\) -> \(u32\) effects\(read,write,trap\) entry\(b0\)\n'
        r'block b0\(v0:mutbuf\)\n'
        r'  v1:usize = buffer.len\(v0\)\n'
        r'  v2:u64 = int.cast\(v1\) \{"mode":"wrap"\}\n'
        r'  v3:u64 = const\(\) \{"value":(\d+)\}\n'
        r'  v4:bool = compare.lt\(v2,v3\)\n'
        r'  branch v4 b1\(v0\) b2\(v0\)\n'
        r'block b1\(v5:mutbuf\)\n'
        r'  v7:u64 = const\(\) \{"value":0\}\n'
        r'  v8:u32 = int.cast\(v7\) \{"mode":"wrap"\}\n'
        r'  ret\(v8\)\nblock b2\(v6:mutbuf\)\n(.*)end\n', function, re.S)
    if guard is None or not 112 < int(guard[1]) <= 8384:
        raise ValueError('static Core literal record guard differs')
    values, bound, record = {}, set(), bytearray()
    lines = guard[2].splitlines()
    if len(lines) < 3:
        raise ValueError('static Core literal record is incomplete')
    cast = re.fullmatch(r'  (v\d+):u32 = int.cast\((v\d+)\) \{"mode":"wrap"\}', lines[-2])
    if cast is None or lines[-1] != '  ret(' + cast[1] + ')':
        raise ValueError('static Core literal record return differs')
    write = re.compile(r'  (v\d+):u64 = call\(v6,(v\d+),(v\d+),(v\d+)\) '
                       + r'\{"function":"f' + str(writer) + r'"\}')
    for line in lines[:-2]:
        constant, output = _CONSTANT.fullmatch(line), write.fullmatch(line)
        instruction = constant if constant is not None else output
        if instruction is None or instruction[1] in bound:
            raise ValueError('static Core template contains a nonliteral or duplicate write')
        bound.add(instruction[1])
        if constant is not None:
            value = int(constant[2])
            if not 0 <= value < 1 << 64:
                raise ValueError('static Core literal word differs')
            values[constant[1]] = value
            continue
        if any(name not in values for name in output.group(2, 3, 4)):
            raise ValueError('static Core template write is not literal')
        offset, value, size = (values[name] for name in output.group(2, 3, 4))
        if offset != len(record) or not 1 <= size <= 8 or value >= 1 << (8 * size):
            raise ValueError('static Core template write extent differs')
        record.extend(value.to_bytes(size, 'little'))
        if len(record) > int(guard[1]):
            raise ValueError('static Core literal record overflows its declared extent')
    if cast[1] in bound or values.get(cast[2]) != len(record) or len(record) != int(guard[1]):
        raise ValueError('static Core literal record is not complete')
    size, count = struct.unpack_from('<2Q', record, 96)
    if not 5 <= size <= 8016 or not 1 <= count <= 32 or len(record) != 112 + 8 * count + size:
        raise ValueError('static Core adapter record layout differs')
    if sha256(record[112 + 8 * count:]).digest() != record[32:64]:
        raise ValueError('static Core adapter stub digest differs')
    return bytes(record)


def current_static_records(templates, adapter_sources):
    """Read all thirteen complete literal rows, including their source identities."""
    if type(templates) is not dict or set(templates) != {'a', 'b'}:
        raise ValueError('static Core template inventory differs')
    if type(adapter_sources) is not dict or set(adapter_sources) != set(ROLE_ORDER):
        raise ValueError('static Core adapter inventory differs')
    rows = {}
    for group, (count, selector_sha, helpers_sha) in _PROFILES.items():
        text = _text(templates[group])
        functions = _FUNCTION.findall(text)
        header = 'hia-asm.v1 hepta.hia.program.v8 adapter_templates_' + group + '\n'
        if (len(functions) != count + 6 or header + ''.join(functions) != text
                or any(not f.startswith('fn f' + str(i) + '(') for i, f in enumerate(functions))
                or sha256(functions[0].encode()).hexdigest() != selector_sha
                or sha256(''.join(functions[count + 1:]).encode()).hexdigest() != helpers_sha):
            raise ValueError('static Core template selector or helpers differ')
        for index, function in enumerate(functions[1:count + 1]):
            role = 2 * index + (group == 'b')
            rows[role] = _literal_record(function, index + 1, count + 3)
    if set(rows) != set(range(13)):
        raise ValueError('static Core template role coverage differs')
    result = {}
    for ordinal, name in enumerate(ROLE_ORDER, 1):
        source = adapter_sources[name]
        _text(source)
        record = rows[STATIC_ROLES[name]]
        if sha256(source).digest() != record[:32]:
            raise ValueError('static Core template source differs: ' + name)
        result[ordinal] = record
    return result


def _pin_names(ordinal):
    return tuple('v' + str(base + 43 * (ordinal - 1)) for base in (10, 20, 30, 40))


def _replace_word(block, name, value):
    pattern = r'(' + name + r':u64 = const\(\) \{"value":)\d+(\})'
    replaced, count = re.subn(pattern, lambda match: match[1] + str(value) + match[2], block)
    if count != 1:
        raise ValueError('static Core policy digest layout differs: ' + name)
    return replaced


def _policy(raw):
    text = _text(raw)
    matches = list(re.finditer(r'^fn f27\(.*?^end\n', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError('static Core policy row predicate differs')
    match, pins = matches[0], {}
    original = match[0]
    normalized = original
    for ordinal in range(1, 14):
        words = []
        for name in _pin_names(ordinal):
            values = re.findall(r'  ' + name + r':u64 = const\(\) \{"value":(\d+)\}', original)
            if len(values) != 1 or not 0 <= int(values[0]) < 1 << 64:
                raise ValueError('static Core policy digest word differs')
            words.append(int(values[0]))
            normalized = _replace_word(normalized, name, 0)
        pins[ordinal] = struct.pack('<4Q', *words)
    if sha256(normalized.encode()).hexdigest() != _POLICY_SHAPE:
        raise ValueError('static Core policy predicates or ordinals differ')
    return text, match, pins


def verify_static_adapter_pins(policy, templates, adapter_sources):
    records = current_static_records(templates, adapter_sources)
    _, _, pins = _policy(policy)
    for ordinal, record in records.items():
        if sha256(record).digest() != pins[ordinal]:
            raise ValueError('static Core policy row digest differs: ' + ROLE_ORDER[ordinal - 1])
    return records


def bind_static_adapter_pins(policy, templates, adapter_sources):
    """Replace only the existing digest words; retain every comparison and role."""
    records = current_static_records(templates, adapter_sources)
    text, match, _ = _policy(policy)
    block = match[0]
    for ordinal, record in records.items():
        for name, word in zip(_pin_names(ordinal), struct.unpack('<4Q', sha256(record).digest()), strict=True):
            block = _replace_word(block, name, word)
    updated = (text[:match.start()] + block + text[match.end():]).encode()
    verify_static_adapter_pins(updated, templates, adapter_sources)
    return updated
