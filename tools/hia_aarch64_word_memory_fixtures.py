"""Independent whole-buffer oracles for direct AArch64 Core v9 word access."""
from tools.hia_aarch64_main_fixtures import ADAPTER, OBSERVER, driver, runtime_prefix
from tools.hia_word_memory_cases import ORDERS, expected, foreign_program, owned_program

VALUES = (0, 1, 0x80, 0xFEDCBA9876543210, (1 << 64) - 1)
POSITIONS = tuple((24, offset) for offset in range(8)) + ((8, 0), (9, 1), (17, 9), (24, 16))
BOUNDS = ((0, 0), (7, 0), (8, 1), (9, 2), (16, 9), (16, 16), (16, 17),
          (24, 1 << 32), (24, 1 << 63), (24, (1 << 64) - 1))


def owned_case():
    document = owned_program()
    rows = []
    for mode in ('load', 'store'):
        for order in ORDERS:
            for size, offset in ((8, 0), (9, 1), (24, 0), (24, 7), (24, 8), (24, 16)):
                for value in (0, 0xFEDCBA9876543210, (1 << 64) - 1):
                    probes = (0,) if mode == 'load' else sorted({0, max(0, offset - 1), offset,
                        offset + 7, min(size - 1, offset + 8), size - 1})
                    for probe in probes:
                        answer = expected(mode, order, size, offset, value, probe)
                        assert answer is not None
                        rows.append({'name': mode + '_' + order,
                            'arguments': [size, offset, value, probe], 'expected': answer})
    counters = (len(rows), len(rows), 0, 0)
    caller, _ = driver(document, rows, counters, kind='multi')
    lines = ['HIA_DIRECT_AARCH64 case ' + str(i) + ' ' + str(row['expected'])
             for i, row in enumerate(rows)]
    lines.append('HIA_AARCH64 resources ' + ' '.join(map(str, counters)))
    return {'name': 'word-owned', 'document': document, 'caller': caller,
            'expected_lines': lines, 'rows': rows, 'foreign': ()}


def _bytes(values):
    return '{' + ','.join(str(x) for x in values) + '}'


def borrowed_rows():
    rows = []
    for tag, (mode, order) in enumerate((mode, order) for mode in ('load', 'store') for order in ORDERS):
        for size, offset in POSITIONS:
            for value in VALUES:
                command = bytes([tag]) + offset.to_bytes(8, 'little') + value.to_bytes(8, 'little')
                initial = bytes((i * 17 + value) & 255 for i in range(64))
                target, result = bytearray(initial), bytearray([0xC3] * 8)
                if mode == 'load':
                    answer = int.from_bytes(initial[offset:offset + 8], ORDERS[order])
                    result[:] = answer.to_bytes(8, 'little')
                else:
                    target[offset:offset + 8] = value.to_bytes(8, ORDERS[order])
                rows.append({'tag': tag, 'mode': mode, 'order': order, 'size': size,
                    'offset': offset, 'value': value, 'command': list(command),
                    'initial': list(initial), 'target_after': list(target), 'result_after': list(result)})
    return rows


