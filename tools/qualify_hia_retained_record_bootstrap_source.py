"""Execute all six unchanged record source controls in their complete 36e tree.

This explicit historical source comparison preserves the original bootstrap,
its tests, construction evidence and workflow bytes. It reuses the complete
Git materializer, descriptor capture and bounded process owner used by the
main source domains. Current word32 B1/B2/B3 construction remains a separate
mandatory workflow step and receives no qualification from this comparison.
"""
from __future__ import annotations

import argparse
import ast
import base64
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

from tools import qualify_hia_main_source_domains as physical

SELF = 'tools/qualify_hia_retained_record_bootstrap_source.py'
TEST = 'tests/test_hia_retained_record_bootstrap_source.py'
ORIGINAL = 'tools/qualify_hia_verified_record_bootstrap.py'
ORIGINAL_TEST = 'tests/test_hia_verified_record_bootstrap_source.py'
WORKFLOW = '.github/workflows/hia-native-record.yml'
ORIGINAL_PIN = {'bytes': 13378, 'sha256': '065785d53b0994f794c1b2b76c2b402cf3699f342c3f8c4f08b672c0685adfa7'}
ORIGINAL_TEST_PIN = {'bytes': 7202, 'sha256': '6a1c93e2f79a11f0353eb2999102597f2b75a10f3f88ee1c9153dbd7f07e47ae'}
HISTORICAL_HEAD = '36e5382dcef9ddd1ff0f663676e9868f1d5367a2'
HISTORICAL_TREE = '64ab41bd86c36cc10ba64452a87c5c7dad0a94b4'
SOURCE_PROFILE = 'retained-record-36e-source6-v1'
SCHEMA = 'hepta.hia.retained-record-bootstrap-source.v1'
CURRENT_PROFILE = 'word32-selfhost-record-bootstrap-v1'
CURRENT_COMPILER = {'bytes': 646696, 'sha256': '6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3'}
QUALIFICATION = {
    'original_source_assertions_rewritten': False,
    'original_bootstrap_or_workflow_rewritten': False,
    'physical_current_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'current_bootstrap_executed': False,
    'native_execution_qualified': False,
    'whole_cold_qualified': False,
    'installed_product_qualified': False,
    'whole_program_retirement': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = physical.require, physical.pin, physical.canonical


def original_ids(reader, tests):
    require(type(reader) is bytes and pin(reader) == ORIGINAL_PIN,
            'complete original record bootstrap source differs')
    require(type(tests) is bytes and pin(tests) == ORIGINAL_TEST_PIN,
            'complete original six record source controls differ')
    classes = [node for node in ast.parse(tests).body if isinstance(node, ast.ClassDef)]
    require(len(classes) == 1 and classes[0].name == 'VerifiedRecordBootstrapSourceTests',
            'complete original record test owner differs')
    ids = [ORIGINAL_TEST[:-3].replace('/', '.') + '.' + classes[0].name + '.' + name
           for name in sorted(node.name for node in classes[0].body
                              if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))]
    require(len(ids) == len(set(ids)) == 6, 'all six original record source methods are required')
    return ids


def checked_historical_index(record):
    require(type(record) is dict and set(record) == {'head', 'tree', 'commit_base64', 'entries'}
            and record['head'] == HISTORICAL_HEAD and record['tree'] == HISTORICAL_TREE,
            'record source comparison requires its exact complete 36e Git domain')
    entries = physical.lineage.checked_git_index(record)
    require(len(entries) == 9722, 'the complete original 36e tree must contain all 9722 files')
    return entries


def historical_index(repo):
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(repo), *args],
                                       env=physical.git_environment(), timeout=30)
    commit = git('cat-file', 'commit', HISTORICAL_HEAD)
    entries = {}
    for row in git('ls-tree', '-r', '-z', HISTORICAL_HEAD).split(b'\0'):
        if row:
            metadata, encoded = row.split(b'\t', 1)
            mode, kind, blob = metadata.decode('ascii').split()
            name = encoded.decode('ascii')
            require(name not in entries, 'historical record Git path is repeated')
            entries[name] = {'mode': mode, 'kind': kind, 'blob': blob}
    record = {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE,
              'commit_base64': base64.b64encode(commit).decode('ascii'), 'entries': entries}
    checked_historical_index(record)
    return record


