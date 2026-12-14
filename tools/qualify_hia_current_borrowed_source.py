"""Execute all fourteen explicit current v9 borrowed source controls.

This fresh source observation keeps the complete retained test plan separate
from the pending nine native controls. No historical or source-only result
can supply current native, cold, installed or retirement qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_current_borrowed_source as profile
from tools import qualify_hia_main_source_domains as physical
from tests import test_hia_current_borrowed_source as controls

SELF = 'tools/qualify_hia_current_borrowed_source.py'
TEST = 'tests/test_hia_current_borrowed_source.py'
SCHEMA = 'hepta.hia.current-borrowed-source-domain.v1'
SELECTORS = (
    'tests.test_hia_current_borrowed_source.CurrentMutableBorrowedSourceTests',
    'tests.test_hia_current_borrowed_source.CurrentBorrowedCfgSourceTests',
)
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = physical.require, physical.pin, physical.canonical


def checked_result(record, expected_relation, required_imports, returncode):
    fields = {'schema', 'source_profile', 'planned_ids', 'executed_ids', 'completed_ids',
              'tests_run', 'method_relation', 'project_imports', 'python_version',
              'python_executable', 'errors', 'failures', 'skipped',
              'expected_failures', 'unexpected_successes'}
    expected = expected_relation['planned_ids']
    require(type(record) is dict and set(record) == fields
            and record['schema'] == SCHEMA + '.controls'
            and record['source_profile'] == profile.PROFILE
            and record['planned_ids'] == expected and len(expected) == len(set(expected)) == 14
            and record['method_relation'] == expected_relation,
            'complete current borrowed plan, source domain or method relation differs')
    require(type(record['tests_run']) is int and all(type(record[name]) is list for name in (
        'executed_ids', 'completed_ids', 'errors', 'failures', 'skipped',
        'expected_failures', 'unexpected_successes')),
        'complete current borrowed result fields differ')
    imports = record['project_imports']
    require(type(imports) is dict and all(
        imports.get(name[:-3].replace('/', '.')) == {'path': name, **expected_pin}
        for name, expected_pin in required_imports.items()),
        'current borrowed tests or profile escaped their complete physical source owners')
    passed = record['executed_ids'] == record['completed_ids'] == expected
    passed = passed and record['tests_run'] == 14 and not any(record[name] for name in (
        'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
    require(returncode == (0 if passed else 1), 'current borrowed process and receipt disagree')
    return passed


def capture_sources(held):
    require(held.read(SELF) == EXECUTED_SOURCE and profile.ROOT == controls.ROOT == physical.ROOT == ROOT,
            'executing current source domain or physical root differs')
    physical.custody.code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    # Capture the actual current production/checker sources before execution,
    # not merely post-hoc hashes of the imports that happened to be loaded.
    for directory in ('hepta', 'tools'):
        for path in sorted((ROOT / directory).rglob('*.py')):
            held.read(path.relative_to(ROOT).as_posix())
    for name in (*physical.TEST_FILES, 'tests/__init__.py', TEST, profile.SOURCE):
        held.read(name)
    profile.retained_sources(held)
    profile.checked_spans(held.read(profile.SOURCE))


def run(source_profile, output):
    profile.selection(source_profile, 'write', profile.MEMORY_AUTHORITY)
    output = Path(output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    held = physical.custody.Capture(ROOT)
    report = {
        'schema': SCHEMA, 'source_profile': profile.PROFILE, 'status': 'HOLD',
        'current_compiler_source': {'path': profile.SOURCE, **profile.CURRENT_SOURCE},
        'qualification': {name: False for name in profile.QUALIFICATION},
        'retained_main_source_profile': physical.RETAINED_PROFILE,
        'retained_main_executed_here': False,
        'native_dependencies': [
            'fresh complete-source cold construction for the exact current compiler',
            'explicit current Core v9 borrowed native owners, including buffer.load.u64.le support',
            'all nine native controls with their original two-second target and twenty-second compiler bounds',
        ],
    }
    passed = False
    try:
        capture_sources(held)
        relation = controls.verify_sources()
        source_ids, native_ids = physical.original_plan({name: held.read(name) for name in physical.TEST_FILES})
        report['retained_source_ids'] = source_ids
        report['separate_pending_native_ids'] = native_ids
        report['method_relation'] = relation
        required_imports = {name: pin(held.read(name)) for name in (
            TEST, profile.SELF, 'tests/test_hia_mutable_borrowed_semantics.py',
            'tests/test_hia_borrowed_cfg_semantics.py')}
        request = {
            'schema': SCHEMA, 'source_profile': profile.PROFILE,
            'ids': relation['planned_ids'], 'selectors': list(SELECTORS),
            'test_files': {**profile.RETAINED_FILES, **required_imports},
            'current_module': TEST[:-3].replace('/', '.'),
        }
        raw = canonical(request)
        request_path, receipt = output / 'request.json', output / 'controls.json'
        request_path.write_bytes(raw)
        allowed = ('PATH', 'HOME', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TMPDIR', 'TMP', 'TEMP', 'TZ', 'SYSTEMROOT')
        environment = {name: os.environ[name] for name in allowed if name in os.environ}
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        process = physical.owner.run_owned(
            [sys.executable, '-I', '-B', '-c', physical.CHILD, str(ROOT), str(request_path),
             str(receipt), sha256(raw).hexdigest()], cwd=ROOT, env=environment,
            stdout_path=output / 'tests.stdout', stderr_path=output / 'tests.stderr',
            receipt_path=output / 'process-owner.json')
        report['process'] = process
        require(process.get('status') in ('OWNED_PROCESS_COMPLETED', 'QUALIFICATION_FAILED')
                and process.get('cleanup', {}).get('complete') is True
                and process.get('qualification_seconds') == 180 and process.get('cleanup_seconds') == 3
                and request_path.read_bytes() == raw and receipt.is_file(),
                'current borrowed controls lack original bounds, a terminal receipt or owned cleanup')
        record = json.loads(receipt.read_bytes(), object_pairs_hook=physical.lineage._object)
        report['controls'] = record
        passed = checked_result(record, relation, required_imports, process['returncode'])
        for row in record['project_imports'].values():
            name = row['path']
            require(name in held.files and row == {'path': name, **pin(held.read(name))},
                    'a current imported source was not captured before execution: ' + name)
        require(controls.verify_sources() == relation, 'terminal current method relation differs')
    except (ValueError, OSError, ImportError, subprocess.SubprocessError, physical.owner.OwnerFailure) as error:
        report['refusal'] = str(error)
        passed = False
    finally:
        try:
            held.verify()
            report['current_inputs_terminally_unchanged'] = True
        except (ValueError, OSError) as error:
            report['terminal_refusal'] = str(error)
            passed = False
        rows = {name: {'bytes': row[1], 'sha256': row[2], 'mode': stat.S_IMODE(row[0][2])}
                for name, row in held.files.items()}
        (output / 'source-inputs.json').write_bytes(canonical(rows))
        report['captured_source_count'] = len(rows)
        report['captured_sources_sha256'] = sha256(canonical(rows)).hexdigest()
        report['status'] = 'COMPLETE_CURRENT_BORROWED_SOURCE_CONTROLS_PASS' if passed else 'HOLD'
        (output / 'report.json').write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', choices=(profile.PROFILE,), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    report = run(args.source_profile, args.output)
    print(json.dumps({'status': report['status'], 'source_profile': report['source_profile'],
                      'qualification': report['qualification']}, sort_keys=True))
    return 0 if report['status'] == 'COMPLETE_CURRENT_BORROWED_SOURCE_CONTROLS_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