def borrowed_case(rows):
    declarations = []
    for index, row in enumerate(rows):
        for name, values in [('command', row['command']), ('initial', row['initial']),
                             ('target', row['target_after']), ('result', row['result_after'])]:
            declarations.append('static const hepta_u8 ' + name + str(index) + '[] = ' + _bytes(values) + ';')
    lines = [runtime_prefix('multi'), ADAPTER, OBSERVER,
        'extern hepta_u64 f0(const hepta_u8 *, hepta_size, hepta_u8 *, hepta_size, hepta_u8 *, hepta_size);',
        *declarations,
        # Keep all byte and guard checks, but compile their body only once.
        # Repeating it in smoke exceeded the independent caller's 45s budget.
        '__attribute__((noinline)) static int check_borrowed_case(',
        '    const hepta_u8 *command, const hepta_u8 *initial,',
        '    const hepta_u8 *expected_target, const hepta_u8 *expected_result, hepta_size size) {',
        '  hepta_u8 source[19], target[66], result[10];',
        '  memset(source, 0x5a, sizeof(source));',
        '  memcpy(source + 1, command, 17);',
        '  memset(target, 0xa5, sizeof(target));',
        '  memcpy(target + 1, initial, 64);',
        '  memset(result, 0xc3, sizeof(result));',
        '  if (f0(source + 1, 17, target + 1, size, result + 1, 8) != 8) return 50;',
        '  for (hepta_size i = 0; i < 17; ++i) if (source[i + 1] != command[i]) return 51;',
        '  for (hepta_size i = 0; i < 64; ++i) if (target[i + 1] != expected_target[i]) return 52;',
        '  for (hepta_size i = 0; i < 8; ++i) if (result[i + 1] != expected_result[i]) return 53;',
        '  if (source[0] != 0x5a || source[18] != 0x5a || target[0] != 0xa5 || target[65] != 0xa5',
        '      || result[0] != 0xc3 || result[9] != 0xc3) return 54;',
        '  return 0;',
        '}',
        'static int smoke(void) {',
        '  if (!memory_primitives_ok()) return 39;',
        '  int status;']
    for index, row in enumerate(rows):
        n = str(index)
        lines += ['  status = check_borrowed_case(command' + n + ', initial' + n + ', target' + n
                  + ', result' + n + ', ' + str(row['size']) + ');',
            '  if (status) return status;',
            '  trace_case(' + n + ', 8);']
    lines += ['  write_counters();',
        '  return successful_allocations || releases || outstanding || denied_allocations ? 55 : 0;',
        '}', '__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }']
    expected_lines = ['HIA_DIRECT_AARCH64 case ' + str(i) + ' 8' for i in range(len(rows))]
    expected_lines.append('HIA_AARCH64 resources 0 0 0 0')
    return {'name': 'word-borrowed', 'document': foreign_program(), 'caller': '\n'.join(lines) + '\n',
            'expected_lines': expected_lines, 'foreign': (('f0', 64),)}


def bounds_rows():
    return [{'tag': tag, 'mode': mode, 'order': order, 'size': size, 'offset': offset,
             'value': 0xFEDCBA9876543210}
            for tag, (mode, order) in enumerate((mode, order) for mode in ('load', 'store') for order in ORDERS)
            for size, offset in BOUNDS]


def bounds_case(index, row):
    prefix = runtime_prefix('multi')
    original = '__attribute__((noreturn)) void abort(void) { hepta_exit(134); }'
    assert prefix.count(original) == 1
    prefix = prefix.replace(original,
        '__attribute__((noreturn)) void word_bounds_abort(void);\n'
        '__attribute__((noreturn)) void abort(void) { word_bounds_abort(); }')
    command = bytes([row['tag']]) + row['offset'].to_bytes(8, 'little') + row['value'].to_bytes(8, 'little')
    caller = prefix + ADAPTER + OBSERVER + '\n' + r'''
extern hepta_u64 f0(const hepta_u8 *, hepta_size, hepta_u8 *, hepta_size, hepta_u8 *, hepta_size);
static hepta_u8 source[19], target[66], result[10];
static hepta_u8 source_before[19], target_before[66], result_before[10];
static volatile hepta_u32 requested;
__attribute__((noreturn)) void word_bounds_abort(void) {
    if (requested != 1) hepta_exit(50);
    for (hepta_size i = 0; i < sizeof(source); ++i) if (source[i] != source_before[i]) hepta_exit(51);
    for (hepta_size i = 0; i < sizeof(target); ++i) if (target[i] != target_before[i]) hepta_exit(52);
    for (hepta_size i = 0; i < sizeof(result); ++i) if (result[i] != result_before[i]) hepta_exit(53);
    if (successful_allocations || releases || outstanding || denied_allocations) hepta_exit(54);
    trace_case(0, 134);
    write_counters();
    hepta_exit(0);
}
static int smoke(void) {
    if (!memory_primitives_ok()) return 39;
    memset(source, 0x5a, sizeof(source));
    memset(target, 0xa5, sizeof(target));
    memset(result, 0xc3, sizeof(result));
''' + '    const hepta_u8 command[17] = ' + _bytes(command) + ';\n' + r'''
    memcpy(source + 1, command, sizeof(command));
    memcpy(source_before, source, sizeof(source));
    memcpy(target_before, target, sizeof(target));
    memcpy(result_before, result, sizeof(result));
    requested = 1;
''' + '    (void)f0(source + 1, 17, target + 1, ' + str(row['size']) + ', result + 1, 8);\n' + r'''
    return 55;
}
__attribute__((noreturn)) void _start(void) { hepta_exit((hepta_u32)smoke()); }
'''
    return {'name': 'word-bounds-' + str(index).zfill(2), 'document': foreign_program(),
            'caller': caller, 'expected_lines': ['HIA_DIRECT_AARCH64 case 0 134',
                'HIA_AARCH64 resources 0 0 0 0'], 'foreign': (('f0', 64),)}
