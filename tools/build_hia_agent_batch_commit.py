"""Bootstrap the explicit Linux x86-64 HIA Agent Store operation executables."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_sqlite_build_inputs import capture_builder_inputs
from tools.build_hia_sqlite_pager import assemble
from tools.generate_hia_native_filter import read_adapter_binding, verify_adapter
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable


PARTS = {
    'writer': 'examples/hia_bootstrap/agent_transaction_writer.hepta',
    'stager': 'examples/hia_bootstrap/agent_transaction_stager.hepta',
    'producer': 'examples/hia_bootstrap/agent_transaction_producer.hepta',
    'namespace': 'examples/hia_bootstrap/agent_store/namespace_init.hepta',
}
VARIANTS = {
    'batch': ('hia-agent-batch-commit', b'HIA3PK01',
              'examples/hia_bootstrap/agent_transaction_stager_packer.hepta',
              'tools/hia_agent_transaction_stager_syscalls.S',
              {name: name + '_call_hole' for name in ('writer', 'stager', 'producer')}),
    'sealed': ('hia-agent-sealed-commit', b'HIAWPK01',
               'examples/hia_bootstrap/agent_transaction_writer_packer.hepta',
               'tools/hia_agent_transaction_writer_syscalls.S',
               {'writer': 'policy_call_hole'}),
    'initialize': ('hia-agent-store-init', b'HIALPK01',
                   'examples/hia_bootstrap/agent_store/namespace_init_packer.hepta',
                   'tools/hia_agent_store_init_syscalls.S',
                   {'namespace': 'policy_call_hole'}),
}
DRIVER = 'tools/build_hia_agent_batch_commit.py'
ELF_HEADER_SIZE = 176


def digest(raw):
    return sha256(raw).hexdigest()


def adapter_text_symbols(object_bytes):
    """Read text symbols from the ordinary ELF64 object produced by GNU as.

    This authoring-only reader accepts complete x86-64 relocatable objects.
    The independent readelf relocation and objcopy text checks remain in
    assemble_adapter. In particular, assembler labels have STT_NOTYPE as well
    as STT_FUNC; restricting this table to function symbols loses call holes.
    """
    raw = bytes(object_bytes)
    def refuse(message):
        raise ValueError('invalid adapter symbol object: ' + message)
    def extent(offset, size):
        if offset < 0 or size < 0 or offset > len(raw) or size > len(raw) - offset:
            refuse('section extent')
        return raw[offset:offset + size]
    if len(raw) < 64:
        refuse('ELF header')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    ident, kind, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr = header
    if (ident != b'\x7fELF\x02\x01\x01' + bytes(9)
            or (kind, machine, version, entry, phoff, flags, ehsize, phsize, phnum, shsize)
            != (1, 62, 1, 0, 0, 0, 64, 0, 0, 64)
            or not 0 < shstr < shnum < 0xff00 or shoff < 64):
        refuse('ordinary ELF64 relocatable profile')
    table = extent(shoff, shnum * 64)
    sections = [struct.unpack_from('<IIQQQQIIQQ', table, offset)
                for offset in range(0, len(table), 64)]
    if any(sections[0]):
        refuse('null section')
    for index, section in enumerate(sections[1:], 1):
        _, section_kind, _, address, offset, size, link, _, align, _ = section
        if address != 0 or (align and align & (align - 1)) or link >= shnum:
            refuse('section metadata')
        if section_kind != 8:  # SHT_NOBITS has no bytes in the object file.
            extent(offset, size)
            if size and (offset < 64 or not (offset + size <= shoff or offset >= shoff + len(table))):
                refuse('section overlaps ELF metadata')
    occupied = sorted((row[4], row[4] + row[5]) for row in sections[1:]
                      if row[1] != 8 and row[5])
    if any(left[1] > right[0] for left, right in zip(occupied, occupied[1:])):
        refuse('overlapping section payloads')
    strings_section = sections[shstr]
    if strings_section[1] != 3:
        refuse('section string table')
    section_strings = extent(strings_section[4], strings_section[5])
    def string(table_bytes, offset):
        if not table_bytes or table_bytes[0] != 0 or not 0 <= offset < len(table_bytes):
            refuse('string offset')
        end = table_bytes.find(b'\0', offset)
        if end < 0:
            refuse('unterminated string')
        try:
            return table_bytes[offset:end].decode('ascii')
        except UnicodeDecodeError:
            refuse('non-ASCII assembler name')
    names = [string(section_strings, row[0]) for row in sections]
    if names[shstr] != '.shstrtab' or names.count('.text') != 1 or names.count('.symtab') != 1:
        refuse('unique text and symbol sections')
    text_index = names.index('.text')
    text = sections[text_index]
    if text[1] != 1 or text[2] != 6 or text[6] != 0 or text[7] != 0 or text[9] != 0:
        refuse('ordinary executable text')
    if any(row[2] & 4 and row[5] for i, row in enumerate(sections) if i != text_index):
        refuse('multiple executable sections')
    sym_index = names.index('.symtab')
    sym = sections[sym_index]
    if (sym[1] != 2 or sym[2] != 0 or sym[9] != 24 or sym[5] < 24 or sym[5] % 24
            or not 0 < sym[6] < shnum or not 0 < sym[7] <= sym[5] // 24):
        refuse('symbol table')
    if [i for i, row in enumerate(sections) if row[1] == 2] != [sym_index]:
        refuse('multiple symbol tables')
    strings = sections[sym[6]]
    if strings[1] != 3 or names[sym[6]] != '.strtab':
        refuse('symbol string table')
    symbol_strings = extent(strings[4], strings[5])
    entries = extent(sym[4], sym[5])
    if entries[:24] != bytes(24):
        refuse('null symbol')
    result = {}
    for ordinal in range(1, len(entries) // 24):
        name_at, info, other, section_index, value, size = struct.unpack_from('<IBBHQQ', entries, ordinal * 24)
        name = string(symbol_strings, name_at)
        binding, symbol_type = info >> 4, info & 15
        if (binding == 0) != (ordinal < sym[7]) or other & ~3:
            refuse('symbol binding or visibility')
        if section_index >= shnum and section_index not in (0xfff1, 0xfff2):
            refuse('symbol section index')
        if section_index != text_index:
            continue
        if symbol_type == 3:  # Anonymous STT_SECTION is not printed by nm -n.
            if name or binding != 0 or value != 0 or size != 0:
                refuse('text section symbol')
            continue
        if symbol_type not in (0, 1, 2):
            refuse('unsupported text symbol type')
        if value > text[5] or size > text[5] - value:
            refuse('text symbol extent')
        if binding == 2:  # Weak text is W/w, outside the previous T/t selection.
            continue
        if (binding not in (0, 1) or not name or name in result
                or any(not 33 <= ord(char) <= 126 for char in name)):
            refuse('text symbol identity')
        result[name] = value
    if result.get('_start') != 0:
        refuse('text entry')
    return result


def assemble_adapter(output, adapter, source):
    # Build-time verification only. The checked-in HIA packer assembles the
    # actual ELF; these tools independently check the retained syscall bytes.
    object_bytes = assemble(output, adapter, source)
    object_path = Path(adapter).name + '.o'
    commands = {
        'relocations': ['readelf', '-r', object_path],
        'text': ['objcopy', '-O', 'binary', '-j', '.text', object_path, 'adapter.text.bin'],
    }
    observations = {}
    for label, (command, *arguments) in commands.items():
        observations[label] = subprocess.run(
            ['/usr/bin/' + command, *arguments], stdin=subprocess.DEVNULL, capture_output=True,
            cwd=output, env={'PATH': '', 'LC_ALL': 'C'}, timeout=10, check=True,
        ).stdout
    if observations['relocations'].strip() != b'There are no relocations in this file.':
        raise ValueError('transaction syscall adapter must not contain ELF relocations')
    symbols = adapter_text_symbols(object_bytes)
    stub = (output / 'adapter.text.bin').read_bytes()
    if (output / object_path).read_bytes() != object_bytes or not stub or symbols.get('_start') != 0:
        raise ValueError('invalid transaction syscall adapter entry or object identity')
    return stub, symbols, digest(object_bytes)


def adapter_layout(output, adapter, source, call_symbols):
    stub, symbols, identity = assemble_adapter(output, adapter, source)
    holes = {name: symbols.get(symbol, 0) for name, symbol in call_symbols.items()}
    if (len(set(holes.values())) != len(holes)
            or any(not 0 < offset <= len(stub) - 4
                   or stub[offset - 1:offset + 4] != b'\xe8\0\0\0\0' for offset in holes.values())):
        raise ValueError('invalid transaction syscall adapter call placement')
    return stub, holes, identity


def verify_placement(binary, binding, parts, *, instructions=None):
    _, adapter_size, _ = binding
    images = bytearray()
    entries = []
    for image in parts.values():
        padding = (-(adapter_size + len(images))) % 8
        images.extend(bytes(padding))
        entries.append(len(images))
        images.extend(image)
    verify_adapter(binary, images, binding, entries=entries, instructions=instructions)


def build(output, compiler, cold_report, *, kind='batch'):
    executable_name, tag, packer, adapter, call_symbols = VARIANTS[kind]
    source_units = {label: PARTS[label] for label in call_symbols}
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    paths = (*source_units.values(), packer, adapter, DRIVER, 'tools/generate_hia_native_filter.py')
    sources = {name: (ROOT / name).read_bytes() for name in paths}
    binding_inputs = capture_builder_inputs(compiler, cold_report, compiler_bytes, cold_bytes,
                                            admitted, sources, root=ROOT)
    binding = read_adapter_binding(sources[packer], sources[adapter], calls=len(call_symbols))
    output.mkdir(mode=0o700)
    compiled = {}
    receipts = {}
    for label, source_name in {**source_units, 'packer': packer}.items():
        image_path, receipts[label] = compile_stage(output, label, compiler, sources[source_name])
        compiled[label] = (image_path, image_path.read_bytes())
        if digest(compiled[label][1]) != receipts[label]['produced_sha256']:
            raise ValueError('compiled transaction image identity changed')
    parts = {label: compiled[label][1] for label in source_units}
    payload = tag + b''.join(struct.pack('<Q', len(image)) for image in parts.values())
    payload += b''.join(parts.values())
    native_path, pack_receipt = compile_stage(output, executable_name, compiled['packer'][0],
                                             payload, output_extension='.elf')
    binary = native_path.read_bytes()
    if digest(binary) != pack_receipt['produced_sha256']:
        raise ValueError('native transaction executable identity changed')
    inspection = inspect_executable(binary)
    verify_placement(binary, binding, parts)
    if (current_sources() != admitted or compiler.read_bytes() != compiler_bytes
            or cold_report.read_bytes() != cold_bytes
            or any(path.read_bytes() != data for path, data in compiled.values())
            or (ROOT / adapter).read_bytes() != sources[adapter]
            or native_path.read_bytes() != binary):
        raise ValueError('transaction commit build input changed before publication')
    binding_inputs.unchanged()
    executable = output / executable_name
    with executable.open('xb') as stream:
        stream.write(binary)
        os.fchmod(stream.fileno(), 0o500)
    report = {
        'schema': ('hepta.hia.agent-store-init-build.v1' if kind == 'initialize'
                   else 'hepta.hia.agent-batch-commit-build.v1'),
        'status': {'batch': 'NATIVE_AGENT_BATCH_COMMIT_BUILT',
                   'sealed': 'NATIVE_AGENT_SEALED_COMMIT_BUILT',
                   'initialize': 'NATIVE_AGENT_STORE_INIT_BUILT'}[kind],
        'executable_path': executable_name,
        'source_sha256': {name: digest(raw) for name, raw in sources.items()},
        'compiler_sha256': digest(compiler_bytes),
        'cold_report_sha256': digest(cold_bytes),
        'adapter_text_sha256': binding[0].hex(),
        'adapter_assembled_during_build': False,
        'executable_sha256': digest(binary),
        'executable': inspection,
        'compile_receipts': receipts,
        'pack_receipt': pack_receipt,
        'agent_store_replaced': False,
    }
    report.update(binding_inputs.report_fields())
    with (output / 'build.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'cold-report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--kind', choices=VARIANTS, default='batch')
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(), kind=args.kind))


if __name__ == '__main__':
    main()
