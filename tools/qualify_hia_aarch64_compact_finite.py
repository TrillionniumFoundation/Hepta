"""Run all original finite Core scenarios through the physical compact compiler.

Original Core, C caller, linker-script bytes, expected results and denominators
are retained. HIA on the phone emits every Core object. Host Clang builds only
the independent finite C caller and a checked resource-entry shim; LLD links
those with the actual device object. The sole C preprocessing change renames
the unique entry function so the shim can set/readback the original limits.
This explicit Android component profile does not qualify the GNU host gate,
complete cold workflow, installed package, or arbitrary-code safety.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import stat
import struct
import subprocess
import sys
import time
import traceback

DENOMINATORS = {'scenarios': 34, 'positive_calls': 354, 'trap_processes': 25, 'negative_controls': 2}
C_FLAGS = ['--target=aarch64-linux-gnu', '-x', 'c', '-std=c11', '-ffreestanding', '-nostdinc',
    '-fno-builtin', '-fno-stack-protector', '-fno-pie', '-fno-asynchronous-unwind-tables',
    '-fno-unwind-tables', '-O2', '-Wall', '-Wextra', '-Werror', '-D_start=hia_finite_caller_start']
CALLER_EXPORTS = frozenset({'malloc', 'calloc', 'free', 'abort', 'memcpy', 'memmove', 'memset', 'hia_finite_caller_start'})
ENTRY_SOURCE = 'tests/hia_aarch64_compact_finite_entry.S'


def read_committed_entry(source, entry, digest, base):
    """Require the exact resource shim in the admitted clean source tree."""
    raw = base.read_bounded(entry, base.SOURCE_BYTES)
    committed = base.read_bounded(source / ENTRY_SOURCE, base.SOURCE_BYTES)
    if sha256(raw).hexdigest() != digest or raw != committed:
        raise ValueError('finite entry must equal the exact committed resource shim')
    return raw


def capture_host_environment(path):
    """Capture a host tool/library; input artifacts keep the stricter reader.

    Distribution-managed system libraries can have multiple root-owned hard
    links. They are accepted here only when group/other cannot write them.
    The full inode/link/mode/time tuple must remain identical during every
    complete read and at final verification. This never handles HIA inputs.
    """
    path = Path(path)
    before = path.lstat()
    fields = lambda s: (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode,
                        s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    if (not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 512 << 20
            or before.st_nlink != 1 and (before.st_uid != 0 or before.st_mode & 0o022)):
        raise ValueError('host tool/library is not a bounded stable regular file')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        if fields(opened) != fields(before):
            raise ValueError('host library changed before capture')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read((512 << 20) + 1)
        if len(raw) != opened.st_size or fields(os.fstat(fd)) != fields(opened):
            raise ValueError('host library changed during capture')
    finally:
        os.close(fd)
    if fields(path.lstat()) != fields(opened):
        raise ValueError('host library path changed during capture')
    return raw, {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                 'physical_identity': list(fields(opened)),
                 'scope': 'actual host tool or ldd dependency; never submitted HIA input'}


def source_identity(source):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=source, text=True, timeout=15).strip()
    return {'commit': git('rev-parse', 'HEAD'), 'tree': git('rev-parse', 'HEAD^{tree}'),
            'worktree_clean': not git('status', '--porcelain', '--untracked-files=all')}


def verify_results(spec, raw, stderr, status):
    expected_status = 133 if spec['expected_returncode'] == 134 else spec['expected_returncode']
    if status != expected_status or stderr:
        raise ValueError('finite target did not return the exact declared shell status/streams')
    cases, counters = [], []
    for line in raw.decode('ascii').splitlines():
        fields = line.split()
        if line.startswith('HIA_DIRECT_AARCH64 case ') and len(fields) == 4:
            cases.append((int(fields[2]), int(fields[3])))
        elif line.startswith('HIA_AARCH64 resources ') and len(fields) == 6:
            counters.append([int(v) for v in fields[2:]])
        else:
            raise ValueError('unrecognized finite runtime result frame')
    wanted = [(i, int(row['expected']) & ((1 << 64) - 1))
              for i, row in enumerate(spec['rows']) if 'expected' in row]
    if spec['expected_returncode'] == 0:
        if cases != wanted or counters != [spec['counters']]:
            raise ValueError('original finite return values or allocator counters differ')
    elif spec['leak_control']:
        if cases != wanted or counters != [[4, 0, 4, 1]]:
            raise ValueError('original leak negative control failed for another reason')
    elif spec['name'] == 'wrong-sum-rejected':
        if cases != [(0, 113)] or counters:
            raise ValueError('original wrong-sum control failed for another reason')
    elif spec['expected_returncode'] != 134 or cases or counters:
        raise ValueError('original trap process returned values or resource observations')
    return {'cases': cases, 'counters': counters, 'expected_shell_status': expected_status,
            'linux_direct_wait_receipt_claimed': False}


def qualify(o, args, base):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.object_symbols import inspect_object_symbols
    from hepta.hia_aarch64_elf import inspect_synthetic_aarch64_elf
    from tools.hia_aarch64_native_finite_inputs import original_scenarios, scenario_payloads, current_sources
    expected = {'commit': args.source_commit, 'tree': args.source_tree, 'worktree_clean': True}
    if source_identity(args.source) != expected:
        raise ValueError('finite qualification requires its pinned clean compiler source')
    predecessor_raw = base.read_bounded(args.base_report, base.METADATA_BYTES)
    if sha256(predecessor_raw).hexdigest() != args.base_report_sha256:
        raise ValueError('complete physical predecessor pin differs')
    parent = json.loads(predecessor_raw)
    if (parent.get('passed') is not True or parent.get('unknown_effect') is not False
            or parent.get('scope') != 'ACTUAL_ANDROID_COMPACT_1M_NATIVE_SELFBOOTSTRAP_ONLY'
            or parent.get('serial') != args.serial
            or parent.get('source_identity_before') != expected or parent.get('source_identity_after') != expected
            or parent.get('target_compiler_selfcompile') is not True
            or base.canonical(parent.get('profile')) != base.canonical(base.EXPECTED_PROFILE)
            or base.canonical(parent.get('execution_profile')) != base.canonical(base.EXPECTED_EXECUTION_PROFILE)
            or set(parent.get('source_manifest', {})) != base.SOURCE_FILES):
        raise ValueError('source-matching physical one-MiB predecessor required')
    source_bytes = {name: base.read_bounded(args.source / name, base.SOURCE_BYTES)
                    for name in sorted(base.SOURCE_FILES)}
    if {n: base.pin(b) for n, b in source_bytes.items()} != parent['source_manifest']:
        raise ValueError('complete predecessor source domain differs')
    compiler_path = args.base_report.parent / 'artifacts' / 'B3.elf'
    compiler = base.read_bounded(compiler_path, base.IMAGE_BYTES)
    if base.pin(compiler) != parent['retained_target_files']['B3.elf']:
        raise ValueError('actual target compiler artifact differs')
    controller = base.read_bounded(Path(__file__), base.SOURCE_BYTES)
    shim = read_committed_entry(args.source, args.entry, args.entry_sha256, base)
    fixtures = current_sources()
    specs = original_scenarios()
    actual = {'scenarios': len(specs),
        'positive_calls': sum(len(s['rows']) for s in specs if s['expected_returncode'] == 0),
        'trap_processes': sum(s['expected_returncode'] == 134 for s in specs),
        'negative_controls': sum(s['expected_returncode'] in (11, 38) for s in specs)}
    if actual != DENOMINATORS:
        raise ValueError('complete original finite denominator changed')
    base.emit(o.output / 'SCENARIOS.json', base.canonical(specs))
    base.emit(o.output / 'fixture-source-manifest.json', base.canonical(fixtures))
    o.report.update(source_identity_before=expected, compiler=base.pin(compiler),
        source_manifest=parent['source_manifest'], predecessor_report=base.pin(predecessor_raw),
        independent_controller=base.pin(controller), independent_entry=base.pin(shim),
        committed_entry={'path': ENTRY_SOURCE, **base.pin(shim)},
        fixture_source_manifest=fixtures, denominators=DENOMINATORS,
        serial=args.serial, target_private_directory=o.device,
        execution_profile=base.EXPECTED_EXECUTION_PROFILE, profile=base.EXPECTED_PROFILE,
        C_caller_source_bytes_unchanged=True, linker_script_bytes_unchanged=True,
        C_preprocessing_difference='rename the single _start definition to hia_finite_caller_start',
        host_tool_codegen_scope='independent C caller and resource-entry shim only',
        HIA_Core_codegen_owner='actual phone B3 native compiler',
        controller=base.pin(o.controller_before), adb={'path': o.adb, **base.pin(o.adb_before)})
    tools = {}
    for name, path, digest in (('clang', args.clang, args.clang_sha256), ('linker', args.linker, args.linker_sha256)):
        raw, tool_row = capture_host_environment(path)
        if sha256(raw).hexdigest() != digest or not os.access(path, os.X_OK):
            raise ValueError('explicit independent host tool differs: ' + name)
        tools[str(path)] = tool_row
        o.command(name + '-version', [str(path), '--version'] if name == 'clang' else [str(path), '-flavor', 'gnu', '--version'])
        dependencies = o.command(name + '-shared-libraries', ['/usr/bin/ldd', str(path)]).decode()
        for value in re.findall(r'(?:=>\s+|^\s*)(/[^\s]+)\s+\(', dependencies, flags=re.M):
            dep = Path(value).resolve(strict=True)
            _, tools[str(dep)] = capture_host_environment(dep)
    o.report['host_tools_and_loaded_libraries'] = tools
    build = o.output / 'construction'
    build.mkdir(mode=0o700)
    shim_source, shim_object = build / 'entry.S', build / 'entry.o'
    base.emit(shim_source, shim)
    o.command('assemble-independent-entry', [str(args.clang), '--target=aarch64-linux-gnu', '-x',
        'assembler-with-cpp', '-c', str(shim_source), '-o', str(shim_object)])
    shim_raw = base.read_bounded(shim_object, 1 << 20)
    symbols = inspect_object_symbols(shim_raw, 'ELF64', 183)
    if symbols['defined'] != frozenset({'_start'}) or symbols['undefined'] != frozenset({'hia_finite_caller_start'}):
        raise ValueError('independent entry shim has an undeclared ABI')
    o.report['independent_entry_object'] = base.pin(shim_raw)
    inventory = o.command('physical-usb-inventory', [o.adb, 'devices', '-l']).decode()
    matches = [line.split() for line in inventory.splitlines() if line.split() and line.split()[0] == args.serial]
    if len(matches) != 1 or matches[0][1] != 'device' or not any(s.startswith('usb:') for s in matches[0][2:]):
        raise ValueError('actual physical USB target required')
    qemu = o.shell('emulator-rejection', ['getprop', 'ro.kernel.qemu']).strip()
    if args.serial.startswith('emulator-') or qemu not in (b'', b'0'):
        raise ValueError('emulator is outside physical finite scope')
    before = o.identity('before')
    if before != parent['device_after']:
        raise ValueError('physical device identity differs from self-bootstrap')
    o.report['device_before'] = before
    o.shell('real-shell-status-control', ['/system/bin/false'], expected=1)
    o.shell('create-private-directory', ['mkdir', '-m', '700', o.device])
    o.device_created = True
    o.push('OWNER', o.nonce)
    o.push('B3.elf', compiler, executable=True)
    o.push('empty.input', b'')
    results = []
    o.report['results'] = results
    for index, spec in enumerate(specs):
        name = spec['name']
        folder = build / name
        folder.mkdir(mode=0o700)
        inputs = scenario_payloads(spec)
        for leaf, raw in inputs.items():
            base.emit(folder / leaf, raw)
        document = json.loads(inputs['projected-core.json'])
        # The same verified Core is rendered as assembly; this is data framing,
        # not host machine generation. Only its output-mode module is selected.
        original_module = document['module']
        document['module'] = 'selfhost_elf'
        assembly = render_assembly(document).encode()
        source_name = f'case-{index:02d}.hepta'
        o.push(source_name, assembly)
        object_name = f'case-{index:02d}.o'
        obj = o.run('core-' + str(index), 'B3.elf', source_name, output_name=object_name)
        base.emit(folder / 'core.o', obj)
        exports = sorted({row['name'] for row in spec['rows']})
        symbols = inspect_object_symbols(obj, 'ELF64', 183)
        if symbols['defined'] != frozenset(exports) or not symbols['undefined'] <= {'calloc', 'free'}:
            raise ValueError('actual phone HIA Core object has an undeclared ABI')
        c_source = inputs['runtime.c']
        if c_source.count(b'_start') != 1 or b'hia_finite_caller_start' in c_source:
            raise ValueError('finite C caller entry rename is not unique')
        caller, executable = folder / 'runtime.o', folder / 'program.elf'
        o.command('compile-caller-' + str(index), [str(args.clang), *C_FLAGS,
            '-c', str(folder / 'runtime.c'), '-o', str(caller)], timeout=35)
        caller_raw = base.read_bounded(caller, 1 << 20)
        symbols = inspect_object_symbols(caller_raw, 'ELF64', 183)
        if symbols['defined'] != CALLER_EXPORTS or symbols['undefined'] != frozenset(exports):
            raise ValueError('finite C caller ABI changed beyond the exact entry rename')
        o.command('link-caller-' + str(index), [str(args.linker), '-flavor', 'gnu', '-m', 'aarch64linux',
            '-static', '-z', 'noexecstack', '-T', str(folder / 'link.ld'), str(folder / 'core.o'),
            str(caller), str(shim_object), '-o', str(executable)], timeout=45)
        elf = base.read_bounded(executable, base.IMAGE_BYTES)
        structure = inspect_synthetic_aarch64_elf(elf, tuple(exports) + ('calloc', 'hia_finite_caller_start'))
        binary_name = f'case-{index:02d}.elf'
        o.push(binary_name, elf, executable=True)
        out_name, err_name = f'result-{index:02d}.out', f'result-{index:02d}.err'
        status = 133 if spec['expected_returncode'] == 134 else spec['expected_returncode']
        command = shlex.join(['/system/bin/toybox', 'timeout', '-s', 'KILL', '20', o.device + '/' + binary_name])
        command += ' < ' + shlex.quote(o.device + '/empty.input')
        command += ' > ' + shlex.quote(o.device + '/' + out_name)
        command += ' 2> ' + shlex.quote(o.device + '/' + err_name)
        o.script('finite-run-' + str(index), 'set -C; ' + command, expected=status)
        out, err = o.pull(out_name), o.pull(err_name)
        observed = verify_results(spec, out, err, status)
        o.report['native_invocations'].append({'label': 'finite-' + name,
            'native_target_execution': True, 'executable': binary_name, 'executable_pin': base.pin(elf),
            'output_pin': base.pin(out), 'stderr_pin': base.pin(err), 'exit_code': status,
            'host_codegen_used': True, 'host_codegen_scope': 'independent finite C caller and entry shim',
            'HIA_Core_bytes_generated_by_host': False, 'wall_seconds': 20, 'automatic_retries': 0})
        for leaf, raw in inputs.items():
            if base.read_bounded(folder / leaf, base.SOURCE_BYTES) != raw:
                raise ValueError('original finite source, input, or linker script changed')
        if base.read_bounded(folder / 'core.o', base.IMAGE_BYTES) != obj or base.read_bounded(caller, base.IMAGE_BYTES) != caller_raw:
            raise ValueError('actual Core or independent caller object changed')
        results.append({'name': name, 'original_inputs': {k: base.pin(v) for k, v in inputs.items()},
            'output_module_selection': {'from': original_module, 'to': 'selfhost_elf'},
            'HIA_assembly': base.pin(assembly), 'actual_target_Core_object': base.pin(obj),
            'independent_C_caller_object': base.pin(caller_raw), 'executable': base.pin(elf),
            'ELF_inventory': structure, 'observed': observed})
        print(json.dumps({'finite_case': name, 'passed': True, 'shell_status': status}), flush=True)
    after = o.identity('after')
    if before != after or len(results) != 34 or source_identity(args.source) != expected:
        raise ValueError('physical target, complete source, or original scenario count changed')
    for name in sorted(o.files):
        o.check_remote(name, base.read_bounded(o.output / 'artifacts' / name, base.IMAGE_BYTES))
    if (base.read_bounded(args.base_report, base.METADATA_BYTES) != predecessor_raw
            or base.read_bounded(compiler_path, base.IMAGE_BYTES) != compiler
            or base.read_bounded(Path(__file__), base.SOURCE_BYTES) != controller
            or base.read_bounded(args.entry, base.SOURCE_BYTES) != shim
            or base.read_bounded(args.source / ENTRY_SOURCE, base.SOURCE_BYTES) != shim
            or base.read_bounded(Path(o.adb), base.METADATA_BYTES) != o.adb_before
            or base.read_bounded(shim_object, base.IMAGE_BYTES) != shim_raw
            or any(capture_host_environment(Path(path))[1] != row for path, row in tools.items())
            or any(base.read_bounded(args.source / name, base.SOURCE_BYTES) != raw for name, raw in source_bytes.items())
            or current_sources() != fixtures):
        raise ValueError('complete finite input, fixture, compiler, host tool or observer binding changed')
    o.check_remote('OWNER', o.nonce)
    o.shell('remove-owned-directory', ['rm', '-r', o.device])
    o.shell('removed-directory-control', ['test', '-e', o.device], expected=1)
    o.report.update(passed=True, source_identity_after=expected, device_after=after,
        target_private_directory_removed=True, retained_target_files=o.files,
        full_before_after_input_equality=True, all_original_34_scenarios_executed=True,
        original_GNU_host_qualified=False, full_cold_qualified=False, installed_package_qualified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'base-report', 'entry', 'clang', 'linker', 'adb', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('source-commit', 'source-tree', 'base-report-sha256', 'entry-sha256',
                 'clang-sha256', 'linker-sha256', 'serial'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    for name in ('source', 'base_report', 'entry', 'clang', 'linker', 'adb'):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    args.output = args.output.resolve()
    if (not re.fullmatch('[A-Za-z0-9_.:-]{1,96}', args.serial)
            or any(not re.fullmatch('[0-9a-f]{40}', getattr(args, n)) for n in ('source_commit', 'source_tree'))
            or any(not re.fullmatch('[0-9a-f]{64}', getattr(args, n)) for n in
                   ('base_report_sha256', 'entry_sha256', 'clang_sha256', 'linker_sha256'))):
        parser.error('exact device, source and full input hashes required')
    if source_identity(args.source) != {'commit': args.source_commit, 'tree': args.source_tree, 'worktree_clean': True}:
        raise ValueError('fixed source identity failed before importing fixture or observer code')
    sys.path.insert(0, str(args.source))
    from tools import qualify_hia_aarch64_android_compact as base
    report = {'schema': 'hepta.hia.aarch64-compact-physical-finite.v1', 'passed': False,
        'scope': 'ACTUAL_ANDROID_COMPACT_CORE_AND_INDEPENDENT_FINITE_CALLERS_ONLY',
        'started_unix_ns': time.time_ns(), 'commands': [], 'native_invocations': [],
        'automatic_retries': 0, 'unknown_effect': False, 'whole_work_seconds': 600,
        'full_cold_qualified': False, 'installed_package_qualified': False, 'MCP_qualified': False}
    observer = base.Observer(args, report)
    try:
        qualify(observer, args, base)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc(), retained_target_files=observer.files,
                      private_directory_retained_after_failure=observer.device_created)
    report.update(completed_unix_ns=time.time_ns(), elapsed_seconds=time.monotonic() - observer.started)
    base.emit(observer.output / 'REPORT.json', base.canonical(report))
    print(json.dumps({k: report[k] for k in ('passed', 'scope', 'elapsed_seconds', 'error') if k in report}), flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
