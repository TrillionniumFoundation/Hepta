"""Read the complete fresh-host v8 campaign, without changing old readers.

The original ai395 v6 consumer deliberately pins that host's compiler, linker,
libc and affinity. This consumer is a separate current-host protocol: it keeps
all original cells, flags, candidate objects, independent proofs, SMT files,
raw outputs and actual tool/runtime identities, and binds the new final ELF.
It does not claim historical ai395 compiler/linker/final-image equivalence.
The original v6 and v7 readers and their controls remain unchanged.

The two original-phase functions below retain the existing readers' detailed
record checks, with explicit current-host scope and actual local identities.
The fixed Z3 4.15.4 implementation identity remains historically pinned.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
import re
import shlex
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import read_hia_verified_kernel_campaign_v6 as v6_reader
from tools import read_hia_verified_kernel_layout_campaign_v7 as v7_reader
from tools.read_hia_verified_kernel_campaign_v6 import (
    require, read_json, digest, relative_file, require_identity_inventory,
    expected_cases, expected_binding, expected_wide_profiles, fixed_build_commands,
    validate_solver_identity, FIXED_SOURCES, SINGLE_BYTE_OBLIGATIONS, SEED, MASK,
)
from tools.hia_kernel_compare_loaded import ELF, V4_FEATURES, pin, canonical
V7_PROTOCOL_PATH = 'benchmarks/hia_verified_kernels/PROTOCOL_LAYOUT_V7.json'
COMPARE_PROTOCOL = 'benchmarks/hia_verified_kernels/PROTOCOL_COMPARE_V8.json'
CPP_ARMS = ('cpp-gcc-unseq', 'cpp-clang-unseq')
PRIMARY_HIA = {'scalar':'scalar-verified','sum':'verified-avx512-bounded-one',
               'zero':'verified-avx512-bounded-one','copy':'verified-avx512-copy-endpoints-fast'}
SOURCE_PATHS = frozenset((
    'benchmarks/hia_verified_kernels/PROTOCOL.json',
    'benchmarks/hia_verified_kernels/PROTOCOL_LAYOUT_V7.json',
    'benchmarks/hia_verified_kernels/driver.c',
    'benchmarks/hia_verified_kernels/driver_compare.c',
    'benchmarks/hia_verified_kernels/driver_layout.c',
    'benchmarks/hia_verified_kernels/reference_cpp.cpp',
    'docs/HIA_KERNEL_COMPARE_V8.md',
    'hepta/clang_capture.py', 'hepta/hia_safe_core_loaded.py',
    'hepta/hia_verified_cpu.py', 'hepta/native_mapping_identity.py',
    'tests/test_hia_kernel_compare.py',
    'tools/benchmark_hia_kernel_compare.py',
    'tools/benchmark_hia_verified_kernels.py',
    'tools/benchmark_hia_verified_kernels_layout.py',
    'tools/hia_kernel_compare_loaded.py', 'tools/read_hia_kernel_compare.py',
    'tools/read_hia_verified_kernel_campaign_v6.py',
    'tools/read_hia_verified_kernel_layout_campaign_v7.py',
))


def strict_json(raw):
    require(type(raw) is bytes and len(raw) <= 512 * 1024 * 1024, 'bounded original JSON required')
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON field')
            result[key] = value
        return result
    def constant(_):
        raise ValueError('nonfinite JSON constant')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def current_original_readback(root, path, expected_commit):
    previous, raw = v6_reader.read_json(root / v6_reader.PREVIOUS_RELATIVE)
    require(sha256(raw).hexdigest() == v6_reader.PREVIOUS_JSON_SHA256 and
            digest(root / v6_reader.PREVIOUS_RELATIVE) == v6_reader.PREVIOUS_GZIP_SHA256,
            'original immutable historical protocol anchor differs')
    protocol, profiles, _ = v6_reader.audit_protocol(root, previous)
    return read_original_v7_current_host(root, path, v6_reader, previous, protocol, profiles,
                                        expected_commit=expected_commit)


def independent_scenarios(protocol):
    items = [dict(mode='scalar', length=0, gap=131072, address_order='src-low')]
    for mode in ('sum', 'zero', 'copy'):
        for n in protocol['lengths']:
            for gap in ((131072, 131136) if mode == 'copy' else (131072,)):
                for order in (('src-low', 'src-high') if mode == 'copy' else ('src-low',)):
                    items.append(dict(mode=mode, length=n, gap=gap, address_order=order))
    require(len(items) == 139, 'independent scenario denominator differs')
    random.Random(20261206).shuffle(items)
    return items


def independent_arms(protocol, mode):
    return [a for m, a, n in v6_reader.expected_cases(protocol) if m == mode and n == 0] + list(CPP_ARMS)


def check_worker_command(command, interpreter, script, configuration, output):
    require(type(command) is list and command == [interpreter, '-I', '-B', str(script),
            '--worker', str(configuration), '--output', str(output)],
            'actual worker executable/source/complete eight-argument invocation differs')


def check_cpu_observation(observed, affinity, root):
    from hepta.hia_verified_cpu import decode_cpu_features, _PROBE_BYTES
    require(type(affinity) is list and len(affinity) == 1 and type(affinity[0]) is int and
            observed['schema'] == 'hepta.hia.fresh-x86-probe.v1' and observed['affinity'] == affinity and
            observed['probe_sha256'] == sha256(_PROBE_BYTES).hexdigest() and
            observed['source_sha256'] == digest(root / 'hepta/hia_verified_cpu.py'),
            'fresh same-CPU hardware/OS/source admission differs')
    require(type(observed['cpus']) is list and len(observed['cpus']) == 1 and
            type(observed['cpus'][0]['cpu']) is int and [row['cpu'] for row in observed['cpus']] == affinity,
            'fresh CPU observations must exactly cover the singleton affinity')
    features, xcr0 = decode_cpu_features(observed['cpus'][0]['raw'])
    require(observed['common_features'] == features and type(observed['common_xcr0']) is int and
            observed['common_xcr0'] == xcr0 and xcr0 & 0xe6 == 0xe6 and
            {'sse2', 'avx', 'avx2', 'avx512f', 'avx512bw', 'avx512dq', 'avx512vl'} <= set(features),
            'fresh original CPUID/XCR0 observation does not admit the fixed ISA ceiling')


def check_loaded_observation(observation, raw, symbols=None):
    elf = ELF(raw)
    require(observation['image'] == pin(raw) and observation['whole_live_rx_bytes_equal'] is True,
            'whole loaded image observation differs from original ELF')
    expected_segments = [s for s in elf.loads if s['flags'] == 5]
    segments = observation['executable_segments']
    require(len(segments) == len(expected_segments), 'loaded executable segment omitted')
    for observed, segment in zip(segments, expected_segments):
        expected = raw[segment['offset']:segment['offset'] + segment['filesz']]
        require(observed['file_offset'] == segment['offset'] and observed['vaddr'] == segment['addr'] and
                {k: observed[k] for k in ('bytes', 'sha256')} == pin(expected), 'loaded RX extent/digest differs')
        cursor = 0
        for row in observed['ranges']:
            require(type(row['bytes']) is int and row['bytes'] > 0 and row['start_offset'] == cursor and
                    row['file_offset'] == segment['offset'] + cursor and row['permissions'] == 'r-xp',
                    'loaded RX mapping gap, permission or file extent differs')
            cursor += row['bytes']
        require(cursor == len(expected), 'loaded RX observation is incomplete')
    mapping = observation['entry_mapping']
    if symbols is None:
        require(mapping is None, 'runtime dependency cannot borrow a sealed candidate receipt')
        return
    require(mapping['schema'] == 'hepta.native.loaded-symbol-identity.v1' and mapping['file_bytes'] == len(raw) and
            type(mapping['seals']) is int and mapping['seals'] & 15 == 15 and
            type(mapping['inode']) is int and mapping['inode'] > 0 and
            all(type(mapping[k]) is int and mapping[k] >= 0 for k in ('device_major', 'device_minor')) and
            set(mapping['symbols']) == set(symbols) and mapping['serialized_evidence_is_authority'] is False,
            'sealed original loaded entry observation differs')
    for name in symbols:
        value = elf.export(name)['value']
        require(mapping['symbols'][name] == {'file_offset': elf.executable_offset(value)[0], 'permissions': 'r-xp'},
                'actual loaded entry does not bind the original final ELF symbol')


def audit_isa_closure(closure, symbol, expected_image, files):
    """Recompute complete CFG membership/features from original ELF files.

    Imported IFUNC choices are the original live GOT+dlsym observations. This
    reader checks their exact files and complete reachable instruction closure;
    it neither reloads code nor turns serialized observations into authority.
    """
    from iced_x86 import Decoder, CpuidFeature, FlowControl, Mnemonic
    names = {v: k for k, v in vars(CpuidFeature).items() if type(v) is int}
    flows = {v: k for k, v in vars(FlowControl).items() if type(v) is int}
    require(closure['schema'] == 'hia.kernel-reachable-isa.v1' and closure['decoder'] == 'iced-x86==1.21.0' and
            closure['ceiling'] == 'x86-64-v4' and closure['entry_symbol'] == symbol and
            closure['image'] == expected_image and closure['whole_language_semantics_proved'] is False,
            'original ISA closure subject or semantic scope differs')
    inventories = {key: ELF(raw) for key, raw in files.items()}
    main_sha = expected_image['sha256']
    require(main_sha in inventories and pin(files[main_sha]) == expected_image, 'original ISA image absent')
    imported = {}
    for row in closure['imported_implementations']:
        key = row['caller_image_sha256'], row['slot_vaddr']
        require(key not in imported or imported[key] == row, 'ambiguous actual imported target')
        require(row['name'] in ('memcpy', 'memmove') and row['actual_loaded_got_observed'] is True and
                row['same_process_dlsym_equal'] is True and row['callee_image']['sha256'] in inventories and
                pin(files[row['callee_image']['sha256']]) == row['callee_image'], 'unbound actual imported implementation')
        imported[key] = row
    fatal = {}
    for row in closure['fatal_imported_implementations']:
        key = row['caller_image_sha256'], row['slot_vaddr']
        require(key not in fatal and row['name'] in ('abort', '__stack_chk_fail') and
                row['actual_loaded_got_observed'] is True and row['same_process_dlsym_equal'] is True and
                row['ordinary_export_equal'] is True and row['callee_image']['sha256'] in inventories and
                pin(files[row['callee_image']['sha256']]) == row['callee_image'] and
                inventories[row['callee_image']['sha256']].export(row['name'])['value'] == row['callee_vaddr'],
                'unbound original fatal import cannot authorize a noreturn classification')
        fatal[key] = row
    used_fatal = set()
    def instruction(image_sha, address):
        elf = inventories[image_sha]
        offset, available = elf.executable_offset(address)
        raw = files[image_sha]
        ins = Decoder(64, raw[offset:offset + min(15, available)], ip=address).decode()
        require(not ins.is_invalid and 0 < ins.len <= available, 'invalid reachable original instruction')
        return ins, offset
    def terminal_error(image_sha, target, depth=0):
        if depth > 2:
            return None
        for _ in range(16):
            ins, _ = instruction(image_sha, target)
            if ins.flow_control == FlowControl.NEXT:
                target = ins.next_ip
            elif ins.flow_control in (FlowControl.CALL, FlowControl.UNCONDITIONAL_BRANCH):
                return terminal_error(image_sha, ins.near_branch_target, depth + 1)
            elif ins.flow_control in (FlowControl.INDIRECT_CALL, FlowControl.INDIRECT_BRANCH) and ins.is_ip_rel_memory_operand:
                rel = inventories[image_sha].relocations.get(ins.ip_rel_memory_address)
                if rel and not rel['section'] and rel['name'] in ('abort', '__stack_chk_fail'):
                    key = image_sha, ins.ip_rel_memory_address
                    if key not in fatal or fatal[key]['name'] != rel['name']:
                        return None
                    used_fatal.add(key)
                    return rel['name']
                if rel and (rel['kind'] == 8 or rel['section']):
                    return terminal_error(image_sha, rel['addend'] if rel['kind'] == 8 else rel['value'], depth + 1)
                return None
            else:
                return None
        return None
    pending = [(main_sha, inventories[main_sha].export(symbol)['value'])]
    actual, occupied, features, compatible, unresolved, errors, used_imports = {}, {}, set(), set(), [], [], set()
    while pending:
        image_sha, address = pending.pop(0)
        ins, offset = instruction(image_sha, address)
        key = image_sha, offset
        if key in actual:
            continue
        require(len(actual) < 100000, 'independent ISA closure exceeds bound')
        for at in range(offset, offset + ins.len):
            byte = image_sha, at
            require(byte not in occupied or occupied[byte] == key, 'overlapping original instruction boundary')
            occupied[byte] = key
        fs = {names[x] for x in ins.cpuid_features()}
        (compatible if ins.mnemonic in (Mnemonic.ENDBR64, Mnemonic.ENDBR32) else features).update(fs)
        flow = ins.flow_control
        actual[key] = {'image_sha256': image_sha, 'file_offset': offset,
            'bytes_hex': files[image_sha][offset:offset + ins.len].hex(), 'features': sorted(fs), 'flow': flows[flow]}
        if flow == FlowControl.NEXT:
            pending.append((image_sha, ins.next_ip))
        elif flow in (FlowControl.CALL, FlowControl.CONDITIONAL_BRANCH, FlowControl.UNCONDITIONAL_BRANCH):
            error = terminal_error(image_sha, ins.near_branch_target)
            if error:
                errors.append({'name': error, 'caller_image_sha256': image_sha, 'file_offset': offset,
                               'terminal_unconditional_thunk': True})
            else:
                pending.append((image_sha, ins.near_branch_target))
            if flow == FlowControl.CONDITIONAL_BRANCH or (flow == FlowControl.CALL and not error):
                pending.append((image_sha, ins.next_ip))
        elif flow in (FlowControl.INDIRECT_CALL, FlowControl.INDIRECT_BRANCH):
            nonreturning = False
            if not ins.is_ip_rel_memory_operand:
                unresolved.append({'image_sha256': image_sha, 'file_offset': offset, 'reason': 'non-RIP indirect edge'})
            else:
                slot = ins.ip_rel_memory_address
                rel = inventories[image_sha].relocations.get(slot)
                owned = rel and (rel['kind'] == 8 or rel['section'])
                if rel is None or (not owned and rel['name'] not in ('memcpy', 'memmove', 'abort', '__stack_chk_fail')):
                    unresolved.append({'image_sha256': image_sha, 'file_offset': offset,
                                       'reason': 'unreviewed imported edge', 'relocation': rel})
                elif owned:
                    target = rel['addend'] if rel['kind'] == 8 else rel['value']
                    error = terminal_error(image_sha, target)
                    if error:
                        nonreturning = True
                        errors.append({'name': error, 'caller_image_sha256': image_sha, 'file_offset': offset,
                                       'terminal_unconditional_thunk': True})
                    else:
                        pending.append((image_sha, target))
                elif rel['name'] in ('abort', '__stack_chk_fail'):
                    if (image_sha, slot) not in fatal or fatal[image_sha, slot]['name'] != rel['name']:
                        unresolved.append({'image_sha256': image_sha, 'file_offset': offset,
                                           'reason': 'unbound actual fatal import', 'name': rel['name']})
                    else:
                        used_fatal.add((image_sha, slot))
                        nonreturning = True
                        errors.append({'name': rel['name'], 'caller_image_sha256': image_sha, 'slot_vaddr': slot})
                else:
                    require((image_sha, slot) in imported, 'missing original actual IFUNC/GOT binding')
                    bound = imported[image_sha, slot]
                    require(bound['name'] == rel['name'], 'actual IFUNC name differs from final relocation')
                    used_imports.add((image_sha, slot))
                    pending.append((bound['callee_image']['sha256'], bound['callee_vaddr']))
            if flow == FlowControl.INDIRECT_CALL and not nonreturning:
                pending.append((image_sha, ins.next_ip))
        elif flow == FlowControl.RETURN:
            pass
        elif flow == FlowControl.EXCEPTION and ins.mnemonic == Mnemonic.UD2:
            errors.append({'name': 'UD2', 'caller_image_sha256': image_sha, 'file_offset': offset})
        else:
            unresolved.append({'image_sha256': image_sha, 'file_offset': offset, 'reason': 'unreviewed flow ' + flows[flow]})
    expected = sorted(actual.values(), key=lambda row: (row['image_sha256'], row['file_offset']))
    normalize = lambda rows: sorted(canonical(row) for row in rows)
    outside = sorted(features - V4_FEATURES)
    require(closure['instructions'] == expected and closure['instruction_count'] == len(expected),
            'original ISA closure omits, alters or invents reachable instructions')
    require(closure['features'] == sorted(features) and closure['compatible_landing_pad_features'] == sorted(compatible) and
            closure['outside_ceiling'] == outside and normalize(closure['unresolved']) == normalize(unresolved) and
            normalize(closure['error_edges_excluded']) == normalize(errors) and used_imports == set(imported) and
            used_fatal == set(fatal) and closure['scope'] ==
            'reachable CFG with explicitly declared fatal-error tails excluded; measured input behavior checked' and
            closure['same_ceiling_qualified'] is (not unresolved and not outside), 'ISA ceiling/callee conclusion differs from complete original closure')
    return closure['same_ceiling_qualified']

def readback(root, path, expected_commit):
    require(root.resolve() == ROOT, 'reader must execute from its exact supplied source root')
    original = strict_json(path.read_bytes())
    protocol = strict_json((root / COMPARE_PROTOCOL).read_bytes())
    require(original['schema'] == protocol['schema'] == 'hepta.hia.verified-kernel-microbench.v8.same-arena' and
            original['status'] == 'completed' and original['ok'] is True and
            original['source_commit'] == expected_commit and re.fullmatch('[0-9a-f]{40}', expected_commit) and
            original['protocol'] == protocol and original['protocol_sha256'] == digest(root / COMPARE_PROTOCOL),
            'exact complete current-host source/protocol result required')
    require((protocol['original_cases'], protocol['original_samples'], protocol['added_scenarios'],
             protocol['added_cases'], protocol['added_samples'], protocol['total_cases'], protocol['total_samples']) ==
            (2281, 47901, 139, 1800, 37800, 4081, 85701), 'closed full comparison denominator differs')
    require(protocol['samples_per_case'] == 21 and protocol['warmup_batches'] == 3 and
            protocol['scenario_seed'] == 20261206 and protocol['batch_seed'] == 202612060000 and
            protocol['command_timeout_seconds'] == 120 and protocol['proof_timeout_ms'] == 60000 and
            protocol['cpp_arms'] == list(CPP_ARMS) and protocol['primary_hia'] == PRIMARY_HIA and
            protocol['isa_ceiling'] == 'x86-64-v4' and protocol['decoder'] == 'iced-x86==1.21.0', 'frozen comparison choices differ')
    require(set(protocol['source_sha256']) == SOURCE_PATHS, 'complete closed comparison source inventory required')
    for name, expected in protocol['source_sha256'].items():
        require(digest(relative_file(root, name)) == expected, 'closed comparison source changed: ' + name)
    base = path.parent
    require((base / 'protocol.json').read_bytes() == (root / COMPARE_PROTOCOL).read_bytes(), 'retained protocol differs')
    checked = current_original_readback(root, base / 'original-v7/RESULT.json', expected_commit)
    require(original['original_readback'] == checked and
            {k: original['original_v7'][k] for k in ('bytes', 'sha256')} == pin((base / 'original-v7/RESULT.json').read_bytes()),
            'original full fresh-host v7 readback/result was substituted')
    legacy_root = base / 'original-v7/original-v6'
    legacy = strict_json((legacy_root / 'RESULT.json').read_bytes())
    old_protocol = legacy['protocol']
    affinity = legacy['host']['actual_affinity']
    require(len(affinity) == 1 and type(affinity[0]) is int, 'one actual CPU is required')
    cpu = affinity[0]
    require(set(original['dependencies']) == {'iced-x86', 'z3-solver'}, 'complete decoder/solver inventory required')
    for name, version in (('iced-x86', '1.21.0'), ('z3-solver', '4.15.4.0')):
        distribution = importlib.metadata.distribution(name)
        current = {str(item): pin(Path(distribution.locate_file(item)).read_bytes()) for item in distribution.files
                   if not str(item).endswith('.pyc') and Path(distribution.locate_file(item)).is_file()}
        require(distribution.version == version and
                original['dependencies'][name] == {'version': version, 'files': current},
                'complete actual decoder/solver file identity differs')
    interpreter = original['python_interpreter']
    require(interpreter == {'path': sys.executable, 'realpath': str(Path(sys.executable).resolve()),
                            **pin(Path(sys.executable).read_bytes()), 'version': sys.version},
            'actual comparison Python interpreter differs')
    check_cpu_observation(original['host_cpu'], affinity, root)
    prefix = ['source-before', 'status-before', 'cpp-gcc-unseq-version', 'cpp-clang-unseq-version',
              'plan-cpp-gcc-unseq', 'build-cpp-gcc-unseq', 'disassemble-cpp-gcc-unseq',
              'plan-cpp-clang-unseq', 'build-cpp-clang-unseq', 'disassemble-cpp-clang-unseq',
              'build-driver-compare', 'disassemble-driver-compare']
    labels = prefix + ['scenario-%03d' % index for index in range(139)] + ['source-after', 'status-after']
    commands = original['commands']
    require(len(commands) == 153 and [row['label'] for row in commands] == labels, 'complete original command sequence differs')
    by_label = {}
    for row in commands:
        require(row['returncode'] == 0 and row['failure'] is None and row['automatic_retry'] is False and
                row['bounded_original_owner_returned'] is True and type(row['elapsed_ns']) is int and row['elapsed_ns'] > 0,
                'a failed/unclosed command cannot qualify the comparison')
        for stream in ('stdout', 'stderr'):
            require(pin((base / (row['label'] + '.' + stream)).read_bytes()) == row[stream], 'original command stream differs')
        short = row['label'].startswith(('source-', 'status-', 'plan-')) or row['label'].endswith('-version')
        require(row['timeout_seconds'] == (10 if short else 120), 'original command time budget changed')
        by_label[row['label']] = row
    cpp_flags = ['-O3', '-march=native', '-std=c++20', '-fopenmp-simd', '-fPIC', '-shared', '-fno-exceptions', '-fno-rtti']
    require(protocol['cpp_flags'] == cpp_flags and protocol['driver_flags'] == ['-O3', '-std=c11', '-fPIC', '-shared'],
            'strong competitor or common driver flags changed')
    files = {}
    for name, identity in legacy['binaries'].items():
        raw = (legacy_root / name).read_bytes()
        require(pin(raw) == identity, 'original same-build binary changed')
        if name.endswith('.so'):
            files[identity['sha256']] = raw
    require(set(original['cpp_compilers']) == set(CPP_ARMS) and set(original['new_binaries']) == set(CPP_ARMS),
            'exact two real C++ compiler arms required')
    for arm in CPP_ARMS:
        compiler, binary = original['cpp_compilers'][arm], original['new_binaries'][arm]
        require(pin(Path(compiler['path']).read_bytes()) == {k: compiler[k] for k in ('bytes', 'sha256')} and
                (base / (arm + '-version.stdout')).read_text() == compiler['version'] and
                by_label[arm + '-version']['argv'] == [compiler['path'], '--version'], 'actual C++ compiler/version differs')
        first = compiler['version'].splitlines()[0]
        require(('g++ (' in first) if arm == CPP_ARMS[0] else ('clang version ' in first), 'declared actual C++ family differs')
        require(compiler['planned_executable_tools'], 'actual C++ tool plan absent')
        planned = {}
        for line in (base / ('plan-' + arm + '.stderr')).read_text().splitlines():
            try:
                words = shlex.split(line)
            except ValueError:
                continue
            if words and Path(words[0]).is_absolute() and Path(words[0]).is_file() and os.access(words[0], os.X_OK):
                planned[words[0]] = pin(Path(words[0]).read_bytes())
        require(planned == compiler['planned_executable_tools'], 'complete actual C++ frontend/tool plan differs')
        for tool, identity in compiler['planned_executable_tools'].items():
            require(pin(Path(tool).read_bytes()) == identity, 'actual C++ frontend/assembler/link tool differs')
        expected_build = [compiler['path'], *cpp_flags, str(root / 'benchmarks/hia_verified_kernels/reference_cpp.cpp'),
                          '-o', str(base / (arm + '.so'))]
        require(by_label['build-' + arm]['argv'] == expected_build and
                by_label['plan-' + arm]['argv'] == [expected_build[0], '-###', *expected_build[1:]] and
                by_label['disassemble-' + arm]['argv'] == ['objdump', '-d', str(base / (arm + '.so'))],
                'real C++ build input or release flags differ')
        require(binary['path'] == str(base / (arm + '.so')), 'actual C++ output path differs')
        raw = (base / (arm + '.so')).read_bytes()
        require(pin(raw) == binary['identity'], 'actual C++ final ELF differs')
        files[sha256(raw).hexdigest()] = raw
    require(original['cpp_compilers'][CPP_ARMS[0]]['sha256'] != original['cpp_compilers'][CPP_ARMS[1]]['sha256'],
            'same compiler cannot masquerade as the other implementation')
    driver = original['driver']
    require(driver['path'] == str(base / 'driver-compare.so') and pin((base / 'driver-compare.so').read_bytes()) == driver['identity'],
            'actual common timing driver bytes differ')
    require(by_label['build-driver-compare']['argv'] == [legacy['toolchain']['cc']['path'], '-O3', '-std=c11', '-fPIC', '-shared',
                str(root / 'benchmarks/hia_verified_kernels/driver_compare.c'), '-o', driver['path']] and
            by_label['disassemble-driver-compare']['argv'] == ['objdump', '-d', driver['path']], 'common timing driver build differs')
    cases = independent_scenarios(old_protocol)
    checksums = v7_reader.independent_checksums(old_protocol)
    value = SEED
    for i in range(old_protocol['scalar_iterations']):
        value = (value * 0x9e3779b97f4a7c15 + i) & MASK
    checksums['scalar', 0] = value
    rows, pairs, total_samples = [], [], 0
    require(len(original['scenarios']) == 139, 'missing original scenario reports')
    for index, scenario in enumerate(cases):
        label = 'scenario-%03d' % index
        configuration = strict_json((base / (label + '.json')).read_bytes())
        raw = (base / label / 'RESULT.json').read_bytes()
        observed = strict_json(raw)
        require(original['scenarios'][index]['index'] == index and original['scenarios'][index]['scenario'] == scenario and
                original['scenarios'][index]['report'] == pin(raw) and observed['config'] == pin((base / (label + '.json')).read_bytes()) and
                observed['ok'] is True and observed['status'] == 'completed' and observed['index'] == index and
                observed['scenario'] == scenario and observed['cpu'] == cpu and observed['automatic_retry'] is False,
                'original same-arena scenario/configuration differs')
        command = by_label[label]['argv']
        check_worker_command(command, interpreter['path'], root / 'tools/benchmark_hia_kernel_compare.py',
                             base / (label + '.json'), base / label)
        arms = independent_arms(old_protocol, scenario['mode'])
        require(configuration['index'] == index and configuration['cpu'] == cpu and configuration['scenario'] == scenario and
                configuration['driver'] == driver and configuration['protocol_sha256'] == original['protocol_sha256'] and
                [row['arm'] for row in configuration['arms']] == arms, 'all fixed worker arms are required')
        identities = {}
        for row in configuration['arms']:
            arm = row['arm']
            if arm in CPP_ARMS:
                binary = original['new_binaries'][arm]
                symbol = 'reference_madd' if scenario['mode'] == 'scalar' else 'reference_' + scenario['mode']
                expected = dict(arm=arm, **binary, symbol=symbol)
            else:
                library, symbol = v6_reader.expected_binding((scenario['mode'], arm, scenario['length']))
                expected = dict(arm=arm, path=str(legacy_root / library), symbol=symbol, identity=legacy['binaries'][library])
            require(row == expected, 'worker substituted a fixed source implementation')
            identities[arm] = expected
        layout = observed['layout']
        fake_case = dict(scenario)
        if scenario['mode'] == 'scalar':
            fake_case['mode'] = 'sum'
        metadata = dict(record='layout', schema='hia.kernel-layout.phase0.v1', validation_only=False,
            mode=fake_case['mode'], length=scenario['length'], gap=scenario['gap'], address_order=scenario['address_order'],
            arena_base=layout['arena_base'], arena_bytes=layout['arena_bytes'], page_bytes=layout['page_bytes'],
            lower_base=layout['arena_base'] + 4096, upper_base=layout['arena_base'] + 4096 + scenario['gap'],
            source_base=layout['source_base'], destination_base=layout['destination_base'], cpu=layout['cpu'],
            source_mod64=layout['source_base'] % 64, destination_mod64=layout['destination_base'] % 64,
            source_mod4096=layout['source_base'] % 4096, destination_mod4096=layout['destination_base'] % 4096,
            destination_minus_source=layout['destination_base'] - layout['source_base'], relative_offsets=[1, 16],
            arena_allocated_before_dlopen=layout['arena_before_business_dlopen'])
        source, destination = v7_reader.validate_observation(metadata, fake_case, affinity)
        require(layout['length'] == scenario['length'] and layout['gap'] == scenario['gap'], 'actual common arena workload differs')
        runtime_files = dict(files)
        for dependency in observed['dependencies']:
            body = Path(dependency['path']).read_bytes()
            require(sha256(body).hexdigest() == legacy['runtime_dependency']['libc_sha256'], 'unreviewed libc implementation file')
            check_loaded_observation(dependency['observation'], body)
            runtime_files[sha256(body).hexdigest()] = body
        require([row['arm'] for row in observed['images']] == arms and set(observed['isa']) == set(arms), 'loaded arm evidence omitted')
        for row in observed['images']:
            expected = identities[row['arm']]
            require(row['before'] == row['after'] and row['symbol'] == expected['symbol'], 'live image changed during actual timing')
            check_loaded_observation(row['before'], files[expected['identity']['sha256']], [expected['symbol']])
            closure_raw = (base / label / (row['arm'] + '.isa.json')).read_bytes()
            closure = strict_json(closure_raw)
            summary = observed['isa'][row['arm']]
            require(summary['full_closure'] == pin(closure_raw) and
                    {k: v for k, v in summary.items() if k != 'full_closure'} ==
                    {k: v for k, v in closure.items() if k != 'instructions'}, 'original full ISA record differs')
            audit_isa_closure(closure, expected['symbol'], expected['identity'], runtime_files)
        check_loaded_observation(observed['driver'], (base / 'driver-compare.so').read_bytes(),
                                 ['hia_compare_create', 'hia_compare_layout', 'hia_compare_batch', 'hia_compare_destroy'])
        expected_order = []
        for ordinal in range(24):
            order = list(arms)
            random.Random(202612060000 + index * 64 + ordinal).shuffle(order)
            expected_order += [(ordinal - 3, arm) for arm in order]
        samples = observed['samples']
        require([(row['batch'], row['arm']) for row in samples] == expected_order, 'warmup/sample order was changed or filtered')
        calls = old_protocol['scalar_iterations'] if scenario['mode'] == 'scalar' else old_protocol['span_iterations'][str(scenario['length'])]
        for sample in samples:
            require(type(sample['calls']) is int and sample['calls'] == calls and type(sample['elapsed_ns']) is int and
                    sample['elapsed_ns'] > 0 and type(sample['checksum']) is int and
                    sample['checksum'] == checksums[scenario['mode'], scenario['length']] and
                    sample['source_base'] == source and sample['destination_base'] == destination and
                    type(sample['ns_per_call']) in (int, float) and math.isfinite(sample['ns_per_call']) and
                    abs(sample['ns_per_call'] - sample['elapsed_ns'] / calls) <= 5.1e-10,
                    'actual same-address sample/checksum/timing differs')
        require(type(observed['started_ns']) is int and type(observed['ended_ns']) is int and
                observed['elapsed_ns'] == observed['ended_ns'] - observed['started_ns'] > 0 and
                observed['cost_ns']['timed_kernel_samples'] == sum(s['elapsed_ns'] for s in samples if s['batch'] >= 0) and
                observed['cost_ns']['timed_warmup_samples'] == sum(s['elapsed_ns'] for s in samples if s['batch'] < 0) and
                all(type(cost) is int and cost >= 0 for cost in observed['cost_ns'].values()) and
                sum(observed['cost_ns'].values()) == observed['elapsed_ns'] and
                original['scenarios'][index]['cost_ns'] == observed['cost_ns'], 'actual complete cost partition differs')
        primary = PRIMARY_HIA[scenario['mode']]
        expected_pairs = [{'hia': primary, 'reference': arm, 'ceiling': 'x86-64-v4',
                          'qualified': observed['isa'][primary]['same_ceiling_qualified'] and observed['isa'][arm]['same_ceiling_qualified']}
                         for arm in ('c', 'rust', *CPP_ARMS)]
        require(observed['primary_pairs'] == expected_pairs and observed['same_isa_primary_complete'] is
                all(row['qualified'] for row in expected_pairs) and
                original['scenarios'][index]['same_isa_primary_complete'] is observed['same_isa_primary_complete'],
                'primary ISA pairs were changed after observing results')
        pairs += expected_pairs
        for arm in arms:
            measured = [row for row in samples if row['arm'] == arm and row['batch'] >= 0]
            require(len(measured) == 21, 'measured sample denominator differs')
            total_samples += len(measured)
            rows.append(dict(scenario, arm=arm, scenario_index=index, samples=measured,
                median_ns_per_call=statistics.median(row['ns_per_call'] for row in measured),
                max_ns_per_call=max(row['ns_per_call'] for row in measured), isa=observed['isa'][arm]))
    require(original['added_rows'] == rows and len(rows) == 1800 and total_samples == 37800,
            'complete added rows differ from all original scenario records')
    require(original['same_isa_primary_complete'] is all(row['qualified'] for row in pairs), 'overall ISA scope was promoted')
    for stage in ('before', 'after'):
        require(by_label['source-' + stage]['argv'] == ['git', 'rev-parse', 'HEAD'] and
                (base / ('source-' + stage + '.stdout')).read_text().strip() == expected_commit and
                by_label['status-' + stage]['argv'] == ['git', 'status', '--porcelain=v1', '--untracked-files=no'] and
                not (base / ('status-' + stage + '.stdout')).read_text().strip(), 'original source boundary changed')
    require(original['model_accounting'] == {'requests_during_campaign': 0, 'inference_ns_during_campaign': 0,
                'authoring_model_cost_measured': False, 'agent_or_ndu_comparison': False} and
            original['cost_ns']['new_commands'] == sum(row['elapsed_ns'] for row in commands) and
            type(original['started_ns']) is int and type(original['ended_ns']) is int and
            original['cost_ns']['elapsed'] == original['ended_ns'] - original['started_ns'] > 0,
            'whole campaign cost/model scope differs')
    return {'status': 'PASS_CURRENT_HOST_COMPLETE_RECORDS', 'source_commit': expected_commit,
            'original_v7_readback': checked, 'original_cases': 2281, 'original_samples': 47901,
            'added_cases': 1800, 'added_samples': 37800, 'total_cases': 4081, 'total_samples': 85701,
            'primary_pairs': len(pairs), 'same_isa_primary_complete': original['same_isa_primary_complete'],
            'historical_ai395_identity_qualified': False, 'new_native_calls_performed': False,
            'agent_ndu_or_common_installation_qualified': False, 'raw_result': pin(path.read_bytes())}


def read_original_v6_current_host(root, path, previous, protocol, profiles, evidence_dir=None, expected_commit=None, solver_library=None):
    result, data = read_json(path)
    require('builds' in result and 'wide_builds' not in result, 'current-host readback requires all raw original files')
    public = False
    evidence = evidence_dir if evidence_dir is not None else path.parent
    require(result.get('ok') is True and result.get('status') == 'completed', 'campaign is not completed successfully')
    require(result['protocol'] == protocol, 'result protocol differs from audited source')
    require(result['protocol_sha256'] == digest(root / 'benchmarks/hia_verified_kernels/PROTOCOL.json'),
            'result protocol bytes differ')
    require(re.fullmatch('[0-9a-f]{40}', result['source_commit']) is not None, 'invalid source commit')
    if expected_commit is not None:
        require(result['source_commit'] == expected_commit, 'unexpected campaign source commit')
    benchmark_identities = result['benchmark_source_sha256'] if public else result['source_identity']
    require_identity_inventory(benchmark_identities, previous['benchmark_source_sha256'],
                               'benchmark source inventory')
    if public:
        require_identity_inventory(result['kernel_source_sha256'],
                                   set(previous['kernel_source_sha256']) |
                                   {'hepta/hia_loaded_source.py', 'hepta/hia_solver_identity.py'},
                                   'public kernel source inventory')
    source_sections = ('benchmark_source_sha256', 'kernel_source_sha256') if public else ('source_identity',)
    checked_sources = set()
    for section in source_sections:
        for name, expected in result[section].items():
            require(digest(relative_file(root, name)) == expected, 'source hash differs: ' + name)
            checked_sources.add(name)
    ordered = expected_cases(protocol)
    random.Random(20261119).shuffle(ordered)
    rows = result['rows']
    keys = [(r['mode'], r['arm'], r['length']) for r in rows]
    require(keys == ordered, 'missing, duplicated or reordered complete cases')
    require([(r['mode'], r['arm'], r['length']) for r in result['case_order']] == ordered,
            'recorded deterministic order differs')
    index = dict(zip(keys, rows))
    scalar = SEED
    for iteration in range(protocol['scalar_iterations']):
        scalar = (scalar * 0x9e3779b97f4a7c15 + iteration) & MASK
    state = 0x3c79ac492ba7b653
    source = bytearray()
    for _ in range(max(protocol['lengths']) + 32):
        state ^= state >> 12
        state ^= (state << 25) & MASK
        state ^= state >> 27
        source.append(((state * 0x2545f4914f6cdd1d) & MASK) >> 56)
    sums = {n: [sum(source[offset:offset + n]) for offset in range(1, 17)] for n in protocol['lengths']}
    samples_checked = 0
    for key, row in index.items():
        mode, arm, n = key
        require((row['library'], row['symbol']) == expected_binding(key), 'result binding differs: ' + str(key))
        calls = protocol['scalar_iterations'] if mode == 'scalar' else protocol['span_iterations'][str(n)]
        expected = (scalar if mode == 'scalar' else (SEED + n * calls) & MASK if mode == 'copy' else
                    (SEED + calls) & MASK if mode == 'zero' else
                    (SEED + sum(value * (calls // 16 + (i < calls % 16)) for i, value in enumerate(sums[n]))) & MASK)
        samples = row['samples']
        require(len(samples) == 21 and [s['batch'] for s in samples] == list(range(21)), 'incomplete batches: ' + str(key))
        for sample in samples:
            require(type(sample['calls']) is int and sample['calls'] == calls, 'iteration count changed')
            require(type(sample['checksum']) is int and sample['checksum'] == expected, 'checksum differs: ' + str(key))
            require(type(sample['elapsed_ns']) is int and sample['elapsed_ns'] > 0, 'invalid elapsed time')
            require(type(sample['ns_per_call']) in (int, float) and math.isfinite(sample['ns_per_call']) and
                    sample['ns_per_call'] > 0 and abs(sample['ns_per_call'] - sample['elapsed_ns'] / calls) <= 5.1e-10,
                    'per-call timing differs from raw nanoseconds')
            samples_checked += 1
        require(row['median_ns_per_call'] == statistics.median(s['ns_per_call'] for s in samples), 'median differs')
        require(row['max_ns_per_call'] == max(s['ns_per_call'] for s in samples), 'maximum differs')
        if public:
            rust = index[mode, 'rust', n]['median_ns_per_call']
            require(row['rust_median_ns_per_call'] == rust and
                    row['median_ratio_to_rust'] == row['median_ns_per_call'] / rust and
                    row['median_difference_from_rust_ns'] == row['median_ns_per_call'] - rust, 'Rust ratio differs')
    require(samples_checked == 16023, 'incomplete sample inventory')
    commands = result['commands']
    labels = [c['label'] for c in commands]
    require(len(labels) == len(set(labels)), 'duplicate command labels')
    noncases = {label for label in labels if not label.startswith('case-')}
    old_noncases = {c['label'] for c in previous['commands'] if not c['label'].startswith('case-')}
    new_profiles = set(profiles) - set(previous['wide_builds'])
    require(noncases == old_noncases | {'disassembly-' + label for label in new_profiles},
            'non-case command inventory changed')
    require(len(commands) == len(previous['commands']) + 92 + 4 == 807,
            'protocol v6 requires exactly 807 commands: 763 case calls plus 44 fixed build/identity/disassembly receipts')
    by_label = {c['label']: c for c in commands}
    for command in commands:
        require(command['returncode'] == 0 and command['timed_out'] is False, 'failed/timed-out command: ' + command['label'])
        require(re.fullmatch('[A-Za-z0-9_.-]+', command['label']) is not None, 'invalid command label')
        for suffix in ('stdout', 'stderr'):
            value = command[suffix + '_sha256']
            require(re.fullmatch('[0-9a-f]{64}', value) is not None, 'invalid command digest')
            if not public:
                require(digest(relative_file(evidence, command['label'] + '.' + suffix)) == value,
                        'original command-output bytes differ: ' + command['label'] + '.' + suffix)
    def normalized_build_word(word):
        for tool in ('cc', 'rustc'):
            if word == 'tool:' + tool or word == result['toolchain'][tool].get('path'):
                return 'tool:' + tool
        name = Path(word).name
        if name in FIXED_SOURCES:
            return 'source/' + name
        if name in ('driver', 'runtime-identity', 'reference-c.so', 'reference-rust.so'):
            return 'evidence/' + name
        return word
    for label, expected in fixed_build_commands(protocol).items():
        require([normalized_build_word(word) for word in by_label[label]['argv']] == expected,
                'actual fixed compiler flags or file roles changed: ' + label)
    for i, row in enumerate(rows):
        mode, arm, n = row['mode'], row['arm'], row['length']
        label = f'case-{i:02d}-{mode}-{arm}-{n}'
        command = by_label[label]
        calls = protocol['scalar_iterations'] if mode == 'scalar' else protocol['span_iterations'][str(n)]
        argv = command['argv']
        require(len(argv) == 7 and Path(argv[0]).name == 'driver' and argv[1] == mode and
                Path(argv[2]).name == row['library'] and argv[3:] == [row['symbol'], '21', str(calls), str(n)],
                'actual driver invocation differs: ' + label)
        if not public:
            observed = [json.loads(line) for line in relative_file(evidence, label + '.stdout').read_text().splitlines()]
            require(observed == row['samples'], 'driver stdout differs from recorded samples: ' + label)
    expected_binaries = set(previous['binaries']) | {label + '.so' for label in new_profiles}
    require(set(result['binaries']) == expected_binaries and len(expected_binaries) == 33,
            'protocol v6 requires exactly 33 binaries, preserving the complete prior inventory')
    for name, record in result['binaries'].items():
        require(Path(name).name == name, 'invalid binary name')
        require(type(record['bytes']) is int and record['bytes'] > 0 and
                re.fullmatch('[0-9a-f]{64}', record['sha256']) is not None,
                'invalid binary byte count or digest: ' + name)
        if not public:
            binary = relative_file(evidence, name)
            require(binary.stat().st_size == record['bytes'] and digest(binary) == record['sha256'],
                    'original binary differs: ' + name)
    builds = result['wide_builds'] if public else {
        name: build for name, build in result['builds'].items() if build.get('simd_isa') in ('avx2', 'avx512')}
    require(set(builds) == set(expected_wide_profiles()), 'wide result build inventory differs')
    queries_checked = 0
    checked_solver = None
    checked_linker = None
    for label, (isa, kind, copy_tail, reduce_tail, obligation_count) in expected_wide_profiles().items():
        build = builds[label]
        proof = build['validation']
        require(build['ok'] is True and proof['ok'] is True and proof['complete'] is True, 'incomplete proof: ' + label)
        require(build['selected_strategy'] == 'simd' and proof['kind'] == kind and proof['target_isa'] == isa and
                proof['subject']['entry_symbol'] == 'calculate' and
                proof['checker']['producer_reemission_used'] is False,
                'proof subject or independent-consumer mode differs: ' + label)
        solver = proof['checker']['solver']
        if checked_solver is None:
            validate_solver_identity(root, solver,
                                     next(iter(previous['wide_builds'].values()))['validation']['checker']['solver'],
                                     public=public, solver_library=solver_library)
            checked_solver = solver
        else:
            require(solver == checked_solver, 'solver loaded identity changed between wide builds')
        require(build['simd_isa'] == isa and build['simd_unroll'] == 4 and build['runtime_solver_calls'] == 0,
                'build profile differs: ' + label)
        require((build['simd_copy_tail'], build['simd_reduce_tail']) == (copy_tail, reduce_tail), 'build strategy changed')
        for field in ('object_sha256', 'text_sha256'):
            require(build[field] == profiles[label][field], 'actual candidate bytes differ: ' + label + '/' + field)
        if label in previous['wide_builds']:
            old = previous['wide_builds'][label]
            for field in ('object_sha256', 'text_sha256'):
                require(build[field] == old[field], 'old complete object/final-image bytes changed: ' + label + '/' + field)
            # The new host binds its actual linker below; historical ai395 linkage is not claimed.
        else:
            old = previous['wide_builds'][label.removesuffix('-bounded-one') + '-bounded-tail']
            # Preserve the old source/profile, independently bind this host's new final ELF.
        if checked_linker is None:
            checked_linker = build['toolchain']
        require(build['toolchain'] == checked_linker, 'linker changed inside current complete campaign')
        expected_profile = old['validation']['profile']
        if reduce_tail == 'bounded-one':
            expected_profile = expected_profile.removesuffix('v2.reduce-bounded') + 'v3.reduce-bounded-one'
        require(proof['profile'] == expected_profile, 'proof profile differs: ' + label)
        if not public:
            require(digest(Path(build['toolchain']['path'])) == build['toolchain']['sha256'],
                    'actual linker bytes differ: ' + label)
        require(proof['subject']['final_image_sha256'] == build['artifact_sha256'] ==
                result['binaries'][label + '.so']['sha256'], 'final-image receipt binding differs')
        require(build['artifact_bytes'] == result['binaries'][label + '.so']['bytes'], 'final-image size binding differs')
        require(proof['subject']['object_sha256'] == build['object_sha256'], 'object receipt binding differs')
        obligations = proof['obligations']
        require(len(obligations) == obligation_count and
                [o['result'] for o in obligations] == ['sat'] + ['unsat'] * (obligation_count - 1),
                'missing/failed obligation: ' + label)
        require(len({o['name'] for o in obligations}) == obligation_count, 'duplicate obligations')
        old_names = [o['name'] for o in old['validation']['obligations']]
        names = [o['name'] for o in obligations]
        if reduce_tail == 'bounded-one':
            require(set(names) == set(old_names) | SINGLE_BYTE_OBLIGATIONS,
                    'new single-byte proof does not retain the complete old obligations')
        else:
            require(names == old_names, 'old proof obligation inventory changed: ' + label)
        for i, obligation in enumerate(obligations, 1):
            require(re.fullmatch('[A-Za-z0-9_]+', obligation['name']) is not None, 'invalid obligation name')
            require(re.fullmatch('[0-9a-f]{64}', obligation['query_sha256']) is not None, 'invalid SMT-query hash')
            if not public:
                query = label + '-queries/' + str(i).zfill(2) + '-' + obligation['name'] + '.smt2'
                require(digest(relative_file(evidence, query)) == obligation['query_sha256'], 'SMT-query bytes differ: ' + query)
            queries_checked += 1
        if not public:
            require(digest(relative_file(evidence, label + '-artifacts/candidate.o')) == build['object_sha256'],
                    'original candidate object differs')
            require(digest(relative_file(evidence, kind + '.core.hepta')) == proof['subject']['core_sha256'],
                    'original Core artifact differs')
        else:
            require(result['core_artifacts_sha256'][kind + '.core.hepta'] == proof['subject']['core_sha256'],
                    'public Core binding differs')
        admission = build['cpu_admission']
        require(admission['affinity'] == result['host']['actual_affinity'],
                'CPU affinity changed')
        require([c['cpu'] for c in admission['cpus']] == admission['affinity'], 'CPU probe inventory incomplete')
        require(set(proof['required_cpu_features']) <= set(admission['common_features']), 'required ISA not admitted')
        require(admission['common_xcr0'] & proof['required_xcr0_mask'] == proof['required_xcr0_mask'], 'OS vector state not admitted')
        require(admission['source_sha256'] == digest(root / 'hepta/hia_verified_cpu.py'), 'CPU admission source differs')
        for identities, old_identities, description in (
                (build['source_identity'], old['source_identity'], 'producer'),
                (proof['checker']['source_identity'], old['validation']['checker']['source_identity'], 'checker')):
            required_identities = set(old_identities) | {'hia_loaded_source.py'}
            if description == 'checker':
                required_identities.add('hia_solver_identity.py')
            require_identity_inventory(identities, required_identities,
                                       description + ' source inventory for ' + label)
            for name, expected in identities.items():
                if name.endswith('.py'):
                    relative = 'hepta/' + name
                    require(digest(relative_file(root, relative)) == expected, 'producer/checker source differs: ' + relative)
                    checked_sources.add(relative)
    require(queries_checked == 356, 'incomplete wide-query inventory')
    for tool in ('cc', 'rustc'):
        current, old = result['toolchain'][tool], previous['toolchain'][tool]
        # Current exact compiler, actual version/sysroot and all unchanged release flags follow.
        if not public:
            require(digest(Path(current['path'])) == current['sha256'], 'actual compiler/launcher bytes differ')
            require(relative_file(evidence, tool + '-version.stdout').read_text().strip() == current['version'],
                    'original compiler version receipt differs: ' + tool)
            if 'compiler_path' in current:
                require(digest(Path(current['compiler_path'])) == current['compiler_sha256'], 'actual Rust compiler differs')
                sysroot = relative_file(evidence, 'rust-sysroot.stdout').read_text().strip()
                require(Path(sysroot) / 'bin/rustc' == Path(current['compiler_path']),
                        'original Rust sysroot receipt differs')
    runtime = result['runtime_dependency']
    require(runtime['binding'] == 'same-affinity baseline-ISA subprocess', 'runtime observation method changed')
    if not public:
        require(digest(Path(runtime['libc_path'])) == runtime['libc_sha256'], 'actual libc bytes differ')
        before = relative_file(evidence, 'runtime-identity.stdout').read_bytes()
        after = relative_file(evidence, 'runtime-identity-after.stdout').read_bytes()
        require(before == after, 'runtime IFUNC changed during campaign')
        observed_runtime = before.decode().splitlines()
        require(len(observed_runtime) == 3 and observed_runtime[0] == runtime['glibc_version'] and
                Path(observed_runtime[1]).resolve(strict=True) == Path(runtime['libc_path']) and
                observed_runtime[2] == str(runtime['memcpy_ifunc_offset']),
                'original runtime version/path/IFUNC receipt differs')
        require(relative_file(evidence, 'source-commit.stdout').read_text().strip() == result['source_commit'] ==
                relative_file(evidence, 'source-commit-after.stdout').read_text().strip(), 'source commit changed during run')
        require(not relative_file(evidence, 'source-status-before.stdout').read_text().strip() and
                not relative_file(evidence, 'source-status-after.stdout').read_text().strip(), 'tracked source dirty during run')
        require(digest(relative_file(evidence, 'protocol.json')) == result['protocol_sha256'], 'retained protocol bytes differ')
    summary = {'scope': 'current_host_original_files_and_record_readback',
               'ok': True, 'source_commit': result['source_commit'], 'result_sha256': sha256(data).hexdigest(),
               'cases': len(rows), 'samples_checked': samples_checked, 'samples_per_case': 21,
               'previous_case_bindings_preserved': 671, 'old_wide_objects_preserved': 14, 'historical_final_image_identity_qualified': False,
               'wide_builds': len(builds), 'wide_queries': queries_checked, 'commands': len(commands),
               'binaries': len(result['binaries']), 'source_files_compared': len(checked_sources),
               'scalar_checksum_method': 'direct 10000000-step u64 recurrence',
               'span_checksum_method': 'independent xorshift64* bytearray and exact slice sums',
               'original_command_output_binary_and_query_bytes_checked': not public,
               'compiler_and_runtime_identities_match_previous_campaign': False, 'historical_ai395_identity_qualified': False,
               'solver_original_four_identity_fields_match_previous_campaign': True,
               'solver_executed_python_and_native_mapping_receipt_checked': True,
               'solver_original_source_library_files_checked': not public,
               'completed_campaign_record_checked': True, 'native_benchmark_observed': not public,
               'native_components_or_installation_qualified': False}
    comparisons = []
    for mode in ('sum', 'zero', 'copy'):
        for length in protocol['lengths']:
            rust = index[mode, 'rust', length]['median_ns_per_call']
            row = {'mode': mode, 'length': length, 'rust_ns': rust}
            for isa in ('avx2', 'avx512'):
                arm = 'verified-' + isa + ('-copy-endpoints-fast' if mode == 'copy' else '-bounded-one')
                value = index[mode, arm, length]['median_ns_per_call']
                row[isa + '_ns'] = value
                row[isa + '_ratio_to_rust'] = value / rust
            comparisons.append(row)
    summary['candidate_rows_vs_rust'] = comparisons
    return summary


def read_original_v7_current_host(root, path, v6_reader, previous, original_protocol, profiles, *, expected_commit=None, solver_library=None):
    protocol = v7_reader.audit_protocol(root, original_protocol)
    evidence = path.parent
    result = json.loads(path.read_text())
    require(result['schema'] == protocol['schema'] and result['ok'] is True and
            result['status'] == 'completed' and result['protocol'] == protocol and
            result['protocol_sha256'] == digest(root / V7_PROTOCOL_PATH) == digest(evidence / 'protocol-layout.json'),
            'layout campaign not complete or protocol bytes differ')
    original = evidence / 'original-v6'
    binding = result['legacy_campaign']
    require(binding['path'] == 'original-v6/RESULT.json' and binding['ok'] is True and binding['cases'] == 763 and
            binding['sha256'] == digest(original / 'RESULT.json'), 'original complete v6 record binding differs')
    legacy = json.loads((original / 'RESULT.json').read_text())
    require(isinstance(legacy.get('builds'), dict) and 'wide_builds' not in legacy,
            'v7 original-file readback requires the raw v6 report, not a public projection')
    checked_v6 = read_original_v6_current_host(root, original / 'RESULT.json', previous, original_protocol, profiles,
                                  expected_commit=expected_commit, solver_library=solver_library)
    require(checked_v6['scope'] == 'current_host_original_files_and_record_readback' and
            checked_v6['original_command_output_binary_and_query_bytes_checked'] is True and
            checked_v6['solver_original_source_library_files_checked'] is True,
            'v6 reader did not check the original command, binary, query and solver files')
    require(result['source_commit'] == binding['source_commit'] == legacy['source_commit'], 'source commit differs across phases')
    required_sources = {V7_PROTOCOL_PATH, 'tools/benchmark_hia_verified_kernels.py',
                        'tools/benchmark_hia_verified_kernels_layout.py', 'benchmarks/hia_verified_kernels/driver_layout.c'}
    require(set(result['source_identity']) == required_sources, 'layout source identity inventory differs')
    for name, expected in result['source_identity'].items():
        require(digest(root / name) == expected, 'layout source hash differs: ' + name)
    require(result['toolchain'] == legacy['toolchain'] and result['runtime_dependency'] == legacy['runtime_dependency'] and
            result['host'] == legacy['host'], 'same-campaign host, toolchain or runtime binding changed')
    affinity = legacy['host']['actual_affinity']
    require(result['layout_affinity_before'] == result['layout_affinity_after'] == affinity and len(affinity) == 1,
            'layout phase CPU affinity changed')
    controlled = v7_reader.independent_layout_inventory(v6_reader, original_protocol)
    old_rows = [dict(row, phase='legacy-v6', layout=None) for row in legacy['rows']]
    require(result['rows'][:763] == old_rows and len(result['rows']) == 2281,
            'original rows changed, discarded or combined inventory incomplete')
    expected_order = [dict(row, phase='legacy-v6', layout=None) for row in legacy['case_order']]
    expected_order += [dict(case, phase='controlled-layout') for case in controlled]
    require(result['case_order'] == expected_order, 'complete two-phase ordering differs')
    commands = result['commands']
    labels = [c['label'] for c in commands]
    prefix = ['layout-source-commit-before', 'layout-source-status-before', 'layout-build-driver',
              'layout-disassembly-driver', 'layout-runtime-identity-before']
    suffix = ['layout-source-commit-after', 'layout-source-status-after', 'layout-runtime-identity-after']
    expected_labels = prefix + [f"layout-case-{i:04d}-{c['mode']}-{c['arm']}-{c['length']}-{c['layout']}"
                                for i, c in enumerate(controlled)] + suffix
    require(len(labels) == len(set(labels)) == 1526 and labels == expected_labels,
            'v7 requires the exact sequence of all 1518 layout calls and eight fixed command receipts')
    by_label = {c['label']: c for c in commands}
    for command in commands:
        require(command['returncode'] == 0 and command['timed_out'] is False, 'failed layout command')
        for stream in ('stdout', 'stderr'):
            require(digest(evidence / (command['label'] + '.' + stream)) == command[stream + '_sha256'],
                    'original layout command output bytes differ: ' + command['label'])
    require(set(result['binaries']) == {'driver-layout'}, 'unexpected new binary inventory')
    binary = result['binaries']['driver-layout']
    require(digest(evidence / 'driver-layout') == binary['sha256'] and
            (evidence / 'driver-layout').stat().st_size == binary['bytes'], 'actual controlled driver binary differs')
    build = by_label['layout-build-driver']['argv']
    require(len(build) == 7 and build[:3] == [legacy['toolchain']['cc']['path'], '-O3', '-std=c11'] and
            Path(build[3]).name == 'driver_layout.c' and build[4:6] == ['-ldl', '-o'] and
            Path(build[6]).name == 'driver-layout', 'actual layout driver compiler flags or input differs')
    recorded_directory = Path(build[6]).parent
    require(digest(Path(build[3])) == protocol['controlled_driver']['sha256'], 'actual layout compiler input bytes differ')
    require(by_label['layout-disassembly-driver']['argv'] == ['objdump', '-d', str(recorded_directory / 'driver-layout')],
            'layout disassembly subject differs')
    expected_sums = v7_reader.independent_checksums(protocol)
    samples_checked = 0
    for index, (case, row) in enumerate(zip(controlled, result['rows'][763:])):
        require(all(row[name] == value for name, value in case.items()) and row['phase'] == 'controlled-layout',
                'controlled case identity, order or layout differs')
        library, symbol = v6_reader.expected_binding((case['mode'], case['arm'], case['length']))
        require((row['library'], row['symbol']) == (library, symbol), 'same-build case/library/symbol binding differs')
        require(library in legacy['binaries'], 'controlled case has no original same-build library')
        calls = protocol['span_iterations'][str(case['length'])]
        label = f"layout-case-{index:04d}-{case['mode']}-{case['arm']}-{case['length']}-{case['layout']}"
        require(by_label[label]['argv'] == [str(recorded_directory / 'driver-layout'), case['mode'],
                    str(recorded_directory / 'original-v6' / library), symbol, '21', str(calls),
                    str(case['length']), str(case['gap']), case['address_order']], 'actual controlled driver invocation differs')
        actual = [json.loads(line) for line in (evidence / (label + '.stdout')).read_text().splitlines()]
        require(actual == [row['layout_observation'], *row['samples']], 'retained layout stdout differs from result rows')
        source, destination = v7_reader.validate_observation(row['layout_observation'], case, affinity)
        samples = row['samples']
        require(len(samples) == 21 and [s['batch'] for s in samples] == list(range(21)), 'incomplete controlled batches')
        for sample in samples:
            require(type(sample['calls']) is int and sample['calls'] == calls and
                    type(sample['elapsed_ns']) is int and sample['elapsed_ns'] > 0 and
                    type(sample['checksum']) is int and sample['checksum'] == expected_sums[case['mode'], case['length']] and
                    sample['source_base'] == source and sample['destination_base'] == destination and
                    type(sample['ns_per_call']) in (int, float) and math.isfinite(sample['ns_per_call']) and
                    sample['ns_per_call'] > 0 and abs(sample['ns_per_call'] - sample['elapsed_ns'] / calls) <= 5.1e-10,
                    'controlled checksum, timing division or pointer stability differs')
            samples_checked += 1
        require(row['median_ns_per_call'] == statistics.median(s['ns_per_call'] for s in samples) and
                row['max_ns_per_call'] == max(s['ns_per_call'] for s in samples), 'controlled timing summary differs')
    require(samples_checked == 31878, 'controlled sample inventory incomplete')
    for stage in ('before', 'after'):
        require(by_label['layout-source-commit-' + stage]['argv'] == ['git', 'rev-parse', 'HEAD'] and
                by_label['layout-source-status-' + stage]['argv'] == ['git', 'status', '--porcelain=v1', '--untracked-files=no'],
                'source-state command differs')
        require((evidence / ('layout-source-commit-' + stage + '.stdout')).read_text().strip() == result['source_commit'] and
                not (evidence / ('layout-source-status-' + stage + '.stdout')).read_text().strip(),
                'tracked source changed during layout phase')
        require(by_label['layout-runtime-identity-' + stage]['argv'] ==
                    [str(recorded_directory / 'original-v6/runtime-identity')] and
                (evidence / ('layout-runtime-identity-' + stage + '.stdout')).read_bytes() ==
                    (original / 'runtime-identity-after.stdout').read_bytes(), 'runtime IFUNC differs between phases')
    return {'ok': True, 'scope': 'current-host original files and complete two-phase record readback; no new execution',
            'historical_ai395_identity_qualified': False,
            'source_commit': result['source_commit'], 'result_sha256': digest(path), 'cases': 2281, 'samples': 47901,
            'original_v6_readback': checked_v6, 'controlled_cases': 1518, 'controlled_samples': samples_checked,
            'controlled_commands': 1526, 'same_build_libraries_reused': True, 'complete_original_763_rows_preserved': True,
            'total_commands': 2333, 'total_binaries': 34,
            'phase_coverage': 'lower base 0 mod 4096, gaps 131072 and 131136, both copy address orders',
            'all_alignments_or_physical_placements_covered': False,
            'native_components_or_installation_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--result', type=Path, required=True)
    parser.add_argument('--expected-commit', required=True)
    args = parser.parse_args()
    try:
        value = readback(args.root.resolve(), args.result.resolve(), args.expected_commit)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({'status': 'FAIL_CURRENT_HOST_READBACK', 'error': str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(value, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
