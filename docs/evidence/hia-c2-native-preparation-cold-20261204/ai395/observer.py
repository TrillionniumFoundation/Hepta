"""Run the original native cold API on a new exact c2 source checkout."""
from pathlib import Path
from hashlib import sha256
import json
import os
import subprocess
import sys
import time
import traceback
import types

TASK = Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-c2-original-cold-20261204-b1359-v1')
SOURCE = TASK / 'source'
HEAD = 'c2af0a759bb90d8158cb8516b4cdb2cc0a0a0d65'
TREE = '78bc0456fc38af4fb3fe94a988a849532a6d79f5'
CACHE = Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-source-prepare-d01-20261204-b1359-v1/source')
UTILITY = Path('/home/qq/HeptaRuntimeTasks/hia-worker-sha-source-prepare-d01-20261204-b1359-v1-driver.py')
UTILITY_SHA = '4c4aa58292a2b74fd6a19b64a6fdb28c0df8960c9ee2331fe28b710d4c0e4947'
ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
       'PYTHONDONTWRITEBYTECODE': '1', 'GIT_OPTIONAL_LOCKS': '0',
       'GIT_TERMINAL_PROMPT': '0', 'TMPDIR': str(TASK / 'tmp')}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def main():
    os.umask(0o022)
    TASK.mkdir(mode=0o700, exist_ok=False)
    (TASK / 'tmp').mkdir(mode=0o700)
    (TASK / 'commands').mkdir(mode=0o700)
    start = time.monotonic_ns()
    deadline = start + 900_000_000_000  # same fifteen-minute aggregate as original formal gate
    # Only file/Git reading functions are reused. Captured source is checked
    # before execution; this module's authoring main is never called.
    helper_raw = UTILITY.read_bytes()
    assert len(helper_raw) == 17144 and sha256(helper_raw).hexdigest() == UTILITY_SHA
    u = types.ModuleType('fixed_d01_observer_file_helpers')
    u.__file__ = str(UTILITY)
    exec(compile(helper_raw, str(UTILITY), 'exec'), u.__dict__)
    u.TASK, u.SOURCE, u.BASE, u.TREE, u.ENV = TASK, SOURCE, HEAD, TREE, ENV
    own_raw, own_identity = u.read(__file__)
    helper_identity = u.read(UTILITY)[1]
    report = {'schema': 'hepta.hia.inline-worker-original-cold-observer.v1',
              'passed': False, 'source_head': HEAD, 'source_tree': TREE,
              'driver': own_identity, 'file_helper': helper_identity,
              'started_ns': start, 'aggregate_deadline_ns': deadline,
              'aggregate_seconds': 900, 'native_qualification_seconds': 180,
              'native_cleanup_seconds': 3, 'commands': [],
              'external_h_cpu_memory_nice': 'unspecified/default; actual cgroup recorded',
              'whole_native_delivery_qualified': False, 'whole_worker_or_mcp_qualified': False}

    def execute(label, argv, *, cwd=TASK, limit):
        remaining = (deadline - time.monotonic_ns()) / 1e9
        assert remaining > 0
        timeout = min(remaining, limit)
        prefix = TASK / 'commands' / label
        command = {'argv': list(map(str, argv)), 'cwd': str(cwd), 'env': ENV,
                   'timeout_seconds': timeout, 'started_ns': time.monotonic_ns()}
        u.write_json(prefix.with_suffix('.command.json'), command)
        process = None
        try:
            with prefix.with_suffix('.stdout').open('xb') as out, prefix.with_suffix('.stderr').open('xb') as err:
                process = subprocess.run(list(map(str, argv)), cwd=cwd, env=ENV,
                                         stdout=out, stderr=err, timeout=timeout, check=False)
        finally:
            row = {**command, 'returncode': None if process is None else process.returncode,
                   'elapsed_ns': time.monotonic_ns() - command['started_ns']}
            for stream in ('stdout', 'stderr'):
                p = prefix.with_suffix('.' + stream)
                if p.exists():
                    row[stream] = u.read(p)[1]
            report['commands'].append(row)
            u.write_json(prefix.with_suffix('.result.json'), row)
            print(json.dumps({'step': label, 'returncode': row['returncode'],
                              'elapsed_ns': row['elapsed_ns']}, sort_keys=True), flush=True)
        assert process.returncode == 0, (label, process.returncode)
        return prefix.with_suffix('.stdout').read_bytes()

    before = None
    try:
        execute('clone-private', ['/usr/bin/git', 'clone', '--no-hardlinks', '--no-checkout', CACHE, SOURCE], limit=240)
        execute('fetch-exact', ['/usr/bin/git', '-C', SOURCE, 'fetch', '--no-tags',
                               'https://github.com/TrillionniumFoundation/Hepta.git', HEAD], limit=240)
        execute('checkout-exact', ['/usr/bin/git', '-C', SOURCE, 'checkout', '--detach', HEAD], limit=120)
        assert u.git('rev-parse', 'HEAD').decode().strip() == HEAD
        assert u.git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
        assert not u.git('status', '--porcelain=v1', '--untracked-files=all')
        before = u.inventory()
        report['source_before'] = u.write_json(TASK / 'SOURCE-BEFORE.json', before)
        assert before['files']['docs/HIA_SELFHOST_CORE_SUPPORT.json']['sha256'] == 'e689bb771b065bae1fe5c1eeeb402b0f515bb2dc1bd3cd73523c485bf523ae9e'
        print(json.dumps({'source_verified': True, 'files': before['tracked_count'],
                          'bytes': before['total_bytes'], 'head': HEAD}), flush=True)
        hardware = {'cpu_count': os.cpu_count(), 'affinity': sorted(os.sched_getaffinity(0)),
                    'load_average': os.getloadavg(), 'cgroup_membership': Path('/proc/self/cgroup').read_text(),
                    'pressure': {n: (Path('/proc/pressure') / n).read_text() for n in ('cpu', 'memory', 'io')},
                    'memory': Path('/proc/meminfo').read_text(), 'cgroup': {}}
        for line in hardware['cgroup_membership'].splitlines():
            if line.startswith('0::'):
                group = Path('/sys/fs/cgroup') / line[3:].lstrip('/')
                hardware['cgroup'] = {n: (group / n).read_text() for n in
                                      ('cpu.max', 'cpu.stat', 'memory.max', 'memory.current') if (group / n).is_file()}
        report['hardware'] = u.write_json(TASK / 'HARDWARE-BEFORE.json', hardware)
        # Original replay adapter owns its 756-second transport bound, while
        # the native bootstrap/cold owners retain their original inner gates.
        execute('original-native-cold', [sys.executable, '-B', SOURCE / 'tools/replay_hia_native_cold.py',
                                        '--output', TASK / 'cold.json'], cwd=SOURCE, limit=756)
        cold_raw, cold_pin = u.read(TASK / 'cold.json', 0o400)
        index_raw, index_pin = u.read(TASK / 'cold.generations.json', 0o400)
        cold, index = json.loads(cold_raw), json.loads(index_raw)
        assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
        assert len(cold['phases']) == 60 and cold['qualification_wall_limit_seconds'] == 180
        assert cold['cleanup_wall_limit_seconds'] == 3
        assert index['source_head'] == HEAD and index['native_report'] == {'path': str(TASK / 'cold.json'), **pin(cold_raw)}
        assert index['location_index_only'] is True and index['hosted_qualification_claimed'] is False
        images = []
        for number, row in enumerate(index['generations'], 1):
            assert row['name'] == 'B' + str(number)
            raw, identity = u.read(row['produced_image'])
            assert pin(raw) == {'bytes': row['produced_bytes'], 'sha256': row['produced_sha256']}
            images.append(raw)
            report.setdefault('generations', []).append({'path': row['produced_image'], **identity})
        assert len(images) == 3 and images[0] == images[1] == images[2]
        admission_code = ('import sys;sys.path.insert(0,' + repr(str(SOURCE)) + ');'
                          'from tools.hia_cold_compiler import compiler_from_cold_report;'
                          'print(compiler_from_cold_report(' + repr(str(TASK / 'cold.json')) + '))')
        execute('original-complete-cold-admission', [sys.executable, '-I', '-B', '-c', admission_code],
                cwd=SOURCE, limit=120)
        assert u.read(TASK / 'cold.json')[1] == cold_pin
        assert u.read(TASK / 'cold.generations.json')[1] == index_pin
        assert u.inventory() == before
        assert not u.git('status', '--porcelain=v1', '--untracked-files=all')
        assert u.git('rev-parse', 'HEAD').decode().strip() == HEAD
        assert u.read(__file__)[0] == own_raw and u.read(UTILITY)[1] == helper_identity
        report.update(passed=True, native_cold_report=cold_pin, generation_index=index_pin,
                      phase_count=len(cold['phases']), native_status=cold['status'],
                      nested_wall_elapsed_ns=cold['nested_wall_elapsed_ns'],
                      source_and_physical_inputs_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        try:
            if before is not None:
                assert u.inventory() == before
                report['source_unchanged_after_failure'] = True
        except BaseException:
            report['source_terminal_error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - start
        u.write_json(TASK / 'REPORT.json', report)
        print(json.dumps({'passed': report['passed'], 'elapsed_ns': report['elapsed_ns'],
                          'report': str(TASK / 'REPORT.json'), 'error': report.get('error')}, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