def checked_readers(capture):
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and capture.read(SELF) == EXECUTED_SOURCE,
            'executing retained record entry differs from its physical source')
    modules = (physical, physical.lineage, physical.custody, physical.owner)
    for module in modules:
        path = Path(module.__file__).resolve(strict=True)
        name = path.relative_to(ROOT).as_posix()
        raw = capture.read(name)
        physical.custody.code_identity.loaded_functions(module, raw)
        if module is physical:
            require(physical.ROOT == ROOT and name == physical.SELF
                    and raw == physical.EXECUTED_SOURCE,
                    'record comparison loaded another complete physical source-domain reader')
            declarations = [node.value for node in ast.parse(raw).body
                            if isinstance(node, ast.Assign)
                            and any(isinstance(target, ast.Name) and target.id == 'CHILD'
                                    for target in node.targets)]
            require(len(declarations) == 1 and ast.literal_eval(declarations[0]) == physical.CHILD,
                    'complete unchanged isolated source child program differs')
    physical.custody.code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    for node in ast.parse(EXECUTED_SOURCE).body:
        if isinstance(node, ast.Assign):
            try:
                expected = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    actual = globals().get(target.id)
                    require(type(actual) is type(expected) and canonical(actual) == canonical(expected),
                            'retained record literal declaration differs: ' + target.id)


