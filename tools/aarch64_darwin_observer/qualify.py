"""Execute frozen finite AArch64 seed controls on a named Darwin ARM CPU.

Clang assembles/links the independent observer and uses .incbin for exact target
bytes. No target HIA source is compiled by Clang. No executable mapping, signing
entitlement, or host policy is changed. This does not qualify Linux installation.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import tarfile
import time
import traceback

ARCHIVE_SHA = '917eea8fe4be323386ded72bec36cfb864a7c8eeffcd1bd2e1fc3f0b001a600f'
COMPONENT = '21e1f87c47f5f8675aba8efb1ac80557e3f7779a'
GUARD = bytes.fromhex('91d34a687e39b2c50183d7f4689caab4')
REGISTERS = tuple(0x13579bdf24680000 + i for i in range(19, 30))

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def need(value, message):
    if not value:
        raise ValueError(message)

def create(path, raw, mode=0o400):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(mode)
    need(path.read_bytes() == raw, 'fresh evidence byte readback differs: ' + str(path))
    return path

def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def immediate(elf, offset, register):
    result = 0
    for half in range(4):
        word = struct.unpack_from('<I', elf, offset + half * 4)[0]
        base = (0xd2800000 if half == 0 else 0xf2800000) | (half << 21) | register
        need(word & ~(0xffff << 5) == base, 'original observer immediate encoding differs')
        result |= ((word >> 5) & 0xffff) << (half * 16)
    return result

def original_case(case, files):
    base = 'aarch64-execution-01/' + case['label'] + '/'
    elf, reference = files[base + 'observed.elf'], files[base + 'stdout.bin']
    need(pin(elf) == case['elf'] and pin(reference) == case['stdout'], 'original evidence bytes differ')
    need(elf[:7] == b'\x7fELF\x02\x01\x01' and struct.unpack_from('<H', elf, 18)[0] == 183,
         'original envelope is not AArch64 ELF')
    entry, program_offset = struct.unpack_from('<QQ', elf, 24)
    entry_size, count = struct.unpack_from('<HH', elf, 54)
    need(entry_size == 56 and count == 3, 'original envelope program table differs')
    text = struct.unpack_from('<II6Q', elf, program_offset)
    data = struct.unpack_from('<II6Q', elf, program_offset + 56)
    need(text[:2] == (1, 5) and data[:2] == (1, 6), 'original envelope segment permissions differ')
    end = text[2] + text[5]
    flat = elf[end - case['flat']['bytes']:end]
    need(pin(flat) == case['flat'], 'extracted target flat differs from frozen source-derived bytes')
    pc = entry - text[3] + text[2]
    arguments = [immediate(elf, pc + 50 * 4 + i * 16, i) for i in range(6)]
    payload = elf[data[2]:data[2] + data[5]]
    need(payload[:128] == bytes(128), 'original observation header is not empty')
    values, cursor = [], 128
    for i in range(3):
        pointer, extent = arguments[2*i:2*i+2]
        need(0 <= extent <= 1048576 and pointer == data[3] + cursor + 16,
             'original six-word ABI pointer or extent differs')
        need(payload[cursor:cursor+16] == GUARD
             and payload[cursor+16+extent:cursor+32+extent] == GUARD,
             'original guard bytes differ')
        values.append(payload[cursor+16:cursor+16+extent])
        cursor += extent + 32
    need(cursor == len(payload) and pin(values[0]) == case['source'], 'original source/payload differs')
    if not case['expected_trap']:
        check_observation(reference, values, darwin=False)
    return {'original': case, 'flat': flat, 'values': values, 'reference': reference}

def check_observation(raw, values, darwin):
    need(len(raw) == 128 + sum(len(value) + 32 for value in values), 'incomplete native observation')
    words = struct.unpack_from('<16Q', raw)
    need(words[0] <= 0xffffffff and words[1] == words[2] and words[1] % 16 == 0
         and words[3:14] == REGISTERS, 'u32 return, x19..x29 or aligned/restored SP differs')
    if darwin:
        need(words[14] == words[15], 'Darwin platform-reserved x18 changed')
    result, cursor = [], 128
    for value in values:
        need(raw[cursor:cursor+16] == GUARD and raw[cursor+16+len(value):cursor+32+len(value)] == GUARD,
             'actual buffer guard changed')
        result.append(raw[cursor+16:cursor+16+len(value)])
        cursor += len(value) + 32
    need(result[0] == values[0], 'actual read-only input changed')
    return words[0], result

def normalized(raw):
    # Address-dependent SP and Darwin's platform x18 are independently checked.
    value = bytearray(raw)
    value[8:24] = bytes(16)
    value[112:128] = bytes(16)
    return bytes(value)

def macho_locations(raw, flats):
    need(len(raw) >= 32, 'incomplete Mach-O observer')
    magic, cpu, unused_subtype, kind, count, total_commands, unused_flags, unused_reserved = (
        struct.unpack_from('<IiiIIIII', raw))
    need(magic == 0xfeedfacf and cpu == 0x0100000c and kind == 2
         and 32 + total_commands <= len(raw), 'observer is not a native ARM64 Mach-O executable')
    cursor, sections, symbols, text_vmaddr = 32, [], None, None
    signature = None
    for unused in range(count):
        command, size = struct.unpack_from('<II', raw, cursor)
        need(size >= 8 and cursor + size <= 32 + total_commands, 'Mach-O load command extent differs')
        if command == 0x19:
            segment = raw[cursor+8:cursor+24].split(b'\0', 1)[0]
            vmaddr, unused_vmsize, unused_fileoff, unused_filesize, unused_max, initial, nsects, unused_flags = (
                struct.unpack_from('<4Q4I', raw, cursor+24))
            if segment == b'__TEXT':
                need(initial == 5, 'Mach-O __TEXT initial mapping is not RX')
                text_vmaddr = vmaddr
            need(72 + 80*nsects <= size, 'Mach-O section table is incomplete')
            for index in range(nsects):
                fields = struct.unpack_from('<16s16sQQ8I', raw, cursor+72+80*index)
                if fields[0].split(b'\0', 1)[0] == b'__text' and segment == b'__TEXT':
                    sections.append({'address': fields[2], 'bytes': fields[3], 'offset': fields[4]})
        elif command == 2:
            symbols = struct.unpack_from('<4I', raw, cursor+8)
        elif command == 0x1d:
            start, length = struct.unpack_from('<2I', raw, cursor+8)
            need(start + length <= len(raw), 'Mach-O signature extent differs')
            signature = {'offset': start, **pin(raw[start:start+length])}
        cursor += size
    need(cursor == 32 + total_commands and text_vmaddr is not None and len(sections) == 1
         and symbols is not None, 'Mach-O target symbol/section inventory differs')
    symoff, nsyms, stroff, strsize = symbols
    need(symoff + nsyms*16 <= len(raw) and stroff + strsize <= len(raw), 'Mach-O symbol table extent differs')
    strings, table = raw[stroff:stroff+strsize], {}
    for i in range(nsyms):
        name_index, symbol_type, section, unused_desc, address = struct.unpack_from('<IBBHQ', raw, symoff+i*16)
        need(name_index < len(strings), 'Mach-O symbol name extent differs')
        name = strings[name_index:].split(b'\0', 1)[0].decode('ascii')
        if name.startswith('_a64_target_'):
            need(name not in table and symbol_type & 0x0e == 0x0e and section != 0,
                 'Mach-O target symbol is not unique defined text')
            table[name] = address
    section = sections[0]
    result = []
    for index, path in enumerate(flats):
        name = '_a64_target_' + str(index)
        start, end = table[name], table[name + '_end']
        flat = path.read_bytes()
        offset = section['offset'] + start - section['address']
        need(section['address'] <= start <= end <= section['address'] + section['bytes']
             and end - start == len(flat) and raw[offset:offset+len(flat)] == flat,
             '.incbin target bytes differ from the complete frozen flat')
        result.append({'symbol': name, 'vmaddr': start, 'file_offset': offset, 'text_vmaddr': text_vmaddr,
                       'flat': pin(flat), 'flat_source': str(path), 'section': '__TEXT,__text'})
    return {'targets': result, 'signature_blob': signature, 'text_vmaddr': text_vmaddr}

def build_observer(folder, source, flats):
    folder.mkdir()
    assembly = ['.section __TEXT,__text,regular,pure_instructions\n']
    declarations = ['#include <stddef.h>\nstruct target {const unsigned char *start,*end;};\n']
    for i, path in enumerate(flats):
        need('"' not in str(path) and '\n' not in str(path), 'unsafe .incbin path')
        name = 'a64_target_' + str(i)
        assembly.append('.p2align 2\n.globl _' + name + '\n.globl _' + name + '_end\n_' + name
                        + ':\n.incbin "' + str(path) + '"\n_' + name + '_end:\n')
        declarations.append('extern const unsigned char ' + name + '[], ' + name + '_end[];\n')
    declarations.append('const struct target targets[] = {\n')
    declarations.extend('{a64_target_%d,a64_target_%d_end},\n' % (i, i) for i in range(len(flats)))
    declarations.append('};\nconst size_t target_count = %d;\n' % len(flats))
    create(folder/'targets.S', ''.join(assembly).encode())
    create(folder/'targets.c', ''.join(declarations).encode())
    argv = ['/usr/bin/clang', '-arch', 'arm64', '-O2', '-Wall', '-Wextra', '-Werror',
            str(source/'observer.c'), str(source/'observer.S'), str(folder/'targets.S'),
            str(folder/'targets.c'), '-o', str(folder/'observer')]
    start = time.monotonic_ns()
    child = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    create(folder/'build.stdout', child.stdout)
    create(folder/'build.stderr', child.stderr)
    record = {'argv': argv, 'returncode': child.returncode, 'elapsed_ns': time.monotonic_ns()-start,
              'stdout': pin(child.stdout), 'stderr': pin(child.stderr), 'timeout_seconds': 20,
              'compiler_scope': 'independent observer, numeric linkage and exact .incbin only'}
    create(folder/'build.json', json_bytes(record))
    need(child.returncode == 0, 'ordinary native observer build refused; retained full compiler output')
    binary = (folder/'observer').read_bytes()
    record.update(executable=pin(binary), locations=macho_locations(binary, flats), path=str(folder/'observer'))
    create(folder/'binding.json', json_bytes(record))
    return record

def execute_case(folder, case, build, index, flat_path, object_paths):
    folder.mkdir()
    argv = [build['path'], str(index), str(flat_path), *(str(p) for p in object_paths), str(folder/'loaded-before.bin')]
    start = time.monotonic_ns()
    child = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    elapsed = time.monotonic_ns() - start
    create(folder/'stdout.bin', child.stdout)
    create(folder/'stderr.bin', child.stderr)
    result = {'label': case['original']['label'], 'argv': argv, 'returncode': child.returncode,
              'elapsed_ns': elapsed, 'wall_seconds': 20, 'cpu_seconds': 10, 'stack_bytes': 8388608,
              'stdout': pin(child.stdout), 'stderr': pin(child.stderr), 'passed': False,
              'original_case': case['original'], 'original_inputs': [pin(x) for x in case['values']],
              'observer': build['executable'], 'target': build['locations']['targets'][index]}
    try:
        flat = flat_path.read_bytes()
        need((folder/'loaded-before.bin').read_bytes() == flat, 'actual loaded bytes differ before execution')
        rows = [json.loads(line) for line in child.stderr.splitlines()]
        need(len(rows) == (1 if case['original']['expected_trap'] else 2), 'native mapping observations missing')
        for i, row in enumerate(rows):
            location = result['target']
            need(row['phase'] == ('before-call' if i == 0 else 'after-call') and row['protection'] == 5
                 and row['loaded_bytes'] == len(flat) and row['complete_bytes_equal'] is True
                 and row['target'] - row['image_base'] == location['vmaddr'] - location['text_vmaddr']
                 and row['cpu_seconds'] == 10 and row['stack_bytes'] == 8388608,
                 'actual loaded mapping differs from the bound Mach-O __TEXT target')
        result['actual_mappings'] = rows
        if case['original']['expected_trap']:
            need(child.returncode == -signal.SIGILL and not child.stdout, 'actual invalid instruction trap differs')
        else:
            need(child.returncode == 0, 'native target failed')
            need((folder/'loaded-before.bin.after').read_bytes() == flat, 'actual loaded bytes changed after execution')
            value, buffers = check_observation(child.stdout, case['values'], darwin=True)
            need(normalized(child.stdout) == normalized(case['reference']),
                 'native u32 result, complete buffers or preserved registers differ from frozen oracle controls')
            result.update(result=value, output=pin(buffers[1]), workspace=pin(buffers[2]),
                          x18_preserved=True, callee_saved_preserved=True, sp_aligned_and_restored=True)
        result['passed'] = True
    finally:
        create(folder/'execution.json', json_bytes(result))
    return result, child.stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--probe', action='store_true')
    args = parser.parse_args()
    need(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'native Darwin ARM host required')
    source = Path(__file__).resolve().parent
    out = args.output.absolute()
    out.mkdir()
    report = {'schema': 'hepta.hia.direct-aarch64-darwin-component.v1', 'passed': False,
              'component_commit': COMPONENT, 'scope': 'finite seed CPU/ABI/component on Darwin ARM64',
              'linux_hardware_qualified': False, 'android_qualified': False, 'ios_qualified': False,
              'installed_release_qualified': False, 'mcp_or_lan_recovery_qualified': False,
              'host': {'system': platform.system(), 'machine': platform.machine(), 'release': platform.release()},
              'reference_archive': None, 'cases': [], 'original_case_count': 526, 'probe_only': args.probe,
              'target_llvm_or_assembler_generation': False, 'host_policy_or_entitlements_changed': False,
              'original_per_call_limits': {'cpu_seconds': 10, 'wall_seconds': 20, 'stack_bytes': 8388608}}
    start = time.monotonic_ns()
    source_before = {name: pin((source/name).read_bytes()) for name in ('observer.c', 'observer.S', 'qualify.py')}
    def save():
        report['elapsed_ns'] = time.monotonic_ns() - start
        (out/'qualification.json').write_bytes(json_bytes(report))
    try:
        for key in ('hw.model', 'machdep.cpu.brand_string'):
            result = subprocess.run(['/usr/sbin/sysctl', '-n', key], capture_output=True, timeout=5)
            need(result.returncode == 0, 'named CPU identity unavailable')
            report['host'][key] = result.stdout.decode().strip()
        version = subprocess.run(['/usr/bin/clang', '--version'], capture_output=True, timeout=20)
        need(version.returncode == 0, 'observer compiler identity unavailable')
        create(out/'clang-version.stdout', version.stdout)
        create(out/'clang-version.stderr', version.stderr)
        report['clang'] = {'driver': pin(Path('/usr/bin/clang').read_bytes()), 'version': version.stdout.decode()}
        archive = args.archive.read_bytes()
        need(len(archive) == 976700 and pin(archive)['sha256'] == ARCHIVE_SHA, 'complete frozen evidence archive differs')
        report['reference_archive'] = pin(archive)
        files = {}
        with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as stream:
            for member in stream:
                need(member.isreg() and member.name not in files and member.size <= 16777216,
                     'original archive member inventory differs')
                files[member.name] = stream.extractfile(member).read()
        original = json.loads(files['aarch64-execution-01/qualification.json'])
        need(original['passed'] is True and len(original['cases']) == 526
             and len({row['label'] for row in original['cases']}) == 526, 'original complete controls differ')
        records = [original_case(row, files) for row in original['cases']]
        selected = [records[2]] if args.probe else records
        objects, flats, indices = {}, [], {}
        def object_path(raw):
            identity = pin(raw)['sha256']
            if identity not in objects:
                objects[identity] = create(out/'objects'/identity, raw)
            return objects[identity]
        for case in selected:
            digest = pin(case['flat'])['sha256']
            if digest not in indices:
                indices[digest] = len(flats)
                flats.append(object_path(case['flat']))
            case['objects'] = [object_path(raw) for raw in case['values']]
        corpus = [{'label': case['original']['label'], 'flat': pin(case['flat']),
                   'inputs': [pin(value) for value in case['values']], 'original_elf': case['original']['elf'],
                   'original_stdout': case['original']['stdout'], 'expected_trap': case['original']['expected_trap']}
                  for case in records]
        corpus_raw = json_bytes(corpus)
        create(out/'frozen-526-inputs.json', corpus_raw)
        report.update(frozen_526_inputs=pin(corpus_raw), observer_sources=source_before)
        initial_build = build_observer(out/'B1-observer', source, flats)
        report['initial_build'] = initial_build
        produced = {}
        for case in selected:
            label = case['original']['label']
            flat_path = object_path(case['flat'])
            build, index = initial_build, indices[pin(case['flat'])['sha256']]
            if label == 'self-compile-B3':
                flat_path = produced['B2']
                need(flat_path.read_bytes() == case['flat'], 'actual native B2 differs before fresh loading')
                build, index = build_observer(out/'B2-observer', source, [flat_path]), 0
                report['B2_build'] = build
            record, raw = execute_case(out/label, case, build, index, flat_path, case['objects'])
            report['cases'].append(record)
            if label in ('self-compile-B2', 'self-compile-B3'):
                value, buffers = check_observation(raw, case['values'], darwin=True)
                product = buffers[1][:value]
                need(product == records[0]['flat'], 'actual native compiler fixed point differs')
                name = label.rsplit('-', 1)[1]
                produced[name] = create(out/(name+'.flat'), product)
            save()
        if not args.probe:
            build = build_observer(out/'B3-observer', source, [produced['B3']])
            report['B3_build'] = build
            record, raw = execute_case(out/'native-B3-self-compile-B4', records[0], build, 0,
                                       produced['B3'], records[0]['objects'])
            value, buffers = check_observation(raw, records[0]['values'], darwin=True)
            product = buffers[1][:value]
            need(product == produced['B2'].read_bytes() == produced['B3'].read_bytes(), 'native B3 execution differs')
            create(out/'B4.flat', product)
            report['fresh_B3_execution'] = record
            report['native_fixed_point'] = {name: pin(path.read_bytes()) for name, path in produced.items()}
            report['native_fixed_point']['B4'] = pin(product)
        need({name: pin((source/name).read_bytes()) for name in source_before} == source_before,
             'independent observer sources changed during native execution')
        need(pin(args.archive.read_bytes()) == report['reference_archive'], 'reference archive changed')
        report.update(passed=True, native_controls=len(report['cases']), full_observer_source_readback=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        save()
    print(json.dumps({'passed': report['passed'], 'native_controls': report['native_controls'],
                      'probe_only': args.probe, 'elapsed_ns': report['elapsed_ns']}))

if __name__ == '__main__':
    main()
