"""Complete v7 plus an independently declared same-arena C++ comparison.

There is no resume, row selector, compiler winner selection or sample retry.
The unchanged original v7 runs first and its original files remain separate.
Each added scenario loads every arm into one process and owns one arena.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import shlex
import shutil
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import benchmark_hia_verified_kernels_layout as v7
from tools.hia_kernel_compare_loaded import Image, isa_closure, recheck_slots, canonical, pin, require

PROTOCOL_PATH = 'benchmarks/hia_verified_kernels/PROTOCOL_COMPARE_V8.json'
CPP_ARMS = ('cpp-gcc-unseq', 'cpp-clang-unseq')
MODES = {'scalar': 0, 'sum': 1, 'zero': 2, 'copy': 3}
PRIMARY_HIA = {'scalar': 'scalar-verified', 'sum': 'verified-avx512-bounded-one',
               'zero': 'verified-avx512-bounded-one', 'copy': 'verified-avx512-copy-endpoints-fast'}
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


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def read_protocol():
    protocol = json.loads((ROOT / PROTOCOL_PATH).read_text())
    v7.read_protocol(ROOT)
    require(protocol['schema'] == 'hepta.hia.verified-kernel-microbench.v8.same-arena' and
            protocol['original_cases'] == 2281 and protocol['original_samples'] == 47901 and
            protocol['added_scenarios'] == 139 and protocol['added_cases'] == 1800 and
            protocol['added_samples'] == 37800 and protocol['total_cases'] == 4081 and
            protocol['total_samples'] == 85701, 'fixed complete v8 denominator differs')
    require(protocol['samples_per_case'] == 21 and protocol['warmup_batches'] == 3 and
            protocol['scenario_seed'] == 20261206 and protocol['batch_seed'] == 202612060000 and
            protocol['command_timeout_seconds'] == 120 and protocol['proof_timeout_ms'] == 60000,
            'original samples, counts, shuffle or command budgets changed')
    require(protocol['cpp_arms'] == list(CPP_ARMS) and protocol['primary_hia'] == PRIMARY_HIA and
            protocol['isa_ceiling'] == 'x86-64-v4' and protocol['decoder'] == 'iced-x86==1.21.0',
            'primary competitors or independent ISA decoder changed')
    require(protocol['cpp_flags'] == ['-O3', '-march=native', '-std=c++20', '-fopenmp-simd',
                                     '-fPIC', '-shared', '-fno-exceptions', '-fno-rtti'],
            'strong C++ release flags changed')
    require(protocol['driver_flags'] == ['-O3', '-std=c11', '-fPIC', '-shared'], 'common C timing driver changed')
    require(set(protocol['source_sha256']) == SOURCE_PATHS, 'complete closed comparison source inventory required')
    for name, expected in protocol['source_sha256'].items():
        require(digest(ROOT / name) == expected, 'frozen protocol input bytes differ: ' + name)
    return protocol


def scenarios():
    result = [{'mode': 'scalar', 'length': 0, 'gap': 131072, 'address_order': 'src-low'}]
    for mode in ('sum', 'zero', 'copy'):
        for length in v7.LENGTHS:
            layouts = [(gap, order) for gap in (131072, 131136) for order in ('src-low', 'src-high')]
            if mode != 'copy':
                layouts = [(131072, 'src-low')]
            result += [dict(mode=mode, length=length, gap=gap, address_order=order) for gap, order in layouts]
    require(len(result) == 139, 'scenario inventory differs')
    random.Random(20261206).shuffle(result)
    return result


def arms_for(mode):
    arms = [arm for m, arm, length in v7.original_inventory() if m == mode and length == 0]
    arms += list(CPP_ARMS)
    require(len(arms) == (6 if mode == 'scalar' else 13) and len(arms) == len(set(arms)), 'arm inventory differs')
    return arms


def batch_orders(index, mode):
    result = []
    for ordinal in range(24):
        order = arms_for(mode)
        random.Random(202612060000 + index * 64 + ordinal).shuffle(order)
        result.append(order)
    return result


def expected_calls(mode, length):
    old = json.loads((ROOT / 'benchmarks/hia_verified_kernels/PROTOCOL.json').read_text())
    return old['scalar_iterations'] if mode == 'scalar' else old['span_iterations'][str(length)]


def scalar_checksum(calls):
    value = 0x123456789abcdef
    for i in range(calls):
        value = (value * 0x9e3779b97f4a7c15 + i) & ((1 << 64) - 1)
    return value


def validate_layout(layout, scenario, cpu):
    require(set(layout) == {'arena_base', 'source_base', 'destination_base', 'gap', 'length', 'cpu',
                           'arena_bytes', 'page_bytes', 'arena_before_business_dlopen'}, 'layout fields differ')
    require(all(type(layout[k]) is int for k in ('arena_base', 'source_base', 'destination_base', 'gap', 'length', 'cpu')),
            'layout numbers must be exact integers')
    arena, src, dst = (layout[k] for k in ('arena_base', 'source_base', 'destination_base'))
    lower, upper = arena + 4096, arena + 4096 + scenario['gap']
    wanted = (upper, lower) if scenario['address_order'] == 'src-high' else (lower, upper)
    require(0 < arena and arena + 262144 < 1 << 64 and arena % 4096 == 0 and (src, dst) == wanted and
            upper + 65536 + 32 <= arena + 262144 and layout['gap'] == scenario['gap'] and
            layout['length'] == scenario['length'] and layout['cpu'] == cpu and
            layout['arena_bytes'] == 262144 and layout['page_bytes'] == 4096 and
            layout['arena_before_business_dlopen'] is True, 'actual shared arena differs')


def validate_samples(result, index, scenario, cpu):
    validate_layout(result['layout'], scenario, cpu)
    mode, length = scenario['mode'], scenario['length']
    calls = expected_calls(mode, length)
    orders = batch_orders(index, mode)
    expected = scalar_checksum(calls) if mode == 'scalar' else v7.checksum(mode, length, calls)
    records = result['samples']
    require(len(records) == len(arms_for(mode)) * 24, 'missing measured or warmup samples')
    require([(r['batch'], r['arm']) for r in records] ==
            [(ordinal - 3, arm) for ordinal, order in enumerate(orders) for arm in order],
            'original complete shuffled batch order differs')
    for row in records:
        require(type(row['elapsed_ns']) is int and row['elapsed_ns'] > 0 and type(row['calls']) is int and
                row['calls'] == calls and type(row['checksum']) is int and row['checksum'] == expected and
                type(row['ns_per_call']) in (int, float) and math.isfinite(row['ns_per_call']) and
                abs(row['ns_per_call'] - row['elapsed_ns'] / calls) <= 5.1e-10 and
                row['source_base'] == result['layout']['source_base'] and
                row['destination_base'] == result['layout']['destination_base'], 'invalid timing/checksum or changed input pointer')
    return records


class Sample(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in ('elapsed_ns', 'calls', 'checksum', 'source_base', 'destination_base')]


def worker(config_path, output):
    protocol = read_protocol()
    raw = Path(config_path).read_bytes()
    require(len(raw) <= 1024 * 1024, 'bounded worker configuration required')
    config = json.loads(raw)
    index, cpu = config['index'], config['cpu']
    require(type(index) is int and 0 <= index < 139 and type(cpu) is int and os.sched_getaffinity(0) == {cpu},
            'fixed worker scenario and singleton affinity required')
    scenario = scenarios()[index]
    require(config['scenario'] == scenario and [row['arm'] for row in config['arms']] == arms_for(scenario['mode']) and
            config['protocol_sha256'] == digest(ROOT / PROTOCOL_PATH), 'worker identity differs from fixed protocol')
    destination = Path(output)
    destination.mkdir(exist_ok=False)
    started = time.monotonic_ns()
    result = {'schema': protocol['schema'], 'status': 'running', 'index': index, 'scenario': scenario,
              'config': pin(raw), 'pid': os.getpid(), 'cpu': cpu, 'started_ns': started, 'samples': [], 'images': [],
              'isa': {}, 'cost_ns': {}, 'automatic_retry': False}
    images, dependencies, slots, opaque, driver = [], [], [], None, None
    def save():
        (destination / 'RESULT.json').write_bytes(canonical(result))
    save()
    try:
        tick = time.monotonic_ns()
        driver = Image(Path(config['driver']['path']), ['hia_compare_create', 'hia_compare_layout',
                       'hia_compare_batch', 'hia_compare_destroy'], config['driver']['identity'])
        create, layout_fn, batch, destroy = (driver.functions[k] for k in
            ('hia_compare_create', 'hia_compare_layout', 'hia_compare_batch', 'hia_compare_destroy'))
        create.argtypes = [ctypes.c_uint, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint]
        create.restype = ctypes.c_void_p
        layout_fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64), ctypes.c_uint64]
        layout_fn.restype = ctypes.c_int
        batch.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(Sample)]
        batch.restype = ctypes.c_int
        destroy.argtypes, destroy.restype = [ctypes.c_void_p], None
        opaque = create(MODES[scenario['mode']], scenario['length'], scenario['gap'], scenario['address_order'] == 'src-high')
        require(opaque, 'actual fixed arena allocation failed')
        numbers = (ctypes.c_uint64 * 5)()
        require(layout_fn(opaque, numbers, 5) == 0, 'actual fixed arena readback failed')
        layout = dict(zip(('arena_base', 'source_base', 'destination_base', 'gap', 'length'), map(int, numbers)))
        layout.update(cpu=cpu, arena_bytes=262144, page_bytes=4096, arena_before_business_dlopen=True)
        validate_layout(layout, scenario, cpu)
        result['layout'] = layout
        result['cost_ns']['driver_load_and_arena_setup'] = time.monotonic_ns() - tick
        by_arm = {}
        for row in config['arms']:
            tick = time.monotonic_ns()
            image = Image(Path(row['path']), [row['symbol']], row['identity'])
            images.append(image)
            by_arm[row['arm']] = (image, row['symbol'])
            result['images'].append({'arm': row['arm'], 'symbol': row['symbol'], 'before': image.before,
                                     'load_and_verify_ns': time.monotonic_ns() - tick})
        tick = time.monotonic_ns()
        for arm in arms_for(scenario['mode']):
            image, symbol = by_arm[arm]
            closure, observed_slots = isa_closure(image, symbol, dependencies)
            slots += observed_slots
            (destination / (arm + '.isa.json')).write_bytes(canonical(closure))
            result['isa'][arm] = {k: v for k, v in closure.items() if k != 'instructions'}
            result['isa'][arm]['full_closure'] = pin(canonical(closure))
        result['cost_ns']['reachable_isa_and_dependency_observation'] = time.monotonic_ns() - tick
        save()
        calls = expected_calls(scenario['mode'], scenario['length'])
        for ordinal, order in enumerate(batch_orders(index, scenario['mode'])):
            for arm in order:
                image, symbol = by_arm[arm]
                sample = Sample()
                error = batch(opaque, ctypes.cast(image.functions[symbol], ctypes.c_void_p), calls, ctypes.byref(sample))
                require(error == 0, 'real native input/checksum/canary/affinity control failed: ' + arm + ':' + str(error))
                row = dict(batch=ordinal - 3, arm=arm, **{k: int(getattr(sample, k)) for k, _ in Sample._fields_})
                row['ns_per_call'] = row['elapsed_ns'] / row['calls']
                result['samples'].append(row)
            save()
        validate_samples(result, index, scenario, cpu)
        tick = time.monotonic_ns()
        for image, row in zip(images, result['images']):
            after = image.observe()
            require(after == image.before, 'actual loaded image changed during full scenario')
            row['after'] = after
        for dependency in dependencies:
            after = dependency.observe()
            require(after == dependency.before, 'actual imported implementation image changed')
        recheck_slots(slots)
        require(driver.observe() == driver.before, 'actual timing driver changed')
        result['driver'] = driver.before
        result['dependencies'] = [dict(path=x.path, observation=x.before) for x in dependencies]
        result['cost_ns']['terminal_loaded_byte_and_ifunc_recheck'] = time.monotonic_ns() - tick
        require(os.sched_getaffinity(0) == {cpu}, 'worker affinity changed')
        result['primary_pairs'] = []
        primary = PRIMARY_HIA[scenario['mode']]
        for arm in ('c', 'rust', *CPP_ARMS):
            result['primary_pairs'].append({'hia': primary, 'reference': arm, 'ceiling': 'x86-64-v4',
                'qualified': result['isa'][primary]['same_ceiling_qualified'] and result['isa'][arm]['same_ceiling_qualified']})
        result.update(status='completed', ok=True, same_isa_primary_complete=all(p['qualified'] for p in result['primary_pairs']))
    except BaseException as exc:
        result.update(status='failed', ok=False, error={'type': type(exc).__name__, 'message': str(exc)})
        raise
    finally:
        if opaque and driver:
            driver.functions['hia_compare_destroy'](opaque)
        for image in [*images, *dependencies, *([driver] if driver else [])]:
            image.close()
        result['cost_ns']['timed_kernel_samples'] = sum(s['elapsed_ns'] for s in result['samples'] if s['batch'] >= 0)
        result['cost_ns']['timed_warmup_samples'] = sum(s['elapsed_ns'] for s in result['samples'] if s['batch'] < 0)
        result['cost_ns']['native_image_load_and_verify'] = sum(r['load_and_verify_ns'] for r in result['images'])
        ended = time.monotonic_ns()
        result.update(ended_ns=ended, elapsed_ns=ended - started)
        result['cost_ns']['host_controls_and_record_io'] = result['elapsed_ns'] - sum(result['cost_ns'].values())
        require(result['cost_ns']['host_controls_and_record_io'] >= 0, 'nonoverlapping cost partition differs')
        save()
    return result


def load_module(name):
    spec = importlib.util.spec_from_file_location('hia_compare_' + name, ROOT / 'tools' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def benchmark(output, *, cpu, cc, rustc, gxx, clangxx):
    protocol = read_protocol()
    destination = Path(output).absolute()
    destination.mkdir(exist_ok=False)
    started = time.monotonic_ns()
    record = {'schema': protocol['schema'], 'status': 'running', 'ok': False,
              'protocol': protocol, 'protocol_sha256': digest(ROOT / PROTOCOL_PATH),
              'commands': [], 'added_rows': [], 'scenarios': [], 'cost_ns': {}, 'started_ns': started,
              'automatic_retry': False, 'scope': 'ordinary trusted-host kernel comparison; not a common installation or Agent/NDU evaluation'}
    def save():
        (destination / 'RESULT.json').write_bytes(canonical(record))
    def run(argv, label, timeout=120):
        from hepta.clang_capture import run_bounded, CaptureRejected
        tick = time.monotonic_ns()
        try:
            result = run_bounded([str(x) for x in argv], cwd=ROOT, timeout=timeout,
                                 stdout_limit=32000000, stderr_limit=1000000)
            stdout, stderr = result.raw_stdout, result.raw_stderr
            code, failure = result.returncode, None
        except CaptureRejected as exc:
            capture = exc.capture
            stdout, stderr = (capture.stdout, capture.stderr) if capture else (b'', b'')
            code, failure = (capture.returncode if capture else None), {'code': exc.code, 'message': str(exc), 'cleanup_error': exc.capture_error}
        stdout = b'' if stdout is None else stdout
        stderr = b'' if stderr is None else stderr
        (destination / (label + '.stdout')).write_bytes(stdout)
        (destination / (label + '.stderr')).write_bytes(stderr)
        record['commands'].append({'argv': [str(x) for x in argv], 'label': label, 'returncode': code,
            'elapsed_ns': time.monotonic_ns() - tick, 'timeout_seconds': timeout, 'stdout': pin(stdout), 'stderr': pin(stderr),
            'failure': failure, 'bounded_original_owner_returned': failure is None, 'automatic_retry': False})
        save()
        require(failure is None and code == 0, 'actual command failed: ' + label)
        return stdout
    save()
    try:
        require(type(cpu) is int and cpu in os.sched_getaffinity(0), 'allowed CPU required')
        os.sched_setaffinity(0, {cpu})
        record['source_commit'] = run(['git', 'rev-parse', 'HEAD'], 'source-before', 10).decode().strip()
        require(not run(['git', 'status', '--porcelain=v1', '--untracked-files=no'], 'status-before', 10).strip(),
                'clean committed source required')
        (destination / 'protocol.json').write_bytes((ROOT / PROTOCOL_PATH).read_bytes())
        from hepta.hia_verified_cpu import require_host_isa
        record['host_cpu'] = require_host_isa(['sse2', 'avx', 'avx2', 'avx512f', 'avx512bw', 'avx512dq', 'avx512vl'], 0xe6)
        record['host_cpuinfo'] = Path('/proc/cpuinfo').read_text()
        record['python_interpreter'] = {'path': sys.executable, 'realpath': str(Path(sys.executable).resolve()),
                                        **pin(Path(sys.executable).read_bytes()), 'version': sys.version}
        record['dependencies'] = {}
        for name in ('iced-x86', 'z3-solver'):
            distribution = importlib.metadata.distribution(name)
            record['dependencies'][name] = {'version': distribution.version,
                'files': {str(p): pin(Path(distribution.locate_file(p)).read_bytes()) for p in distribution.files
                          if not str(p).endswith('.pyc') and Path(distribution.locate_file(p)).is_file()}}
        require(record['dependencies']['iced-x86']['version'] == '1.21.0' and
                record['dependencies']['z3-solver']['version'] == '4.15.4.0', 'frozen decoder/solver versions differ')
        tick = time.monotonic_ns()
        old = v7.benchmark(destination / 'original-v7', cpu=cpu, cc=cc, rustc=rustc)
        record['cost_ns']['complete_original_v7'] = time.monotonic_ns() - tick
        record['original_v7'] = {'path': 'original-v7/RESULT.json', **pin((destination / 'original-v7/RESULT.json').read_bytes()),
                                 'ok': old['ok'], 'cases': len(old['rows'])}
        require(old['ok'] is True and old['status'] == 'completed' and len(old['rows']) == 2281 and
                sum(len(r['samples']) for r in old['rows']) == 47901 and old['source_commit'] == record['source_commit'],
                'complete unchanged original v7 failed')
        legacy_root = destination / 'original-v7/original-v6'
        legacy = json.loads((legacy_root / 'RESULT.json').read_text())
        tick = time.monotonic_ns()
        # The original independent reader checks every original output, binary,
        # SMT query and solver library. No synthetic fixture is used here.
        reader = load_module('read_hia_kernel_compare')
        v6_reader = load_module('read_hia_verified_kernel_campaign_v6')
        previous, previous_raw = v6_reader.read_json(ROOT / v6_reader.PREVIOUS_RELATIVE)
        require(sha256(previous_raw).hexdigest() == v6_reader.PREVIOUS_JSON_SHA256, 'original historical control changed')
        original_protocol, profiles, _ = v6_reader.audit_protocol(ROOT, previous)
        record['original_readback'] = reader.read_original_v7_current_host(ROOT, destination / 'original-v7/RESULT.json', v6_reader,
            previous, original_protocol, profiles, expected_commit=record['source_commit'])
        record['cost_ns']['complete_original_readback'] = time.monotonic_ns() - tick
        compilers = {}
        for arm, supplied in zip(CPP_ARMS, (gxx, clangxx)):
            path = shutil.which(supplied)
            require(path is not None, 'actual C++ compiler is required: ' + arm)
            path = Path(path).absolute()
            compilers[arm] = {'path': str(path), **pin(path.read_bytes()),
                              'version': run([path, '--version'], arm + '-version', 10).decode()}
            version = compilers[arm]['version'].splitlines()[0]
            require(('g++ (' in version) if arm == 'cpp-gcc-unseq' else ('clang version ' in version),
                    'supplied compiler does not identify the declared C++ family')
        require(compilers[CPP_ARMS[0]]['sha256'] != compilers[CPP_ARMS[1]]['sha256'], 'distinct actual C++ toolchains required')
        record['cpp_compilers'] = compilers
        binaries = {}
        for arm in CPP_ARMS:
            binary = destination / (arm + '.so')
            command = [compilers[arm]['path'], *protocol['cpp_flags'],
                       ROOT / 'benchmarks/hia_verified_kernels/reference_cpp.cpp', '-o', binary]
            run([command[0], '-###', *command[1:]], 'plan-' + arm, 10)
            plan = (destination / ('plan-' + arm + '.stderr')).read_text()
            planned_tools = {}
            for line in plan.splitlines():
                try:
                    words = shlex.split(line)
                except ValueError:
                    continue
                if words and Path(words[0]).is_absolute() and Path(words[0]).is_file() and os.access(words[0], os.X_OK):
                    planned_tools[words[0]] = pin(Path(words[0]).read_bytes())
            require(planned_tools, 'actual C++ frontend/assembler/linker plan absent')
            compilers[arm]['planned_executable_tools'] = planned_tools
            run(command, 'build-' + arm)
            binaries[arm] = {'path': str(binary), 'identity': pin(binary.read_bytes())}
            run(['objdump', '-d', binary], 'disassemble-' + arm)
        driver = destination / 'driver-compare.so'
        run([old['toolchain']['cc']['path'], *protocol['driver_flags'],
             ROOT / 'benchmarks/hia_verified_kernels/driver_compare.c', '-o', driver], 'build-driver-compare')
        record['driver'] = {'path': str(driver), 'identity': pin(driver.read_bytes())}
        record['new_binaries'] = binaries
        run(['objdump', '-d', driver], 'disassemble-driver-compare')
        original_rows = {(r['mode'], r['arm'], r['length']): r for r in legacy['rows']}
        for index, scenario in enumerate(scenarios()):
            arms = []
            for arm in arms_for(scenario['mode']):
                if arm in CPP_ARMS:
                    row = dict(arm=arm, **binaries[arm], symbol='reference_madd' if scenario['mode'] == 'scalar' else 'reference_' + scenario['mode'])
                else:
                    original = original_rows[scenario['mode'], arm, scenario['length']]
                    binary = legacy_root / original['library']
                    row = dict(arm=arm, path=str(binary), identity=pin(binary.read_bytes()), symbol=original['symbol'])
                    require(row['identity'] == legacy['binaries'][original['library']], 'same original library changed')
                arms.append(row)
            config = {'index': index, 'cpu': cpu, 'scenario': scenario, 'arms': arms, 'driver': record['driver'],
                      'protocol_sha256': record['protocol_sha256']}
            config_path = destination / ('scenario-%03d.json' % index)
            config_path.write_bytes(canonical(config))
            case_output = destination / ('scenario-%03d' % index)
            run([sys.executable, '-I', '-B', Path(__file__).resolve(), '--worker', config_path, '--output', case_output],
                'scenario-%03d' % index)
            raw = (case_output / 'RESULT.json').read_bytes()
            observed = json.loads(raw)
            require(observed['ok'] is True and observed['status'] == 'completed' and observed['config'] == pin(config_path.read_bytes()),
                    'actual same-arena scenario did not complete')
            samples = validate_samples(observed, index, scenario, cpu)
            record['scenarios'].append({'index': index, 'scenario': scenario, 'report': pin(raw),
                                        'same_isa_primary_complete': observed['same_isa_primary_complete'], 'cost_ns': observed['cost_ns']})
            for arm in arms_for(scenario['mode']):
                kept = [s for s in samples if s['arm'] == arm and s['batch'] >= 0]
                require(len(kept) == 21, 'all original sample counts required')
                record['added_rows'].append(dict(scenario, arm=arm, scenario_index=index, samples=kept,
                    median_ns_per_call=statistics.median(s['ns_per_call'] for s in kept),
                    max_ns_per_call=max(s['ns_per_call'] for s in kept), isa=observed['isa'][arm]))
            save()
        require(len(record['added_rows']) == 1800 and sum(len(r['samples']) for r in record['added_rows']) == 37800,
                'new complete comparison denominator differs')
        require(run(['git', 'rev-parse', 'HEAD'], 'source-after', 10).decode().strip() == record['source_commit'] and
                not run(['git', 'status', '--porcelain=v1', '--untracked-files=no'], 'status-after', 10).strip(),
                'tracked source changed during full campaign')
        require(pin((destination / 'original-v7/RESULT.json').read_bytes()) ==
                {k: record['original_v7'][k] for k in ('bytes', 'sha256')}, 'original result changed')
        for value in compilers.values():
            require(pin(Path(value['path']).read_bytes()) == {k: value[k] for k in ('bytes', 'sha256')}, 'C++ compiler changed')
            for path, identity in value['planned_executable_tools'].items():
                require(pin(Path(path).read_bytes()) == identity, 'actual C++ planned frontend/link tool changed')
        read_protocol()
        record.update(status='completed', ok=True, same_isa_primary_complete=all(r['same_isa_primary_complete'] for r in record['scenarios']))
    except BaseException as exc:
        record.update(status='failed', error={'type': type(exc).__name__, 'message': str(exc)})
    finally:
        record['cost_ns']['new_commands'] = sum(c['elapsed_ns'] for c in record['commands'])
        record['model_accounting'] = {'requests_during_campaign': 0, 'inference_ns_during_campaign': 0,
            'authoring_model_cost_measured': False, 'agent_or_ndu_comparison': False}
        record['ended_ns'] = time.monotonic_ns()
        record['cost_ns']['elapsed'] = record['ended_ns'] - started
        save()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output')
    parser.add_argument('--cpu', type=int)
    parser.add_argument('--cc', default='gcc')
    parser.add_argument('--rustc', default='rustc')
    parser.add_argument('--gxx', default='g++')
    parser.add_argument('--clangxx', default='clang++')
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--worker', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.plan_only:
        read_protocol()
        print(json.dumps({'status': 'INVENTORY_ONLY_NOT_A_BENCHMARK', 'original_cases': 2281, 'original_samples': 47901,
                          'new_scenarios': len(scenarios()), 'new_cases': sum(len(arms_for(s['mode'])) for s in scenarios()),
                          'new_samples': 37800, 'total_cases': 4081, 'total_samples': 85701}, sort_keys=True))
        return 0
    require(args.output is not None, '--output is required')
    if args.worker is not None:
        result = worker(args.worker, args.output)
    else:
        require(args.cpu is not None, '--cpu is required')
        result = benchmark(args.output, cpu=args.cpu, cc=args.cc, rustc=args.rustc, gxx=args.gxx, clangxx=args.clangxx)
    print(json.dumps({'ok': result.get('ok', False), 'status': result['status'],
                      'same_isa_primary_complete': result.get('same_isa_primary_complete', False),
                      'output': args.output, 'error': result.get('error')}, sort_keys=True))
    return 0 if result.get('ok') is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