def checked_result(record, expected, returncode):
    require(type(record) is dict and set(record) == {'schema', 'source_profile', 'planned_ids',
            'executed_ids', 'completed_ids', 'tests_run', 'method_relation', 'project_imports',
            'python_version', 'python_executable', 'errors', 'failures', 'skipped',
            'expected_failures', 'unexpected_successes'}
            and record['schema'] == SCHEMA + '.controls'
            and record['source_profile'] == SOURCE_PROFILE
            and type(expected) is list and len(expected) == len(set(expected)) == 6
            and record['planned_ids'] == expected and record['method_relation'] is None,
            'complete unchanged record source receipt or original plan differs')
    require(all(type(record[field]) is list for field in ('executed_ids', 'completed_ids', 'errors',
                'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
            and type(record['tests_run']) is int, 'retained record result fields differ')
    imports = record['project_imports']
    require(type(imports) is dict and all(
        imports.get(name[:-3].replace('/', '.')) == {'path': name, **expected_pin}
        for name, expected_pin in ((ORIGINAL, ORIGINAL_PIN), (ORIGINAL_TEST, ORIGINAL_TEST_PIN))),
        'original record tests or bootstrap escaped their exact physical source owners')
    passed = record['executed_ids'] == record['completed_ids'] == expected
    passed = passed and record['tests_run'] == 6 and not any(record[field] for field in (
        'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
    require(returncode == (0 if passed else 1), 'record source process status and receipt disagree')
    return passed


def run_child(root, output, identities):
    request = {'schema': SCHEMA, 'source_profile': SOURCE_PROFILE, 'ids': identities,
               'selectors': [ORIGINAL_TEST[:-3].replace('/', '.')],
               'test_files': {ORIGINAL: ORIGINAL_PIN, ORIGINAL_TEST: ORIGINAL_TEST_PIN},
               'current_module': None}
    raw = canonical(request)
    request_path, receipt = output / 'request.json', output / 'controls.json'
    request_path.write_bytes(raw)
    # The record workflow publishes its complete evidence directory. Pass only
    # ordinary execution settings, without importing runner service credentials
    # into the owner's durable request. No native selector is admitted here.
    allowed = ('PATH', 'HOME', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TMPDIR', 'TMP', 'TEMP', 'TZ', 'SYSTEMROOT')
    environment = {name: os.environ[name] for name in allowed if name in os.environ}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    process = physical.owner.run_owned(
        [sys.executable, '-I', '-B', '-c', physical.CHILD, str(root), str(request_path), str(receipt),
         sha256(raw).hexdigest()], cwd=root, env=environment,
        stdout_path=output / 'tests.stdout', stderr_path=output / 'tests.stderr',
        receipt_path=output / 'process-owner.json')
    require(process.get('status') == 'OWNED_PROCESS_COMPLETED'
            and process.get('cleanup', {}).get('complete') is True
            and request_path.read_bytes() == raw and receipt.is_file(),
            'retained record execution lacks its terminal receipt or complete owned cleanup')
    record = json.loads(receipt.read_bytes(), object_pairs_hook=physical.lineage._object)
    return record, checked_result(record, identities, process['returncode']), process


def run(source_profile, output, *, git_source=ROOT):
    require(type(source_profile) is str and source_profile == SOURCE_PROFILE,
            'the explicit retained 36e record source profile is required')
    output = Path(output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {'schema': SCHEMA, 'source_profile': SOURCE_PROFILE, 'status': 'HOLD',
              'historical_source': {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE},
              'current_bootstrap': {'required_source_profile': CURRENT_PROFILE,
                                    'expected_compiler': dict(CURRENT_COMPILER), 'executed_here': False},
              'qualification': {name: False for name in QUALIFICATION}}
    held = physical.custody.Capture(ROOT)
    passed = False
    try:
        checked_readers(held)
        reader, tests = held.read(ORIGINAL), held.read(ORIGINAL_TEST)
        identities = original_ids(reader, tests)
        held.read(TEST)
        held.read(WORKFLOW)
        report['original_source_ids'] = identities
        git_source = Path(git_source).resolve(strict=True)
        index = historical_index(git_source)
        (output / 'historical-git-index.json').write_bytes(canonical(index))
        with physical.materialized(git_source, index, output) as (root, historical):
            require(historical.read(ORIGINAL) == reader and historical.read(ORIGINAL_TEST) == tests,
                    'current retained record files differ from their complete historical originals')
            report['controls'], passed, report['process'] = run_child(root, output, identities)
            rows = {name: {'bytes': row[1], 'sha256': row[2],
                           'mode': stat.S_IMODE(row[0][2])}
                    for name, row in historical.files.items()}
            (output / 'historical-physical-inputs.json').write_bytes(canonical(rows))
            report['complete_historical_files'] = len(rows)
            report['complete_historical_bytes'] = sum(row['bytes'] for row in rows.values())
            require(report['complete_historical_files'] == 9722
                    and report['complete_historical_bytes'] == 624139799,
                    'the complete physical historical record source extent differs')
        report['complete_tree_blobs_modes_membership_and_terminal_capture_verified'] = True
        report['current_input_pins'] = {name: {'bytes': row[1], 'sha256': row[2],
                                              'mode': stat.S_IMODE(row[0][2])}
                                        for name, row in held.files.items()}
    except (ValueError, OSError, ImportError, subprocess.SubprocessError, physical.owner.OwnerFailure) as error:
        report['refusal'] = str(error)
        passed = False
    finally:
        try:
            checked_readers(held)
            held.verify()
            report['current_inputs_terminally_unchanged'] = True
        except (ValueError, OSError) as error:
            report['terminal_refusal'] = str(error)
            passed = False
        report['status'] = 'COMPLETE_RETAINED_RECORD_SOURCE_CONTROLS_PASS' if passed else 'HOLD'
        (output / 'report.json').write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', choices=(SOURCE_PROFILE,), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--git-source', type=Path, default=ROOT)
    args = parser.parse_args(argv)
    report = run(args.source_profile, args.output, git_source=args.git_source)
    print(json.dumps({'status': report['status'], 'source_profile': report['source_profile'],
                      'qualification': report['qualification']}, sort_keys=True))
    return 0 if report['status'] == 'COMPLETE_RETAINED_RECORD_SOURCE_CONTROLS_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
