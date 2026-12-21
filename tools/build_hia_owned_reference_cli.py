"""Build the Linux x86-64 owned-reference CLI with explicit source-built v95 G3.

The current cold compiler and its complete report remain mandatory inputs.
No historical binary, implicit profile, caller-selected offset or weakened
compiler budget can stand in for the original four-generation reader.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_owned_reference import ADAPTER_PATH, PACKER_MAGIC, PACKER_PATH, SOURCE_PATH
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding, verify_adapter
from tools.hia_owned_reference_compiler_observation import (
    CALL_BUDGET, CAPACITY, READER_FILES, V95CompilerSelection, digest,
    select_compiler, verify_private_entry,
)
from tools.hia_selfhost_compiler_observation import _read
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

DRIVER = 'tools/build_hia_owned_reference_cli.py'


def verify_owned_call_budget(binary, binding):
    """Keep the original adapter's exact packed private-call budget."""
    private_call = len(elf_header()) + binding[2][1]
    expected = b'\xba' + struct.pack('<I', CALL_BUDGET) + b'\xe8'
    if (type(binary) is not bytes or not 6 <= private_call <= len(binary) - 4
            or binary[private_call - 6:private_call] != expected):
        raise ValueError('owned reference adapter private call budget differs')


def assemble(output, selected, sources, binding):
    """Use actual admitted G3, then reconcile full output and both relocations."""
    if type(selected) is not V95CompilerSelection:
        raise ValueError('owned reference builder requires its explicit source-built v95 compiler')
    selected.recheck()
    image, image_receipt = compile_stage(output, 'owned-reference', selected.image_path, sources[SOURCE_PATH],
                                        owned_reference_v95_compiler=selected)
    selected.recheck()
    packer, packer_receipt = compile_stage(output, 'owned-reference-packer', selected.image_path, sources[PACKER_PATH])
    selected.recheck()
    image_bytes, packer_bytes = _read(image, CAPACITY), _read(packer, CAPACITY)
    for raw, receipt in ((image_bytes, image_receipt), (packer_bytes, packer_receipt)):
        if digest(raw) != receipt['produced_sha256']:
            raise ValueError('compiled HIA owned reference input changed')
    workspace = _read(output / 'owned-reference.compiler-workspace.bin', CAPACITY)
    entry, entry_receipt = verify_private_entry(image_bytes, workspace)
    observed = image_receipt['compiler_function_observation']
    if (observed['workspace_sha256'] != digest(workspace)
            or observed['private_entry_offset'] != entry or observed['private_entry'] != entry_receipt):
        raise ValueError('owned reference private entry differs from its full original observation')
    payload = struct.pack('<3Q', PACKER_MAGIC, len(image_bytes), entry) + image_bytes
    exe, receipt = compile_stage(output, 'owned-reference-executable', packer, payload, output_extension='.elf')
    selected.recheck()
    binary = _read(exe, CAPACITY)
    if digest(binary) != receipt['produced_sha256']:
        raise ValueError('compiled HIA owned reference executable changed')
    inspected = inspect_executable(binary)
    verify_adapter(binary, image_bytes, binding, entries=(0, entry))
    verify_owned_call_budget(binary, binding)
    if _read(image, CAPACITY) != image_bytes or _read(packer, CAPACITY) != packer_bytes or _read(exe, CAPACITY) != binary:
        raise ValueError('native packer altered the verified owned reference transport or image')
    return binary, {'executable': inspected, 'transport_adapter_sha256': binding[0].hex(),
        'transport_assembled_during_build': False, 'private_entry_offset': entry, 'private_entry': entry_receipt,
        'native_compile_receipt': image_receipt, 'native_packer_receipt': packer_receipt,
        'native_pack_receipt': receipt}


def build(output, compiler, cold_report, *, v95_compiler_directory):
    # Admission is read-only and must finish before any output directory exists.
    selected = select_compiler(v95_compiler_directory, compiler, cold_report)
    admitted = json.loads(selected.sources_bytes)
    paths = (SOURCE_PATH, ADAPTER_PATH, PACKER_PATH, DRIVER)
    sources = {name: _read(ROOT / name, CAPACITY) for name in paths}
    if any(admitted.get(name) != digest(raw) for name, raw in sources.items()):
        raise ValueError('standalone HIA owned reference needs matching complete current cold source')
    binding = read_adapter_binding(sources[PACKER_PATH], sources[ADAPTER_PATH], calls=2)
    selected.recheck()
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    binary, report = assemble(output, selected, sources, binding)
    selected.recheck()
    if any(_read(ROOT / name, CAPACITY) != raw for name, raw in sources.items()):
        raise ValueError('owned reference sources changed before publication')
    executable = output / 'hia-owned-reference-wire'
    with executable.open('xb') as stream:
        stream.write(binary)
    executable.chmod(0o500)
    report.update({'schema': 'hepta.hia.owned-reference-wire-build.v2',
        'source_sha256': {name: digest(raw) for name, raw in sources.items()},
        'current_source_manifest_sha256': digest(selected.sources_bytes),
        'reader_source_sha256': {name: admitted[name] for name in READER_FILES},
        'compiler_profile': 'historical-v95-source', 'compiler_sha256': digest(selected.image_bytes),
        'current_cold_compiler': str(selected.current_cold_compiler),
        'current_cold_report': str(selected.current_cold_report),
        'v95_compiler_directory': str(selected.directory),
        'v95_producer_report_sha256': digest(selected.producer_report_bytes),
        'v95_producer_report': json.loads(selected.producer_report_bytes),
        'wall_seconds_per_call': 20, 'CPU_seconds_per_call': 10,
        'executable_path': executable.name, 'executable_sha256': digest(binary),
        'historical_binary_input': False, 'restores_original_cold_process_custody': False,
        'default_store_replaced': False, 'native_store_qualified': False})
    with (output / 'build.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report', 'v95-compiler-directory'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report,
                v95_compiler_directory=args.v95_compiler_directory))


if __name__ == '__main__':
    main()
