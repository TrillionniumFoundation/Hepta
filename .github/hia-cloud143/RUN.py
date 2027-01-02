import time
STARTED = time.monotonic()
DEADLINE = STARTED + 2040

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import traceback

OWNER_PINS = {
    'ORIGINAL_OWNER.py': '415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea',
    'MAINTENANCE_OWNER.py': '45d8226e159a328eeba8daa541b1e1135f282a27cdb9dca395fd9290dd7b256c',
}
BRANCH = 'codex/hia-native-tail-migration-cloud143-generation-a79e-r2'


def require(value, message):
    if not value:
        raise ValueError(message)


def write_original(path, value):
    raw = (json.dumps(value, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, indent=2) + '\n').encode()
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(Path(path).read_bytes() == raw, 'complete write/readback differs')
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def load_owner(path):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == OWNER_PINS[path.name],
            'original process owner bytes differ')
    specification = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def tick():
    require(time.monotonic() < DEADLINE, 'original whole 2040 second deadline')


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--ready', choices=('false', 'true'), default='false')
    parser.add_argument('--evidence', required=True)
    arguments = parser.parse_args(argv)
    if arguments.ready != 'true':
        print(json.dumps({'status': 'INACTIVE', 'ready': False,
                          'product_launched': False}), flush=True)
        return 2
    output = None
    owned_output = False
    report = {'schema': 'hepta.audit.cloud143-original-source-generation.v1',
              'status': 'FAIL', 'ready': True, 'whole_budget_seconds': 2040,
              'prepare_seconds': 180, 'maintenance_seconds': 1800,
              'cleanup_seconds': 3, 'historical_h4021_status': 'UNKNOWN',
              'historical_job_replayed': False, 'new_environment': 'GitHub Actions Ubuntu 24.04',
              'native_execution_qualified': False, 'formal_qualified': False,
              'release_qualified': False, 'source_ref_moved': False, 'owners': {},
              'closure_failures': []}
    try:
        tick()
        require(os.environ.get('GITHUB_ACTIONS') == 'true'
                and os.environ.get('RUNNER_OS') == 'Linux'
                and os.environ.get('RUNNER_ARCH') == 'X64', 'actual GitHub Linux x64 runner required')
        source = Path(os.environ['GITHUB_WORKSPACE']).resolve(strict=True)
        automation = Path(__file__).resolve().parent
        require(automation == source / '.github/hia-cloud143', 'normal checkout caller path differs')
        github = {name: os.environ[key] for name, key in (
            ('repository', 'GITHUB_REPOSITORY'), ('sha', 'GITHUB_SHA'), ('ref', 'GITHUB_REF'),
            ('event_name', 'GITHUB_EVENT_NAME'), ('run_id', 'GITHUB_RUN_ID'),
            ('run_attempt', 'GITHUB_RUN_ATTEMPT'), ('job', 'GITHUB_JOB'))}
        require(github['repository'] == 'TrillionniumFoundation/Hepta'
                and github['event_name'] == 'push'
                and github['ref'] == 'refs/heads/' + BRANCH
                and re.fullmatch('[0-9a-f]{40}', github['sha']), 'dedicated actual source event differs')
        runner_temp = Path(os.environ['RUNNER_TEMP']).resolve(strict=True)
        output = Path(arguments.evidence).absolute()
        require(output.parent.resolve(strict=True) == runner_temp
                and not output.is_relative_to(source), 'independent create-only evidence root required')
        output.mkdir(mode=0o700)
        owned_output = True
        for phase in ('prepare', 'maintenance'):
            (output / phase).mkdir(mode=0o700)
            (output / phase / 'tmp').mkdir(mode=0o700)
        python = Path(sys.executable).absolute()
        config = {'schema': 'hepta.audit.cloud143-environment.v1', 'github': github,
                  'source': str(source), 'evidence_root': str(output), 'python': str(python),
                  'python_prefix': str(Path(sys.prefix).resolve(strict=True)),
                  'python_base': str(Path(sys.base_prefix).resolve(strict=True)),
                  'git': '/usr/bin/git', 'whole_started_monotonic': STARTED,
                  'whole_deadline_monotonic': DEADLINE}
        config_path = output / 'CONFIG.json'
        write_original(config_path, config)
        os.environ['HIA_CLOUD143_CONFIG'] = str(config_path)
        sys.path.insert(0, str(automation))
        import COMMON
        require(COMMON.INPUT['branch'] == BRANCH
                and COMMON.INPUT['whole_seconds'] == 2040, 'frozen cloud input differs')
        write_original(output / 'CALLER_SOURCE_PINS.json', {
            name: COMMON.pin(source / name) for name in COMMON.INPUT['automation_paths']})
        for phase, owner_name, child_name, seconds in (
                ('prepare', 'ORIGINAL_OWNER.py', 'PREPARE_CHILD.py', 180),
                ('maintenance', 'MAINTENANCE_OWNER.py', 'MAINTENANCE_CHILD.py', 1800)):
            tick()
            owner = load_owner(automation / owner_name)
            env = COMMON.environment(output / phase)
            env['HIA_CLOUD143_CONFIG'] = str(config_path)
            returned = owner.run_owned(
                [str(python), '-B', str(automation / child_name)], cwd=source, env=env,
                stdout_path=output / phase / 'outer.stdout',
                stderr_path=output / phase / 'outer.stderr',
                receipt_path=output / phase / 'owner.json',
                qualification_seconds=seconds, cleanup_seconds=3)
            write_original(output / phase / 'RETURNED.json', returned)
            report['owners'][phase] = {'returned': COMMON.pin(output / phase / 'RETURNED.json'),
                                       'receipt': COMMON.pin(output / phase / 'owner.json'),
                                       'stdout': COMMON.pin(output / phase / 'outer.stdout'),
                                       'stderr': COMMON.pin(output / phase / 'outer.stderr')}
            require(returned['status'] == 'OWNED_PROCESS_COMPLETED'
                    and returned['returncode'] == 0 and returned['supervisor_returncode'] == 0
                    and returned['exit_observed_before_deadline'] is True
                    and returned['timed_out'] is False
                    and returned['cleanup']['complete'] is True
                    and returned['cleanup']['observed_echild'] is True
                    and returned['cleanup']['remaining_direct_children'] == [],
                    'original ' + phase + ' process owner did not fully complete')
            phase_report = json.loads((output / phase / 'REPORT.json').read_bytes())
            require(phase_report['status'] == 'PASS' and phase_report['closure_failures'] == [],
                    phase + ' report did not pass complete bookends')
            report[phase] = COMMON.pin(output / phase / 'REPORT.json')
            tick()
        completed = json.loads((output / 'maintenance/REPORT.json').read_bytes())
        require(completed['full_refresh_passed'] is True and completed['related_controls_passed'] is True
                and completed['completed_stages'] == 143
                and completed['cli_source_controls_passed'] is True
                and completed['cli_module_discovery_complete'] is True
                and completed['cli_native_execution_qualified'] is False
                and completed['proof_source_controls_passed'] is True
                and completed['source_map_source_controls_passed'] is True
                and completed['source_map_module_discovery_complete'] is True
                and completed['source_map_native_execution_qualified'] is False
                and completed['json_spans_source_controls_passed'] is True
                and completed['json_spans_module_discovery_complete'] is True
                and completed['json_spans_native_execution_qualified'] is False
                and completed['optimized_direct_module_discovery_complete'] is True
                and completed['optimized_direct_module_tests_executed'] is False
                and completed['optimized_direct_native_execution_qualified'] is False
                and completed['migration_source_controls_passed'] is True
                and completed['migration_native_execution_qualified'] is False
                and completed['program_native_module_discovery_complete'] is True
                and completed['program_native_module_tests_executed'] is False
                and completed['program_native_execution_qualified'] is False
                and completed['capacity_dag_source_controls_passed'] is True
                and completed['capacity_dag_native_execution_qualified'] is False,
                'incomplete original source maintenance or explicit CLI/proof/source-map/JSON spans/migration controls')
        report.update(status='PASS', github=github, candidate_tree=completed['candidate_tree'],
                      source_files=completed['source_files'], source_bytes=completed['source_bytes'],
                      related_natural_count=completed['related_natural_count'],
                      cli_source_natural_count=completed['cli_source_natural_count'],
                      cli_module_natural_count=completed['cli_module_natural_count'],
                      cli_native_discovered_count=completed['cli_native_discovered_count'],
                      cli_native_execution_qualified=False,
                      proof_source_natural_count=completed['proof_source_natural_count'],
                      proof_source_natural_ids=completed['proof_source_natural_ids'],
                      source_map_source_natural_count=completed['source_map_source_natural_count'],
                      source_map_module_natural_count=completed['source_map_module_natural_count'],
                      source_map_native_discovered_count=completed['source_map_native_discovered_count'],
                      source_map_source_natural_ids=completed['source_map_source_natural_ids'],
                      source_map_module_natural_ids=completed['source_map_module_natural_ids'],
                      source_map_native_execution_qualified=False,
                      json_spans_source_natural_count=completed['json_spans_source_natural_count'],
                      json_spans_module_natural_count=completed['json_spans_module_natural_count'],
                      json_spans_native_discovered_count=completed['json_spans_native_discovered_count'],
                      json_spans_source_natural_ids=completed['json_spans_source_natural_ids'],
                      json_spans_module_natural_ids=completed['json_spans_module_natural_ids'],
                      json_spans_native_execution_qualified=False,
                      optimized_direct_module_discovery_complete=True,
                      optimized_direct_module_natural_count=completed['optimized_direct_module_natural_count'],
                      optimized_direct_source_discovered_count=completed['optimized_direct_source_discovered_count'],
                      optimized_direct_native_discovered_count=completed['optimized_direct_native_discovered_count'],
                      optimized_direct_module_natural_ids=completed['optimized_direct_module_natural_ids'],
                      optimized_direct_module_tests_executed=False,
                      optimized_direct_native_execution_qualified=False,
                      migration_source_controls_passed=True,
                      migration_source_natural_count=completed['migration_source_natural_count'],
                      migration_source_natural_ids=completed['migration_source_natural_ids'],
                      migration_native_execution_qualified=False,
                      program_native_module_discovery_complete=True,
                      program_native_module_natural_count=completed['program_native_module_natural_count'],
                      program_native_module_natural_ids=completed['program_native_module_natural_ids'],
                      program_native_module_tests_executed=False,
                      program_native_execution_qualified=False,
                      capacity_dag_source_controls_passed=True,
                      capacity_dag_native_execution_qualified=False,
                      capacity_dag_source_natural_count=completed['capacity_dag_source_natural_count'],
                      capacity_dag_source_group_counts=completed['capacity_dag_source_group_counts'],
                      capacity_dag_source_selectors=completed['capacity_dag_source_selectors'],
                      capacity_dag_source_natural_ids=completed['capacity_dag_source_natural_ids'],
                      changed_outputs=completed['changed_outputs'])
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        traceback.print_exc()
    finally:
        if owned_output and output is not None and output.is_dir():
            try:
                import COMMON
                # Full final source index/tree plus exact generated before/after
                # bytes, reconstructable from the actual normal seed Git objects.
                # The unchanged retirement object is referenced, never copied
                # into a new audit document.
                index = []
                for path in sorted(output.rglob('*')):
                    info = path.lstat()
                    require(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode),
                            'unexpected evidence special file')
                    if stat.S_ISREG(info.st_mode):
                        index.append({'path': path.relative_to(output).as_posix(), **COMMON.pin(path)})
                write_original(output / 'ARTIFACT_INDEX.json', {
                    'files': index,
                    'excluded_self_and_final': ['ARTIFACT_INDEX.json', 'FINAL.json', 'LATE_DELIVERY.json']})
                report['artifact_index'] = COMMON.pin(output / 'ARTIFACT_INDEX.json')
            except BaseException as error:
                report['closure_failures'].append('artifact original index: ' + repr(error))
        report['elapsed_seconds'] = time.monotonic() - STARTED
        if report['closure_failures'] or report['elapsed_seconds'] >= 2040:
            report['status'] = 'FAIL'
        if owned_output and output is not None and output.is_dir():
            write_original(output / 'FINAL.json', report)
        print(json.dumps(report, sort_keys=True), flush=True)
    if time.monotonic() >= DEADLINE:
        if owned_output and output is not None and output.is_dir():
            write_original(output / 'LATE_DELIVERY.json', {
                'status': 'FAIL', 'error': 'whole original deadline after complete FINAL write',
                'elapsed_seconds': time.monotonic() - STARTED, 'budget_seconds': 2040})
        return 1
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
