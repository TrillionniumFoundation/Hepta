"""Observe comparison ELF/RX bytes and decode their bounded reachable ISA.

This is an observation of the ordinary trusted Linux loader, not an ELF
semantic proof or an execution authority. Original HIA proof readers remain
unchanged. All candidate descriptors and dlopen references stay alive through
timing. Native competitors retain their full optimization/ISA flags.
"""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import stat
import struct

from hepta.native_mapping_identity import verify_loaded_symbols
from hepta.hia_safe_core_loaded import _executable_ranges

MAX_ELF = 64 * 1024 * 1024
MAX_EXEC = 16 * 1024 * 1024
MAX_INSTRUCTIONS = 100000
# x86-64-v4 is the fixed primary ceiling, not a per-arm claim that a compiler
# must use every feature. CET ENDBR is recorded separately as a compatible
# landing pad; no other out-of-ceiling feature is silently accepted.
V4_FEATURES = frozenset((
    'INTEL8086', 'INTEL186', 'INTEL286', 'INTEL386', 'INTEL486', 'X64',
    'FPU', 'CPUID', 'CMOV', 'CX8', 'CX16', 'LAHF', 'MMX', 'FXSR', 'MULTIBYTENOP',
    'SSE', 'SSE2', 'SSE3', 'SSSE3', 'SSE4_1', 'SSE4_2', 'POPCNT',
    'AVX', 'AVX2', 'BMI1', 'BMI2', 'F16C', 'FMA', 'LZCNT', 'MOVBE',
    'XSAVE', 'OSXSAVE', 'AVX512F', 'AVX512BW', 'AVX512CD', 'AVX512DQ', 'AVX512VL',
))
ERROR_IMPORTS = frozenset(('abort', '__stack_chk_fail'))
FOLLOW_IMPORTS = frozenset(('memcpy', 'memmove'))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


class ELF:
    """Bounded ELF64 inventory for observation, including ordinary Rust/libc."""
    def __init__(self, raw):
        require(type(raw) is bytes and 64 <= len(raw) <= MAX_ELF, 'bounded ELF bytes required')
        self.raw = raw
        h = self.unpack('<16sHHIQQQIHHHHHH', 0)
        require(h[0][:7] == b'\x7fELF\x02\x01\x01' and h[1:4] == (3, 62, 1) and
                h[8] == 64 and h[9] == 56 and 1 <= h[10] <= 128 and
                h[11] == 64 and 1 <= h[12] <= 4096, 'expected bounded x86-64 ET_DYN')
        self.loads = []
        for i in range(h[10]):
            typ, flags, off, addr, _, filesz, memsz, align = self.unpack('<IIQQQQQQ', h[5] + i * 56)
            if typ != 1:
                continue
            require(flags in (4, 5, 6) and filesz <= memsz and addr + memsz < 1 << 64,
                    'invalid or writable executable PT_LOAD')
            self.slice(off, filesz)
            if flags & 1:
                require(0 < filesz == memsz <= MAX_EXEC, 'unbounded or zero-filled executable load')
            self.loads.append(dict(flags=flags, offset=off, addr=addr, filesz=filesz, memsz=memsz, align=align))
        require(self.loads and any(s['flags'] == 5 for s in self.loads), 'missing executable load')
        self.sections = [self.unpack('<IIQQQQIIQQ', h[6] + i * 64) for i in range(h[12])]
        for row in self.sections:
            if row[1] != 8:
                self.slice(row[4], row[5])
        self.symbols = {}
        tables = {}
        for index, row in enumerate(self.sections):
            if row[1] != 11:
                continue
            require(row[9] == 24 and row[5] % 24 == 0 and row[5] <= 24 * 100000 and
                    row[6] < len(self.sections), 'bad dynamic symbol table')
            strings = self.sections[row[6]]
            require(strings[1] == 3, 'dynamic symbol names need string table')
            values = []
            for at in range(row[4], row[4] + row[5], 24):
                name, info, other, section, value, size = self.unpack('<IBBHQQ', at)
                name = self.string(strings, name)
                symbol = dict(name=name, info=info, other=other, section=section, value=value, size=size)
                values.append(symbol)
                if name and section and info & 15 in (2, 10):
                    self.symbols.setdefault(name, []).append(symbol)
            tables[index] = values
        require(tables, 'missing dynamic symbol inventory')
        self.relocations = {}
        for row in self.sections:
            if row[1] != 4 or row[6] not in tables:
                continue
            require(row[9] == 24 and row[5] % 24 == 0 and row[5] <= 24 * 100000, 'bad RELA inventory')
            symbols = tables[row[6]]
            for at in range(row[4], row[4] + row[5], 24):
                offset, info, addend = self.unpack('<QQq', at)
                kind, index = info & 0xffffffff, info >> 32
                if kind not in (6, 7, 8):  # GLOB_DAT / JUMP_SLOT / RELATIVE; actual GOT read below
                    continue
                require(index < len(symbols) and offset not in self.relocations, 'ambiguous import slot')
                self.relocations[offset] = dict(name=symbols[index]['name'], kind=kind, addend=addend,
                                                value=symbols[index]['value'], section=symbols[index]['section'])

    def slice(self, offset, size):
        require(type(offset) is int and type(size) is int and 0 <= offset <= len(self.raw)
                and 0 <= size <= len(self.raw) - offset, 'out-of-file ELF extent')
        return self.raw[offset:offset + size]

    def unpack(self, fmt, offset):
        return struct.unpack(fmt, self.slice(offset, struct.calcsize(fmt)))

    def string(self, table, index):
        require(0 <= index < table[5], 'out-of-file symbol name')
        raw = self.slice(table[4], table[5])
        end = raw.find(b'\0', index)
        require(index <= end <= index + 4096, 'unbounded symbol name')
        return raw[index:end].decode('ascii')

    def export(self, name):
        candidates = self.symbols.get(name, [])
        require(len(candidates) == 1 and candidates[0]['info'] & 15 == 2 and candidates[0]['size'] > 0,
                'expected unique ordinary exported function: ' + name)
        symbol = candidates[0]
        self.executable_offset(symbol['value'])
        return symbol

    def executable_offset(self, value):
        rows = [s for s in self.loads if s['flags'] == 5 and s['addr'] <= value < s['addr'] + s['filesz']]
        require(len(rows) == 1, 'code address lacks unique executable file extent')
        s = rows[0]
        return s['offset'] + value - s['addr'], s['addr'] + s['filesz'] - value


