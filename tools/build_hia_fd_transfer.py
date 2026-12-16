"""Build the HIA policy plus fixed Linux x86-64 inherited-fd ABI adapter.

No program payload is implemented by the assembler/linker. The whole transfer
state machine is the native-compiler-produced HIA object. Source-tree only.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage, inspect_selfhost_object
from hepta.object_symbols import inspect_object_symbols

PROFILE = 'hia.inherited-fd-transfer.v1-linux-x86_64'
SOURCES = (
    'examples/hia_bootstrap/fd_transfer_policy.hepta',
    'tools/generate_hia_fd_transfer.py',
    'tools/hia_fd_transfer_syscalls.S',
    'tools/hia_fd_transfer.h',
    'tools/build_hia_fd_transfer.py',
)
POLICY_SYMBOL = 'hia_fd_transfer_policy_v1'
ENTRY = 'hia_fd_transfer_v1'

def _text(raw):
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    if header[0][:6] != b'\x7fELF\x02\x01' or header[2] != 62:
        raise ValueError('expected an x86-64 ELF object')
    offset, size, count, names_index = header[6], header[11], header[12], header[13]
    if size != 64 or offset + count * 64 > len(raw) or names_index >= count:
        raise ValueError('ELF section inventory is outside object')
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, offset + i * size) for i in range(count)]
    names = sections[names_index]
    strings = raw[names[4]:names[4]+names[5]]
    found = []
    for section in sections:
        start = section[0]
        stop = strings.find(b'\0', start)
        if stop < start:
            raise ValueError('unterminated ELF section name')
        if strings[start:stop] == b'.text':
            if section[1:3] != (1, 6) or section[4] + section[5] > len(raw):
                raise ValueError('invalid executable text extent')
            found.append(raw[section[4]:section[4]+section[5]])
    if len(found) != 1:
        raise ValueError('one actual executable text section is required')
    return found[0]

def build(output: Path, compiler: Path, cold_report: Path):
    paths = [compiler, cold_report, *(ROOT / name for name in SOURCES)]
    pins = {path: path.read_bytes() for path in paths}
    sources = admit_cold_build(pins[compiler], pins[cold_report])
    cold = json.loads(pins[cold_report])
    if cold.get('qualification_wall_limit_seconds') != 180 or cold.get('cleanup_wall_limit_seconds') != 3:
        raise ValueError('the original completed cold budgets are required')
    if any(name not in sources or sha256(pins[ROOT/name]).hexdigest() != sources[name] for name in SOURCES):
        raise ValueError('fd transfer inputs are outside the admitted cold source')
    source = pins[ROOT / SOURCES[0]]
    prefix = b'hia-asm.v1 hepta.hia.program.v8 fd_transfer_policy\n'
    if not source.startswith(prefix):
        raise ValueError('the fixed fd transfer HIA entry source changed')
    object_source = b'hia-asm.v1 hepta.hia.program.v8 selfhost_elf\n' + source[len(prefix):]
    output.mkdir(mode=0o700)
    policy, receipt = compile_stage(output, 'fd-transfer-policy', compiler, object_source, output_extension='.o')
    inspection = inspect_selfhost_object(policy.read_bytes())
    named = output / 'fd-transfer-policy-named.o'
    adapter = output / 'fd-transfer-syscalls.o'
    archive = output / 'libhia_fd_transfer_v1.a'
    library = output / 'libhia_fd_transfer_v1.so'
    commands = [
        ['objcopy', '--redefine-sym=f0=' + POLICY_SYMBOL, str(policy), str(named)],
        ['as', '--64', str(ROOT / SOURCES[2]), '-o', str(adapter)],
        ['ar', 'crsD', str(archive), str(adapter), str(named)],
        ['ld', '-m', 'elf_x86_64', '-shared', '-Bsymbolic', '-z', 'defs', '-z', 'noexecstack',
         '-z', 'relro', '-z', 'now', '--build-id=none', str(adapter), str(named), '-o', str(library)],
    ]
    for index, command in enumerate(commands):
        result = subprocess.run(command, capture_output=True, timeout=60)
        (output / ('platform-command-' + str(index) + '.stdout')).write_bytes(result.stdout)
        (output / ('platform-command-' + str(index) + '.stderr')).write_bytes(result.stderr)
        if result.returncode != 0:
            raise RuntimeError({'platform_command': command[0], 'exit_code': result.returncode,
                                'stderr': result.stderr.decode(errors='replace')})
    named_raw = named.read_bytes()
    if sha256(_text(named_raw)).hexdigest() != inspection['text_sha256']:
        raise ValueError('ELF symbol renaming changed HIA instruction bytes')
    if inspect_object_symbols(named_raw, 'ELF64', 62) != {
            'defined': frozenset((POLICY_SYMBOL,)), 'undefined': frozenset()}:
        raise ValueError('the HIA policy has an unexpected object interface')
    if inspect_object_symbols(adapter.read_bytes(), 'ELF64', 62) != {
            'defined': frozenset((ENTRY,)), 'undefined': frozenset((POLICY_SYMBOL,))}:
        raise ValueError('the syscall adapter has an unexpected object interface')
    members = subprocess.check_output(['ar', 't', str(archive)], text=True, timeout=30).splitlines()
    if members != [adapter.name, named.name]:
        raise ValueError('the static archive member inventory changed')
    for path in (adapter, named):
        if subprocess.check_output(['ar', 'p', str(archive), path.name], timeout=30) != path.read_bytes():
            raise ValueError('static archive bytes differ from the built objects')
    header = output / 'hia_fd_transfer.h'
    header.write_bytes(pins[ROOT / SOURCES[3]])
    if (any(path.read_bytes() != raw for path, raw in pins.items())
            or current_sources() != sources):
        raise ValueError('fd transfer source, compiler or qualification custody changed')
    artifacts = (policy, named, adapter, archive, library, header)
    record = {
        'schema': 'hepta.hia.inherited-fd-transfer-build.v1',
        'status': 'NATIVE_FD_TRANSFER_BUILT', 'profile': PROFILE,
        'source_manifest': sources,
        'source_sha256': {name: sha256(pins[ROOT/name]).hexdigest() for name in SOURCES},
        'compiler_sha256': sha256(pins[compiler]).hexdigest(),
        'cold_report_sha256': sha256(pins[cold_report]).hexdigest(),
        'compile_receipt': receipt, 'policy_object': inspection, 'platform_commands': commands,
        'artifacts': {path.name: {'sha256': sha256(path.read_bytes()).hexdigest(),
                                'bytes': path.stat().st_size} for path in artifacts},
        'entry': ENTRY, 'state_bytes': 80, 'maximum_syscalls_per_step': 1,
        'runtime_requires_Python_Rust_libc': False,
        'host_build_and_code_custody': True, 'descriptor_and_buffer_lifetime_external': True,
        'open_close_seek_fsync_provided': False, 'crash_recovery_provided': False,
        'execution_qualification_claimed_by_build': False,
        'default_changed': False,
    }
    with (output / 'build.json').open('x') as stream:
        json.dump(record, stream, sort_keys=True, indent=2); stream.write('\n')
    return output / 'build.json'

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'compiler', 'cold-report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve()))
