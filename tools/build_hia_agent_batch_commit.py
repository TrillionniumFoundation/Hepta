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
from tools.hia_native_store_build_support import assemble
from tools.hia_native_adapter_binding import read_adapter_binding, verify_adapter
from tools.hia_native_store_contract import validate_original_sources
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


def assemble_adapter(output, adapter, source):
    # Build-time verification only. The checked-in HIA packer assembles the
    # actual ELF; these tools independently check the retained syscall bytes.
    object_bytes = assemble(output, adapter, source)
    object_path = Path(adapter).name + '.o'
    commands = {
        'relocations': ['readelf', '-r', object_path],
        'symbols': ['nm', '-n', object_path],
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
    symbols = {}
    for row in observations['symbols'].splitlines():
        fields = row.split()
        if len(fields) == 3 and fields[1] in {b'T', b't'}:
            symbols[fields[2].decode('ascii')] = int(fields[0], 16)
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


def build(output, compiler, cold_report, *, kind='batch',
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('transaction build requires both a v3 source-builder manifest and its SHA256')
    if source_builder_manifest is None:
        return _build(output, compiler, cold_report, kind)
    from tools.hia_agent_transaction_native_build import TransactionBuild
    if kind not in VARIANTS:
        raise ValueError('unknown native Agent transaction kind')
    native = TransactionBuild(compiler, cold_report, source_builder_manifest, source_builder_manifest_sha256)
    return _build(output, compiler, cold_report, kind, native)


def _build(output, compiler, cold_report, kind, native=None):
    executable_name, tag, packer, adapter, call_symbols = VARIANTS[kind]
    source_units = {label: PARTS[label] for label in call_symbols}
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    validate_original_sources()
    paths = (*source_units.values(), packer, adapter, DRIVER,
             'tools/hia_native_adapter_binding.py', 'tools/hia_native_store_build_support.py')
    sources = {name: (ROOT / name).read_bytes() for name in paths}
    if any(admitted.get(name) != digest(raw) for name, raw in sources.items()):
        raise ValueError('transaction commit build source differs from admitted cold source')
    binding = read_adapter_binding(sources[packer], sources[adapter], calls=len(call_symbols))
    units = {**source_units, 'packer': packer}
    if native is not None:
        native.select(kind, admitted, sources, compiler_bytes, cold_bytes)
    output.mkdir(mode=0o700)
    try:
        return _produce(output, compiler, cold_report, kind, native, units, binding,
                        sources, admitted, compiler_bytes, cold_bytes)
    except BaseException as error:
        if native is not None:
            native.failed(output, error)
        raise


def _produce(output, compiler, cold_report, kind, native, units, binding,
             sources, admitted, compiler_bytes, cold_bytes):
    executable_name, tag, _, adapter, call_symbols = VARIANTS[kind]
    if native is not None:
        native.start(output, {name.removeprefix('examples/hia_bootstrap/').removesuffix('.hepta'): sources[name]
                              for name in units.values()})
    compiled = {}
    receipts = {}
    for label, source_name in units.items():
        if native is None:
            image_path, receipts[label] = compile_stage(output, label, compiler, sources[source_name])
        else:
            image_path, receipts[label] = native.compile(output, label, sources[source_name])
        compiled[label] = (image_path, image_path.read_bytes())
        if digest(compiled[label][1]) != receipts[label]['produced_sha256']:
            raise ValueError('compiled transaction image identity changed')
    parts = {label: compiled[label][1] for label in call_symbols}
    if native is None:
        payload = tag + b''.join(struct.pack('<Q', len(image)) for image in parts.values())
        payload += b''.join(parts.values())
        native_path, pack_receipt = compile_stage(output, executable_name, compiled['packer'][0],
                                                 payload, output_extension='.elf')
    else:
        native_path, pack_receipt = native.pack_tool(output, executable_name, tag, parts, compiled['packer'][0])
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
    executable = output / executable_name
    if native is None:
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
    if native is None:
        with (output / 'build.json').open('x') as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write('\n')
    else:
        native.publish_transaction(output, report, executable_name, binary)
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'cold-report', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--kind', choices=VARIANTS, default='batch')
    parser.add_argument('--source-builder-manifest', type=Path, help='explicit v3 HIA compiler transport')
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(), kind=args.kind,
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