def maps():
    raw = Path('/proc/self/maps').read_bytes()
    require(len(raw) <= 16 * 1024 * 1024, 'mapping inventory exceeds bound')
    result = []
    for line in raw.splitlines():
        fields = line.split(None, 5)
        require(len(fields) >= 5, 'incomplete mapping record')
        low, high = (int(x, 16) for x in fields[0].split(b'-'))
        major, minor = (int(x, 16) for x in fields[3].split(b':'))
        result.append(dict(low=low, high=high, permissions=fields[1].decode(), offset=int(fields[2], 16),
                           device_major=major, device_minor=minor, inode=int(fields[4]),
                           path=fields[5].decode() if len(fields) == 6 else None))
    return result


def read_fd(fd):
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_ELF, 'bounded ordinary file required')
    raw = os.pread(fd, before.st_size + 1, 0)
    after = os.fstat(fd)
    identity = lambda x: (x.st_dev, x.st_ino, x.st_mode, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
    require(len(raw) == before.st_size and identity(before) == identity(after), 'file changed during read')
    return raw, before


class Image:
    def __init__(self, path, symbols, expected):
        original = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            raw, _ = read_fd(original)
        finally:
            os.close(original)
        require(pin(raw) == expected, 'same-build library bytes changed')
        self.path = str(path)
        self.raw = raw
        self.identity = pin(raw)
        self.elf = ELF(raw)
        self.fd = os.memfd_create('hia-paired-native', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            offset = 0
            while offset < len(raw):
                count = os.write(self.fd, raw[offset:])
                require(count > 0, 'short sealed image write')
                offset += count
            fcntl.fcntl(self.fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
            self.library = ctypes.CDLL('/proc/self/fd/' + str(self.fd), mode=os.RTLD_NOW | os.RTLD_LOCAL)
            self.functions = {name: getattr(self.library, name) for name in symbols}
            self.mapping = verify_loaded_symbols(self.fd, self.functions)
            biases = set()
            for name, function in self.functions.items():
                symbol = self.elf.export(name)
                offset, _ = self.elf.executable_offset(symbol['value'])
                require(self.mapping['symbols'][name]['file_offset'] == offset, 'dlsym entry differs from actual ELF export')
                biases.add(ctypes.cast(function, ctypes.c_void_p).value - symbol['value'])
            require(len(biases) == 1, 'inconsistent loaded image bias')
            self.bias = biases.pop()
            self.before = self.observe()
        except BaseException:
            os.close(self.fd)
            raise

    def observe(self):
        raw, st = read_fd(self.fd)
        require(raw == self.raw, 'retained loaded file bytes differ')
        mapping = {'device_major': os.major(st.st_dev), 'device_minor': os.minor(st.st_dev), 'inode': st.st_ino}
        if hasattr(self, 'functions'):
            require(verify_loaded_symbols(self.fd, self.functions) == self.mapping, 'actual loaded symbols changed')
        observations = []
        memory = os.open('/proc/self/mem', os.O_RDONLY | os.O_CLOEXEC)
        try:
            for s in self.elf.loads:
                if s['flags'] != 5:
                    continue
                address = self.bias + s['addr']
                ranges = _executable_ranges(address, s['filesz'], s['offset'], mapping)
                actual = os.pread(memory, s['filesz'], address)
                expected = self.raw[s['offset']:s['offset'] + s['filesz']]
                require(actual == expected, 'actual whole RX bytes differ from final ELF')
                observations.append({'file_offset': s['offset'], 'vaddr': s['addr'], **pin(actual), 'ranges': ranges})
        finally:
            os.close(memory)
        return {'image': pin(self.raw), 'executable_segments': observations,
                'entry_mapping': getattr(self, 'mapping', None), 'whole_live_rx_bytes_equal': True}

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class Dependency(Image):
    def __init__(self, address):
        matches = [row for row in maps() if row['low'] <= address < row['high']]
        require(len(matches) == 1 and matches[0]['permissions'] == 'r-xp' and matches[0]['path'] and
                not matches[0]['path'].endswith(' (deleted)'), 'unavailable actual imported code mapping')
        row = matches[0]
        self.path = str(Path(row['path']).resolve(strict=True))
        self.fd = os.open(self.path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            self.raw, st = read_fd(self.fd)
            self.identity = pin(self.raw)
            require((os.major(st.st_dev), os.minor(st.st_dev), st.st_ino) ==
                    (row['device_major'], row['device_minor'], row['inode']), 'imported mapping file identity differs')
            self.elf = ELF(self.raw)
            file_offset = row['offset'] + address - row['low']
            segments = [s for s in self.elf.loads if s['flags'] == 5 and
                        s['offset'] <= file_offset < s['offset'] + s['filesz']]
            require(len(segments) == 1, 'ambiguous imported executable address')
            s = segments[0]
            self.bias = address - (s['addr'] + file_offset - s['offset'])
            self.before = self.observe()
        except BaseException:
            os.close(self.fd)
            raise


def isa_closure(image, symbol, dependencies):
    """Conservative reachable CFG; unresolved edges refuse same-ISA status."""
    from iced_x86 import Decoder, CpuidFeature, FlowControl, Mnemonic
    require(importlib.metadata.version('iced-x86') == '1.21.0', 'frozen decoder version differs')
    feature_names = {v: k for k, v in vars(CpuidFeature).items() if type(v) is int}
    flow_names = {v: k for k, v in vars(FlowControl).items() if type(v) is int}
    entry = ctypes.cast(image.functions[symbol], ctypes.c_void_p).value
    known = [image, *dependencies]
    pending, visited, occupied = [(image, entry)], {}, {}
    features, compatible, unresolved, imports, slots, error_edges = set(), set(), [], [], [], []
    fatal_bindings = {}
    memory = os.open('/proc/self/mem', os.O_RDONLY | os.O_CLOEXEC)
    try:
        def bind_fatal(owner, name, slot, raw):
            target = int.from_bytes(raw, 'little')
            actual = ctypes.cast(getattr(ctypes.CDLL(None), name), ctypes.c_void_p).value
            if actual != target:
                return None
            selected = next((candidate for candidate in known if any(
                s['flags'] == 5 and candidate.bias + s['addr'] <= target < candidate.bias + s['addr'] + s['filesz']
                for s in candidate.elf.loads)), None)
            if selected is None:
                selected = Dependency(target)
                dependencies.append(selected)
                known.append(selected)
            # Ordinary fatal imports are not IFUNCs. Bind the actual dlsym/GOT
            # target to their final ELF export as well as the complete RX file.
            if selected.bias + selected.elf.export(name)['value'] != target:
                return None
            row = {'name': name, 'caller_image_sha256': owner.identity['sha256'],
                   'slot_vaddr': slot - owner.bias, 'callee_image': selected.identity,
                   'callee_vaddr': target - selected.bias, 'actual_loaded_got_observed': True,
                   'same_process_dlsym_equal': True, 'ordinary_export_equal': True}
            fatal_bindings[owner.identity['sha256'], slot - owner.bias] = row
            return row

        def error_thunk(owner, address, depth=0):
            # A direct call to a PLT abort stub has no fallthrough. Follow only
            # a finite unconditional chain; a conditional branch refuses this
            # classification. These are explicitly excluded error paths, not
            # a claim that the general compiler/control-flow semantics proved
            # them unreachable for every possible input.
            if depth > 2:
                return None
            for _ in range(16):
                try:
                    off, available = owner.elf.executable_offset(address - owner.bias)
                except ValueError:
                    return None
                ins = Decoder(64, owner.raw[off:off + min(15, available)], ip=address).decode()
                if ins.is_invalid:
                    return None
                if ins.flow_control == FlowControl.NEXT:
                    address = ins.next_ip
                    continue
                if ins.flow_control in (FlowControl.CALL, FlowControl.UNCONDITIONAL_BRANCH):
                    return error_thunk(owner, ins.near_branch_target, depth + 1)
                if ins.flow_control in (FlowControl.INDIRECT_CALL, FlowControl.INDIRECT_BRANCH) and ins.is_ip_rel_memory_operand:
                    slot = ins.ip_rel_memory_address
                    relocation = owner.elf.relocations.get(slot - owner.bias)
                    if relocation is not None and relocation['name'] in ERROR_IMPORTS and not relocation['section']:
                        raw = os.pread(memory, 8, slot)
                        require(len(raw) == 8, 'short actual error GOT target read')
                        if bind_fatal(owner, relocation['name'], slot, raw) is not None:
                            return relocation['name'], [(slot, raw)]
                        return None
                    if relocation is not None and (relocation['kind'] == 8 or relocation['section']):
                        raw = os.pread(memory, 8, slot)
                        require(len(raw) == 8, 'short actual owned error GOT target read')
                        target = int.from_bytes(raw, 'little')
                        value = relocation['addend'] if relocation['kind'] == 8 else relocation['value']
                        require(target == owner.bias + value, 'owned error thunk target differs from final relocation')
                        terminal = error_thunk(owner, target, depth + 1)
                        if terminal is not None:
                            return terminal[0], [(slot, raw), *terminal[1]]
                return None
            return None

        while pending:
            owner, ip = pending.pop()
            key = (owner.identity['sha256'], ip - owner.bias)
            if key in visited:
                continue
            require(len(visited) < MAX_INSTRUCTIONS, 'ISA closure exceeds instruction bound')
            offset, available = owner.elf.executable_offset(ip - owner.bias)
            instruction = Decoder(64, owner.raw[offset:offset + min(15, available)], ip=ip).decode()
            require(not instruction.is_invalid and instruction.len and instruction.len <= available,
                    'invalid or truncated reachable instruction')
            for at in range(ip - owner.bias, ip - owner.bias + instruction.len):
                byte_key = (key[0], at)
                require(byte_key not in occupied or occupied[byte_key] == key, 'overlapping reachable instruction boundary')
                occupied[byte_key] = key
            names = {feature_names[v] for v in instruction.cpuid_features()}
            if instruction.mnemonic in (Mnemonic.ENDBR64, Mnemonic.ENDBR32):
                compatible.update(names)
            else:
                features.update(names)
            flow = instruction.flow_control
            visited[key] = {'image_sha256': key[0], 'file_offset': offset,
                            'bytes_hex': owner.raw[offset:offset + instruction.len].hex(),
                            'features': sorted(names), 'flow': flow_names[flow]}
            if flow == FlowControl.NEXT:
                pending.append((owner, instruction.next_ip))
            elif flow in (FlowControl.CALL, FlowControl.CONDITIONAL_BRANCH, FlowControl.UNCONDITIONAL_BRANCH):
                target = instruction.near_branch_target
                owner.elf.executable_offset(target - owner.bias)
                terminal = error_thunk(owner, target)
                if terminal is None:
                    pending.append((owner, target))
                else:
                    name, terminal_slots = terminal
                    slots.extend(terminal_slots)
                    error_edges.append({'name': name, 'caller_image_sha256': key[0],
                                        'file_offset': offset, 'terminal_unconditional_thunk': True})
                if flow == FlowControl.CONDITIONAL_BRANCH or (flow == FlowControl.CALL and terminal is None):
                    pending.append((owner, instruction.next_ip))
            elif flow in (FlowControl.INDIRECT_CALL, FlowControl.INDIRECT_BRANCH):
                nonreturning = False
                if not instruction.is_ip_rel_memory_operand:
                    unresolved.append({'image_sha256': key[0], 'file_offset': offset, 'reason': 'non-RIP indirect edge'})
                else:
                    slot = instruction.ip_rel_memory_address
                    relocation = owner.elf.relocations.get(slot - owner.bias)
                    own_relative = relocation is not None and (relocation['kind'] == 8 or relocation['section'] != 0)
                    if relocation is None or (not own_relative and relocation['name'] not in FOLLOW_IMPORTS | ERROR_IMPORTS):
                        unresolved.append({'image_sha256': key[0], 'file_offset': offset,
                                           'reason': 'unreviewed imported edge', 'relocation': relocation})
                    else:
                        raw = os.pread(memory, 8, slot)
                        require(len(raw) == 8, 'short actual GOT target read')
                        target = int.from_bytes(raw, 'little')
                        slots.append((slot, raw))
                        name = relocation['name']
                        if own_relative:
                            value = relocation['addend'] if relocation['kind'] == 8 else relocation['value']
                            require(target == owner.bias + value, 'actual owned indirect entry differs from final relocation')
                            owner.elf.executable_offset(value)
                            terminal = error_thunk(owner, target)
                            if terminal is None:
                                pending.append((owner, target))
                            else:
                                nonreturning = True
                                slots.extend(terminal[1])
                                error_edges.append({'name': terminal[0], 'caller_image_sha256': key[0],
                                                    'file_offset': offset, 'terminal_unconditional_thunk': True})
                        elif name in ERROR_IMPORTS:
                            if bind_fatal(owner, name, slot, raw) is None:
                                unresolved.append({'image_sha256': key[0], 'file_offset': offset,
                                                   'reason': 'unbound actual fatal import', 'name': name})
                            else:
                                nonreturning = True
                                error_edges.append({'name': name, 'caller_image_sha256': key[0], 'slot_vaddr': slot - owner.bias})
                        else:
                            current_symbol = ctypes.cast(getattr(ctypes.CDLL(None), name), ctypes.c_void_p).value
                            require(current_symbol == target, 'actual imported GOT target differs from same-process default libc symbol')
                            selected = None
                            for candidate in known:
                                if any(s['flags'] == 5 and candidate.bias + s['addr'] <= target <
                                       candidate.bias + s['addr'] + s['filesz'] for s in candidate.elf.loads):
                                    selected = candidate
                                    break
                            if selected is None:
                                selected = Dependency(target)
                                dependencies.append(selected)
                                known.append(selected)
                            imports.append({'name': name, 'caller_image_sha256': key[0], 'slot_vaddr': slot - owner.bias,
                                            'callee_image': selected.identity, 'callee_vaddr': target - selected.bias,
                                            'actual_loaded_got_observed': True, 'same_process_dlsym_equal': True})
                            pending.append((selected, target))
                if flow == FlowControl.INDIRECT_CALL and not nonreturning:
                    pending.append((owner, instruction.next_ip))
            elif flow == FlowControl.RETURN:
                pass
            elif flow == FlowControl.EXCEPTION and instruction.mnemonic == Mnemonic.UD2:
                error_edges.append({'name': 'UD2', 'caller_image_sha256': key[0], 'file_offset': offset})
            else:
                unresolved.append({'image_sha256': key[0], 'file_offset': offset, 'reason': 'unreviewed flow ' + flow_names[flow]})
    finally:
        os.close(memory)
    rows = sorted(visited.values(), key=lambda row: (row['image_sha256'], row['file_offset']))
    outside = sorted(features - V4_FEATURES)
    result = {'schema': 'hia.kernel-reachable-isa.v1', 'ceiling': 'x86-64-v4',
              'decoder': 'iced-x86==1.21.0', 'entry_symbol': symbol, 'image': pin(image.raw),
              'instruction_count': len(rows), 'instructions': rows, 'features': sorted(features),
              'compatible_landing_pad_features': sorted(compatible), 'outside_ceiling': outside,
              'unresolved': unresolved, 'imported_implementations': imports, 'error_edges_excluded': error_edges,
              'fatal_imported_implementations': [fatal_bindings[k] for k in sorted(fatal_bindings)],
              'same_ceiling_qualified': not unresolved and not outside,
              'scope': 'reachable CFG with explicitly declared fatal-error tails excluded; measured input behavior checked',
              'whole_language_semantics_proved': False}
    return result, slots


def recheck_slots(slots):
    fd = os.open('/proc/self/mem', os.O_RDONLY | os.O_CLOEXEC)
    try:
        require(all(os.pread(fd, len(raw), address) == raw for address, raw in slots),
                'actual imported implementation changed during timing')
    finally:
        os.close(fd)
