"""Qualify the HIA-owned Read entry against actual native and ABI observations.

This is a component observer. It neither replaces an installed package nor
promotes the current release, cold generation, Worker, or whole HIA stack.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    'tools/generate_hia_worker_read_native_entry.py',
    'examples/hia_bootstrap/worker_read_native_entry_packer.hepta',
    'tools/qualify_hia_worker_read_native_entry.py',
    'tools/generate_hia_scalar_workspace_pipeline.py',
    'tools/generate_hia_worker_read_release.py',
    'tools/hia_worker_read_entry.S',
    'tools/qualify_hia_safe_core_calls_native.py',
    'tools/qualify_hia_selfhost.py',
    'tools/build_hia_source_build.py',
    'tools/build_hia_agent_batch_commit.py',
    'tools/generate_hia_native_filter.py',
)
MODES = {'--worker-read': b'R', '--own-store': b'S', '--own-cost': b'C'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def require(value, message):
    if not value:
        raise ValueError(message)


def qualify(args):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize, 'run with -I -S -B and assertions enabled')
    require(sys.platform == 'linux' and platform.machine() == 'x86_64',
            'actual Linux x86-64 execution required')
    require(not any(key.startswith('HEPTA_HIA_') for key in os.environ),
            'ambient component selectors are not admitted')
    source = ROOT.absolute()
    compiler_source = args.compiler_source.absolute()
    output = args.output.absolute()
    require(not output.exists() and not output.is_symlink()
            and output.parent.resolve(strict=True) == output.parent
            and not output.is_relative_to(source)
            and not output.is_relative_to(compiler_source),
            'fresh independent output required')
    output.mkdir(mode=0o700)
    began = time.monotonic_ns()
    report = {'schema': 'hepta.hia.worker-read-native-entry-qualification.v1',
              'status': 'HOLD', 'whole_backend_native': False,
              'current_release_qualified': False,
              'installed_native_MCP_qualified': False,
              'execution_authority_granted': False,
              'host': platform.uname()._asdict(), 'python': sys.version,
              'compiler_source_is_separate_from_entry_source': True,
              'hosted_fixture_producer': 'INDEPENDENT_GNU_ASSEMBLER_ABI_ORACLE',
              'native_calls': [], 'executions': [], 'negative_controls': []}

    def save():
        report['elapsed_ns'] = time.monotonic_ns() - began
        (output / 'qualification.json').write_text(
            json.dumps(report, indent=2, sort_keys=True) + '\n')

    try:
        save()
        sys.path.insert(0, str(source))
        from tools.qualify_hia_safe_core_calls_native import (
            compiler_admission, git, snapshot)
        from tools.qualify_hia_selfhost import compile_stage, invoke
        from tools.build_hia_source_build import _check_pack_output
        from tools.build_hia_agent_batch_commit import assemble_adapter
        from tools.generate_hia_native_filter import elf_header
        from tools.generate_hia_worker_read_release import (
            ENTRIES, source_packer as legacy_source_packer)
        from tools import generate_hia_worker_read_native_entry as entry
        from hepta.hia_agent_assembly import render_assembly

        before = snapshot(source, args.expected_source)
        compiler_before = snapshot(compiler_source, args.expected_compiler_source)
        report['source'], report['compiler_source'] = before, compiler_before
        captured = {name: (source / name).read_bytes() for name in SOURCE_FILES}
        require(all(git(source, 'show', args.expected_source + ':' + name) == raw
                    for name, raw in captured.items()), 'tracked source bytes differ')
        report['source_files'] = {name: pin(raw) for name, raw in captured.items()}
        with patch('subprocess.run', side_effect=AssertionError('assembler forbidden')):
            authored = render_assembly(entry.document()).encode()
        require(authored == captured[entry.SOURCE], 'complete HIA author differs')
        admitted = compiler_admission(compiler_source, args.cold_report,
                                       args.expected_compiler_source)
        compiler = Path(admitted['compiler'])
        compiler_raw = compiler.read_bytes()
        require(sha256(compiler_raw).hexdigest() == admitted['compiler_sha256'],
                'admitted compiler changed')
        report['complete_native_cold_admission'] = admitted
        image, compilation = compile_stage(output, 'read-hia-entry', compiler, authored)
        image_raw = image.read_bytes()
        repeated, repeat_receipt = compile_stage(output, 'read-hia-entry-repeat',
                                                 compiler, authored)
        require(repeated.read_bytes() == image_raw, 'actual native build repeats differ')
        report['component'] = {'source': pin(authored), 'image': pin(image_raw),
                               'native_compile': compilation,
                               'native_repeat': repeat_receipt}
        save()

        original = captured['tools/hia_worker_read_entry.S']
        mutated = original
        for marker in (b' lea rdi, [rip+.Lstore_mode]', b' lea rdi, [rip+.Lcost_mode]'):
            complete = b' mov rsi, [rsp+16]\n' + marker
            require(mutated.count(complete) == 1, 'independent original oracle structure differs')
            mutated = mutated.replace(complete, marker)
        reference_source = render_assembly(legacy_source_packer(original)).encode()
        mutant_source = render_assembly(legacy_source_packer(mutated)).encode()
        reference, reference_compile = compile_stage(output, 'original-gnu-oracle',
                                                      compiler, reference_source)
        mutant, mutant_compile = compile_stage(output, 'missing-reload-mutant',
                                                    compiler, mutant_source)
        report['independent_oracle'] = {
            'original_adapter': pin(original), 'deliberate_missing_reload_mutant': pin(mutated),
            'reference_source': pin(reference_source),
            'reference_compile': reference_compile,
            'mutant_compile': mutant_compile}
        fixture_members = []
        for ordinal, role in enumerate((b'R', b'S', b'C', b'E')):
            directory = output / ('abi-member-' + str(ordinal))
            directory.mkdir()
            assembly = ('.text\n.global _start\n_start:\n'
                        ' mov (%rsp), %r8\n sub $16, %rsp\n'
                        f' movb {chr(36)}{role[0]}, (%rsp)\n'
                        ' movb %r8b, 1(%rsp)\n mov $1, %eax\n mov $1, %edi\n'
                        ' mov %rsp, %rsi\n mov $2, %edx\n syscall\n'
                        ' cmp $2, %rax\n jne .Lbad\n xor %edi, %edi\n'
                        ' mov $60, %eax\n syscall\n ud2\n'
                        '.Lbad:\n mov $93, %edi\n mov $60, %eax\n syscall\n ud2\n'
                        '.section .note.GNU-stack,"",@progbits\n').encode()
            member, symbols, object_sha = assemble_adapter(directory, 'member.S', assembly)
            require(symbols['_start'] == 0, 'ABI fixture entry differs')
            fixture_members.append(member)
            report.setdefault('fixture_members', []).append({
                'role': role.decode(), 'assembly': pin(assembly),
                'object_sha256': object_sha, 'text': pin(member)})

        def frame(parts):
            return b'HIARLF01' + struct.pack('<4Q', *(len(v) for v in parts)) + b''.join(parts)

        def pack(label, selected, raw, capacity=1 << 20):
            artifact = selected.read_bytes()
            receipt, data = invoke(output, label, selected, raw,
                                   capacity=capacity, workspace_size=0)
            product = _check_pack_output(receipt, data, artifact=artifact,
                                         source=raw, capacity=capacity)
            report['native_calls'].append({'case': label, 'input': pin(raw),
                'product': pin(product), 'receipt': pin(
                    (output / (label + '.receipt.json')).read_bytes())})
            return product

        request = frame(fixture_members)
        product = pack('native-fixture-link', image, request)
        expected = pack('oracle-fixture-link', reference, request)
        require(product == expected, 'HIA labels/instructions differ from original GNU oracle')
        mutant_product = pack('mutant-fixture-link', mutant, request)
        executable = output / 'hia-read-native-entry-fixture'
        mutant_executable = output / 'hia-read-missing-reload-mutant'
        for path, raw in ((executable, product), (mutant_executable, mutant_product)):
            path.write_bytes(raw)
            path.chmod(0o500)

        def execute(path, arguments, label, expected_role):
            trace = output / (label + '.strace')
            result = subprocess.run(
                ['/usr/bin/strace', '-f', '-qq', '-e', 'trace=execve',
                 '-o', str(trace), str(path), *arguments],
                input=b'', capture_output=True, timeout=10,
                env={'PATH': '', 'LC_ALL': 'C'}, cwd=output)
            observed = {'case': label, 'arguments': arguments,
                        'returncode': result.returncode, 'stdout_hex': result.stdout.hex(),
                        'stderr': result.stderr.decode(errors='replace'),
                        'trace': pin(trace.read_bytes()),
                        'executable': pin(path.read_bytes())}
            report['executions'].append(observed)
            require(result.returncode == 0 and not result.stderr
                    and result.stdout == expected_role + bytes([1 + len(arguments)]),
                    'actual mode/stack observation differs: ' + label)
            lines = [line for line in trace.read_text().splitlines() if 'execve(' in line]
            require(len(lines) == 1 and str(path) in lines[0],
                    'standalone Read dispatcher invoked an external child')
            return observed

        report['missing_reload_mutant_observations'] = []
        for ordinal, (mode, expected_role) in enumerate(
                (('--worker-read', b'R'), ('--own-store', b'E'), ('--own-cost', b'E'))):
            report['missing_reload_mutant_observations'].append(execute(
                mutant_executable, [mode], 'mutant-mode-' + str(ordinal), expected_role))
        report['injected_missing_reload_mutation_observed'] = True

        cases = [[], [''], ['-'], ['--'], ['---'], ['x'],
                 ['--worker-read-extra'], ['--own-store-extra'], ['--own-cost-extra'],
                 ['--WORKER-read'], ['--worker-READ'], ['--own-Store'], ['--own-Cost'],
                 [' --worker-read'], ['--own-store '], ['--own-cost\n']]
        for mode in MODES:
            cases.extend([[mode], [mode, 'extra', 'arguments']])
            cases.extend([[mode[:extent]] for extent in range(1, len(mode))])
        seen = set()
        for arguments in cases:
            key = tuple(arguments)
            if key in seen:
                continue
            seen.add(key)
            role = MODES.get(arguments[0], b'E') if arguments else b'E'
            execute(executable, arguments, 'native-mode-' + str(len(seen)), role)
        report['native_mode_cases'] = len(seen)

        for ordinal, lengths in enumerate(((1, 7, 8, 9), (9, 8, 7, 1),
                                           (31, 32, 33, 34), (255, 256, 257, 258))):
            varied = frame([bytes([65 + i]) * amount for i, amount in enumerate(lengths)])
            require(pack('varied-native-' + str(ordinal), image, varied)
                    == pack('varied-oracle-' + str(ordinal), reference, varied),
                    'native alignment/member copying differs')

        controls = [
            ('empty', b'', 4096, 0xffffffff),
            ('header-only', b'HIARLF01' + bytes(32), 4096, 0xffffffff),
            ('bad-magic', b'BADMAGIC' + request[8:], 4096, 0xffffffff),
            ('zero-member', request[:8] + bytes(8) + request[16:], 4096, 0xfffffffe),
            ('truncated', request[:-1], 4096, 0xfffffffe),
            ('trailing', request + b'x', 4096, 0xffffffff),
            ('short-prefix-output', request, 175, 0xfffffffe),
            ('short-product-output', request, len(product) - 1, 0xfffffffe),
            ('maximum-input', request + bytes((1 << 20) - len(request)), 4096, 0xffffffff),
        ]
        for label, raw, capacity, expected_result in controls:
            receipt, data = invoke(output, 'reject-' + label, image, raw,
                                   capacity=capacity, workspace_size=0)
            require(receipt.get('status') == 'returned'
                    and receipt.get('core_u32') == expected_result
                    and receipt.get('result_u64') == expected_result
                    and receipt.get('artifact_sha256') == sha256(image_raw).hexdigest()
                    and receipt.get('input_sha256') == sha256(raw).hexdigest()
                    and receipt.get('output_sha256') == sha256(data).hexdigest(),
                    'native invalid/capacity control differs: ' + label)
            report['negative_controls'].append({'case': label, 'input': pin(raw),
                'stage': 'native_entry_packer',
                'capacity': capacity, 'result_u32': expected_result,
                'receipt': pin((output / ('reject-' + label + '.receipt.json')).read_bytes())})
        oversized = request + bytes((1 << 20) + 1 - len(request))
        rejected, rejected_output = invoke(output, 'reject-oversized-transport', image,
                                           oversized, capacity=4096, workspace_size=0)
        require(rejected.get('status') == 'child_failed'
                and rejected.get('returncode') == 1 and not rejected_output
                and 'len(source) <= extent' in rejected.get('stderr', '')
                and rejected.get('input_sha256') == sha256(oversized).hexdigest()
                and rejected.get('artifact_sha256') == sha256(image_raw).hexdigest(),
                'original one-MiB observer transport did not reject oversized input')
        report['negative_controls'].append({
            'case': 'oversized-transport', 'stage': 'original_flat_observer_transport',
            'input': pin(oversized), 'native_entry_called': False,
            'receipt': pin((output / 'reject-oversized-transport.receipt.json').read_bytes())})
        save()

        original_carrier = args.original_carrier.absolute()
        carrier_raw = original_carrier.read_bytes()
        old_dir = output / 'legacy-abi-layout'
        old_dir.mkdir()
        stub, symbols, object_sha = assemble_adapter(old_dir, 'legacy-entry.S', original)
        header = elf_header()
        prefix = bytearray(carrier_raw[:len(header) + len(stub)])
        pristine = bytearray(header + stub)
        struct.pack_into('<Q', pristine, 96, len(carrier_raw))
        struct.pack_into('<Q', pristine, 104, len(carrier_raw))
        starts = []
        for name in ENTRIES.values():
            hole = len(header) + symbols[name]
            starts.append(hole + 4 + struct.unpack_from('<i', carrier_raw, hole)[0])
            prefix[hole:hole + 4] = bytes(4)
        require(prefix == pristine and starts == sorted(starts)
                and len(set(starts)) == 4 and starts[0] >= len(pristine)
                and starts[-1] < len(carrier_raw),
                'real Read carrier is not the independently selected legacy ABI')
        ends = starts[1:] + [len(carrier_raw)]
        real_members = [carrier_raw[begin:end] for begin, end in zip(starts, ends)]
        real_request = frame(real_members)
        real_product = pack('native-real-member-link', image, real_request)
        real_expected = pack('oracle-real-member-link', reference, real_request)
        require(real_product == real_expected == carrier_raw,
                'native link of supplied Read members differs from original independent oracle')
        (output / 'hia-agent-read-carrier').write_bytes(real_product)
        (output / 'hia-agent-read-carrier').chmod(0o500)
        report['real_member_relink'] = {
            'original_path': str(original_carrier), 'original': pin(carrier_raw),
            'members': {role: pin(raw) for role, raw in zip(ENTRIES, real_members)},
            'members_include_original_alignment_padding': True,
            'native_product': pin(real_product), 'original_oracle_equal': True, 'original_executable_byte_identical': True,
            'actual_member_request_execution_qualified': False}
        require(original_carrier.read_bytes() == carrier_raw
                and all((source / name).read_bytes() == raw for name, raw in captured.items())
                and snapshot(source, args.expected_source) == before
                and snapshot(compiler_source, args.expected_compiler_source) == compiler_before
                and compiler.read_bytes() == compiler_raw and image.read_bytes() == image_raw
                and compiler_admission(compiler_source, args.cold_report,
                                       args.expected_compiler_source) == admitted,
                'source/compiler/cold/real-member inputs changed before observation completed')
        report['native_component_controls_qualified'] = True
        report['status'] = 'NATIVE_READ_ENTRY_COMPONENT_CONTROLS_PASS'
    except BaseException:
        report['error'] = traceback.format_exc()
    finally:
        save()
    print(json.dumps({'status': report['status'], 'report': str(output / 'qualification.json'),
                      'current_release_qualified': False}, sort_keys=True), flush=True)
    return 0 if report['status'] == 'NATIVE_READ_ENTRY_COMPONENT_CONTROLS_PASS' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler-source', 'cold-report', 'original-carrier', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--expected-source', required=True)
    parser.add_argument('--expected-compiler-source', required=True)
    return qualify(parser.parse_args())


if __name__ == '__main__':
    raise SystemExit(main())
